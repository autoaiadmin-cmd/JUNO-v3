import asyncio
from contextlib import asynccontextmanager
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import uuid
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import httpx

from juno_core.config import settings, UPLOADS_DIR, SCREENSHOTS_DIR, DATA_DIR, BASE_DIR
from juno_core.database.db import (
    init_db, save_document, get_document, list_documents,
    save_recipe, get_recipe, list_recipes
)
from juno_core.models.document import InvoiceSchema
from juno_core.models.execution import IngestedDocument, QueueItemStatus, ExecutionRun
from juno_core.models.recipe import ERPRecipe, RecipeStep, ActionType, ElementSelector
from juno_core.extractor.ollama_client import ollama_client
from juno_core.extractor.document_engine import document_engine
from juno_core.automation.win_driver import win_driver
from juno_core.automation.executor import recipe_executor
from juno_core.agent.autonomous_agent import autonomous_agent
from juno_core.agent.copilot_agent import copilot_agent
from juno_core.agent.agent_memory import agent_memory_store
from juno_core.shadow.shadow_learner import shadow_learner_daemon
from juno_core.shadow.policy_synthesizer import policy_synthesizer
from juno_core.shadow.dataset_exporter import ai_dataset_exporter
from juno_core.shadow.session_inspector import session_inspector
from juno_core.ingestion.gmail_client import gmail_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("juno.main")


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing JunoAgent 3.0 Shadow Learning Architecture...")
    await init_db()
    
    # Initialize default sample recipes if none exist
    existing = await list_recipes()
    recipe_ids = [r.recipe_id for r in existing]
    
    if "mock_dotnet_erp_purchase_entry" not in recipe_ids:
        sample_recipe = ERPRecipe(
            recipe_id="mock_dotnet_erp_purchase_entry",
            erp_name="Juno Mock .NET ERP",
            doc_type="purchase_invoice",
            main_window_title="Juno ERP",
            description="Automated Purchase Invoice Entry for Juno Mock .NET WinForms ERP",
            version="1.0.0",
            steps=[
                RecipeStep(
                    step_id="step_focus_app",
                    description="Focus Juno ERP Main Window",
                    action=ActionType.FOCUS_WINDOW,
                    delay_after_seconds=0.3
                ),
                RecipeStep(
                    step_id="step_txt_inv_no",
                    description="Enter Invoice Number into txtInvoiceNo",
                    action=ActionType.TYPE_TEXT,
                    target=ElementSelector(automation_id="txtInvoiceNo", name="Invoice Number"),
                    field_mapping_key="invoice_number",
                    delay_after_seconds=0.2
                ),
                RecipeStep(
                    step_id="step_txt_inv_date",
                    description="Enter Invoice Date into txtInvoiceDate",
                    action=ActionType.TYPE_TEXT,
                    target=ElementSelector(automation_id="txtInvoiceDate", name="Invoice Date"),
                    field_mapping_key="invoice_date",
                    delay_after_seconds=0.2
                ),
                RecipeStep(
                    step_id="step_txt_vendor_name",
                    description="Enter Vendor Name into txtVendorName",
                    action=ActionType.TYPE_TEXT,
                    target=ElementSelector(automation_id="txtVendorName", name="Vendor Name"),
                    field_mapping_key="vendor.name",
                    delay_after_seconds=0.2
                ),
                RecipeStep(
                    step_id="step_txt_vendor_gstin",
                    description="Enter Vendor GSTIN into txtVendorGSTIN",
                    action=ActionType.TYPE_TEXT,
                    target=ElementSelector(automation_id="txtVendorGSTIN", name="Vendor GSTIN"),
                    field_mapping_key="vendor.gstin_tax_id",
                    delay_after_seconds=0.2
                ),
                RecipeStep(
                    step_id="step_populate_grid",
                    description="Populate Invoice Items into DataGridView",
                    action=ActionType.POPULATE_GRID_ROWS,
                    target=ElementSelector(automation_id="gridItems", name="Invoice Items Grid"),
                    grid_column_mappings={
                        "description": "{TAB}",
                        "quantity": "{TAB}",
                        "unit_price": "{TAB}",
                        "total_amount": "{TAB}{DOWN}"
                    },
                    delay_after_seconds=0.4
                ),
                RecipeStep(
                    step_id="step_txt_subtotal",
                    description="Fill Subtotal",
                    action=ActionType.TYPE_TEXT,
                    target=ElementSelector(automation_id="txtSubtotal", name="Subtotal"),
                    field_mapping_key="subtotal",
                    delay_after_seconds=0.2
                ),
                RecipeStep(
                    step_id="step_txt_grand_total",
                    description="Fill Grand Total",
                    action=ActionType.TYPE_TEXT,
                    target=ElementSelector(automation_id="txtGrandTotal", name="Grand Total"),
                    field_mapping_key="grand_total",
                    delay_after_seconds=0.3
                ),
                RecipeStep(
                    step_id="step_btn_save",
                    description="Click Save & Post Entry Button",
                    action=ActionType.CLICK,
                    target=ElementSelector(automation_id="btnSave", name="Save Entry"),
                    delay_after_seconds=0.5
                )
            ]
        )
        await save_recipe(sample_recipe)

    if "excel_invoice_data_entry" not in recipe_ids:
        excel_recipe = ERPRecipe(
            recipe_id="excel_invoice_data_entry",
            erp_name="Microsoft Excel / Spreadsheet",
            doc_type="purchase_invoice",
            main_window_title="Excel",
            app_executable_path="excel.exe",
            description="Automated Data Entry into Microsoft Excel / Spreadsheet cells",
            version="1.0.0",
            steps=[
                RecipeStep(
                    step_id="step_focus_excel",
                    description="Focus Excel Window",
                    action=ActionType.FOCUS_WINDOW,
                    delay_after_seconds=0.5
                ),
                RecipeStep(
                    step_id="step_type_inv_no",
                    description="Type Invoice Number and Tab",
                    action=ActionType.SEND_KEYS,
                    value_template="{{invoice.invoice_number}}{TAB}",
                    delay_after_seconds=0.3
                ),
                RecipeStep(
                    step_id="step_type_inv_date",
                    description="Type Invoice Date and Tab",
                    action=ActionType.SEND_KEYS,
                    value_template="{{invoice.invoice_date}}{TAB}",
                    delay_after_seconds=0.3
                ),
                RecipeStep(
                    step_id="step_type_vendor",
                    description="Type Vendor Name and Tab",
                    action=ActionType.SEND_KEYS,
                    value_template="{{invoice.vendor.name}}{TAB}",
                    delay_after_seconds=0.3
                ),
                RecipeStep(
                    step_id="step_type_gstin",
                    description="Type Vendor GSTIN and Tab",
                    action=ActionType.SEND_KEYS,
                    value_template="{{invoice.vendor.gstin_tax_id}}{TAB}",
                    delay_after_seconds=0.3
                ),
                RecipeStep(
                    step_id="step_type_grand_total",
                    description="Type Grand Total and Enter",
                    action=ActionType.SEND_KEYS,
                    value_template="{{invoice.grand_total}}{ENTER}",
                    delay_after_seconds=0.4
                )
            ]
        )
        await save_recipe(excel_recipe)

    yield
    # Shutdown
    shadow_learner_daemon.stop()
    logger.info("JunoAgent 3.0 Core Services Stopped.")


