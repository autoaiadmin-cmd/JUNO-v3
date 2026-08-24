import ctypes
from ctypes import wintypes
import logging
import os
from pathlib import Path
import subprocess
import time
from typing import Any, List, Optional
import psutil
import pyautogui
import win32gui
import win32con
import win32api
import win32process
from pywinauto import Desktop

logger = logging.getLogger("juno.win_driver")
user32 = ctypes.windll.user32


def ensure_thread_com():
    """Ensure COM and UIAutomation are initialized for the current thread."""
    try:
        import pythoncom
        pythoncom.CoInitialize()
    except Exception:
        try:
            ctypes.windll.ole32.CoInitialize(None)
        except Exception:
            pass


def ensure_input_desktop():
    """Attach current thread to the user's active interactive desktop (WinSta0\\Default) and initialize COM."""
    ensure_thread_com()
    try:
        hdesk = user32.OpenInputDesktop(0, False, 0x01FF)
        if hdesk:
            user32.SetThreadDesktop(hdesk)
    except Exception as e:
        logger.warning(f"Could not switch to input desktop: {e}")


def is_real_interactive_window(h: int) -> bool:
    """Verify HWND is a real, visible, top-level GUI application window."""
    try:
        if not user32.IsWindow(h) or not user32.IsWindowVisible(h):
            return False
        # Must have realistic GUI dimensions (> 50x50 pixels)
        rect = win32gui.GetWindowRect(h)
        w = rect[2] - rect[0]
        h_size = rect[3] - rect[1]
        if w < 50 or h_size < 50:
            return False
        # Exclude background/IME/hook classes
        cls_name = win32gui.GetClassName(h)
        if cls_name in ["IME", "MSCTFIME UI", "GDI+ Hook Window Class", "Default IME"]:
            return False
        return True
    except Exception:
        return False


class WindowHandleWrapper:
    """Lightweight, non-blocking window handle wrapper."""
    def __init__(self, hwnd: int, title: str = ""):
        self.handle = hwnd
        self.title = title or (win32gui.GetWindowText(hwnd) if win32gui.IsWindow(hwnd) else "")

    def set_focus(self):
        try:
            ensure_input_desktop()
            user32.ShowWindow(self.handle, 9) # SW_RESTORE
            user32.SwitchToThisWindow(self.handle, True)
            user32.SetForegroundWindow(self.handle)
        except Exception:
            pass

    def child_window(self, **kwargs):
        ensure_input_desktop()
        try:
            return Desktop(backend="uia").window(handle=self.handle).child_window(**kwargs)
        except Exception:
            return Desktop(backend="uia").top_window().child_window(**kwargs)


