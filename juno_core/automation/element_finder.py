import logging
import time
from typing import Any, Optional
import uiautomation as uia
from pywinauto import Desktop
from juno_core.models.recipe import ElementSelector
from juno_core.automation.win_driver import ensure_thread_com

logger = logging.getLogger("juno.element_finder")


class ElementFinder:
    """Discovers UI elements in Windows applications using multiple fallback criteria."""
    
    @staticmethod
    def find_element(parent_window: Any, selector: ElementSelector) -> Any:
        ensure_thread_com()
        timeout = selector.timeout_seconds or 5.0
        start_time = time.time()
        hwnd = getattr(parent_window, "handle", None)
        
        while time.time() - start_time < timeout:
            # 1. High-Speed Direct UIA Search via uiautomation
            try:
                root = uia.ControlFromHandle(hwnd) if hwnd else uia.GetRootControl()
                if root:
                    if selector.automation_id:
                        elem = root.Control(AutomationId=selector.automation_id, searchDepth=10)
                        if elem.Exists(maxSearchSeconds=0.5):
                            return elem
                    if selector.name:
                        elem = root.Control(Name=selector.name, searchDepth=10)
                        if elem.Exists(maxSearchSeconds=0.5):
                            return elem
            except Exception:
                pass

            # 2. Pywinauto Child Search fallback
            try:
                if selector.automation_id:
                    elem = parent_window.child_window(auto_id=selector.automation_id)
                    if elem.exists():
                        return elem
                if selector.name:
                    elem = parent_window.child_window(title_re=f".*{selector.name}.*")
                    if elem.exists():
                        return elem
            except Exception:
                pass
                
            time.sleep(0.2)
            
        raise TimeoutError(
            f"UI element not found within {timeout}s: "
            f"auto_id={selector.automation_id}, name={selector.name}"
        )


element_finder = ElementFinder()
