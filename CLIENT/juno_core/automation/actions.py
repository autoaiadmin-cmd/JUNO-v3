import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import pyautogui
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.01
from PIL import ImageGrab
from juno_core.config import SCREENSHOTS_DIR
from juno_core.automation.win_driver import ensure_input_desktop

logger = logging.getLogger("juno.actions")


class UIActions:
    """Executes atomic UI operations on Windows Controls."""

    @staticmethod
    def click(element: Any):
        """Click on element wrapper."""
        ensure_input_desktop()
        try:
            element.click_input()
        except Exception:
            # Fallback to direct click pattern
            element.click()

    @staticmethod
    def double_click(element: Any):
        ensure_input_desktop()
        try:
            element.double_click_input()
        except Exception:
            rect = element.rectangle()
            pyautogui.doubleClick((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)

    @staticmethod
    def type_text(element: Any, text: str, clear_first: bool = True):
        """Type text into a target UI element.
        Strategy priority:
        1. Direct UIA Value/Edit pattern (fastest, immune to everything)
        2. Clipboard paste via Ctrl+V (atomic, immune to focus-loss)
        3. pyautogui.write() character-by-character (last resort)
        """
        import pyperclip
        val_str = str(text) if text is not None else ""
        if not val_str:
            return

        try:
            # 1. Direct UIA Value / Edit pattern (Fastest and immune to focus/SendInput drops)
            if hasattr(element, "set_edit_text"):
                element.set_edit_text(val_str)
                return
            if hasattr(element, "set_text"):
                element.set_text(val_str)
                return
            if hasattr(element, "iface_value"):
                element.iface_value.SetValue(val_str)
                return
        except Exception:
            pass

        # 2. Focus the element before typing
        try:
            if hasattr(element, "set_focus"):
                element.set_focus()
            if hasattr(element, "click_input"):
                element.click_input()
            time.sleep(0.05)
        except Exception:
            pass

        # 3. Clear existing content if requested
        if clear_first:
            UIActions.send_keys("^a{BACKSPACE}")
            time.sleep(0.03)

        # 4. Atomic clipboard paste (immune to focus-loss during typing)
        try:
            pyperclip.copy(val_str)
            time.sleep(0.03)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.08)
            return
        except Exception:
            pass

        # 5. Last resort: character-by-character typing
        UIActions.send_keys(val_str)

    @staticmethod
    def set_value(element: Any, value: str):
        """Set text value directly via UIA ValuePattern (fast & immune to focus loss)."""
        try:
            if hasattr(element, "set_edit_text"):
                element.set_edit_text(value)
            elif hasattr(element, "iface_value"):
                element.iface_value.SetValue(value)
            else:
                UIActions.type_text(element, value, clear_first=True)
        except Exception:
            UIActions.type_text(element, value, clear_first=True)

    @staticmethod
    def select_combobox(element: Any, item_name: str):
        """Select item from combobox / dropdown."""
        try:
            element.select(item_name)
        except Exception:
            element.click_input()
            time.sleep(0.2)
            element.type_keys(f"{item_name}{{ENTER}}", with_spaces=True)

    @staticmethod
    def send_keys(keys_str: str, pause: float = 0.05):
        """Send raw keyboard strokes with rock-solid token parsing and human-like timing."""
        import re
        import pyperclip
        ensure_input_desktop()

        val_str = str(keys_str) if keys_str is not None else ""
        if not val_str:
            return

        # Direct token parser: handles {ENTER}, {TAB}, {DOWN}, {UP}, {F2}, ^a, ^c, ^v, ^s, {DELETE}, {BACKSPACE}
        tokens = re.split(r"(\{[A-Za-z0-9_]+\}|\^[a-zA-Z])", val_str)
        
        for token in tokens:
            if not token:
                continue
                
            t_upper = token.upper()
            if t_upper == "{ENTER}":
                pyautogui.press("enter")
                time.sleep(0.06)
            elif t_upper == "{TAB}":
                pyautogui.press("tab")
                time.sleep(0.06)
            elif t_upper == "{DOWN}":
                pyautogui.press("down")
                time.sleep(0.04)
            elif t_upper == "{UP}":
                pyautogui.press("up")
                time.sleep(0.04)
            elif t_upper == "{LEFT}":
                pyautogui.press("left")
            elif t_upper == "{RIGHT}":
                pyautogui.press("right")
            elif t_upper in ["{ESC}", "{ESCAPE}"]:
                pyautogui.press("esc")
            elif t_upper == "{F2}":
                pyautogui.press("f2")
                time.sleep(0.06)
            elif t_upper == "{BACKSPACE}":
                pyautogui.press("backspace")
            elif t_upper == "{DELETE}":
                pyautogui.press("delete")
            elif t_upper == "^A":
                pyautogui.hotkey("ctrl", "a")
                time.sleep(0.05)
            elif t_upper == "^S":
                pyautogui.hotkey("ctrl", "s")
                time.sleep(0.05)
            elif t_upper == "^C":
                pyautogui.hotkey("ctrl", "c")
            elif t_upper == "^V":
                pyautogui.hotkey("ctrl", "v")
                time.sleep(0.05)
            else:
                # Regular text content -> simulate human typing with clean character interval
                try:
                    pyautogui.write(token, interval=0.015)
                except Exception:
                    pyperclip.copy(token)
                    pyautogui.hotkey("ctrl", "v")
                    
            if pause > 0:
                time.sleep(pause)

    @staticmethod
    def populate_grid_rows(parent_window: Any, items: List[Dict[str, Any]], column_mappings: Dict[str, str]):
        """
        Populate repeating table/grid rows in ERP desktop app.
        Iterates over extracted line items and executes configured keystrokes/inputs per row.
        """
        logger.info(f"Populating {len(items)} line items into ERP grid")
        
        for idx, item in enumerate(items):
            logger.info(f"Filling grid row #{idx + 1}: {item.get('description', 'Item')}")
            
            # Example sequence for standard ERP grids:
            # 1. Item Code / Description
            # 2. Tab -> Quantity
            # 3. Tab -> Rate / Unit Price
            # 4. Tab -> Tax % or Discount
            # 5. Enter -> New Row
            
            for field_key, action_spec in column_mappings.items():
                val = str(item.get(field_key, ""))
                if val:
                    UIActions.send_keys(val)
                    time.sleep(0.05)
                
                # If column mapping specifies navigation key after field
                if action_spec:
                    UIActions.send_keys(action_spec)
                    time.sleep(0.05)

    @staticmethod
    def capture_screenshot(prefix: str = "error") -> str:
        """Capture screenshot, save to disk, and return a relative URL (not an absolute path).
        The server mounts SCREENSHOTS_DIR at /screenshots, so returning a relative URL
        allows the frontend to display the image directly via <img src=...> or <a href=...>.
        """
        filename = f"{prefix}_{int(time.time())}.png"
        save_path = SCREENSHOTS_DIR / filename
        img = ImageGrab.grab()
        img.save(str(save_path))
        # Return a relative URL that the static file server can serve, not an absolute Windows path
        return f"/screenshots/{filename}"


ui_actions = UIActions()
