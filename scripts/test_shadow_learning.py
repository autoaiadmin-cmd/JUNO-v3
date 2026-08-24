import asyncio
import logging
import os
import sys

# Ensure root directory is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from juno_core.shadow.correlation_engine import correlation_engine
from juno_core.shadow.policy_synthesizer import policy_synthesizer
from juno_core.agent.copilot_agent import copilot_agent
from juno_core.models.document import InvoiceSchema, VendorInfo, LineItem

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("test_shadow")


def test_correlation_engine():
    logger.info("=== 1. Testing Cross-Correlation Matcher ===")
    source_blocks = [
        "INVOICE",
        "Apex Bearings Pvt. Ltd.",
        "Invoice No: APEX-2026-8891",
        "Date: 15/08/2026",
        "GSTIN: 27AABCA1234F1Z5",
        "Deep Groove Ball Bearing 6204-2RS",
        "Qty: 100",
        "Rate: 145.00",
        "Subtotal: 14,500.00",
        "CGST (9%): 1,305.00",
        "SGST (9%): 1,305.00",
        "Grand Total: Rs. 17,110.00"
    ]

    # Test 1: Exact / Alphanumeric Invoice No
    match_inv = correlation_engine.find_best_source_match("APEX-2026-8891", source_blocks, {"name": "txtInvoiceNo"})
    assert match_inv is not None, "Invoice match failed"
    assert match_inv["inferred_field_name"] == "record.invoice_number"
    assert match_inv["confidence"] >= 0.90
    logger.info(f" Match Invoice No: {match_inv}")

    # Test 2: Date Format Transformation (15/08/2026 -> 2026-08-15)
    match_date = correlation_engine.find_best_source_match("2026-08-15", source_blocks, {"name": "txtDate"})
    assert match_date is not None, "Date transform match failed"
    assert match_date["match_type"] == "date_transform"
    assert match_date["inferred_field_name"] == "record.invoice_date"
    logger.info(f" Match Date Transformation: {match_date}")

    # Test 3: Numeric Currency Transform (17110.00 vs Rs. 17,110.00)
    match_total = correlation_engine.find_best_source_match("17110.00", source_blocks, {"name": "txtGrandTotal"})
    assert match_total is not None, "Numeric transform match failed"
    assert match_total["match_type"] == "numeric_transform"
    assert match_total["inferred_field_name"] == "record.grand_total"
    logger.info(f" Match Currency Normalization: {match_total}")

    # Test 4: GSTIN Match
    match_gstin = correlation_engine.find_best_source_match("27AABCA1234F1Z5", source_blocks, {"name": "txtGSTIN"})
    assert match_gstin is not None, "GSTIN match failed"
    assert match_gstin["inferred_field_name"] == "record.gstin_tax_id"
    logger.info(f" Match GSTIN: {match_gstin}")

    # Test 5: Fuzzy OCR Match (minor typo 'Apex Bearngs')
    match_fuzzy = correlation_engine.find_best_source_match("Apex Bearngs", source_blocks, {"name": "txtParty"})
    assert match_fuzzy is not None, "Fuzzy match failed"
    assert match_fuzzy["match_type"] == "fuzzy"
    logger.info(f" Match Fuzzy OCR: {match_fuzzy}")


def test_multi_session_policy_convergence():
    logger.info("\n=== 2. Testing Multi-Session Convergence & Policy Synthesizer ===")
    
    # Simulate 5 recorded sessions from human operators
    mock_sessions = []
    for i in range(1, 6):
        mock_sessions.append({
            "session_id": f"session_00{i}",
            "source_window": "Apex_Invoice_Aug2026.pdf - Adobe Acrobat Reader",
            "target_window": "Juno ERP - Purchase Order Entry",
            "total_actions": 6,
            "actions": [
                {
                    "type": "type_text",
                    "typed_value": f"INV-2026-{1000 + i}",
                    "target": {"automation_id": "txtInvoiceNo", "name": "Invoice Number"},
                    "correlation": {"inferred_field_name": "record.invoice_number", "match_type": "exact", "confidence": 0.99}
                },
                {
                    "type": "type_text",
                    "typed_value": "2026-08-16",
                    "target": {"automation_id": "txtInvoiceDate", "name": "Date"},
                    "correlation": {"inferred_field_name": "record.invoice_date", "match_type": "date_transform", "confidence": 0.97}
                },
                {
                    "type": "type_text",
                    "typed_value": "Apex Bearings Ltd",
                    "target": {"automation_id": "txtVendor", "name": "Vendor"},
                    "correlation": {"inferred_field_name": "record.vendor_name", "match_type": "exact", "confidence": 0.98}
                },
                {
                    "type": "type_text",
                    "typed_value": f"{15000 + i * 500}.00",
                    "target": {"automation_id": "txtGrandTotal", "name": "Grand Total"},
                    "correlation": {"inferred_field_name": "record.grand_total", "match_type": "numeric_transform", "confidence": 0.96}
                },
                {
                    "type": "click_save",
                    "target": {"automation_id": "btnSave", "name": "Save"}
                }
            ],
            "confidence": 0.98,
            "created_at": "2026-08-16T18:00:00"
        })

    policy_res = policy_synthesizer.synthesize_policy_from_observations(mock_sessions)
    assert policy_res["status"] == "success"
    assert policy_res["overall_confidence"] >= 0.90
    assert len(policy_res["recipe"]["steps"]) >= 4
    logger.info(f" Progression Stage: {policy_res['progression_stage']}")
    logger.info(f" Overall Confidence: {int(policy_res['overall_confidence'] * 100)}%")
    logger.info(f" Synthesized Policy Steps: {len(policy_res['recipe']['steps'])}")
    for matrix_item in policy_res["confidence_matrix"]:
        logger.info(f"   -> Field: {matrix_item['field_key']:<24} Confidence: {int(matrix_item['confidence'] * 100)}% ({matrix_item['transform_rule']})")


async def test_copilot_preview():
    logger.info("\n=== 3. Testing Phase 2 AI Co-Pilot Preview ===")
    sample_invoice = InvoiceSchema(
        invoice_number="APEX-2026-8891",
        invoice_date="2026-08-15",
        vendor=VendorInfo(name="Apex Bearings Pvt. Ltd.", gstin_tax_id="27AABCA1234F1Z5"),
        subtotal=14500.0,
        cgst=1305.0,
        sgst=1305.0,
        grand_total=17110.0,
        items=[
            LineItem(description="Deep Groove Ball Bearing", quantity=100.0, unit_price=145.0, total_amount=14500.0)
        ]
    )

    preview = await copilot_agent.generate_copilot_preview(sample_invoice)
    assert preview["status"] == "ready"
    assert preview["can_auto_fill"] is True
    assert preview["overall_confidence"] >= 0.90
    logger.info(f" Co-Pilot Overall Confidence: {int(preview['overall_confidence'] * 100)}%")
    logger.info(f" Matched Fields: {len(preview['fields'])}")
    for f in preview["fields"]:
        logger.info(f"   -> {f['field_name']:<20}: {f['value']:<30} ({int(f['confidence'] * 100)}% match)")


if __name__ == "__main__":
    test_correlation_engine()
    test_multi_session_policy_convergence()
    asyncio.run(test_copilot_preview())
    logger.info("\n ALL SHADOW LEARNER TESTS PASSED PERFECTLY!")