class WindowsDriver:
    """Manages Windows process attachment, window focus, and desktop access."""
    
    def __init__(self, backend: str = "uia"):
        self.backend = backend

    def attach_or_launch(self, window_title: str, exe_path: Optional[str] = None) -> Any:
        """Find existing window on the user's desktop or launch it if not open."""
        ensure_input_desktop()
        
        # 1. If 'Active Window' or blank, grab current foreground window
        if not window_title or window_title.lower() in ["active", "active window", "current"]:
            hwnd = user32.GetForegroundWindow()
            if hwnd and is_real_interactive_window(hwnd):
                win = WindowHandleWrapper(hwnd)
                self.bring_to_front(win)
                return win

        # 2. Process & Title Finder on the interactive desktop
        def find_hwnd(title_sub: str, exe_filter: Optional[str] = None) -> Optional[int]:
            ensure_input_desktop()
            found = []
            target_sub = title_sub.lower().strip()
            hdesk = user32.OpenInputDesktop(0, False, 0x01FF)
            
            def cb(h, _):
                if is_real_interactive_window(h):
                    txt = win32gui.GetWindowText(h)
                    
                    try:
                        _, pid = win32process.GetWindowThreadProcessId(h)
                        proc = psutil.Process(pid)
                        p_name = proc.name().lower()
                    except Exception:
                        p_name = ""

                    # Filter out browser / IDE tabs
                    if p_name in ["chrome.exe", "msedge.exe", "firefox.exe", "code.exe", "antigravity ide.exe"]:
                        if target_sub not in ["chrome", "edge", "browser"]:
                            return True

                    # 1. Match by process name
                    if exe_filter and exe_filter.lower() in p_name:
                        found.append((h, 1))
                        return True
                    if "notepad" in target_sub and ("notepad" in p_name or "notepad" in txt.lower()):
                        found.append((h, 1))
                        return True
                    if "excel" in target_sub and ("excel" in p_name or "excel" in txt.lower()):
                        found.append((h, 1))
                        return True
                    if ("juno" in target_sub or "mock" in target_sub) and "junomockerp" in p_name:
                        found.append((h, 1))
                        return True

                    # 2. Match by window title
                    if txt and target_sub in txt.lower():
                        found.append((h, 2))
                return True
                
            try:
                WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
                c_cb = WNDENUMPROC(cb)
                if hdesk:
                    user32.EnumDesktopWindows(hdesk, c_cb, 0)
                else:
                    user32.EnumWindows(c_cb, 0)
            except Exception as e:
                logger.warning(f"Window enumeration note: {e}")
                
            if found:
                found.sort(key=lambda x: x[1])
                return found[0][0]
            return None

        hwnd = find_hwnd(window_title, exe_path)
        
        # 3. If window is already open, bring it to front
        if hwnd:
            logger.info(f"Found true top-level target window HWND {hwnd} for '{window_title}'")
            win = WindowHandleWrapper(hwnd, window_title)
            self.bring_to_front(win)
            return win

        # 4. If window not open, auto-launch executable
        target_exe = exe_path
        if not target_exe:
            title_lower = window_title.lower()
            base_dir = Path(__file__).resolve().parent.parent.parent
            mock_erp_path = base_dir / "juno_mock_erp" / "bin" / "Debug" / "net9.0-windows" / "JunoMockERP.exe"
            
            if "juno" in title_lower or "mock" in title_lower or "erp" in title_lower:
                if mock_erp_path.exists():
                    target_exe = str(mock_erp_path)
            elif "notepad" in title_lower:
                target_exe = "notepad.exe"
            elif "excel" in title_lower:
                target_exe = "excel.exe"

        if target_exe:
            logger.info(f"Auto-launching application: '{target_exe}'")
            try:
                if target_exe == "excel.exe":
                    subprocess.Popen(["cmd", "/c", "start", "excel"], shell=True)
                else:
                    subprocess.Popen([target_exe], shell=True)
                time.sleep(1.5)
                
                # Re-search for the newly opened application window
                hwnd = find_hwnd(window_title, target_exe)
                if hwnd:
                    win = WindowHandleWrapper(hwnd, window_title)
                    self.bring_to_front(win)
                    return win
            except Exception as e:
                logger.warning(f"Auto-launch failed for {target_exe}: {e}")

        # 4. Strict Validation: If target window was not found, safely fail without blind fallback
        raise RuntimeError(f"Target window '{window_title}' is not open on your desktop. Please open '{window_title}' on your screen before running this recipe.")

    def bring_to_front(self, window_wrapper: Any):
        """Bring target window visibly to the front and focus editor."""
        ensure_input_desktop()
        try:
            handle = getattr(window_wrapper, "handle", None)
            if isinstance(handle, int) and user32.IsWindow(handle):
                # 1. Restore if minimized
                user32.ShowWindow(handle, 9) # SW_RESTORE
                user32.ShowWindow(handle, 5) # SW_SHOW

                # 2. Native SwitchToThisWindow and focus
                try:
                    user32.SwitchToThisWindow(handle, True)
                    user32.SetForegroundWindow(handle)
                except Exception:
                    pass

                # 3. Click inside editor canvas to activate blinking text cursor
                try:
                    time.sleep(0.25)
                    rect = win32gui.GetWindowRect(handle)
                    w = rect[2] - rect[0]
                    h = rect[3] - rect[1]
                    click_x = rect[0] + min(200, max(50, w // 3))
                    click_y = rect[1] + min(200, max(80, h // 3))
                    pyautogui.click(click_x, click_y)
                except Exception:
                    pass
                    
            time.sleep(0.3)
        except Exception as e:
            logger.warning(f"Failed to bring window to front: {e}")

    def list_open_windows(self) -> List[dict]:
        """List all visible top-level desktop application windows."""
        ensure_input_desktop()
        windows = []
        hdesk = user32.OpenInputDesktop(0, False, 0x01FF)
        
        def enum_handler(hwnd, _):
            if is_real_interactive_window(hwnd):
                title = win32gui.GetWindowText(hwnd).strip()
                ignored_titles = [
                    "Program Manager", "Settings", "Windows Input Experience", 
                    "Setup", "Taskbar", "Search"
                ]
                if title and title not in ignored_titles and not title.startswith("MSCTFIME"):
                    try:
                        _, pid = win32process.GetWindowThreadProcessId(hwnd)
                        proc_name = ""
                        try:
                            proc_name = psutil.Process(pid).name()
                        except Exception:
                            pass
                        windows.append({
                            "handle": hwnd,
                            "title": title,
                            "pid": pid,
                            "process_name": proc_name
                        })
                    except Exception:
                        pass
            return True
                        
        try:
            WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            c_handler = WNDENUMPROC(enum_handler)
            if hdesk:
                user32.EnumDesktopWindows(hdesk, c_handler, 0)
            else:
                user32.EnumWindows(c_handler, 0)
        except Exception:
            pass
            
        # Deduplicate by handle and sort by title
        seen = set()
        deduped = []
        for w in windows:
            if w["handle"] not in seen:
                seen.add(w["handle"])
                deduped.append(w)
        deduped.sort(key=lambda x: x["title"].lower())
        return deduped


win_driver = WindowsDriver()
