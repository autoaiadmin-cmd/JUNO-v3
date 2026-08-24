import asyncio
import logging
import os
import sys
import threading
import time
from typing import Any, Dict, Optional
import webbrowser
from PIL import Image, ImageDraw
import pystray
from pystray import Icon, Menu, MenuItem

from juno_core.config import settings
from juno_core.shadow.shadow_learner import shadow_learner_daemon
from juno_core.shadow.policy_synthesizer import policy_synthesizer

logger = logging.getLogger("juno.tray_app")


def create_tray_icon_image(is_active: bool = True) -> Image.Image:
    """
    Generate a sleek, high-DPI system tray icon.
    - Active: Glowing Emerald / Cyan ring with bright center.
    - Paused: Amber / Slate ring.
    """
    width = 64
    height = 64
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    
    if is_active:
        # Outer ring (Emerald Glow)
        draw.ellipse((2, 2, 62, 62), fill=(6, 78, 59, 255), outline=(16, 185, 129, 255), width=3)
        # Mid ring (Cyan)
        draw.ellipse((14, 14, 50, 50), fill=(14, 116, 144, 255), outline=(6, 182, 212, 255), width=3)
        # Inner core (Bright White)
        draw.ellipse((24, 24, 40, 40), fill=(255, 255, 255, 255))
    else:
        # Outer ring (Slate / Dark Amber)
        draw.ellipse((2, 2, 62, 62), fill=(30, 41, 59, 255), outline=(148, 163, 184, 255), width=3)
        # Mid ring
        draw.ellipse((14, 14, 50, 50), fill=(71, 85, 105, 255), outline=(217, 119, 6, 255), width=3)
        # Inner core (Amber)
        draw.ellipse((24, 24, 40, 40), fill=(245, 158, 11, 255))
        
    return image


