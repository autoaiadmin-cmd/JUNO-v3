import asyncio
import ctypes
import datetime
import json
import logging
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import aiosqlite
import psutil
from PIL import ImageGrab
from pynput import keyboard, mouse
import uiautomation as auto
import win32gui
import win32process

from juno_core.config import settings, SCREENSHOTS_DIR
from juno_core.shadow.correlation_engine import correlation_engine
from juno_core.automation.win_driver import ensure_thread_com

logger = logging.getLogger("juno.shadow_learner")
user32 = ctypes.windll.user32


class ShadowLearnerDaemon:
    """
    Background Passive Imitation Learning Daemon (Shadow Learner).
    Monitors human operator desktop data entry in split-screen mode:
    - Left Side: Source Document (PDF / Email / Image / Order Scan)
    - Right Side: Target Application (ERP / Excel / Accounting Software)
    
    Passively observes mouse clicks and keystrokes, calculates real-time
    source-to-target correlations, and accumulates transaction sessions for
    multi-entry policy convergence without interrupting the human operator.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.db_path
        self.is_active = False
        self.total_observed_sessions = 0
        self.broadcast_callback: Optional[Callable[[Dict[str, Any]], None]] = None
        
        # Default Recording Mode (Workflow Purpose & Persona)
        self.active_workflow_purpose = "Purchase Invoice Entry"
        self.active_agent_role = "Invoice Entry Specialist"
        
        # Internal state
        self._mouse_listener: Optional[mouse.Listener] = None
        self._keyboard_listener: Optional[keyboard.Listener] = None
        self._text_buffer = ""
        self._text_buffer_target_elem: Optional[Dict[str, Any]] = None
        self._current_session_id = f"session_{int(time.time())}"
        self._current_actions: List[Dict[str, Any]] = []
        self._current_source_blocks: List[str] = []
        self._current_source_title = ""
        self._lock = threading.Lock()
        self._init_done = False

    def get_active_recording_mode(self) -> Dict[str, str]:
        """Return the default purpose and persona assigned to new live recordings."""
        return {
            "workflow_purpose": self.active_workflow_purpose,
            "agent_role": self.active_agent_role
        }

    def set_active_recording_mode(self, purpose: str, role: Optional[str] = None) -> Dict[str, str]:
        """Set the default purpose and persona assigned to new live recordings."""
        if purpose:
            self.active_workflow_purpose = purpose
        if role:
            self.active_agent_role = role
        logger.info(f"🎯 Default recording mode set to: Purpose='{self.active_workflow_purpose}', Persona='{self.active_agent_role}'")
        return self.get_active_recording_mode()

    async def _init_db(self):
        if self._init_done:
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS shadow_observations (
                    session_id TEXT PRIMARY KEY,
                    machine_id TEXT DEFAULT 'LOCAL-PC',
                    operator_name TEXT DEFAULT 'operator',
                    source_window TEXT,
                    target_window TEXT,
                    total_actions INTEGER,
                    correlations_json TEXT,
                    actions_json TEXT,
                    confidence REAL,
                    created_at TEXT
                )
            """)
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN machine_id TEXT DEFAULT 'LOCAL-PC'")
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN operator_name TEXT DEFAULT 'operator'")
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN status TEXT DEFAULT 'pending_review'")
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN workflow_purpose TEXT DEFAULT 'Purchase Invoice Entry'")
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN agent_role TEXT DEFAULT 'Invoice Entry Specialist'")
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN qa_notes_json TEXT DEFAULT '[]'")
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE shadow_observations ADD COLUMN attached_document_json TEXT DEFAULT NULL")
            except Exception:
                pass

            # Workflow Categories Table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS workflow_categories (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    icon TEXT DEFAULT '📁',
                    default_agent_role TEXT DEFAULT 'ERP Automation Agent',
                    description TEXT DEFAULT '',
                    expected_fields_json TEXT DEFAULT '[]',
                    created_at TEXT
                )
            """)
            await db.commit()

            # Seed default categories if empty
            async with db.execute("SELECT COUNT(*) FROM workflow_categories") as c_cursor:
                c_row = await c_cursor.fetchone()
                if c_row and c_row[0] == 0:
                    default_cats = [
                        (
                            "cat_purchase_invoice",
                            "Purchase Invoice Entry",
                            "🧾",
                            "Invoice Entry Specialist",
                            "Extracts purchase bill header details, supplier tax ID, date, line items with rate/qty, and posts voucher into accounting ERP.",
                            json.dumps(["invoice_number", "invoice_date", "vendor_name", "gstin_tax_id", "grand_total", "line_items"]),
                            datetime.datetime.now().isoformat()
                        ),
                        (
                            "cat_sales_order",
                            "Sales Order Booking",
                            "🛒",
                            "Sales Order Booking Agent",
                            "Processes customer purchase orders, matches customer account ledger, enters item SKUs, applies discounts, and books order.",
                            json.dumps(["order_number", "order_date", "customer_name", "items", "subtotal", "grand_total"]),
                            datetime.datetime.now().isoformat()
                        ),
                        (
                            "cat_inventory_grn",
                            "Inventory Goods Receipt (GRN)",
                            "📦",
                            "Inventory Management Agent",
                            "Records physical delivery challan quantities into warehouse stock register and reconciles against purchase order.",
                            json.dumps(["challan_number", "grn_date", "supplier_name", "item_code", "received_qty", "warehouse_location"]),
                            datetime.datetime.now().isoformat()
                        ),
                        (
                            "cat_bank_payment",
                            "Bank Payment & Voucher Booking",
                            "💳",
                            "Accounts Payable Agent",
                            "Enters vendor payment disbursements, cheque / UTR transaction numbers, TDS deductions, and settles pending bills.",
                            json.dumps(["voucher_number", "payment_date", "payee_name", "amount", "bank_account", "utr_ref"]),
                            datetime.datetime.now().isoformat()
                        ),
                        (
                            "cat_master_entry",
                            "Customer & Vendor Master Entry",
                            "👥",
                            "Master Data Management Agent",
                            "Creates new customer or supplier ledger accounts with GSTIN, billing/shipping address, payment terms, and credit limits.",
                            json.dumps(["entity_name", "gstin", "pan_number", "contact_person", "phone", "billing_address", "credit_days"]),
                            datetime.datetime.now().isoformat()
                        )
                    ]
                    await db.executemany("""
                        INSERT INTO workflow_categories (id, name, icon, default_agent_role, description, expected_fields_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, default_cats)
                    await db.commit()
            
            async with db.execute("SELECT COUNT(*) FROM shadow_observations") as cursor:
                row = await cursor.fetchone()
                self.total_observed_sessions = row[0] if row else 0
            self._init_done = True

    def start(self, broadcast_callback: Optional[Callable[[Dict[str, Any]], None]] = None):
        with self._lock:
            if self.is_active:
                return
            self.is_active = True
            if broadcast_callback:
                self.broadcast_callback = broadcast_callback
            self._current_session_id = f"session_{int(time.time())}"
            self._current_actions = []
            
            logger.info("Shadow Learner daemon started. Passively observing operator entries...")
            
            self._mouse_listener = mouse.Listener(on_click=self._on_click)
            self._keyboard_listener = keyboard.Listener(on_press=self._on_key)
            
            self._mouse_listener.start()
            self._keyboard_listener.start()

    def stop(self):
        with self._lock:
            if not self.is_active:
                return
            self.is_active = False
            self._flush_buffer()
            
            if self._mouse_listener:
                try:
                    self._mouse_listener.stop()
                except Exception:
                    pass
                self._mouse_listener = None
                
            if self._keyboard_listener:
                try:
                    self._keyboard_listener.stop()
                except Exception:
                    pass
                self._keyboard_listener = None
                
            logger.info("Shadow Learner daemon stopped.")

    def _get_active_windows_context(self) -> Dict[str, Any]:
        """Discover active target window and visible source document window."""
        ensure_thread_com()
        foreground_hwnd = user32.GetForegroundWindow()
        fg_title = win32gui.GetWindowText(foreground_hwnd).strip() if foreground_hwnd else ""
        
        source_title = ""
        source_blocks: List[str] = []
        
        def enum_win(hwnd, _):
            nonlocal source_title
            if not user32.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd).strip()
            title_lower = title.lower()
            if any(k in title_lower for k in [".pdf", "acrobat", "foxit", "reader", "invoice", "order", "bill", "document", "edge", "chrome"]) and "juno" not in title_lower:
                if hwnd != foreground_hwnd and not source_title:
                    source_title = title
            return True
            
        try:
            win32gui.EnumWindows(enum_win, None)
        except Exception:
            pass
            
        # Extract text snippets from source window if found
        if source_title:
            try:
                src_win = auto.WindowControl(searchDepth=1, SubName=source_title.split(" - ")[0])
                if src_win.Exists(0.1):
                    for elem in src_win.GetChildren():
                        name = elem.Name
                        if name and len(name.strip()) > 1:
                            source_blocks.append(name.strip())
            except Exception:
                pass

        return {
            "target_hwnd": foreground_hwnd,
            "target_title": fg_title,
            "source_title": source_title or "Source Document (PDF / Scan)",
            "source_blocks": source_blocks
        }

    def _capture_keyframe(self, session_id: str, action_idx: int) -> Optional[str]:
        """Capture lightweight compressed keyframe screenshot for AI training and admin review."""
        try:
            session_folder = SCREENSHOTS_DIR / "sessions" / session_id
            session_folder.mkdir(parents=True, exist_ok=True)
            img_filename = f"step_{action_idx}.jpg"
            img_path = session_folder / img_filename
            
            img = ImageGrab.grab()
            # Scale down if higher than 1280px width for space efficiency (~60-90KB per step)
            if img.width > 1280:
                scale = 1280.0 / float(img.width)
                new_size = (1280, int(float(img.height) * scale))
                img = img.resize(new_size)
                
            img.convert("RGB").save(str(img_path), "JPEG", quality=75, optimize=True)
            return f"/screenshots/sessions/{session_id}/{img_filename}"
        except Exception as e:
            logger.debug(f"Keyframe capture skipped: {e}")
            return None

    def _on_click(self, x: int, y: int, button, pressed: bool):
        if not self.is_active or not pressed:
            return
            
        ensure_thread_com()
        self._flush_buffer()
        
        # Resolve target element under cursor
        elem_info = {}
        try:
            elem = auto.ControlFromPoint(x, y)
            if elem:
                elem_info = {
                    "automation_id": elem.AutomationId or None,
                    "name": elem.Name or None,
                    "control_type": (elem.ControlTypeName or "").replace("Control", "") or None
                }
                rect = elem.BoundingRectangle
                if rect and (rect.right - rect.left) > 0 and (rect.bottom - rect.top) > 0:
                    elem_info["bounding_box"] = [rect.left, rect.top, rect.right, rect.bottom]
        except Exception:
            pass
            
        ctx = self._get_active_windows_context()
        # Avoid recording clicks inside JunoAgent UI itself
        if "juno" in ctx["target_title"].lower() and "localhost" in ctx["target_title"].lower():
            return
            
        elem_name = (elem_info.get("name") or "").lower()
        elem_id = (elem_info.get("automation_id") or "").lower()
        
        step_idx = len(self._current_actions) + 1
        shot_path = self._capture_keyframe(self._current_session_id, step_idx)
        
        # Check if clicking a Save / Post / Submit button completes the transaction
        if any(k in elem_name or k in elem_id for k in ["save", "post", "submit", "btnok", "btnpost", "btnsave"]):
            action = {
                "type": "click_save",
                "target": elem_info,
                "target_window": ctx["target_title"],
                "source_window": ctx["source_title"],
                "screenshot_path": shot_path,
                "timestamp": time.time()
            }
            self._current_actions.append(action)
            self._complete_transaction_session()
            return
            
        action = {
            "type": "click",
            "target": elem_info,
            "target_window": ctx["target_title"],
            "source_window": ctx["source_title"],
            "screenshot_path": shot_path,
            "timestamp": time.time()
        }
        self._current_actions.append(action)
        self._text_buffer_target_elem = elem_info
        self._current_source_blocks = ctx["source_blocks"]
        self._current_source_title = ctx["source_title"]

    def _on_key(self, key):
        if not self.is_active:
            return
            
        ensure_thread_com()
        # Detect transaction completion shortcut (Ctrl+S or F2)
        try:
            if hasattr(key, 'char') and key.char:
                if key.char == '\x13':  # Ctrl+S
                    self._flush_buffer()
                    self._complete_transaction_session()
                    return
                self._text_buffer += key.char
            elif key == keyboard.Key.space:
                self._text_buffer += " "
            elif key in (keyboard.Key.tab, keyboard.Key.enter):
                self._flush_buffer()
            elif key == keyboard.Key.f2:
                self._flush_buffer()
                self._complete_transaction_session()
        except Exception:
            pass
        except Exception:
            pass

    def _flush_buffer(self):
        if not self._text_buffer or not self._text_buffer.strip():
            self._text_buffer = ""
            return
            
        val = self._text_buffer.strip()
        self._text_buffer = ""
        elem_info = self._text_buffer_target_elem
        
        # Run Cross-Correlation Engine
        match = correlation_engine.find_best_source_match(
            typed_text=val,
            source_text_blocks=self._current_source_blocks,
            control_info=elem_info
        )
        
        ctx = self._get_active_windows_context()
        
        step_idx = len(self._current_actions) + 1
        shot_path = self._capture_keyframe(self._current_session_id, step_idx)
        
        action = {
            "type": "type_text",
            "typed_value": val,
            "target": elem_info,
            "target_window": ctx["target_title"],
            "source_window": ctx["source_title"],
            "correlation": match,
            "screenshot_path": shot_path,
            "timestamp": time.time()
        }
        self._current_actions.append(action)
        
        if self.broadcast_callback:
            try:
                self.broadcast_callback({
                    "type": "shadow_action_observed",
                    "action": action,
                    "session_actions_count": len(self._current_actions)
                })
            except Exception:
                pass

    def _complete_transaction_session(self):
        if not self._current_actions:
            return
            
        session_id = self._current_session_id
        actions = list(self._current_actions)
        self._current_actions = []
        self._current_session_id = f"session_{int(time.time())}"
        
        type_actions = [a for a in actions if a["type"] == "type_text"]
        correlated = [a for a in actions if a.get("correlation")]
        conf = round(len(correlated) / max(1, len(type_actions)), 2) if type_actions else 1.0
        
        logger.info(f"Completed Shadow Observation Session '{session_id}' with {len(actions)} actions (Confidence: {int(conf * 100)}%).")
        self.total_observed_sessions += 1
        
        # Save to SQLite asynchronously
        threading.Thread(target=self._save_session_sync, args=(session_id, actions, conf), daemon=True).start()
        
        if self.broadcast_callback:
            try:
                self.broadcast_callback({
                    "type": "shadow_session_completed",
                    "session_id": session_id,
                    "total_actions": len(actions),
                    "confidence": conf,
                    "total_sessions": self.total_observed_sessions
                })
            except Exception:
                pass

    def _save_session_sync(self, session_id: str, actions: List[Dict[str, Any]], confidence: float):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def do_save():
            await self._init_db()
            async with aiosqlite.connect(self.db_path) as db:
                target_win = actions[0].get("target_window", "Target Application") if actions else "Target Application"
                source_win = actions[0].get("source_window", "Source Document") if actions else "Source Document"
                correlations = [a.get("correlation") for a in actions if a.get("correlation")]
                machine_id = getattr(settings, 'machine_id', 'LOCAL-PC')
                operator_name = getattr(settings, 'operator_name', 'operator')
                
                await db.execute("""
                    INSERT OR REPLACE INTO shadow_observations
                    (session_id, machine_id, operator_name, source_window, target_window, total_actions, 
                     correlations_json, actions_json, confidence, created_at, workflow_purpose, agent_role)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    session_id, machine_id, operator_name, source_win, target_win, len(actions),
                    json.dumps(correlations), json.dumps(actions), confidence,
                    time.strftime("%Y-%m-%dT%H:%M:%S"),
                    self.active_workflow_purpose,
                    self.active_agent_role
                ))
                await db.commit()
                
            # If configured with a remote central server URL, push observation across the network
            try:
                server_url = getattr(settings, 'central_server_url', '')
                if server_url and not any(k in server_url for k in ["127.0.0.1", "localhost"]):
                    import httpx
                    async with httpx.AsyncClient(timeout=30.0) as client:
                        # Step 1: Push session metadata (JSON)
                        await client.post(f"{server_url}/api/shadow/report-session", json={
                            "session_id": session_id,
                            "machine_id": machine_id,
                            "operator_name": operator_name,
                            "source_window": source_win,
                            "target_window": target_win,
                            "total_actions": len(actions),
                            "correlations": correlations,
                            "actions": actions,
                            "confidence": confidence,
                            "workflow_purpose": self.active_workflow_purpose,
                            "agent_role": self.active_agent_role
                        }, timeout=10.0)

                        # Step 2: Upload each screenshot file so the server dashboard can display them
                        for action in actions:
                            shot_path_str = action.get("screenshot_path")
                            if not shot_path_str:
                                continue
                            # screenshot_path is a relative URL like /screenshots/sessions/{id}/step_N.jpg
                            # Resolve it to the actual file on the client's local disk
                            rel = shot_path_str.lstrip("/")  # "screenshots/sessions/{id}/step_N.jpg"
                            local_file = SCREENSHOTS_DIR.parent / rel  # DATA_DIR / rel (correct path)
                            if not local_file.exists():
                                # Also try directly under SCREENSHOTS_DIR/sessions folder
                                session_path = Path(shot_path_str)
                                local_file = SCREENSHOTS_DIR / "sessions" / session_id / session_path.name
                            if not local_file.exists():
                                logger.debug(f"Screenshot file not found locally, skipping upload: {shot_path_str}")
                                continue
                            try:
                                step_filename = Path(shot_path_str).name
                                with open(local_file, "rb") as img_f:
                                    await client.post(
                                        f"{server_url}/api/shadow/upload-screenshot",
                                        params={"session_id": session_id, "step_filename": step_filename},
                                        files={"file": (step_filename, img_f, "image/jpeg")},
                                        timeout=15.0
                                    )
                                logger.debug(f"Uploaded screenshot to server: {step_filename}")
                            except Exception as img_err:
                                logger.debug(f"Could not upload screenshot {shot_path_str}: {img_err}")
            except Exception as e:
                logger.debug(f"Could not push observation to central server: {e}")
        
        loop.run_until_complete(do_save())
        loop.close()

    async def save_remote_observation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Accept an observation pushed from a remote network client workstation."""
        await self._init_db()
        session_id = data.get("session_id", f"remote_{int(time.time())}")
        machine_id = data.get("machine_id", "REMOTE-PC")
        operator_name = data.get("operator_name", "operator")
        source_win = data.get("source_window", "Source Document")
        target_win = data.get("target_window", "Target Application")
        purpose = data.get("workflow_purpose", self.active_workflow_purpose)
        role = data.get("agent_role", self.active_agent_role)
        actions = data.get("actions", [])
        correlations = data.get("correlations", [])
        confidence = float(data.get("confidence", 0.95))
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO shadow_observations
                (session_id, machine_id, operator_name, source_window, target_window, total_actions, 
                 correlations_json, actions_json, confidence, created_at, workflow_purpose, agent_role)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id, machine_id, operator_name, source_win, target_win, len(actions),
                json.dumps(correlations), json.dumps(actions), confidence,
                time.strftime("%Y-%m-%dT%H:%M:%S"),
                purpose,
                role
            ))
            await db.commit()
            
        self.total_observed_sessions += 1
        if self.broadcast_callback:
            try:
                self.broadcast_callback({
                    "type": "shadow_session_completed",
                    "session_id": session_id,
                    "machine_id": machine_id,
                    "operator_name": operator_name,
                    "total_actions": len(actions),
                    "confidence": confidence,
                    "total_sessions": self.total_observed_sessions
                })
            except Exception:
                pass
        return {"status": "success", "session_id": session_id}

    async def get_all_observations(self, machine_id: Optional[str] = None) -> List[Dict[str, Any]]:
        await self._init_db()
        sessions = []
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if machine_id and machine_id != "all":
                cursor = await db.execute("SELECT * FROM shadow_observations WHERE machine_id = ? ORDER BY created_at DESC LIMIT 50", (machine_id,))
            else:
                cursor = await db.execute("SELECT * FROM shadow_observations ORDER BY created_at DESC LIMIT 50")
            rows = await cursor.fetchall()
            for r in rows:
                r_keys = r.keys()
                sessions.append({
                    "session_id": r["session_id"],
                    "machine_id": r["machine_id"] if "machine_id" in r_keys and r["machine_id"] else "LOCAL-PC",
                    "operator_name": r["operator_name"] if "operator_name" in r_keys and r["operator_name"] else "operator",
                    "status": r["status"] if "status" in r_keys and r["status"] else "pending_review",
                    "workflow_purpose": r["workflow_purpose"] if "workflow_purpose" in r_keys and r["workflow_purpose"] else "Purchase Invoice Entry",
                    "agent_role": r["agent_role"] if "agent_role" in r_keys and r["agent_role"] else "Invoice Entry Specialist",
                    "qa_notes": json.loads(r["qa_notes_json"]) if "qa_notes_json" in r_keys and r["qa_notes_json"] else [],
                    "source_window": r["source_window"],
                    "target_window": r["target_window"],
                    "total_actions": r["total_actions"],
                    "correlations": json.loads(r["correlations_json"]),
                    "actions": json.loads(r["actions_json"]),
                    "confidence": r["confidence"],
                    "created_at": r["created_at"],
                    "attached_document": json.loads(r["attached_document_json"]) if "attached_document_json" in r_keys and r["attached_document_json"] else None
                })
        return sessions

    async def set_attached_document(self, session_id: str, attached_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Persist uploaded source document metadata on a shadow observation session."""
        await self._init_db()
        sessions = await self.get_all_observations()
        target = next((s for s in sessions if s["session_id"] == session_id), None)
        if not target:
            raise ValueError(f"Session {session_id} not found")

        source_label = f"Document: {attached_doc.get('filename', 'Upload')}"
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE shadow_observations
                SET attached_document_json = ?, source_window = ?
                WHERE session_id = ?
            """, (json.dumps(attached_doc), source_label, session_id))
            await db.commit()

        return {"status": "attached", "session_id": session_id, "attached_document": attached_doc}

    async def create_document_session(self, attached_doc: Dict[str, Any]) -> str:
        """Create a dashboard session entry for a standalone document upload."""
        await self._init_db()
        session_id = f"doc_session_{int(time.time())}"
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        source_label = f"Document: {attached_doc.get('filename', 'Upload')}"
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO shadow_observations
                (session_id, machine_id, operator_name, source_window, target_window, total_actions,
                 correlations_json, actions_json, confidence, created_at, status,
                 workflow_purpose, agent_role, qa_notes_json, attached_document_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                settings.machine_id,
                settings.operator_name,
                source_label,
                "Document Upload",
                0,
                "[]",
                "[]",
                0.0,
                now,
                "pending_review",
                self.active_workflow_purpose,
                self.active_agent_role,
                "[]",
                json.dumps(attached_doc)
            ))
            await db.commit()
        return session_id

    async def approve_session(self, session_id: str, purpose: str, agent_role: str, qa_notes: List[Any]) -> Dict[str, Any]:
        """Approve a reviewed session and mark it as ready in the AI training pool."""
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE shadow_observations
                SET status = 'approved', workflow_purpose = ?, agent_role = ?, qa_notes_json = ?
                WHERE session_id = ?
            """, (purpose, agent_role, json.dumps(qa_notes), session_id))
            await db.commit()
        return {"status": "approved", "session_id": session_id}

    async def mark_sessions_trained(self, session_ids: List[str]) -> bool:
        """Mark sessions as successfully trained into the AI model."""
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            for sid in session_ids:
                await db.execute("UPDATE shadow_observations SET status = 'trained' WHERE session_id = ?", (sid,))
            await db.commit()
        return True

    async def get_all_machines(self) -> List[Dict[str, Any]]:
        """Return list of distinct workstations contributing observations to the fleet."""
        await self._init_db()
        machines = []
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT machine_id, operator_name, COUNT(*) as session_count, MAX(created_at) as last_seen
                FROM shadow_observations
                GROUP BY machine_id, operator_name
                ORDER BY last_seen DESC
            """)
            rows = await cursor.fetchall()
            for r in rows:
                machines.append({
                    "machine_id": r[0] or "LOCAL-PC",
                    "operator_name": r[1] or "operator",
                    "session_count": r[2],
                    "last_seen": r[3]
                })
        return machines

    async def update_observation(self, session_id: str, updated_actions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Update an observation session after user adds/edits/deletes steps in the UI."""
        await self._init_db()
        correlations = [a.get("correlation") for a in updated_actions if a.get("correlation")]
        # Recalculate confidence
        if correlations:
            conf = round(sum(c.get("confidence", 0.8) for c in correlations) / len(correlations), 2)
        else:
            conf = 0.85
            
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE shadow_observations
                SET total_actions = ?, correlations_json = ?, actions_json = ?, confidence = ?
                WHERE session_id = ?
            """, (
                len(updated_actions),
                json.dumps(correlations),
                json.dumps(updated_actions),
                conf,
                session_id
            ))
            await db.commit()
            
        return {
            "session_id": session_id,
            "total_actions": len(updated_actions),
            "correlations": correlations,
            "actions": updated_actions,
            "confidence": conf
        }

    async def clean_session_noise(self, session_id: str) -> Dict[str, Any]:
        """Purge system noise clicks (Start menu, taskbar, browser tabs, close/minimize buttons)."""
        sessions = await self.get_all_observations()
        target_session = next((s for s in sessions if s["session_id"] == session_id), None)
        if not target_session:
            raise ValueError(f"Session {session_id} not found")
            
        noise_names = {"start", "microsoft edge", "google chrome", "close", "minimize", "maximize", "system", "taskbar", "shell_traywnd"}
        cleaned_actions = []
        
        for act in target_session.get("actions", []):
            act_type = act.get("type")
            target = act.get("target") or {}
            name = (target.get("name") or "").lower().strip()
            autoid = (target.get("automation_id") or "").lower().strip()
            
            # Keep all text typing actions
            if act_type == "type_text":
                cleaned_actions.append(act)
                continue
                
            # Filter out obvious OS shell clicks
            if any(n == name or n in autoid for n in noise_names):
                continue
            if "edge" in name or "chrome" in name or "taskbar" in name:
                continue
                
            cleaned_actions.append(act)
            
        return await self.update_observation(session_id, cleaned_actions)

    async def delete_observation(self, session_id: str) -> bool:
        """Delete an individual observation session from SQLite."""
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM shadow_observations WHERE session_id = ?", (session_id,))
            await db.commit()
        sessions = await self.get_all_observations()
        self.total_observed_sessions = len(sessions)
        logger.info(f"🗑️ Deleted observation session '{session_id}'")
        return True

    async def delete_all_observations(self) -> bool:
        """Clear all observation records from SQLite."""
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM shadow_observations")
            await db.commit()
            self.total_observed_sessions = 0
        return True

    async def get_all_categories(self) -> List[Dict[str, Any]]:
        """Return all defined workflow categories with descriptions and agent personas."""
        await self._init_db()
        cats = []
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM workflow_categories ORDER BY name ASC")
            rows = await cursor.fetchall()
            for r in rows:
                cats.append({
                    "id": r["id"],
                    "name": r["name"],
                    "icon": r["icon"],
                    "default_agent_role": r["default_agent_role"],
                    "description": r["description"],
                    "expected_fields": json.loads(r["expected_fields_json"]) if r["expected_fields_json"] else [],
                    "created_at": r["created_at"]
                })
        return cats

    async def save_category(self, cat_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update a workflow category."""
        await self._init_db()
        cat_id = cat_data.get("id") or f"cat_{int(time.time())}"
        name = cat_data.get("name", "Custom Workflow")
        icon = cat_data.get("icon", "📁")
        role = cat_data.get("default_agent_role", "ERP Automation Agent")
        desc = cat_data.get("description", "")
        fields_json = json.dumps(cat_data.get("expected_fields", []))
        created_at = datetime.datetime.now().isoformat()

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO workflow_categories (id, name, icon, default_agent_role, description, expected_fields_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    icon = excluded.icon,
                    default_agent_role = excluded.default_agent_role,
                    description = excluded.description,
                    expected_fields_json = excluded.expected_fields_json
            """, (cat_id, name, icon, role, desc, fields_json, created_at))
            await db.commit()

        return {
            "id": cat_id,
            "name": name,
            "icon": icon,
            "default_agent_role": role,
            "description": desc,
            "expected_fields": cat_data.get("expected_fields", []),
            "created_at": created_at
        }

    async def delete_category(self, cat_id: str) -> bool:
        """Delete a workflow category."""
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM workflow_categories WHERE id = ?", (cat_id,))
            await db.commit()
        return True

    async def merge_sessions(self, session_ids: List[str], custom_purpose: Optional[str] = None) -> Dict[str, Any]:
        """Merge multiple fragmented observation sessions into one single continuous entry session."""
        if len(session_ids) < 2:
            raise ValueError("Need at least 2 sessions to merge")
            
        sessions = await self.get_all_observations()
        selected = [s for s in sessions if s["session_id"] in session_ids]
        if len(selected) < 2:
            raise ValueError("Could not find all specified sessions to merge")
            
        # Sort chronologically
        selected.sort(key=lambda s: s.get("created_at", ""))
        
        # Combine actions
        merged_actions = []
        for s in selected:
            merged_actions.extend(s.get("actions", []))
            
        primary = selected[0]
        merged_id = f"merged_{int(time.time())}"
        purpose = custom_purpose or primary.get("workflow_purpose", "Purchase Invoice Entry")
        agent_role = primary.get("agent_role", "Invoice Entry Specialist")
        target_win = primary.get("target_window", "Target ERP Application")
        source_win = primary.get("source_window", "Source Document")
        
        # Calculate combined correlations
        correlations = correlation_engine.cross_correlate_entry(
            source_elements=[], 
            target_actions=merged_actions
        )
        conf = round(sum(c.get("confidence", 0.95) for c in correlations) / max(len(correlations), 1), 2) if correlations else 0.95
        created_at = datetime.datetime.now().isoformat()
        
        # Save merged session and delete fragmented ones
        await self._init_db()
        async with aiosqlite.connect(self.db_path) as db:
            # Delete old sessions
            placeholders = ",".join("?" * len(session_ids))
            await db.execute(f"DELETE FROM shadow_observations WHERE session_id IN ({placeholders})", session_ids)
            
            # Insert merged session
            await db.execute("""
                INSERT INTO shadow_observations 
                (session_id, machine_id, operator_name, source_window, target_window, total_actions, 
                 correlations_json, actions_json, confidence, created_at, status, workflow_purpose, agent_role, qa_notes_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                merged_id,
                primary.get("machine_id", "LOCAL-PC"),
                primary.get("operator_name", "operator"),
                source_win,
                target_win,
                len(merged_actions),
                json.dumps(correlations),
                json.dumps(merged_actions),
                conf,
                created_at,
                "pending_review",
                purpose,
                agent_role,
                json.dumps([f"Merged from {len(selected)} sessions: {', '.join(session_ids)}"])
            ))
            await db.commit()
            
        logger.info(f"🔗 Successfully merged {len(session_ids)} sessions into '{merged_id}' with {len(merged_actions)} actions")
        return {
            "session_id": merged_id,
            "total_actions": len(merged_actions),
            "merged_from": session_ids,
            "status": "pending_review",
            "workflow_purpose": purpose,
            "agent_role": agent_role
        }


shadow_learner_daemon = ShadowLearnerDaemon()
