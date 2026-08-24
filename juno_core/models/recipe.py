from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ActionType(str, Enum):
    LAUNCH_APP = "launch_app"
    FOCUS_WINDOW = "focus_window"
    CLICK = "click"
    DOUBLE_CLICK = "double_click"
    RIGHT_CLICK = "right_click"
    TYPE_TEXT = "type_text"
    SET_VALUE = "set_value"
    SEND_KEYS = "send_keys"
    SELECT_COMBOBOX = "select_combobox"
    SET_CHECKBOX = "set_checkbox"
    WAIT_FOR_ELEMENT = "wait_for_element"
    SLEEP = "sleep"
    POPULATE_GRID_ROWS = "populate_grid_rows"
    VERIFY_TEXT = "verify_text"
    CAPTURE_SCREENSHOT = "capture_screenshot"


class ElementSelector(BaseModel):
    automation_id: Optional[str] = Field(default=None, description="Windows UIA AutomationId")
    name: Optional[str] = Field(default=None, description="Control Name / Accessible Name / Text")
    class_name: Optional[str] = Field(default=None, description="Control ClassName (e.g. WindowsForms10.EDIT, TextBox, DataGridView)")
    control_type: Optional[str] = Field(default=None, description="UIA ControlType (e.g. Edit, Button, ComboBox, DataGrid, Pane)")
    window_title: Optional[str] = Field(default=None, description="Target window title substring or regex")
    coordinates: Optional[List[int]] = Field(default=None, description="Fallback bounding rect [left, top, right, bottom] or [x, y]")
    timeout_seconds: float = Field(default=10.0, description="Max seconds to wait for element discovery")


class RecipeStep(BaseModel):
    step_id: str = Field(..., description="Unique step identifier (e.g. 'step_1_open_purchase_form')")
    description: str = Field(..., description="Human readable step description")
    action: ActionType = Field(..., description="Action to perform")
    target: Optional[ElementSelector] = Field(default=None, description="Target UI control selector")
    
    # Value mapping: can be static or dynamic placeholder like '{{invoice.vendor.name}}'
    value_template: Optional[str] = Field(default=None, description="Static text or dynamic Jinja/placeholder template")
    field_mapping_key: Optional[str] = Field(default=None, description="Direct key in data JSON (e.g. 'vendor.name', 'invoice_number'). For POPULATE_GRID_ROWS, specifies the key holding the array of row items (e.g. 'items').")
    
    # Grid loop settings (for multi-row line items in ERP tables)
    grid_column_mappings: Optional[Dict[str, str]] = Field(
        default=None,
        description="For POPULATE_GRID_ROWS: mapping of item property to grid column automationId or keypresses"
    )
    
    keys_to_send: Optional[str] = Field(default=None, description="Special keys (e.g. '{TAB}', '{ENTER}', '{F2}', '^s')")
    delay_after_seconds: float = Field(default=0.5, description="Pause duration after executing step")
    continue_on_error: bool = Field(default=False, description="Whether to continue recipe if step fails")
    optional: bool = Field(default=False, description="Step is optional / condition-based")


class ERPRecipe(BaseModel):
    recipe_id: str = Field(..., description="Unique recipe ID (e.g. 'purchase_entry_winforms_erp')")
    erp_name: str = Field(..., description="Target ERP Software Name (e.g. 'Marg ERP', 'Custom .NET ERP', 'Tally Prime')")
    doc_type: str = Field(default="purchase_invoice", description="Target document type matching this recipe")
    app_executable_path: Optional[str] = Field(default=None, description="Full path to .exe if launch is supported")
    main_window_title: str = Field(..., description="Main window title pattern for process attachment")
    description: Optional[str] = Field(default="", description="Recipe description and notes")
    version: str = Field(default="1.0.0", description="Recipe version")
    steps: List[RecipeStep] = Field(default_factory=list, description="Ordered sequence of automation steps")