app = FastAPI(
    title="JunoAgent 3.0",
    description="Passive Observational Imitation Learning & Autonomous Desktop Automation",
    version="3.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving for uploads & screenshots
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/screenshots", StaticFiles(directory=str(SCREENSHOTS_DIR)), name="screenshots")


# --- WebSocket live endpoint ---

@app.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)


# --- Health & Status Endpoints ---

@app.get("/api/health")
async def get_system_health():
    """System health overview."""
    ollama_ok = await ollama_client.is_available()
    ollama_models = await ollama_client.list_models() if ollama_ok else []
    return {
        "status": "online",
        "version": "3.0.0",
        "architecture": "Passive Observational Imitation Learning (Shadow Learning)",
        "ollama": {
            "available": ollama_ok,
            "models": ollama_models,
            "selected_model": settings.ollama_model
        },
        "shadow_learner": {
            "is_active": shadow_learner_daemon.is_active,
            "total_observed_sessions": shadow_learner_daemon.total_observed_sessions
        },
        "directories": {
            "uploads": str(UPLOADS_DIR),
            "screenshots": str(SCREENSHOTS_DIR)
        }
    }


# --- Document Queue & Management ---

async def _save_uploaded_document_to_dashboard(
    file: UploadFile,
    session_id: Optional[str] = None
) -> Dict[str, Any]:
    """Save an uploaded file to disk, the documents table, and the shadow dashboard session."""
    file_id = str(uuid.uuid4())
    filename = file.filename or "uploaded_document"
    ext = Path(filename).suffix.lower()
    dest_filename = f"{file_id}{ext}"
    dest_path = UPLOADS_DIR / dest_filename

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(dest_path)
    doc_id = f"doc_{int(asyncio.get_event_loop().time() * 1000)}_{uuid.uuid4().hex[:6]}"
    doc = IngestedDocument(
        id=doc_id,
        file_name=filename,
        file_path=str(dest_path),
        file_type=ext.replace(".", "") or "unknown",
        file_size_bytes=file_size,
        status=QueueItemStatus.PENDING_REVIEW,
    )
    await save_document(doc)

    attached_doc = {
        "filename": filename,
        "file_path": str(dest_path),
        "download_url": f"/uploads/{dest_filename}",
        "file_size_kb": round(file_size / 1024, 1),
        "file_type": (ext.replace(".", "") or "DOC").upper(),
        "document_id": doc_id,
        "is_image": ext in [".png", ".jpg", ".jpeg", ".gif", ".webp"],
    }

    target_session_id = session_id
    if target_session_id:
        await shadow_learner_daemon.set_attached_document(target_session_id, attached_doc)
    else:
        target_session_id = await shadow_learner_daemon.create_document_session(attached_doc)

    await ws_manager.broadcast({
        "type": "document_attached",
        "session_id": target_session_id,
        "document": attached_doc,
    })

    return {
        "status": "saved",
        "session_id": target_session_id,
        **attached_doc,
    }


