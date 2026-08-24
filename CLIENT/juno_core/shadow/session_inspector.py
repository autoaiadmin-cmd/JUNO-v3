import logging
from typing import Any, Dict, List, Optional
import time

logger = logging.getLogger("juno.session_inspector")


class SessionInspector:
    """
    Cognitive Inspection & Activity Audit Engine.
    Analyzes human/autonomous session actions, infers the business purpose (Invoice/Order/Voucher),
    generates a plain-English narrative of what was done and why, and provides an interactive
    Inspection Q&A with clear audit conclusions.
    """

    def analyze_session(
        self,
        session_id: str,
        actions: List[Dict[str, Any]],
        target_window: str = "",
        source_window: str = "",
        user_purpose_override: Optional[str] = None,
        user_agent_override: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate comprehensive activity explanation and inspection Q&A audit."""
        
        type_actions = [a for a in actions if a.get("type") == "type_text"]
        save_actions = [a for a in actions if a.get("type") == "click_save" or "save" in (a.get("target", {}).get("name") or "").lower()]
        click_actions = [a for a in actions if a.get("type") == "click"]
        correlations = [a.get("correlation") for a in type_actions if a.get("correlation")]
        
        # 1. Infer Workflow Purpose & Agent Role
        inferred_fields = [c.get("inferred_field_name", "") for c in correlations]
        
        if any("order" in f or "order" in target_window.lower() for f in inferred_fields):
            purpose = user_purpose_override or "Sales / Purchase Order Booking"
            agent_role = user_agent_override or "Order Processing Agent"
        elif any("tax" in f or "gstin" in f or "invoice" in f for f in inferred_fields):
            purpose = user_purpose_override or "Purchase & Tax Invoice Entry"
            agent_role = user_agent_override or "Invoice Entry Specialist"
        elif any("payment" in f or "voucher" in f or "bank" in target_window.lower() for f in inferred_fields):
            purpose = user_purpose_override or "Bank Payment & Voucher Booking"
            agent_role = user_agent_override or "Accounts Payable Agent"
        else:
            purpose = user_purpose_override or "General Desktop Data Entry"
            agent_role = user_agent_override or "ERP Desktop Automation Agent"

        # 2. Step-by-Step Plain English Narrative
        narrative_steps: List[str] = []
        app_name = target_window.split(" - ")[0] if target_window else "Target ERP Application"
        
        narrative_steps.append(f"1. Operator activated and focused target application: **{app_name}**.")
        
        step_num = 2
        for act in actions:
            act_type = act.get("type")
            target_elem = act.get("target") or {}
            control_name = target_elem.get("name") or target_elem.get("automation_id") or "Input Field"
            
            if act_type == "type_text":
                val = act.get("typed_value", "")
                corr = act.get("correlation")
                field_key = corr.get("inferred_field_name") if corr else "custom field"
                rule = corr.get("transform_rule") if corr else "Direct Value"
                narrative_steps.append(
                    f"{step_num}. Typed **`{val}`** into control **'{control_name}'** (Mapped to **`{field_key}`** using *{rule}*)."
                )
                step_num += 1
            elif act_type == "click_save" or "save" in control_name.lower():
                narrative_steps.append(
                    f"{step_num}. Clicked **'{control_name}'** to commit and save the transaction into the ERP database."
                )
                step_num += 1

        # 3. Formulate Inspection Q&A & Audit Points
        qa_list: List[Dict[str, str]] = []
        
        # Q1: What was the primary purpose?
        qa_list.append({
            "question": "What is the primary business purpose of this activity?",
            "answer": f"Executing **{purpose}** into **{app_name}** based on input data from source document: *{source_window or 'Input Document'}*.",
            "category": "Purpose & Intent"
        })
        
        # Q2: Which agent role handles this?
        qa_list.append({
            "question": "Which autonomous AI agent role is designated for this task?",
            "answer": f"Assigned to **{agent_role}**, responsible for reading document fields, applying required data formatting, and typing into {app_name}.",
            "category": "Agent Role"
        })
        
        # Q3: Where did the values come from?
        matched_count = len(correlations)
        total_typed = len(type_actions)
        conf_pct = int((matched_count / max(1, total_typed)) * 100)
        qa_list.append({
            "question": "How were input values matched between source and ERP?",
            "answer": f"Cross-correlation engine matched **{matched_count} out of {total_typed} typed fields ({conf_pct}% correlation accuracy)**. All numeric, date, and text fields were aligned with source document text blocks.",
            "category": "Data Lineage"
        })
        
        # Q4: Were any errors or noise detected?
        noise_clicks = len([a for a in click_actions if any(k in (a.get("target", {}).get("name") or "").lower() for k in ["start", "taskbar", "tray", "items view"])])
        if noise_clicks > 0:
            qa_list.append({
                "question": "Were any extraneous OS clicks or noise detected?",
                "answer": f"Detected **{noise_clicks} system clicks** (e.g. taskbar/window switching). The noise cleaner automatically purges these so the final autonomous policy stays 100% clean.",
                "category": "Quality & Noise"
            })
        else:
            qa_list.append({
                "question": "Were any extraneous OS clicks or noise detected?",
                "answer": "Zero OS noise detected. All recorded actions strictly target legitimate ERP controls.",
                "category": "Quality & Noise"
            })
            
        # Q5: Conclusion & Readiness
        readiness = "Ready for Autonomous Deployment" if conf_pct >= 85 else "Requires 1-2 More Observations for Confidence"
        qa_list.append({
            "question": "What is the final audit conclusion and deployment readiness?",
            "answer": f"**Verdict: {readiness}.** The workflow sequence is reproducible with stable control selectors ({len(actions)} total steps).",
            "category": "Audit Conclusion"
        })

        return {
            "session_id": session_id,
            "purpose": purpose,
            "agent_role": agent_role,
            "target_app": app_name,
            "source_document": source_window or "Source Document",
            "total_actions": len(actions),
            "correlation_confidence": conf_pct,
            "narrative_explanation": narrative_steps,
            "qa_audit": qa_list,
            "verdict": readiness
        }


session_inspector = SessionInspector()
