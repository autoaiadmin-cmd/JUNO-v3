from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from juno_core.models.document import InvoiceSchema
from juno_core.models.recipe import ActionType, ElementSelector


class QueueItemStatus(str, Enum):
    PENDING_EXTRACTION = "pending_extraction"
    EXTRACTED = "extracted"
    EXTRACTION_FAILED = "extraction_failed"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


class IngestedDocument(BaseModel):
    id: str = Field(..., description="Unique ID for the queued document")
    file_name: str = Field(..., description="Original attachment file name")
    file_path: str = Field(..., description="Stored local file path")
    file_type: str = Field(..., description="File extension / MIME type (pdf, png, jpg, xlsx, docx, csv)")
    file_size_bytes: int = Field(default=0)
    source_email_id: Optional[str] = Field(default=None, description="Gmail Message ID")
    source_sender: Optional[str] = Field(default=None, description="Sender email address")
    source_subject: Optional[str] = Field(default=None, description="Email subject line")
    source_received_at: Optional[str] = Field(default=None, description="Email timestamp")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    status: QueueItemStatus = Field(default=QueueItemStatus.PENDING_EXTRACTION)
    error_message: Optional[str] = Field(default=None)
    
    extracted_data: Optional[InvoiceSchema] = Field(default=None, description="Extracted invoice data")
    assigned_recipe_id: Optional[str] = Field(default=None, description="ERP Recipe ID to use for execution")
    execution_id: Optional[str] = Field(default=None, description="Reference to execution run")


class StepExecutionResult(BaseModel):
    step_id: str
    step_description: str
    action: ActionType
    status: str = Field(default="success", description="success | failed | skipped")
    duration_seconds: float = Field(default=0.0)
    error_message: Optional[str] = Field(default=None)
    screenshot_path: Optional[str] = Field(default=None)
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class ExecutionRun(BaseModel):
    execution_id: str
    recipe_id: str
    document_id: Optional[str] = None
    status: str = Field(default="running", description="running | completed | failed | stopped")
    start_time: str = Field(default_factory=lambda: datetime.now().isoformat())
    end_time: Optional[str] = None
    total_steps: int = 0
    completed_steps: int = 0
    logs: List[str] = Field(default_factory=list)
    step_results: List[StepExecutionResult] = Field(default_factory=list)
    error: Optional[str] = None
