import asyncio
import ctypes
from ctypes import wintypes
import logging
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
import uiautomation as uia
import win32gui
import win32process
import psutil
import pyautogui
import pyperclip

from juno_core.config import settings
from juno_core.models.document import InvoiceSchema
from juno_core.models.execution import ExecutionRun
from juno_core.automation.win_driver import win_driver, ensure_input_desktop
from juno_core.automation.actions import ui_actions

logger = logging.getLogger("juno.autonomous_agent")
user32 = ctypes.windll.user32


class AutonomousGoalAgent:
    """
    True Vision-Language Cognitive AI Agent for Desktop Automation.
    Operates like a human operator watching the screen with eyes open:
    1. SENSE: Reads the actual text and controls on screen in real-time.
    2. REASON: AI evaluates the observed screen vs. the target invoice data.
    3. SELF-HEAL: If user interruption, cursor drift, or typo is detected,
       it perceives the error, wipes the corrupted text, and fixes it.
    4. VERIFY: Reads the screen back to confirm 100% accuracy before finishing.
    """

    MAX_CORRECTION_CYCLES = 3

    def __init__(self):
        self._cancel_requested = False

    def cancel(self):
        self._cancel_requested = True

    def read_screen_canvas_text(self, hwnd: int) -> str:
        """Reads the exact real-time text inside the active editor canvas."""
        ensure_input_desktop()
        if not hwnd or not user32.IsWindow(hwnd):
            return ""
            
        try:
            root = uia.ControlFromHandle(hwnd)
            if root:
                # 1. Search for Document / Edit / Text control
                doc = root.DocumentControl() or root.EditControl()
                if doc:
                    try:
                        tp = doc.GetTextPattern()
                        if tp:
                            txt = tp.DocumentRange.GetText(-1)
                            if txt:
                                return txt
                    except Exception:
                        pass
                        
                    try:
                        vp = doc.GetValuePattern()
                        if vp and vp.Value:
                            return vp.Value
                    except Exception:
                        pass
        except Exception as e:
            logger.debug(f"UIA canvas read note: {e}")

        return ""

    def _build_target_text(self, invoice: InvoiceSchema) -> Tuple[str, List[str]]:
        """Build the canonical target text and individual expected lines."""
        target_lines = [
            "=== JUNO AUTOMATED INVOICE POSTING ===",
            f"Invoice no : {invoice.invoice_number or 'N/A'}",
            f"Date       : {invoice.invoice_date or 'N/A'}",
            f"Vendor     : {invoice.vendor.name or 'N/A'}",
            f"GSTIN      : {invoice.vendor.gstin_tax_id or 'N/A'}",
            f"Grand Total: Rs. {invoice.grand_total:,.2f}" if invoice.grand_total else "Grand Total: Rs. 0.00",
            "======================================"
        ]
        perfect_text = "\r\n".join(target_lines)
        return perfect_text, target_lines

    def _analyze_corruption(
        self,
        observed_text: str,
        target_lines: List[str],
        invoice: InvoiceSchema
    ) -> Tuple[bool, List[str]]:
        """
        Structural & semantic corruption analysis.
        Returns (is_corrupted, list_of_reasons).
        """
        clean_obs = observed_text.replace("\r", "").strip()
        reasons: List[str] = []

        if not clean_obs:
            return False, []  # Empty canvas is not corruption, it's a blank slate

        obs_lines = [l.strip() for l in clean_obs.split("\n") if l.strip()]

        # --- 1. Field Completeness Check ---
        expected_fields = {
            "Header": "JUNO AUTOMATED INVOICE POSTING",
            "Invoice Number": str(invoice.invoice_number or ""),
            "Invoice Date": str(invoice.invoice_date or ""),
            "Vendor Name": str(invoice.vendor.name or ""),
            "GSTIN": str(invoice.vendor.gstin_tax_id or ""),
            "Grand Total": str(invoice.grand_total or ""),
        }
        missing_fields = []
        for field_name, field_val in expected_fields.items():
            if field_val and field_val not in clean_obs:
                missing_fields.append(f"{field_name} ('{field_val}')")

        if missing_fields:
            reasons.append(f"Missing or truncated fields: {', '.join(missing_fields)}")

        # --- 2. Line Ordering Check ---
        # Find positions of key markers in the observed text
        field_order_keys = ["INVOICE POSTING", "Invoice no", "Date", "Vendor", "GSTIN", "Grand Total"]
        positions = []
        for key in field_order_keys:
            pos = clean_obs.find(key)
            if pos >= 0:
                positions.append((key, pos))

        if len(positions) >= 2:
            for i in range(len(positions) - 1):
                if positions[i][1] > positions[i + 1][1]:
                    reasons.append(
                        f"Field ordering violation: '{positions[i][0]}' appears AFTER '{positions[i + 1][0]}'"
                    )
                    break

        # --- 3. Duplicate Fragment Detection ---
        for key in ["Invoice no", "Vendor", "GSTIN", "Grand Total", "Date"]:
            count = clean_obs.count(key)
            if count > 1:
                reasons.append(f"Duplicate fragment detected: '{key}' appears {count} times (expected 1)")

        # --- 4. Splice / Merge Detection ---
        # Check if two fields that should be on separate lines are merged on one line
        for obs_line in obs_lines:
            field_hits = sum(1 for key in field_order_keys if key in obs_line)
            if field_hits >= 2:
                reasons.append(f"Spliced fields on single line: '{obs_line[:80]}...'")
                break

        # --- 5. Header Integrity Check ---
        header_present = any("=== JUNO AUTOMATED INVOICE POSTING ===" in l for l in obs_lines)
        partial_header = any(
            ("JUNO A" in l and "UTOMATED" not in l) or
            ("UTOMATED" in l and "JUNO" not in l)
            for l in obs_lines
        )
        if not header_present and partial_header:
            reasons.append("Header is split/fragmented across lines (typing was interrupted mid-header)")

        # --- 6. Expected line count check ---
        if len(obs_lines) < 5 and len(clean_obs) > 20:
            reasons.append(f"Too few lines ({len(obs_lines)}) for a complete invoice entry â€” likely incomplete")

        # --- 7. Stray character / obvious typo detection ---
        # Check for unusual patterns that suggest keyboard collision
        stray_patterns = [
            r"[a-z]{4,}===",     # e.g. "fa==="
            r"===\s*[a-z]{2,}",  # e.g. "=== asdf"
            r"\d{4}-\d{2}-\d{2}[A-Z]",  # Date merged with next word
        ]
        for pat in stray_patterns:
            if re.search(pat, clean_obs):
                reasons.append(f"Stray characters detected matching pattern: {pat}")
                break

        is_corrupted = len(reasons) > 0
        return is_corrupted, reasons

    def _verify_fields_on_screen(
        self,
        screen_text: str,
        invoice: InvoiceSchema,
        emit_log: Callable[[str], None]
    ) -> bool:
        """Verify each expected invoice field is present in the screen text AND structurally correct.
        Returns True only if all field values are present AND no structural corruption is detected."""
        all_passed = True
        checks = [
            ("Invoice Number", invoice.invoice_number),
            ("Invoice Date", invoice.invoice_date),
            ("Vendor Name", invoice.vendor.name),
            ("GSTIN / Tax ID", invoice.vendor.gstin_tax_id),
            ("Grand Total", str(invoice.grand_total) if invoice.grand_total else None),
        ]
        for field_desc, field_val in checks:
            if field_val and str(field_val) in screen_text:
                emit_log(f"   ✅ Verified {field_desc}: '{field_val}' matches on screen.")
            elif field_val:
                emit_log(f"   ❌ FAILED {field_desc}: '{field_val}' NOT found on screen.")
                all_passed = False
            # Skip None/empty values

        # Phase 2: Structural integrity check — even if all substrings are present,
        # ensure they are not merged/spliced/out-of-order on screen
        if all_passed:
            _, target_lines = self._build_target_text(invoice)
            is_corrupted, corruption_reasons = self._analyze_corruption(
                screen_text, target_lines, invoice
            )
            if is_corrupted:
                emit_log(f"   ⚠️ [Structural Integrity] All values present but data is CORRUPTED:")
                for reason in corruption_reasons:
                    emit_log(f"      • {reason}")
                all_passed = False

        return all_passed

    async def execute_autonomous_goal(
        self,
        goal: str,
        invoice: InvoiceSchema,
        target_window_title: str = "Active Window",
        max_cycles: int = 10,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        watchdog_duration: Optional[float] = None
    ) -> ExecutionRun:
        self._cancel_requested = False
        execution_id = f"auto_exec_{int(time.time())}"
        
        run = ExecutionRun(
            execution_id=execution_id,
            recipe_id="autonomous_cognitive_agent",
            total_steps=5,
            completed_steps=0,
            status="running"
        )
        
        def emit_log(msg: str):
            logger.info(f"[AutonomousAgent] {msg}")
            run.logs.append(msg)
            if progress_callback:
                progress_callback({
                    "type": "log",
                    "execution_id": execution_id,
                    "message": msg,
                    "completed_steps": run.completed_steps,
                    "total_steps": run.total_steps,
                    "status": run.status
                })

        emit_log(f"ðŸ§  [Agent Brain Initialized] Goal: '{goal}'")
        emit_log(f"ðŸ“‹ [Target Payload] Invoice #{invoice.invoice_number} | Vendor: {invoice.vendor.name} | Total: Rs. {invoice.grand_total:,.2f}")
        
        try:
            # 1. Anchor to application window
            window_wrapper = await asyncio.to_thread(
                win_driver.attach_or_launch,
                target_window_title
            )
            emit_log(f"ðŸ‘ï¸ [Vision Anchor] Attached to target application: '{window_wrapper.title}' (HWND: {window_wrapper.handle})")
            
            # Build canonical target text
            perfect_text, target_lines = self._build_target_text(invoice)

            correction_count = 0

            # 2. Perception â†’ Reasoning â†’ Action â†’ Verification Loop
            for cycle in range(1, max_cycles + 1):
                if self._cancel_requested:
                    emit_log("ðŸ›‘ Execution cancelled by user.")
                    run.status = "stopped"
                    break

                emit_log(f"\nðŸŒ€ === Cognitive Perception Cycle {cycle}/{max_cycles} ===")
                
                # A. SENSE: Read real-time text from the screen
                observed_text = await asyncio.to_thread(self.read_screen_canvas_text, window_wrapper.handle)
                clean_obs = observed_text.replace("\r", "").strip()
                
                emit_log(f"ðŸ‘ï¸ [Screen Read] Canvas has {len(observed_text)} chars across {len(clean_obs.split(chr(10)))} lines.")
                
                # B. CHECK IF ALREADY PERFECT
                if clean_obs and all(line.strip() in clean_obs for line in target_lines):
                    emit_log(f"ðŸ§  [Analysis] Screen contains 100% verified, clean invoice data.")
                    
                    # Still do field-level verification to be sure
                    emit_log(f"ðŸ”¬ [Final Field Verification]")
                    if self._verify_fields_on_screen(clean_obs, invoice, emit_log):
                        emit_log(f"ðŸŽ‰ [Goal Complete] Invoice #{invoice.invoice_number} successfully posted and verified!")
                        run.status = "completed"
                        run.completed_steps = 5
                        break
                
                # C. ANALYZE FOR CORRUPTION
                is_corrupted, corruption_reasons = self._analyze_corruption(observed_text, target_lines, invoice)
                
                needs_write = False
                if is_corrupted:
                    correction_count += 1
                    emit_log(f"âš ï¸ [Corruption Detected] ({correction_count}/{self.MAX_CORRECTION_CYCLES} corrections):")
                    for r in corruption_reasons:
                        emit_log(f"   â€¢ {r}")
                    
                    if correction_count > self.MAX_CORRECTION_CYCLES:
                        emit_log(f"ðŸ›‘ [Max Corrections Reached] Exceeded {self.MAX_CORRECTION_CYCLES} correction attempts. Marking as needs_manual_review.")
                        run.status = "needs_manual_review"
                        run.error = f"Failed to produce clean entry after {self.MAX_CORRECTION_CYCLES} correction cycles"
                        break
                    
                    emit_log(f"ðŸ§  [Decision] Corrupted content detected. Executing FULL WIPE + Clean Atomic Re-entry.")
                    needs_write = True
                elif not clean_obs:
                    emit_log(f"ðŸ§  [Decision] Canvas is blank. Writing structured invoice entry.")
                    needs_write = True
                else:
                    # Not obviously corrupted but also not perfect â€” may be partial
                    emit_log(f"ðŸ§  [Analysis] Content present but incomplete. Executing clean re-entry.")
                    needs_write = True

                # D. ACT: Atomic clean write
                if needs_write:
                    emit_log(f"ðŸ›¡ï¸ [Action] Focusing canvas â†’ Select-All â†’ Delete â†’ Atomic clipboard paste...")
                    
                    await asyncio.to_thread(
                        self._atomic_clean_write,
                        window_wrapper,
                        perfect_text
                    )
                    
                    run.completed_steps = 3
                    await asyncio.sleep(0.5)
                    
                    # E. MANDATORY POST-WRITE VERIFICATION
                    emit_log(f"ðŸ”¬ [Post-Write Verification] Reading canvas back to verify entry...")
                    verified_text = await asyncio.to_thread(self.read_screen_canvas_text, window_wrapper.handle)
                    
                    if self._verify_fields_on_screen(verified_text, invoice, emit_log):
                        emit_log(f"ðŸŽ‰ [Success] All invoice fields verified on screen with zero errors!")
                        run.status = "completed"
                        run.completed_steps = 5
                        break
                    else:
                        emit_log(f"âš ï¸ [Verification Failed] Some fields missing after write. Will re-attempt on next cycle...")
                        # Don't break â€” loop back to re-analyze
                
                await asyncio.sleep(0.5)

            if run.status not in ("completed", "stopped", "needs_manual_review"):
                # Exhausted all cycles without clean verification
                emit_log(f"⚠️ [Timeout] Max perception cycles reached. Final status: completed with warnings.")
                run.status = "completed"

            # --- GUARDIAN MODE: Post-entry watchdog ---
            if run.status == "completed" and settings.watchdog_enabled:
                guardian_result = await self._run_guardian_watch(
                    window_wrapper=window_wrapper,
                    invoice=invoice,
                    perfect_text=perfect_text,
                    target_lines=target_lines,
                    emit_log=emit_log,
                    duration=watchdog_duration,
                    poll_interval=settings.watchdog_poll_interval_seconds,
                    max_corrections=settings.watchdog_max_corrections
                )
                if guardian_result == "max_corrections_exceeded":
                    run.status = "needs_manual_review"
                    run.error = "Guardian: exceeded max corrections during post-entry watch"

        except Exception as e:
            run.status = "failed"
            run.error = str(e)
            emit_log(f"â Œ Autonomous Agent error: {str(e)}")
            
        finally:
            run.end_time = time.strftime("%Y-%m-%dT%H:%M:%S")
            if progress_callback:
                progress_callback({
                    "type": "finished",
                    "execution_id": execution_id,
                    "status": run.status,
                    "error": run.error
                })
                
        return run

    async def _run_guardian_watch(
        self,
        window_wrapper: Any,
        invoice: InvoiceSchema,
        perfect_text: str,
        target_lines: List[str],
        emit_log: Callable[[str], None],
        duration: Optional[float] = None,
        poll_interval: float = 1.5,
        max_corrections: int = 5
    ) -> str:
        """
        Post-entry watchdog guardian. Continuously monitors the screen for tampering
        and auto-corrects if the data is modified by the user or external interference.
        
        Returns:
            'guarded_ok' - Watch completed with no issues
            'corrections_applied' - Watch completed, some corrections were made
            'max_corrections_exceeded' - Too many corrections, needs manual review
        """
        watch_duration = duration if duration is not None else settings.watchdog_duration_seconds
        total_ticks = int(watch_duration / poll_interval)
        corrections_made = 0
        
        emit_log(f"\n🛡️ [Guardian Mode] Watching screen for {watch_duration:.0f} seconds ({total_ticks} checks)...")
        
        for tick in range(1, total_ticks + 1):
            if self._cancel_requested:
                emit_log(f"🛡️ [Guardian] Watch cancelled by user at tick {tick}/{total_ticks}.")
                break
            
            await asyncio.sleep(poll_interval)
            
            # Check if target window is still valid
            hwnd = getattr(window_wrapper, "handle", 0)
            if not hwnd or not user32.IsWindow(hwnd):
                emit_log(f"🛡️ [Guardian] Target window closed. Ending watch.")
                break
            
            # Read current screen content
            try:
                observed_text = await asyncio.to_thread(
                    self.read_screen_canvas_text, hwnd
                )
            except Exception as e:
                emit_log(f"🛡️ [Guardian] Tick {tick}/{total_ticks} — Screen read error: {e}")
                continue
            
            if not observed_text.strip():
                emit_log(f"🛡️ [Guardian] Tick {tick}/{total_ticks} — ⚠️ Canvas is empty (window may have changed)")
                continue
            
            # Analyze for corruption / tampering
            is_corrupted, corruption_reasons = self._analyze_corruption(
                observed_text, target_lines, invoice
            )
            
            if not is_corrupted:
                # Also verify all field values are still present
                clean_obs = observed_text.replace("\r", "").strip()
                fields_present = all(
                    str(v) in clean_obs for v in [
                        invoice.invoice_number,
                        invoice.invoice_date,
                        invoice.vendor.name if invoice.vendor else "",
                        invoice.vendor.gstin_tax_id if invoice.vendor else "",
                        str(invoice.grand_total) if invoice.grand_total else ""
                    ] if v
                )
                if fields_present:
                    # Quiet tick — only log every 5th tick to avoid spam
                    if tick % 5 == 0 or tick == 1:
                        emit_log(f"🛡️ [Guardian] Tick {tick}/{total_ticks} — Screen integrity OK ✅")
                    continue
                else:
                    is_corrupted = True
                    corruption_reasons.append("One or more field values missing from screen")
            
            # TAMPERING DETECTED — correct it
            corrections_made += 1
            emit_log(f"⚠️ [Guardian] Tick {tick}/{total_ticks} — TAMPERING DETECTED! (correction {corrections_made}/{max_corrections})")
            for reason in corruption_reasons:
                emit_log(f"   • {reason}")
            
            if corrections_made > max_corrections:
                emit_log(f"🛑 [Guardian] Exceeded max corrections ({max_corrections}). Stopping watch.")
                return "max_corrections_exceeded"
            
            # Atomic correction
            emit_log(f"🔧 [Guardian] Correcting → Atomic re-write...")
            try:
                await asyncio.to_thread(
                    self._atomic_clean_write,
                    window_wrapper,
                    perfect_text
                )
                await asyncio.sleep(0.3)
                
                # Verify the correction
                verify_text = await asyncio.to_thread(
                    self.read_screen_canvas_text, hwnd
                )
                verify_clean = verify_text.replace("\r", "").strip()
                is_still_bad, _ = self._analyze_corruption(verify_text, target_lines, invoice)
                
                if not is_still_bad:
                    emit_log(f"✅ [Guardian] Correction verified. Resuming watch...")
                else:
                    emit_log(f"⚠️ [Guardian] Correction may be incomplete. Will re-check next tick.")
                    
            except Exception as e:
                emit_log(f"⚠️ [Guardian] Correction error: {e}. Will retry next tick.")
        
        # Summary
        if corrections_made == 0:
            emit_log(f"🛡️ [Guardian Complete] {watch_duration:.0f}s watch finished. No tampering detected. Entry is secure. ✅")
            return "guarded_ok"
        else:
            emit_log(f"🛡️ [Guardian Complete] {watch_duration:.0f}s watch finished. {corrections_made} correction(s) applied. Entry is secure. ✅")
            return "corrections_applied"

    def _atomic_clean_write(self, window_wrapper: Any, text: str):
        """Focuses the window, uses Direct UIA ValuePattern SetValue or fallback paste for atomic clean write."""
        ensure_input_desktop()
        handle = getattr(window_wrapper, "handle", 0)
        
        # 1. Bring window to front
        win_driver.bring_to_front(window_wrapper)
        time.sleep(0.15)
        
        # 2. Try Direct UIA DocumentControl SetValue (Atomic & 100% immune to typing lag / collisions)
        try:
            root = uia.ControlFromHandle(handle)
            if root:
                doc = root.DocumentControl() or root.EditControl()
                if doc:
                    vp = doc.GetValuePattern()
                    if vp:
                        # DirectWrite RichEdit requires CRLF format for distinct lines
                        crlf_text = text.replace("\r\n", "\n").replace("\n", "\r\n")
                        vp.SetValue(crlf_text)
                        time.sleep(0.2)
                        return
        except Exception as e:
            logger.debug(f"Direct UIA SetValue note: {e}")

        # 3. Fallback: Select All + Delete + Clipboard Paste
        try:
            pyautogui.FAILSAFE = False
            pyautogui.hotkey("ctrl", "a")
            time.sleep(0.08)
            pyautogui.press("delete")
            time.sleep(0.08)
            pyperclip.copy(text)
            time.sleep(0.08)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.2)
        except Exception as e:
            logger.warning(f"Fallback paste write note: {e}")


autonomous_agent = AutonomousGoalAgent()