@app.get("/api/documents")
async def get_all_documents():
    """List all ingested documents in the queue."""
    docs = await list_documents()
    return docs


@app.post("/api/documents/upload")
async def upload_document_file(file: UploadFile = File(...)):
    """Upload a new invoice document file (PDF, Image, Excel, CSV, Word, Text)."""
    doc_id = f"doc_{int(asyncio.get_event_loop().time() * 1000)}_{uuid.uuid4().hex[:6]}"
    filename = file.filename or "uploaded_document"
    ext = Path(filename).suffix.lower()
    
    saved_filename = f"{doc_id}{ext}"
    saved_path = UPLOADS_DIR / saved_filename
    
    with open(saved_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    mime_type = file.content_type or "application/octet-stream"
    file_size = os.path.getsize(saved_path)
    
    doc = IngestedDocument(
        id=doc_id,
        file_name=filename,
        file_path=str(saved_path),
        file_type=ext.replace(".", "") or "unknown",
        file_size_bytes=file_size,
        status=QueueItemStatus.PENDING_REVIEW,
    )
    await save_document(doc)
    
    # Extraction disabled — document is saved for dashboard review only
    # asyncio.create_task(process_document_extraction(doc_id))
    return doc


async def process_document_extraction(doc_id: str):
    """Background extraction pipeline for an ingested document."""
    doc = await get_document(doc_id)
    if not doc:
        return
        
    doc.status = QueueItemStatus.EXTRACTING
    await save_document(doc)
    await ws_manager.broadcast({"type": "extraction_started", "doc_id": doc_id})
    
    try:
        schema, preview_img, raw_text = await document_engine.extract_document(doc.file_path)
        doc.extracted_data = schema
        doc.raw_extracted_text = raw_text
        doc.preview_image_path = preview_img
        doc.status = QueueItemStatus.PENDING_REVIEW
        await save_document(doc)
        
        await ws_manager.broadcast({
            "type": "extraction_completed",
            "doc_id": doc_id,
            "status": "pending_review",
            "invoice_number": schema.invoice_number,
            "vendor_name": schema.vendor.name if schema.vendor else None,
            "grand_total": schema.grand_total
        })
    except Exception as e:
        logger.exception(f"Extraction failed for document '{doc_id}': {e}")
        doc.status = QueueItemStatus.FAILED
        doc.error_message = str(e)
        await save_document(doc)
        await ws_manager.broadcast({
            "type": "extraction_failed",
            "doc_id": doc_id,
            "error": str(e)
        })


@app.get("/api/documents/{doc_id}")
async def get_document_details(doc_id: str):
    """Retrieve details for a specific document."""
    doc = await get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@app.put("/api/documents/{doc_id}")
async def update_document_data(doc_id: str, updated_schema: InvoiceSchema):
    """Update human-reviewed extracted data for a document."""
    doc = await get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    doc.extracted_data = updated_schema
    doc.status = QueueItemStatus.REVIEWED
    await save_document(doc)
    return doc


@app.post("/api/documents/{doc_id}/extract")
async def retry_document_extraction(doc_id: str):
    """Force re-run AI extraction on an existing document."""
    asyncio.create_task(process_document_extraction(doc_id))
    return {"status": "extraction_queued", "doc_id": doc_id}


# --- ERP Automation Recipes ---

@app.get("/api/recipes")
async def get_all_recipes():
    """List all saved ERP automation recipes / shadow policies."""
    recipes = await list_recipes()
    return recipes


@app.get("/api/recipes/{recipe_id}")
async def get_recipe_by_id(recipe_id: str):
    """Retrieve a recipe by ID."""
    recipe = await get_recipe(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@app.post("/api/recipes")
async def create_or_update_recipe(recipe: ERPRecipe):
    """Save an ERP automation recipe."""
    await save_recipe(recipe)
    return {"status": "saved", "recipe": recipe}


# --- Background Shadow Learner Endpoints ---

@app.get("/api/shadow/status")
async def get_shadow_status():
    """Get the current background status of the Shadow Learner daemon."""
    return {
        "is_active": shadow_learner_daemon.is_active,
        "total_observed_sessions": shadow_learner_daemon.total_observed_sessions
    }


@app.post("/api/shadow/start")
async def start_shadow_daemon():
    """Start passive background observation of split-screen operator transactions."""
    loop = asyncio.get_event_loop()
    def on_broadcast(event: dict):
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast(event), loop)
        
    shadow_learner_daemon.start(broadcast_callback=on_broadcast)
    return {"status": "shadow_learner_started", "is_active": True}


@app.post("/api/shadow/stop")
async def stop_shadow_daemon():
    """Stop the background shadow learner."""
    shadow_learner_daemon.stop()
    return {"status": "shadow_learner_stopped", "is_active": False}


@app.get("/api/shadow/observations")
async def get_shadow_observations(machine_id: Optional[str] = None):
    """Retrieve logged human operator observation sessions from SQLite, optionally filtered by machine."""
    obs = await shadow_learner_daemon.get_all_observations(machine_id=machine_id)
    machines = await shadow_learner_daemon.get_all_machines()
    return {"total": len(obs), "observations": obs, "machines": machines}


@app.get("/api/shadow/machines")
async def get_shadow_machines():
    """Retrieve list of distinct workstations contributing observations to the fleet."""
    machines = await shadow_learner_daemon.get_all_machines()
    return {"total": len(machines), "machines": machines}


@app.post("/api/shadow/report-session")
async def report_shadow_session_from_client(req: Dict[str, Any]):
    """Accept and persist a completed observation session pushed from a remote network client workstation."""
    res = await shadow_learner_daemon.save_remote_observation(req)
    return res


@app.post("/api/shadow/upload-screenshot")
async def upload_session_screenshot(
    session_id: str,
    step_filename: str,
    file: UploadFile = File(...)
):
    """
    Receive and save a screenshot image uploaded by a remote client workstation.
    The client uploads each step JPEG after a session completes so the server
    dashboard can display the screenshots from its own data/screenshots/sessions/ folder.
    """
    try:
        # Sanitize inputs — prevent path traversal
        safe_session_id = Path(session_id).name
        safe_filename = Path(step_filename).name
        if not safe_session_id or not safe_filename:
            raise HTTPException(status_code=400, detail="Invalid session_id or filename")

        session_folder = SCREENSHOTS_DIR / "sessions" / safe_session_id
        session_folder.mkdir(parents=True, exist_ok=True)

        dest_path = session_folder / safe_filename
        with open(dest_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        relative_url = f"/screenshots/sessions/{safe_session_id}/{safe_filename}"
        logger.info(f"Screenshot saved from remote client: {relative_url}")
        return {"status": "saved", "url": relative_url}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to save uploaded screenshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class UpdateObservationRequest(BaseModel):
    actions: List[Dict[str, Any]]


@app.put("/api/shadow/observations/{session_id}")
async def update_shadow_observation(session_id: str, req: UpdateObservationRequest):
    """Update a specific observation session's actions, correlations, and mappings."""
    try:
        updated = await shadow_learner_daemon.update_observation(session_id, req.actions)
        return updated
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update observation: {e}")


@app.post("/api/shadow/observations/{session_id}/clean-noise")
async def clean_shadow_session_noise(session_id: str):
    """Auto-clean OS system clicks (Start menu, taskbar, browser chrome) from an observation."""
    try:
        cleaned = await shadow_learner_daemon.clean_session_noise(session_id)
        return cleaned
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clean noise: {e}")


@app.delete("/api/shadow/observations/{session_id}")
async def delete_shadow_observation(session_id: str):
    """Delete a specific observation session."""
    await shadow_learner_daemon.delete_observation(session_id)
    return {"status": "deleted", "session_id": session_id}


@app.delete("/api/shadow/observations")
async def delete_all_shadow_observations():
    """Clear all recorded observation sessions."""
    await shadow_learner_daemon.delete_all_observations()
    return {"status": "all_deleted"}


class SynthesizeShadowPolicyRequest(BaseModel):
    recipe_name: Optional[str] = None


@app.post("/api/shadow/synthesize-policy")
async def synthesize_shadow_policy(req: Optional[SynthesizeShadowPolicyRequest] = None):
    """Aggregate multi-session observations and synthesize an autonomous ERPRecipe."""
    obs = await shadow_learner_daemon.get_all_observations()
    if not obs:
        raise HTTPException(status_code=400, detail="No shadow observations found yet. Observe at least 1 human entry.")
        
    res = policy_synthesizer.synthesize_policy_from_observations(
        observations=obs,
        recipe_name_override=req.recipe_name if req else None
    )
    
    if res.get("status") == "success" and res.get("recipe"):
        recipe_obj = ERPRecipe(**res["recipe"])
        await save_recipe(recipe_obj)
        
    return res


@app.post("/api/shadow/dataset/export")
@app.post("/api/shadow/export")
async def export_shadow_ai_dataset():
    """Curate and export clean, noise-free Multimodal VLM training dataset from verified observations."""
    obs = await shadow_learner_daemon.get_all_observations()
    if not obs:
        raise HTTPException(status_code=400, detail="No observations found to export. Record at least 1 human entry.")
        
    result = ai_dataset_exporter.export_curated_vlm_dataset(obs)
    return result


@app.get("/api/shadow/dataset/download/{filename}")
async def download_exported_ai_dataset(filename: str):
    """Download the curated AI training zip/jsonl bundle."""
    file_path = DATA_DIR / "ai_training_exports" / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Exported dataset bundle not found.")
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/zip" if filename.endswith(".zip") else "application/json"
    )


class InspectSessionRequest(BaseModel):
    purpose_override: Optional[str] = None
    agent_override: Optional[str] = None


@app.post("/api/shadow/inspect-session/{session_id}")
async def inspect_shadow_session(session_id: str, req: Optional[InspectSessionRequest] = None):
    """Analyze and generate human-readable activity explanation, purpose, and Q&A audit for a session."""
    obs = await shadow_learner_daemon.get_all_observations()
    target_session = next((s for s in obs if s["session_id"] == session_id), None)
    if not target_session:
        raise HTTPException(status_code=404, detail="Observation session not found.")
        
    analysis = session_inspector.analyze_session(
        session_id=session_id,
        actions=target_session.get("actions", []),
        target_window=target_session.get("target_window", ""),
        source_window=target_session.get("source_window", ""),
        user_purpose_override=req.purpose_override if req else None,
        user_agent_override=req.agent_override if req else None
    )
    return analysis


class ApproveSessionRequest(BaseModel):
    purpose: str
    agent_role: str
    qa_notes: List[Any] = []


@app.post("/api/shadow/observations/{session_id}/approve")
async def approve_shadow_session(session_id: str, req: ApproveSessionRequest):
    """Approve a reviewed session after human Q&A inspection and add to training pool."""
    res = await shadow_learner_daemon.approve_session(
        session_id=session_id,
        purpose=req.purpose,
        agent_role=req.agent_role,
        qa_notes=req.qa_notes
    )
    return res


class TrainModelRequest(BaseModel):
    session_ids: Optional[List[str]] = None
    target_model: str = "qwen2.5-vl:latest"
    training_mode: str = "curated_policy_synthesis" # or "vlm_finetune"


@app.post("/api/shadow/train-model")
async def train_model_from_sessions(req: TrainModelRequest):
    """Compile and train autonomous model/policy from approved human entry sessions."""
    obs = await shadow_learner_daemon.get_all_observations()
    
    # Filter for selected or approved sessions
    if req.session_ids:
        selected_obs = [s for s in obs if s["session_id"] in req.session_ids]
    else:
        selected_obs = [s for s in obs if s.get("status") == "approved"] or obs
        
    if not selected_obs:
        raise HTTPException(status_code=400, detail="No approved sessions found in training pool. Review and approve sessions first.")

    # 1. Synthesize autonomous recipe policy
    synthesis_result = policy_synthesizer.synthesize_policy_from_observations(selected_obs)
    recipe_dict = synthesis_result.get("recipe")
    if recipe_dict:
        recipe_obj = ERPRecipe(**recipe_dict)
        await save_recipe(recipe_obj)
        
    # 2. Export clean VLM dataset for vision fine-tuning
    dataset_export = ai_dataset_exporter.export_curated_vlm_dataset(selected_obs)
    
    # 3. Mark sessions as trained
    trained_sids = [s["session_id"] for s in selected_obs]
    await shadow_learner_daemon.mark_sessions_trained(trained_sids)
    
    return {
        "status": "success",
        "trained_sessions_count": len(selected_obs),
        "target_model": req.target_model,
        "progression_stage": synthesis_result.get("progression_stage"),
        "overall_confidence": synthesis_result.get("overall_confidence"),
        "recipe_id": recipe_dict.get("recipe_id") if recipe_dict else None,
        "dataset_export": dataset_export,
        "message": f"Successfully trained {len(selected_obs)} sessions into {req.target_model} autonomous policy!"
    }


# --- Workflow Categories Management Endpoints ---

@app.get("/api/shadow/categories")
async def get_workflow_categories():
    """List all workflow categories with detailed prompts and agent roles."""
    cats = await shadow_learner_daemon.get_all_categories()
    return cats


class SaveCategoryRequest(BaseModel):
    id: Optional[str] = None
    name: str
    icon: str = "📁"
    default_agent_role: str = "ERP Automation Agent"
    description: str = ""
    expected_fields: List[str] = []


@app.post("/api/shadow/categories")
async def save_workflow_category(req: SaveCategoryRequest):
    """Create or update a workflow category definition."""
    cat = await shadow_learner_daemon.save_category(req.dict())
    return cat


@app.delete("/api/shadow/categories/{category_id}")
async def delete_workflow_category(category_id: str):
    """Delete a workflow category."""
    success = await shadow_learner_daemon.delete_category(category_id)
    return {"status": "deleted", "category_id": category_id, "success": success}


class ActiveRecordingModeRequest(BaseModel):
    workflow_purpose: str
    agent_role: Optional[str] = None


@app.get("/api/shadow/active-recording-mode")
async def get_active_recording_mode():
    """Get the current default purpose and persona for live shadow recordings."""
    return shadow_learner_daemon.get_active_recording_mode()


@app.post("/api/shadow/active-recording-mode")
async def set_active_recording_mode(req: ActiveRecordingModeRequest):
    """Set the default purpose and persona for all incoming live shadow recordings."""
    res = shadow_learner_daemon.set_active_recording_mode(req.workflow_purpose, req.agent_role)
    return res


class MergeSessionsRequest(BaseModel):
    session_ids: List[str]
    custom_purpose: Optional[str] = None


@app.post("/api/shadow/merge-sessions")
async def merge_observation_sessions(req: MergeSessionsRequest):
    """Merge multiple fragmented human sessions into a single continuous session."""
    try:
        res = await shadow_learner_daemon.merge_sessions(req.session_ids, req.custom_purpose)
        return res
    except Exception as e:
        logger.error(f"Failed to merge sessions: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/shadow/observations/{session_id}/attach-document")
async def attach_document_to_session(session_id: str, file: UploadFile = File(...)):
    """Upload and attach a source document (PDF/Order/Scan/Excel) to a session without extracting."""
    try:
        sessions = await shadow_learner_daemon.get_all_observations()
        if not any(s["session_id"] == session_id for s in sessions):
            raise HTTPException(status_code=404, detail="Session not found")
        result = await _save_uploaded_document_to_dashboard(file, session_id=session_id)
        return {
            "status": "attached",
            "filename": result["filename"],
            "file_path": result["file_path"],
            "download_url": result["download_url"],
            "file_size_kb": result["file_size_kb"],
            "file_type": result["file_type"],
            "session_id": result["session_id"],
        }
    except Exception as e:
        logger.error(f"Failed to attach document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class ExtractDocumentRequest(BaseModel):
    file_path: Optional[str] = None
    model_override: Optional[str] = None


@app.post("/api/shadow/observations/{session_id}/extract-document")
async def extract_session_document(session_id: str, req: Optional[ExtractDocumentRequest] = None):
    """Run AI document extraction & OCR inspection on demand during session review."""
    try:
        sessions = await shadow_learner_daemon.get_all_observations()
        target = next((s for s in sessions if s["session_id"] == session_id), None)
        if not target:
            raise HTTPException(status_code=404, detail="Session not found")
            
        # Find file path from attached document metadata or legacy upload pattern
        target_path = None
        attached = target.get("attached_document")
        if attached and attached.get("file_path") and os.path.exists(attached["file_path"]):
            target_path = attached["file_path"]
        elif req and req.file_path and os.path.exists(req.file_path):
            target_path = req.file_path
        else:
            matching = list(UPLOADS_DIR.glob(f"session_{session_id}_*"))
            if matching:
                target_path = str(matching[0])
                
        if not target_path or not os.path.exists(target_path):
            raise HTTPException(status_code=400, detail="No attached document found for this session. Please upload a document first.")
            
        # 1. Run document engine extraction
        extracted_doc = await document_engine.extract_document(target_path, model_override=req.model_override if req else None)
        
        # 2. Extract raw text blocks for inspection table
        ext = Path(target_path).suffix.lower()
        raw_blocks: List[str] = []
        if ext == ".pdf":
            pdf_res = pdf_parser.parse_pdf(target_path)
            raw_blocks = [b.strip() for b in pdf_res.get("text", "").split("\n") if b.strip()]
        elif ext in [".xlsx", ".xls", ".csv"]:
            excel_res = excel_parser.parse_file(target_path)
            raw_blocks = [b.strip() for b in excel_res.get("text", "").split("\n") if b.strip()]
        else:
            raw_blocks = [f"Attached {Path(target_path).name}"]
            
        # 3. Cross correlate target actions
        actions = target.get("actions", [])
        correlations = correlation_engine.cross_correlate_entry(
            source_elements=raw_blocks,
            target_actions=actions
        )
        
        await shadow_learner_daemon.update_observation(session_id, actions)
        
        return {
            "status": "extracted",
            "file_path": target_path,
            "filename": Path(target_path).name,
            "raw_text_blocks": raw_blocks[:30],
            "extracted_data": extracted_doc.dict() if hasattr(extracted_doc, "dict") else extracted_doc,
            "total_correlations": len(correlations)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to extract document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/shadow/upload-and-execute")
async def upload_document_and_execute(file: UploadFile = File(...), recipe_id: Optional[str] = None):
    """Upload a document and save it to the dashboard data section (extraction/execution disabled)."""
    try:
        result = await _save_uploaded_document_to_dashboard(file)
        return {
            "status": "saved",
            "session_id": result["session_id"],
            "filename": result["filename"],
            "download_url": result["download_url"],
            "file_size_kb": result["file_size_kb"],
            "file_type": result["file_type"],
            "document_id": result["document_id"],
            "message": "Document saved to dashboard. Extraction and ERP execution are currently disabled.",
        }

        # --- Extraction & autonomous execution (disabled) ---
        # file_id = str(uuid.uuid4())
        # ext = Path(file.filename or "upload.pdf").suffix
        # dest_filename = f"{file_id}{ext}"
        # dest_path = UPLOADS_DIR / dest_filename
        # with open(dest_path, "wb") as f:
        #     shutil.copyfileobj(file.file, f)
        # doc_data = await document_engine.extract_document(str(dest_path))
        # all_recipes = await list_recipes()
        # selected_recipe = await get_recipe(recipe_id) if recipe_id else (all_recipes[0] if all_recipes else None)
        # if not selected_recipe:
        #     raise HTTPException(status_code=400, detail="No synthesized policy found.")
        # exec_run = await recipe_executor.execute_recipe(
        #     recipe=selected_recipe,
        #     invoice_data=doc_data,
        #     log_callback=lambda msg: ws_manager.broadcast({"type": "log", "message": msg})
        # )
        # return {
        #     "status": "success" if exec_run.status == QueueItemStatus.COMPLETED else "failed",
        #     "execution_id": exec_run.run_id,
        #     "invoice_number": doc_data.invoice_number,
        #     "vendor_name": doc_data.vendor.name if doc_data.vendor else None,
        #     "grand_total": doc_data.grand_total,
        #     "logs": exec_run.logs,
        #     "recipe_name": selected_recipe.erp_name
        # }
    except Exception as e:
        logger.error(f"Failed to upload document: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# --- Phase 2: AI Co-Pilot Endpoints ---

class CopilotPreviewRequest(BaseModel):
    invoice_data: InvoiceSchema
    recipe_id: Optional[str] = None


@app.post("/api/copilot/preview")
async def copilot_preview_route(req: CopilotPreviewRequest):
    """Generate 1-Click Co-Pilot assisted field alignment preview."""
    preview = await copilot_agent.generate_copilot_preview(
        invoice=req.invoice_data,
        target_recipe_id=req.recipe_id
    )
    return preview


class CopilotExecuteRequest(BaseModel):
    recipe_id: str
    doc_id: Optional[str] = None
    custom_data: Optional[InvoiceSchema] = None


@app.post("/api/copilot/execute")
async def copilot_execute_route(req: CopilotExecuteRequest):
    """Execute 1-Click Co-Pilot assisted fill into target desktop application."""
    invoice_data = req.custom_data
    if not invoice_data and req.doc_id:
        doc = await get_document(req.doc_id)
        if doc and doc.extracted_data:
            invoice_data = doc.extracted_data
            
    if not invoice_data:
        raise HTTPException(status_code=400, detail="No invoice data provided for Co-Pilot execution.")
        
    loop = asyncio.get_event_loop()
    def on_progress(event: dict):
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast(event), loop)
        
    result = await copilot_agent.execute_copilot_fill(
        invoice=invoice_data,
        recipe_id=req.recipe_id,
        progress_callback=on_progress
    )
    return result


# --- Phase 3: Autonomous Agent Execution ---

class AutonomousEntryRequest(BaseModel):
    goal: str
    doc_id: Optional[str] = None
    custom_data: Optional[InvoiceSchema] = None
    target_window_title: Optional[str] = "Active Window"
    max_cycles: Optional[int] = 15
    watchdog_duration_seconds: Optional[float] = 180.0


@app.post("/api/agent/autonomous-entry")
async def autonomous_entry_route(req: AutonomousEntryRequest):
    """Execute goal-directed cognitive AI agent with screen verification & self-healing."""
    invoice = req.custom_data
    if not invoice and req.doc_id:
        doc = await get_document(req.doc_id)
        if doc and doc.extracted_data:
            invoice = doc.extracted_data
            
    if not invoice:
        raise HTTPException(status_code=400, detail="No invoice payload provided.")
        
    loop = asyncio.get_event_loop()
    def on_progress(event: dict):
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast(event), loop)
        
    run_result = await autonomous_agent.execute_goal_directed_entry(
        goal=req.goal,
        invoice=invoice,
        target_window_title=req.target_window_title or "Active Window",
        max_cycles=req.max_cycles or 15,
        progress_callback=on_progress,
        watchdog_duration=req.watchdog_duration_seconds
    )
    
    if req.doc_id:
        doc = await get_document(req.doc_id)
        if doc:
            doc.status = QueueItemStatus.COMPLETED if run_result.status == "completed" else QueueItemStatus.FAILED
            doc.execution_id = run_result.execution_id
            await save_document(doc)
            
    return run_result


class ExecuteRecipeRequest(BaseModel):
    recipe_id: str
    doc_id: Optional[str] = None
    custom_data: Optional[InvoiceSchema] = None


@app.post("/api/execute")
async def execute_recipe_route(req: ExecuteRecipeRequest):
    """Execute standard recipe step sequence."""
    recipe = await get_recipe(req.recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
        
    invoice = req.custom_data
    if not invoice and req.doc_id:
        doc = await get_document(req.doc_id)
        if doc and doc.extracted_data:
            invoice = doc.extracted_data
            
    loop = asyncio.get_event_loop()
    def on_progress(event: dict):
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast(event), loop)
        
    run_result = await recipe_executor.execute_recipe(
        recipe=recipe,
        invoice=invoice,
        progress_callback=on_progress
    )
    
    if req.doc_id:
        doc = await get_document(req.doc_id)
        if doc:
            doc.status = QueueItemStatus.COMPLETED if run_result.status == "completed" else QueueItemStatus.FAILED
            doc.execution_id = run_result.execution_id
            await save_document(doc)
            
    return run_result


@app.get("/api/agent/memory/{recipe_id}")
async def get_agent_memory_route(recipe_id: str):
    """Retrieve learned execution rules and mistake adaptation logs."""
    summary = await agent_memory_store.get_memory_summary(recipe_id)
    return summary


# --- Window Discovery ---

@app.get("/api/windows")
async def get_open_windows_route():
    """List all visible top-level desktop application windows."""
    windows = await asyncio.to_thread(win_driver.list_open_windows)
    return {"windows": windows}


# --- Gmail Ingestion ---

@app.post("/api/gmail/sync")
async def sync_gmail():
    """Trigger Gmail sync for new invoice attachments."""
    docs = await gmail_client.fetch_new_invoices()
    for d in docs:
        asyncio.create_task(process_document_extraction(d.id))
    return {"synced_count": len(docs), "documents": docs}


# --- Ollama Service Management ---

_ollama_process: Optional[subprocess.Popen] = None


@app.get("/api/ollama/status")
async def get_ollama_status_route():
    """Check if Ollama server is running and return installed models."""
    available = await ollama_client.is_available()
    models = await ollama_client.list_models() if available else []
    return {"available": available, "models": models}


@app.post("/api/ollama/start")
async def start_ollama_route():
    """Attempt to start local Ollama server process."""
    global _ollama_process
    if await ollama_client.is_available():
        models = await ollama_client.list_models()
        return {"status": "already_running", "models": models}
        
    try:
        _ollama_process = subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        for _ in range(15):
            await asyncio.sleep(0.5)
            if await ollama_client.is_available():
                models = await ollama_client.list_models()
                return {"status": "started", "models": models}
        return {"status": "starting", "message": "Ollama serve initiated."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start Ollama: {e}")


@app.post("/api/ollama/stop")
async def stop_ollama_route():
    """Stop the locally spawned Ollama server."""
    global _ollama_process
    if _ollama_process:
        _ollama_process.terminate()
        _ollama_process = None
        return {"status": "stopped"}
    return {"status": "not_managed_or_external"}


class OllamaPullRequest(BaseModel):
    model_name: str


@app.post("/api/ollama/pull")
async def pull_ollama_model_route(req: OllamaPullRequest):
    """Pull a model from Ollama library with streaming progress."""
    loop = asyncio.get_event_loop()
    def on_progress(status: str, progress: float):
        asyncio.run_coroutine_threadsafe(
            ws_manager.broadcast({
                "type": "ollama_pull_progress",
                "model": req.model_name,
                "status": status,
                "progress": progress
            }),
            loop
        )
    asyncio.create_task(ollama_client.pull_model(req.model_name, progress_callback=on_progress))
    return {"status": "pull_started", "model": req.model_name}


@app.delete("/api/ollama/models/{model_name}")
async def delete_ollama_model_route(model_name: str):
    """Delete an Ollama model."""
    success = await ollama_client.delete_model(model_name)
    if not success:
        raise HTTPException(status_code=500, detail=f"Failed to delete model {model_name}")
    remaining = await ollama_client.list_models()
    return {"status": "deleted", "model": model_name, "remaining_models": remaining}
