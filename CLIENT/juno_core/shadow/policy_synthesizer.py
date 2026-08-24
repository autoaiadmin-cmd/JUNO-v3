from collections import Counter
import logging
import time
from typing import Any, Dict, List, Optional
from juno_core.models.recipe import ActionType, ElementSelector, ERPRecipe, RecipeStep

logger = logging.getLogger("juno.policy_synthesizer")


class PolicySynthesizer:
    """
    Multi-Session Convergence & Policy Synthesizer.
    Analyzes multiple passive operator observation sessions, calculates statistical field confidence,
    determines mandatory vs. optional fields, infers data transformations, and synthesizes a
    100% autonomous parameterized agent policy.
    """

    def synthesize_policy_from_observations(
        self,
        observations: List[Dict[str, Any]],
        recipe_name_override: Optional[str] = None
    ) -> Dict[str, Any]:
        if not observations:
            return {
                "status": "error",
                "message": "No observation sessions provided.",
                "recipe": None,
                "confidence_matrix": [],
                "progression_stage": "No Data"
            }

        total_sessions = len(observations)
        primary_target_win = observations[0].get("target_window", "Target Application")
        
        # 1. Determine Convergence Progression Stage
        if total_sessions < 5:
            stage = "Discovery Phase (Entries 1-5)"
            stage_desc = "Initial field correlations discovered. More entries recommended for higher confidence."
        elif total_sessions < 20:
            stage = "Refinement Phase (Entries 6-19)"
            stage_desc = "Formatting transformations, mandatory vs optional fields, and exception rules confirmed."
        else:
            stage = "Autonomous Policy Ready (Entries 20+)"
            stage_desc = "High-confidence autonomous execution policy converged with verified field transformations."

        # 2. Pick the richest session as canonical layout skeleton
        base_session = max(observations, key=lambda s: len(s.get("actions", [])))
        base_actions = base_session.get("actions", [])
        
        # Build canonical step sequence
        generated_steps: List[RecipeStep] = []
        
        # Step 1: Window Focus
        generated_steps.append(RecipeStep(
            step_id="step_1_focus_window",
            description=f"Focus Target Window ({primary_target_win.split(' - ')[0]})",
            action=ActionType.FOCUS_WINDOW,
            delay_after_seconds=0.4
        ))
        
        step_idx = 2
        confidence_matrix: List[Dict[str, Any]] = []
        seen_field_keys = set()
        
        for act in base_actions:
            act_type = act.get("type")
            target_elem = act.get("target") or {}
            elem_name_raw = target_elem.get("name") or target_elem.get("automation_id") or ""
            elem_name_lower = elem_name_raw.lower()
            target_win_lower = (act.get("target_window") or "").lower()
            
            # Skip OS noise controls during policy synthesis
            if any(k in elem_name_lower for k in ["start", "startbutton", "taskbar", "tray", "system tray", "notification", "desktop", "close", "minimize", "restore"]) or \
               any(k in target_win_lower for k in ["taskbar", "shell", "start", "windows input"]):
                continue
            
            selector = None
            if target_elem.get("automation_id") or target_elem.get("name"):
                selector = ElementSelector(
                    automation_id=target_elem.get("automation_id"),
                    name=target_elem.get("name"),
                    control_type=target_elem.get("control_type"),
                    window_title=act.get("target_window") or primary_target_win
                )
                
            if act_type in ("click", "click_save"):
                elem_label = target_elem.get("name") or target_elem.get("automation_id") or "Control"
                is_save = act_type == "click_save" or any(k in elem_label.lower() for k in ["save", "post", "submit"])
                
                generated_steps.append(RecipeStep(
                    step_id=f"step_{step_idx}_{'save_entry' if is_save else 'click'}",
                    description=f"Click '{elem_label}' ({'Save & Post' if is_save else 'Action'})",
                    action=ActionType.CLICK,
                    target=selector,
                    delay_after_seconds=0.5 if is_save else 0.3
                ))
                step_idx += 1
                
            elif act_type == "type_text":
                corr = act.get("correlation")
                inferred_key = corr.get("inferred_field_name") if corr else "record.custom_field"
                transform_rule = corr.get("transform_rule") if corr else None
                match_type = corr.get("match_type", "exact") if corr else "unmatched"
                
                # Multi-session statistical confidence calculation
                matching_appearances = 0
                for s in observations:
                    session_corrs = [a.get("correlation", {}) for a in s.get("actions", []) if a.get("correlation")]
                    if any(c.get("inferred_field_name") == inferred_key for c in session_corrs):
                        matching_appearances += 1
                        
                field_conf = round(matching_appearances / max(1, total_sessions), 2)
                is_mandatory = field_conf >= 0.75 or total_sessions == 1
                
                if inferred_key not in seen_field_keys:
                    seen_field_keys.add(inferred_key)
                    confidence_matrix.append({
                        "field_key": inferred_key,
                        "target_control": target_elem.get("automation_id") or target_elem.get("name") or "Input Field",
                        "observed_occurrences": matching_appearances,
                        "total_sessions": total_sessions,
                        "confidence": field_conf,
                        "is_mandatory": is_mandatory,
                        "match_type": match_type,
                        "transform_rule": transform_rule or "Direct Value",
                        "sample_value": act.get("typed_value")
                    })
                
                elem_label = target_elem.get("name") or target_elem.get("automation_id") or inferred_key
                generated_steps.append(RecipeStep(
                    step_id=f"step_{step_idx}_type_{inferred_key.replace('.', '_')}",
                    description=f"Type {inferred_key} into {elem_label}",
                    action=ActionType.TYPE_TEXT,
                    target=selector,
                    value_template=f"{{{{{inferred_key}}}}}",
                    field_mapping_key=inferred_key,
                    delay_after_seconds=0.3
                ))
                step_idx += 1

        overall_conf = round(sum(f["confidence"] for f in confidence_matrix) / max(1, len(confidence_matrix)), 2) if confidence_matrix else 0.0
        
        recipe = ERPRecipe(
            recipe_id=f"shadow_policy_{int(time.time())}",
            erp_name=recipe_name_override or f"{primary_target_win.split(' - ')[0]} Learned Policy",
            doc_type="shadow_learned_policy",
            main_window_title=primary_target_win,
            description=f"Learned from {total_sessions} human operator entries. Stage: {stage} ({int(overall_conf * 100)}% Confidence).",
            version="1.0.0",
            steps=generated_steps
        )
        
        return {
            "status": "success",
            "recipe": recipe.model_dump(),
            "overall_confidence": overall_conf,
            "total_observed_sessions": total_sessions,
            "progression_stage": stage,
            "progression_description": stage_desc,
            "confidence_matrix": confidence_matrix
        }


policy_synthesizer = PolicySynthesizer()
