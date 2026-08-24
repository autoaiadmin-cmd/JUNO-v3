import json
import aiosqlite
from typing import Any, Dict, List, Optional
from juno_core.config import settings
from juno_core.models.execution import IngestedDocument, ExecutionRun, QueueItemStatus
from juno_core.models.recipe import ERPRecipe


async def get_db():
    db = await aiosqlite.connect(settings.db_path)
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size_bytes INTEGER,
                source_email_id TEXT,
                source_sender TEXT,
                source_subject TEXT,
                source_received_at TEXT,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL,
                error_message TEXT,
                extracted_data TEXT,
                assigned_recipe_id TEXT,
                execution_id TEXT
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS recipes (
                recipe_id TEXT PRIMARY KEY,
                erp_name TEXT NOT NULL,
                doc_type TEXT NOT NULL,
                app_executable_path TEXT,
                main_window_title TEXT NOT NULL,
                description TEXT,
                version TEXT,
                recipe_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS executions (
                execution_id TEXT PRIMARY KEY,
                recipe_id TEXT NOT NULL,
                document_id TEXT,
                status TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                total_steps INTEGER,
                completed_steps INTEGER,
                logs_json TEXT,
                step_results_json TEXT,
                error TEXT
            )
        """)
        
        await db.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL
            )
        """)
        
        # Seed default profiles if empty
        cursor = await db.execute("SELECT COUNT(*) FROM recipes")
        count_row = await cursor.fetchone()
        if count_row and count_row[0] == 0:
            import time
            from datetime import datetime
            default_excel = {
                "recipe_id": "recipe_excel_default",
                "erp_name": "Excel General Data Logger",
                "doc_type": "generic_task",
                "main_window_title": "Excel",
                "description": "General spreadsheet cell keystroke navigation profile",
                "version": "1.0.0",
                "steps": [
                    {"step_id": "step_1_focus", "description": "Focus Excel Spreadsheet", "action": "focus_window", "delay_after_seconds": 0.4},
                    {"step_id": "step_2_order", "description": "Type Order ID and Tab", "action": "send_keys", "value_template": "{{record.order_id}}{TAB}", "delay_after_seconds": 0.2},
                    {"step_id": "step_3_date", "description": "Type Date and Tab", "action": "send_keys", "value_template": "{{record.date}}{TAB}", "delay_after_seconds": 0.2},
                    {"step_id": "step_4_name", "description": "Type Customer/Vendor and Tab", "action": "send_keys", "value_template": "{{record.name}}{TAB}", "delay_after_seconds": 0.2},
                    {"step_id": "step_5_total", "description": "Type Total and Enter", "action": "send_keys", "value_template": "{{record.amount}}{ENTER}", "delay_after_seconds": 0.2}
                ]
            }
            default_erp = {
                "recipe_id": "recipe_erp_default",
                "erp_name": "Desktop ERP General Agent",
                "doc_type": "generic_task",
                "main_window_title": "ERP Window",
                "description": "General desktop Windows application automation profile",
                "version": "1.0.0",
                "steps": [
                    {"step_id": "step_1_focus", "description": "Focus ERP Application", "action": "focus_window", "delay_after_seconds": 0.4}
                ]
            }
            now_iso = datetime.now().isoformat()
            await db.execute("""
                INSERT INTO recipes (recipe_id, erp_name, doc_type, main_window_title, description, version, recipe_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ("recipe_excel_default", default_excel["erp_name"], "generic_task", "Excel", default_excel["description"], "1.0.0", json.dumps(default_excel), now_iso))
            await db.execute("""
                INSERT INTO recipes (recipe_id, erp_name, doc_type, main_window_title, description, version, recipe_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, ("recipe_erp_default", default_erp["erp_name"], "generic_task", "ERP Window", default_erp["description"], "1.0.0", json.dumps(default_erp), now_iso))

        await db.commit()


# Document Operations
async def save_document(doc: IngestedDocument):
    async with aiosqlite.connect(settings.db_path) as db:
        extracted_data_str = doc.extracted_data.model_dump_json() if doc.extracted_data else None
        await db.execute("""
            INSERT OR REPLACE INTO documents (
                id, file_name, file_path, file_type, file_size_bytes,
                source_email_id, source_sender, source_subject, source_received_at,
                created_at, status, error_message, extracted_data,
                assigned_recipe_id, execution_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            doc.id, doc.file_name, doc.file_path, doc.file_type, doc.file_size_bytes,
            doc.source_email_id, doc.source_sender, doc.source_subject, doc.source_received_at,
            doc.created_at, doc.status.value if hasattr(doc.status, 'value') else str(doc.status),
            doc.error_message, extracted_data_str, doc.assigned_recipe_id, doc.execution_id
        ))
        await db.commit()


async def get_document(doc_id: str) -> Optional[IngestedDocument]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            doc_dict = dict(row)
            if doc_dict.get("extracted_data"):
                doc_dict["extracted_data"] = json.loads(doc_dict["extracted_data"])
            return IngestedDocument(**doc_dict)


async def list_documents(status: Optional[str] = None) -> List[IngestedDocument]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM documents"
        params = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY created_at DESC"
        
        async with db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            results = []
            for r in rows:
                d = dict(r)
                if d.get("extracted_data"):
                    d["extracted_data"] = json.loads(d["extracted_data"])
                results.append(IngestedDocument(**d))
            return results


# Recipe Operations
async def save_recipe(recipe: ERPRecipe):
    import datetime
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute("""
            INSERT OR REPLACE INTO recipes (
                recipe_id, erp_name, doc_type, app_executable_path,
                main_window_title, description, version, recipe_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            recipe.recipe_id, recipe.erp_name, recipe.doc_type, recipe.app_executable_path,
            recipe.main_window_title, recipe.description, recipe.version,
            recipe.model_dump_json(), datetime.datetime.now().isoformat()
        ))
        await db.commit()


async def get_recipe(recipe_id: str) -> Optional[ERPRecipe]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM recipes WHERE recipe_id = ?", (recipe_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            return ERPRecipe.model_validate_json(row["recipe_json"])


async def list_recipes() -> List[ERPRecipe]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM recipes ORDER BY updated_at DESC") as cursor:
            rows = await cursor.fetchall()
            return [ERPRecipe.model_validate_json(r["recipe_json"]) for r in rows]