class ShadowTrayApp:
    """
    Windows Taskbar System Tray Desktop App for the Passive Shadow Learner.
    Provides live status, action notifications, and quick access to the Control Center.
    """

    def __init__(self):
        self.icon: Optional[Icon] = None
        self._is_running = False
        self._last_active_app = "Desktop Active"
        self._has_notified_session_start = False

    def start(self):
        self._is_running = True
        
        # Start background shadow learner daemon
        shadow_learner_daemon.start(broadcast_callback=self._on_shadow_event)
        
        img = create_tray_icon_image(is_active=True)
        menu = self._build_menu()
        
        self.icon = Icon(
            name="JunoShadowLearner",
            icon=img,
            title="JunoAgent 3.0: Shadow Observer (Active)",
            menu=menu
        )
        
        # Show startup desktop notification
        self._send_notification(
            title="🟢 JunoAgent Shadow Observer Active",
            message="Passively watching human ERP entries in the background.\nNo configuration or manual clicks needed!"
        )
        
        # Run tray loop (blocking call on main thread)
        self.icon.run()

    def _build_menu(self) -> Menu:
        """Construct a rich, beautifully arranged tray context menu with live indicators."""
        return Menu(
            # Status Header (Informational, Disabled)
            MenuItem(
                text=lambda item: f"🟢 Status: {'ACTIVE (Observing)' if shadow_learner_daemon.is_active else 'PAUSED'}",
                action=None,
                enabled=False
            ),
            MenuItem(
                text=lambda item: f"📊 Recorded: {shadow_learner_daemon.total_observed_sessions} Human Entries",
                action=None,
                enabled=False
            ),
            MenuItem(
                text=lambda item: f"🎯 Target App: {self._last_active_app[:28]}",
                action=None,
                enabled=False
            ),
            Menu.SEPARATOR,
            
            # Primary Navigation
            MenuItem("🌐 Open JunoAgent Control Center", self._open_studio),
            MenuItem("🧠 Open Shadow Learning Studio", self._open_shadow_hub),
            MenuItem("📄 Upload Document & Run Entry...", self._upload_and_execute_dialog),
            MenuItem("⚡ Synthesize Autonomous Policy", self._synthesize_policy),
            
            Menu.SEPARATOR,
            
            # Active Recording Purpose & Persona Mode
            MenuItem(
                text=lambda item: f"🎯 Record As: {shadow_learner_daemon.active_workflow_purpose[:24]}",
                action=Menu(
                    MenuItem(
                        "🧾 Purchase Invoice Entry (Invoice Entry Specialist)",
                        self._create_mode_action("Purchase Invoice Entry", "Invoice Entry Specialist"),
                        checked=self._is_active_mode("Purchase Invoice Entry"),
                        radio=True
                    ),
                    MenuItem(
                        "🛒 Sales Order Booking (Sales Order Booking Agent)",
                        self._create_mode_action("Sales Order Booking", "Sales Order Booking Agent"),
                        checked=self._is_active_mode("Sales Order Booking"),
                        radio=True
                    ),
                    MenuItem(
                        "📦 Inventory Goods Receipt (GRN) (Inventory Management Agent)",
                        self._create_mode_action("Inventory Goods Receipt (GRN)", "Inventory Management Agent"),
                        checked=self._is_active_mode("Inventory Goods Receipt (GRN)"),
                        radio=True
                    ),
                    MenuItem(
                        "💳 Bank Payment Voucher (Accounts Auditor)",
                        self._create_mode_action("Bank Payment Voucher", "Accounts Auditor"),
                        checked=self._is_active_mode("Bank Payment Voucher"),
                        radio=True
                    ),
                    MenuItem(
                        "👥 Customer & Vendor Master (Master Data Specialist)",
                        self._create_mode_action("Customer & Vendor Master", "Master Data Specialist"),
                        checked=self._is_active_mode("Customer & Vendor Master"),
                        radio=True
                    ),
                    MenuItem(
                        "📊 General Desktop Data Entry (ERP Automation Agent)",
                        self._create_mode_action("General Desktop Data Entry", "ERP Automation Agent"),
                        checked=self._is_active_mode("General Desktop Data Entry"),
                        radio=True
                    )
                )
            ),
            
            Menu.SEPARATOR,
            
            # Controls
            MenuItem(
                text=lambda item: "⏸️ Pause Shadow Observer" if shadow_learner_daemon.is_active else "▶️ Resume Shadow Observer",
                action=self._toggle_active
            ),
            MenuItem("🧹 Auto-Clean Noise from Sessions", self._clean_noise_action),
            
            Menu.SEPARATOR,
            
            # Exit
            MenuItem("❌ Exit Shadow Observer", self._exit_app)
        )

    def _create_mode_action(self, purpose: str, role: str):
        """Create a tray menu handler to switch default recording purpose and persona."""
        def _action(icon, item):
            shadow_learner_daemon.set_active_recording_mode(purpose, role)
            self._send_notification(
                title="🎯 Recording Mode Set",
                message=f"Now recording as '{purpose}'\n(🤖 {role})"
            )
        return _action

    def _is_active_mode(self, purpose: str):
        """Return True if this category is currently active."""
        def _check(item):
            return shadow_learner_daemon.active_workflow_purpose == purpose
        return _check

    def _get_server_url(self) -> str:
        """Get the configured central server URL, falling back to localhost for development."""
        server_url = getattr(settings, 'central_server_url', '').strip()
        if not server_url:
            return "http://127.0.0.1:8765"
        return server_url.rstrip("/")

    def _get_frontend_url(self) -> str:
        """Derive frontend URL from backend URL by changing port 8765 -> 5173."""
        return self._get_server_url().replace(':8765', ':5173')

    def _send_notification(self, title: str, message: str):
        """Send a Windows desktop balloon notification."""
        if not self.icon:
            return
        try:
            self.icon.notify(message, title)
        except Exception as e:
            logger.debug(f"Notification error: {e}")

    def _on_shadow_event(self, event: dict):
        """Handle real-time events from the Shadow Learner daemon."""
        event_type = event.get("type")
        
        if event_type == "shadow_action_observed":
            action = event.get("action", {})
            action_count = event.get("session_actions_count", 1)
            target_win = action.get("target_window", "")
            if target_win:
                self._last_active_app = target_win.split(" - ")[0]
                
            # Notify when a new session starts (first human action)
            if action_count == 1 and not self._has_notified_session_start:
                self._has_notified_session_start = True
                field_name = action.get("correlation", {}).get("inferred_field_name") or action.get("typed_value") or "Field"
                self._send_notification(
                    title="📝 Human Entry Session Started",
                    message=f"Watching live entry on '{self._last_active_app}'. First action: {field_name}"
                )
                
        elif event_type == "shadow_session_completed":
            self._has_notified_session_start = False
            count = event.get("total_sessions", shadow_learner_daemon.total_observed_sessions)
            actions_count = event.get("total_actions", 0)
            conf = int(event.get("confidence", 0.95) * 100)
            
            self._send_notification(
                title=f"🎉 Human Entry Session #{count} Completed!",
                message=f"Successfully learned transaction ({actions_count} actions, {conf}% source correlation)."
            )
            
            # Update tray icon title tooltip
            if self.icon:
                self.icon.title = f"JunoAgent: {count} Entries Learned ({conf}% Match)"
                self.icon.update_menu()

    def _open_studio(self, icon=None, item=None):
        webbrowser.open(self._get_frontend_url())

    def _open_shadow_hub(self, icon=None, item=None):
        webbrowser.open(self._get_frontend_url())

    def _upload_and_execute_dialog(self, icon=None, item=None):
        threading.Thread(target=self._run_upload_and_execute, daemon=True).start()

    def _run_upload_and_execute(self):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            file_path = filedialog.askopenfilename(
                title="Select Invoice / Order Document for Autonomous ERP Entry",
                filetypes=[
                    ("Documents & Images", "*.pdf;*.png;*.jpg;*.jpeg;*.xlsx;*.csv"),
                    ("All Files", "*.*")
                ]
            )
            root.destroy()
            
            if not file_path:
                return
                
            filename = os.path.basename(file_path)
            self._send_notification(
                title="📤 Uploading Document...",
                message=f"Saving '{filename}' to dashboard..."
            )
            
            # Post to configured upload endpoint (save only — extraction disabled)
            import httpx
            server_url = self._get_server_url()
            with open(file_path, "rb") as f:
                files = {"file": (filename, f, "application/octet-stream")}
                response = httpx.post(f"{server_url}/api/shadow/upload-and-execute", files=files, timeout=60.0)
                
            if response.status_code == 200:
                data = response.json()
                saved_name = data.get("filename", filename)
                file_type = data.get("file_type", "DOC")
                
                self._send_notification(
                    title="✅ Document Saved to Dashboard",
                    message=f"'{saved_name}' ({file_type}) is now visible in the Data section."
                )
            else:
                err = response.json().get("detail", "Execution failed")
                self._send_notification(
                    title="❌ Autonomous Entry Failed",
                    message=f"Error: {err}"
                )
        except Exception as e:
            logger.error(f"Upload and execute error: {e}")
            self._send_notification(
                title="❌ Execution Error",
                message=str(e)
            )

    def _synthesize_policy(self, icon=None, item=None):
        webbrowser.open(self._get_frontend_url())
        # Trigger background synthesis
        threading.Thread(target=self._async_synthesize).start()

    def _async_synthesize(self):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            obs = loop.run_until_complete(shadow_learner_daemon.get_all_observations())
            if obs:
                res = policy_synthesizer.synthesize_policy_from_observations(obs)
                stage = res.get("progression_stage", "Autonomous Policy Ready")
                conf = int(res.get("overall_confidence", 0.95) * 100)
                self._send_notification(
                    title="⚡ Autonomous Policy Synthesized!",
                    message=f"Stage: {stage}\nOverall Confidence: {conf}%"
                )
            loop.close()
        except Exception as e:
            logger.error(f"Synthesis error: {e}")

    def _clean_noise_action(self, icon=None, item=None):
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            obs = loop.run_until_complete(shadow_learner_daemon.get_all_observations())
            cleaned_count = 0
            for s in obs:
                loop.run_until_complete(shadow_learner_daemon.clean_session_noise(s["session_id"]))
                cleaned_count += 1
            loop.close()
            self._send_notification(
                title="🧹 OS Noise Cleaned",
                message=f"Purged system/taskbar noise clicks from {cleaned_count} sessions."
            )
        except Exception as e:
            logger.error(f"Clean noise error: {e}")

    def _toggle_active(self, icon=None, item=None):
        if shadow_learner_daemon.is_active:
            shadow_learner_daemon.stop()
            if self.icon:
                self.icon.icon = create_tray_icon_image(is_active=False)
                self.icon.title = "JunoAgent: Shadow Observer (Paused)"
                self.icon.update_menu()
            self._send_notification(
                title="⏸️ Shadow Observer Paused",
                message="Background observation is temporarily paused."
            )
        else:
            shadow_learner_daemon.start(broadcast_callback=self._on_shadow_event)
            if self.icon:
                self.icon.icon = create_tray_icon_image(is_active=True)
                self.icon.title = "JunoAgent: Shadow Observer (Active)"
                self.icon.update_menu()
            self._send_notification(
                title="▶️ Shadow Observer Resumed",
                message="Actively listening for human data entries."
            )

    def _exit_app(self, icon=None, item=None):
        shadow_learner_daemon.stop()
        if self.icon:
            self.icon.stop()
        sys.exit(0)


shadow_tray_app = ShadowTrayApp()
