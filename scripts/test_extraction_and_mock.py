import asyncio
import os
import sys
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass
import subprocess
import time

from juno_core.config import settings, DATA_DIR
from juno_core.database.db import init_db, list_recipes, get_recipe, save_document
from juno_core.models.execution import IngestedDocument, QueueItemStatus
from juno_core.extractor.document_engine import document_engine
from juno_core.automation.executor import recipe_executor
from juno_core.models.recipe import ActionType, ERPRecipe, RecipeStep, ElementSelector


async def main():
    print("=== 1. Initializing Juno Database ===")
    await init_db()
    print("Database initialized successfully at:", settings.db_path)
    
    samples_dir = DATA_DIR / "sample_documents"
    pdf_sample = samples_dir / "sample_purchase_invoice.pdf"
    csv_sample = samples_dir / "sample_vendor_order.csv"
    img_sample = samples_dir / "sample_scanned_receipt.png"
    
    print("\n=== 2. Testing Extraction on Sample PDF ===")
    if pdf_sample.exists():
        extracted_pdf = await document_engine.extract_document(str(pdf_sample))
        print(f"Extracted Invoice #: {extracted_pdf.invoice_number}")
        print(f"Vendor: {extracted_pdf.vendor.name} (GSTIN: {extracted_pdf.vendor.gstin_tax_id})")
        print(f"Line Items ({len(extracted_pdf.items)}):")
        for it in extracted_pdf.items:
            print(f"  - {it.description}: Qty {it.quantity} @ Rs {it.unit_price} = Rs {it.total_amount}")
        print(f"Subtotal: Rs {extracted_pdf.subtotal}, Grand Total: Rs {extracted_pdf.grand_total}")
        
        # Save to database queue
        doc = IngestedDocument(
            id="doc_test_pdf_01",
            file_name=pdf_sample.name,
            file_path=str(pdf_sample),
            file_type="pdf",
            file_size_bytes=os.path.getsize(pdf_sample),
            source_sender="sales@apexbearings.example.com",
            source_subject="Invoice APEX-2026-8891 for Juno Enterprise",
            status=QueueItemStatus.PENDING_REVIEW,
            extracted_data=extracted_pdf
        )
        await save_document(doc)
        print("Saved PDF document to DB queue.")

    print("\n=== 3. Testing Extraction on Sample CSV ===")
    if csv_sample.exists():
        extracted_csv = await document_engine.extract_document(str(csv_sample))
        print(f"CSV Extracted Vendor: {extracted_csv.vendor.name}, Items: {len(extracted_csv.items)}, Total: Rs {extracted_csv.grand_total}")
        
    print("\n=== 4. Testing Extraction on Sample Scanned Image ===")
    if img_sample.exists():
        extracted_img = await document_engine.extract_document(str(img_sample))
        print(f"Image Extracted Invoice: {extracted_img.invoice_number}, Total: Rs {extracted_img.grand_total}")

    print("\n=== 5. Testing Automated UI Entry into Mock .NET WinForms ERP ===")
    mock_erp_exe = Path(__file__).resolve().parent.parent / "juno_mock_erp" / "bin" / "Debug" / "net9.0-windows" / "JunoMockERP.exe"
    
    if not mock_erp_exe.exists():
        print(f"Mock ERP executable not found at {mock_erp_exe}. Please build it first.")
        return
        
    print(f"Launching Mock ERP from: {mock_erp_exe}")
    erp_proc = subprocess.Popen([str(mock_erp_exe)])
    time.sleep(2.5) # Wait for window to render
    
    test_recipe = ERPRecipe(
        recipe_id="mock_dotnet_erp_test",
        erp_name="Juno Mock .NET WinForms ERP",
        doc_type="purchase_invoice",
        main_window_title="Juno ERP",
        description="Automated Purchase Invoice Entry Test",
        version="1.0.0",
        steps=[
            RecipeStep(
                step_id="step_focus",
                description="Focus Juno ERP Window",
                action=ActionType.FOCUS_WINDOW,
                delay_after_seconds=0.3
            ),
            RecipeStep(
                step_id="step_txt_inv",
                description="Enter Invoice Number",
                action=ActionType.TYPE_TEXT,
                target=ElementSelector(automation_id="txtInvoiceNo", name="Invoice Number"),
                field_mapping_key="invoice_number",
                delay_after_seconds=0.2
            ),
            RecipeStep(
                step_id="step_txt_date",
                description="Enter Invoice Date",
                action=ActionType.TYPE_TEXT,
                target=ElementSelector(automation_id="txtInvoiceDate", name="Invoice Date"),
                field_mapping_key="invoice_date",
                delay_after_seconds=0.2
            ),
            RecipeStep(
                step_id="step_txt_vendor",
                description="Enter Vendor Name",
                action=ActionType.TYPE_TEXT,
                target=ElementSelector(automation_id="txtVendorName", name="Vendor Name"),
                field_mapping_key="vendor.name",
                delay_after_seconds=0.2
            ),
            RecipeStep(
                step_id="step_txt_gstin",
                description="Enter Vendor GSTIN",
                action=ActionType.TYPE_TEXT,
                target=ElementSelector(automation_id="txtVendorGSTIN", name="Vendor GSTIN"),
                field_mapping_key="vendor.gstin_tax_id",
                delay_after_seconds=0.2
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
                step_id="step_txt_grand",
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
    
    print("\nExecuting automation steps against Mock ERP...")
    result = await recipe_executor.execute_recipe(
        recipe=test_recipe,
        invoice=extracted_pdf,
        progress_callback=lambda event: print(f"  [RPA Event] {event.get('message', event.get('type'))}")
    )
    
    print("\n=== Automation Result ===")
    print(f"Status: {result.status}")
    print(f"Steps Completed: {result.completed_steps}/{result.total_steps}")
    print("Logs:")
    for l in result.logs:
        print(f"  {l}")
        
    time.sleep(2)
    erp_proc.terminate()
    print("\nMock ERP test run complete.")


if __name__ == "__main__":
    asyncio.run(main())
