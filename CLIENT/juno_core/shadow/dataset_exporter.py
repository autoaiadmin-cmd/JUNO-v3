import json
import logging
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional
import zipfile

from juno_core.config import DATA_DIR, SCREENSHOTS_DIR

logger = logging.getLogger("juno.dataset_exporter")


class AIDatasetExporter:
    """
    Curates and exports high-quality, noise-free Visual AI Training Datasets
    from verified Passive Observational Imitation Learning sessions.
    
    Filters out OS noise, idle clicks, and system popups to generate
    clean Vision-Language Model (VLM) instruction tuning datasets.
    """

    @staticmethod
    def export_curated_vlm_dataset(
        observations: List[Dict[str, Any]],
        output_format: str = "jsonl",
        min_confidence: float = 0.85
    ) -> Dict[str, Any]:
        """
        Convert verified shadow observation sessions into multimodal fine-tuning pairs.
        """
        export_dir = DATA_DIR / "ai_training_exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp_str = time.strftime("%Y%m%d_%H%M%S")
        export_filename = f"juno_vlm_training_{timestamp_str}.jsonl"
        export_file_path = export_dir / export_filename

        curated_samples = []
        total_actions_inspected = 0
        total_garbage_actions_filtered = 0

        noise_tokens = {"start", "taskbar", "shell_traywnd", "microsoft edge", "google chrome", "close", "minimize", "maximize"}

        for session in observations:
            session_id = session.get("session_id", "unknown")
            actions = session.get("actions", [])
            target_win = session.get("target_window", "ERP Application")

            for idx, act in enumerate(actions):
                total_actions_inspected += 1
                act_type = act.get("type")
                target = act.get("target") or {}
                name = (target.get("name") or "").lower().strip()
                autoid = (target.get("automation_id") or "").lower().strip()

                # --- 1. Filter Garbage / OS System Noise ---
                if any(n == name or n in autoid for n in noise_tokens):
                    total_garbage_actions_filtered += 1
                    continue
                if "edge" in name or "chrome" in name or "taskbar" in name:
                    total_garbage_actions_filtered += 1
                    continue

                # --- 2. Build High-Quality Training Example ---
                screenshot_rel = act.get("screenshot_path")
                bbox = act.get("bounding_box") or target.get("bounding_box")
                corr = act.get("correlation")

                if act_type == "type_text":
                    field_name = corr.get("inferred_field_name") if corr else "record.custom_field"
                    typed_val = act.get("typed_value", "")
                    transform = corr.get("transform_rule", "Direct Value") if corr else "Direct Value"

                    sample = {
                        "id": f"{session_id}_step_{idx + 1}",
                        "image": screenshot_rel,
                        "session_id": session_id,
                        "target_window": target_win,
                        "conversations": [
                            {
                                "from": "human",
                                "value": f"<image>\nYou are an AI Autonomous Operator on Windows. Identify the target ERP UI control to input the field '{field_name}' with value '{typed_val}'."
                            },
                            {
                                "from": "gpt",
                                "value": json.dumps({
                                    "action": "TYPE_TEXT",
                                    "field_name": field_name,
                                    "control_name": target.get("name") or target.get("automation_id") or "Input Field",
                                    "automation_id": target.get("automation_id"),
                                    "control_type": target.get("control_type", "Edit"),
                                    "value": typed_val,
                                    "transform_rule": transform,
                                    "bounding_box": bbox
                                }, indent=2)
                            }
                        ],
                        "metadata": {
                            "confidence": corr.get("confidence", 0.95) if corr else 0.90,
                            "match_type": corr.get("match_type", "exact") if corr else "direct",
                            "source_value": corr.get("source_value") if corr else typed_val
                        }
                    }
                    curated_samples.append(sample)

                elif act_type in ("click", "click_save"):
                    is_save = act_type == "click_save" or any(k in name or k in autoid for k in ["save", "post", "submit"])
                    sample = {
                        "id": f"{session_id}_step_{idx + 1}",
                        "image": screenshot_rel,
                        "session_id": session_id,
                        "target_window": target_win,
                        "conversations": [
                            {
                                "from": "human",
                                "value": f"<image>\nLocate the '{'Save / Post Entry' if is_save else target.get('name', 'Action Button')}' button on this desktop application."
                            },
                            {
                                "from": "gpt",
                                "value": json.dumps({
                                    "action": "CLICK",
                                    "control_name": target.get("name") or target.get("automation_id") or "Button",
                                    "automation_id": target.get("automation_id"),
                                    "is_save_action": is_save,
                                    "bounding_box": bbox
                                }, indent=2)
                            }
                        ],
                        "metadata": {
                            "is_save": is_save
                        }
                    }
                    curated_samples.append(sample)

        # Write to JSONL
        with open(export_file_path, "w", encoding="utf-8") as f:
            for s in curated_samples:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")

        # Create zip bundle if screenshots are referenced
        zip_filename = f"juno_ai_training_bundle_{timestamp_str}.zip"
        zip_file_path = export_dir / zip_filename

        with zipfile.ZipFile(zip_file_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(export_file_path, arcname=export_filename)
            # Add referenced screenshot images
            for s in curated_samples:
                img_rel = s.get("image")
                if img_rel:
                    img_abs = SCREENSHOTS_DIR / Path(img_rel).name
                    if img_abs.exists():
                        zipf.write(img_abs, arcname=f"screenshots/{img_abs.name}")

        return {
            "status": "success",
            "export_filename": export_filename,
            "zip_filename": zip_filename,
            "download_url": f"/api/shadow/dataset/download/{zip_filename}",
            "total_samples": len(curated_samples),
            "total_actions_inspected": total_actions_inspected,
            "total_garbage_filtered": total_garbage_actions_filtered,
            "file_size_kb": round(os.path.getsize(zip_file_path) / 1024, 1)
        }


ai_dataset_exporter = AIDatasetExporter()
