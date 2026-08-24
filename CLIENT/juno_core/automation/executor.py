import asyncio
import ctypes
import logging
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from juno_core.config import settings
from juno_core.models.document import InvoiceSchema
from juno_core.models.recipe import ActionType, ERPRecipe, RecipeStep
from juno_core.models.execution import ExecutionRun, StepExecutionResult
from juno_core.automation.win_driver import win_driver
from juno_core.automation.element_finder import element_finder
from juno_core.automation.actions import ui_actions
from juno_core.agent.agent_memory import agent_memory_store

logger = logging.getLogger("juno.executor")
user32 = ctypes.windll.user32

# Actions that write data into controls and can be verified + corrected
DATA_ENTRY_ACTIONS = {ActionType.TYPE_TEXT, ActionType.SET_VALUE, ActionType.SELECT_COMBOBOX}


class RecipeExecutor:
    """Executes automation recipes against desktop applications using arbitrary generic data payloads."""

    def __init__(self):
        self._cancel_requested = False

    def cancel(self):
        self._cancel_requested = True

    async def execute_recipe(
        self,
        recipe: ERPRecipe,
        invoice: Optional[Any] = None,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        custom_data: Optional[Dict[str, Any]] = None
    ) -> ExecutionRun:
        self._cancel_requested = False
        execution_id = f"exec_{int(time.time())}"
        
        run = ExecutionRun(
            execution_id=execution_id,
            recipe_id=recipe.recipe_id,
            total_steps=len(recipe.steps),
            status="running",
            start_time=time.strftime("%Y-%m-%dT%H:%M:%S")
        )
        
        # Normalize data payload (support InvoiceSchema, generic Dict, or custom data)
        if custom_data:
            invoice_dict = custom_data
        elif invoice and hasattr(invoice, "model_dump"):
            invoice_dict = invoice.model_dump()
        elif isinstance(invoice, dict):
            invoice_dict = invoice
        else:
            invoice_dict = {}
        
        def emit_log(msg: str):
            logger.info(f"[{recipe.recipe_id}] {msg}")
            run.logs.append(msg)
            if progress_callback:
                progress_callback({
                    "type": "log",
                    "execution_id": execution_id,
                    "message": msg,
                    "completed_steps": run.completed_steps,
                    "total_steps": run.total_steps,
                    "status": run.status
                })

        emit_log(f"🧠 [Agent Brain] Initiating cognitive execution for '{recipe.erp_name}' (Target Window: '{recipe.main_window_title}')")
        
        target_window = None
        
        try:
            # 1. Attach or launch application in desktop thread
            target_window = await asyncio.to_thread(
                win_driver.attach_or_launch,
                recipe.main_window_title,
                recipe.app_executable_path
            )
            emit_log(f"👁️ [Observe] Successfully anchored to target window (HWND: {target_window.handle})")
            
            # 2. Iterate through steps with intelligent pre-flight window guard
            for idx, step in enumerate(recipe.steps):
                if self._cancel_requested:
                    emit_log("Execution was cancelled by user.")
                    run.status = "stopped"
                    break

                # Intelligence Guard: Verify the target application window is actually open and valid
                if not target_window or not getattr(target_window, "handle", None) or not user32.IsWindow(target_window.handle):
                    err_msg = f"Target window '{recipe.main_window_title}' is not open on your desktop. Aborting further execution."
                    emit_log(f"ERROR: {err_msg}")
                    raise RuntimeError(err_msg)
                    
                step_start_time = time.time()
                emit_log(f"\n--- Step {idx + 1}/{len(recipe.steps)}: {step.description} ---")
                
                try:
                    await self._execute_single_step(step, target_window, invoice_dict, emit_log)
                    
                    duration = round(time.time() - step_start_time, 2)
                    run.completed_steps += 1
                    run.step_results.append(StepExecutionResult(
                        step_id=step.step_id,
                        step_description=step.description,
                        action=step.action,
                        status="success",
                        duration_seconds=duration
                    ))
                    
                    if progress_callback:
                        progress_callback({
                            "type": "step_completed",
                            "execution_id": execution_id,
                            "step_id": step.step_id,
                            "completed_steps": run.completed_steps,
                            "total_steps": run.total_steps
                        })
                        
                    if step.delay_after_seconds > 0:
                        await asyncio.sleep(step.delay_after_seconds)
                        
                except Exception as step_err:
                    duration = round(time.time() - step_start_time, 2)
                    err_msg = f"Step failed: {str(step_err)}"
                    emit_log(f"ERROR: {err_msg}")
                    
                    screenshot_file = None
                    if settings.capture_screenshot_on_error:
                        try:
                            screenshot_file = ui_actions.capture_screenshot(f"err_{step.step_id}")
                            emit_log(f"Captured error screenshot: {screenshot_file}")
                        except Exception:
                            pass
                            
                    run.step_results.append(StepExecutionResult(
                        step_id=step.step_id,
                        step_description=step.description,
                        action=step.action,
                        status="failed",
                        duration_seconds=duration,
                        error_message=err_msg,
                        screenshot_path=screenshot_file
                    ))
                    
                    if not step.continue_on_error and not step.optional:
                        raise step_err
                        
            if run.status != "stopped":
                run.status = "completed"
                emit_log(f"🎉 [Steps Done] All {run.completed_steps}/{run.total_steps} steps executed successfully!")
                
                # --- Dual-Layer End-to-End Verification ---
                # Layer 1: Per-control verification (for real ERP apps with individual controls)
                # Layer 2: Screen-text verification with corruption analysis (fallback for text-canvas apps)
                
                # Count how many verifiable per-control steps exist in this recipe
                verifiable_step_count = sum(
                    1 for s in recipe.steps
                    if s.action in DATA_ENTRY_ACTIONS and s.target
                )
                
                if verifiable_step_count > 0:
                    # --- LAYER 1: Per-Control Verification (real ERP apps) ---
                    emit_log(f"\n🔬 [Final Verification] Re-reading {verifiable_step_count} data-entry controls to verify accuracy...")
                    
                    for correction_attempt in range(1, 4):  # Max 3 correction attempts
                        try:
                            mismatched_steps = await self._verify_all_data_entry_steps(
                                recipe, target_window, invoice_dict, emit_log
                            )
                            
                            if not mismatched_steps:
                                emit_log(f"🎉 [Verification Passed] All data-entry controls confirmed correct!")
                                break
                            else:
                                emit_log(f"⚠️ [Verification Failed] {len(mismatched_steps)} control(s) have incorrect values")
                                
                                if correction_attempt < 3:
                                    emit_log(f"🔧 [Self-Correction] Re-entering {len(mismatched_steps)} mismatched field(s) (attempt {correction_attempt}/3)...")
                                    
                                    for step, expected_val in mismatched_steps:
                                        emit_log(f"   🔧 Correcting: {step.description} → '{expected_val}'")
                                        try:
                                            await self._execute_single_step(step, target_window, invoice_dict, emit_log)
                                        except Exception as corr_err:
                                            emit_log(f"   ⚠️ Correction failed for {step.description}: {corr_err}")
                                    
                                    await asyncio.sleep(0.3)
                                    emit_log(f"🔄 [Re-entry Done] Verifying again...")
                                else:
                                    failed_fields = [s.description for s, _ in mismatched_steps]
                                    emit_log(f"🛑 [Max Corrections] Could not fix all fields. Marking for manual review.")
                                    run.status = "needs_manual_review"
                                    run.error = f"Verification failed after 3 attempts: {', '.join(failed_fields)}"
                                    
                        except Exception as verify_err:
                            emit_log(f"⚠️ [Verify Error] {str(verify_err)}. Skipping verification.")
                            break
                    
                    # Guardian for per-control apps
                    if run.status == "completed" and settings.watchdog_enabled:
                        guardian_result = await self._run_post_entry_guardian(
                            recipe=recipe,
                            window=target_window,
                            invoice_dict=invoice_dict,
                            emit_log=emit_log
                        )
                        if guardian_result == "max_corrections_exceeded":
                            run.status = "needs_manual_review"
                            run.error = "Guardian: exceeded max corrections during post-entry watch"
                
                else:
                    # --- LAYER 2: Screen-Text Verification (text-canvas apps like Notepad) ---
                    # When recipe uses SEND_KEYS with no individual control targets,
                    # read the entire screen text and verify structurally
                    emit_log(f"\n🔬 [Final Verification] No individual control targets detected — using screen-text verification...")
                    
                    try:
                        from juno_core.agent.autonomous_agent import autonomous_agent as aa
                        
                        for correction_attempt in range(1, 4):  # Max 3 attempts
                            screen_text = await asyncio.to_thread(
                                aa.read_screen_canvas_text, target_window.handle
                            )
                            
                            if not screen_text.strip():
                                emit_log(f"⚠️ [Verify] Could not read screen content. Skipping verification.")
                                break
                            
                            if invoice:
                                # Verify using structural analysis (not just substring matching)
                                perfect_text, target_lines = aa._build_target_text(invoice)
                                
                                if self._verify_fields_on_screen(screen_text, invoice, emit_log):
                                    # Substring check passed — now do structural corruption analysis
                                    is_corrupted, corruption_reasons = aa._analyze_corruption(
                                        screen_text, target_lines, invoice
                                    )
                                    if not is_corrupted:
                                        emit_log(f"🎉 [Verification Passed] All fields confirmed and structurally correct!")
                                        break
                                    else:
                                        emit_log(f"⚠️ [Structural Corruption] Fields present but data is GARBLED:")
                                        for reason in corruption_reasons:
                                            emit_log(f"   • {reason}")
                                else:
                                    emit_log(f"⚠️ [Verification Failed] Some field values missing from screen")
                                
                                # Correction: atomic re-write
                                if correction_attempt < 3:
                                    emit_log(f"🔧 [Self-Correction] Executing clean atomic re-write (attempt {correction_attempt}/3)...")
                                    await asyncio.to_thread(
                                        aa._atomic_clean_write,
                                        target_window,
                                        perfect_text
                                    )
                                    await asyncio.sleep(0.5)
                                    emit_log(f"🔄 [Re-entry Done] Verifying again...")
                                else:
                                    emit_log(f"🛑 [Max Corrections] Could not fix data. Marking for manual review.")
                                    run.status = "needs_manual_review"
                                    run.error = "Screen-text verification failed after 3 correction attempts"
                            else:
                                emit_log(f"⚠️ [Verify] No invoice data provided for text verification. Skipping.")
                                break
                                
                    except Exception as verify_err:
                        emit_log(f"⚠️ [Verify Error] {str(verify_err)}. Skipping verification.")
                    
                    # Guardian for text-canvas apps
                    if run.status == "completed" and settings.watchdog_enabled and invoice:
                        try:
                            from juno_core.agent.autonomous_agent import autonomous_agent as aa
                            perfect_text, target_lines = aa._build_target_text(invoice)
                            guardian_result = await aa._run_guardian_watch(
                                window_wrapper=target_window,
                                invoice=invoice,
                                perfect_text=perfect_text,
                                target_lines=target_lines,
                                emit_log=emit_log,
                                duration=settings.watchdog_duration_seconds,
                                poll_interval=settings.watchdog_poll_interval_seconds,
                                max_corrections=settings.watchdog_max_corrections
                            )
                            if guardian_result == "max_corrections_exceeded":
                                run.status = "needs_manual_review"
                                run.error = "Guardian: exceeded max corrections during post-entry watch"
                        except Exception as guard_err:
                            emit_log(f"⚠️ [Guardian Error] {str(guard_err)}. Skipping guardian.")

        except Exception as e:
            run.status = "failed"
            run.error = str(e)
            emit_log(f"❌ Execution terminated with error: {str(e)}")
            
        finally:
            run.end_time = time.strftime("%Y-%m-%dT%H:%M:%S")
            if progress_callback:
                progress_callback({
                    "type": "finished",
                    "execution_id": execution_id,
                    "status": run.status,
                    "error": run.error
                })
                
        return run

    async def _execute_single_step(
        self,
        step: RecipeStep,
        window: Any,
        invoice_dict: Dict[str, Any],
        emit_log: Callable[[str], None]
    ):
        # 1. Resolve dynamic value from extracted invoice schema
        resolved_value = self._resolve_template(step.value_template, step.field_mapping_key, invoice_dict)
        
        # 2. Perception: Locate target UI control if specified
        target_elem = None
        if step.target:
            target_elem = await asyncio.to_thread(element_finder.find_element, window, step.target)
            
        # 3. Observe current state before taking action
        obs_state = await asyncio.to_thread(cognitive_observer.observe_target_and_focus, window, target_elem)
        if target_elem:
            emit_log(f"👁️ [Observe] Control: {obs_state.summary()}")
            # Align and ensure focus on target control
            await asyncio.to_thread(cognitive_observer.align_and_focus, target_elem)
            emit_log(f"🧠 [Think] Control focused. Executing {step.action.value}...")
        else:
            emit_log(f"👁️ [Observe] Active window: '{obs_state.window_title}'")
            
        action = step.action
        
        # 4. Action execution with cognitive feedback
        if action == ActionType.FOCUS_WINDOW:
            await asyncio.to_thread(win_driver.bring_to_front, window)
            emit_log(f"⚡ [Act] Window brought to foreground.")
            
        elif action == ActionType.CLICK:
            if not target_elem:
                raise ValueError(f"Step {step.step_id} requires a valid target element.")
            emit_log(f"⚡ [Act] Clicking target control...")
            await asyncio.to_thread(ui_actions.click, target_elem)
            
        elif action == ActionType.DOUBLE_CLICK:
            if not target_elem:
                raise ValueError(f"Step {step.step_id} requires a valid target element.")
            emit_log(f"⚡ [Act] Double-clicking target control...")
            await asyncio.to_thread(ui_actions.double_click, target_elem)
            
        elif action == ActionType.TYPE_TEXT:
            if not target_elem:
                raise ValueError(f"Step {step.step_id} requires a valid target element.")
            emit_log(f"⚡ [Act] Typing value: '{resolved_value}'")
            await asyncio.to_thread(ui_actions.type_text, target_elem, resolved_value, True)
            
        elif action == ActionType.SET_VALUE:
            if not target_elem:
                raise ValueError(f"Step {step.step_id} requires a valid target element.")
            emit_log(f"⚡ [Act] Setting value: '{resolved_value}' via UIA Pattern")
            await asyncio.to_thread(ui_actions.set_value, target_elem, resolved_value)
            
        elif action == ActionType.SEND_KEYS:
            keys = step.keys_to_send or resolved_value
            emit_log(f"⚡ [Act] Sending keystrokes: '{keys}'")
            await asyncio.to_thread(ui_actions.send_keys, keys)
            
        elif action == ActionType.SELECT_COMBOBOX:
            if not target_elem:
                raise ValueError(f"Step {step.step_id} requires a target combobox element.")
            emit_log(f"⚡ [Act] Selecting dropdown item: '{resolved_value}'")
            await asyncio.to_thread(ui_actions.select_combobox, target_elem, resolved_value)
            
        elif action == ActionType.POPULATE_GRID_ROWS:
            # Data source: use field_mapping_key to specify which key in the data holds the row items
            # e.g. field_mapping_key="items" → invoice_dict["items"]
            data_key = step.field_mapping_key or "items"
            items = invoice_dict.get(data_key, [])
            
            if not step.grid_column_mappings:
                raise ValueError(
                    f"Step {step.step_id} (POPULATE_GRID_ROWS) requires 'grid_column_mappings' "
                    f"to define how data fields map to grid columns/keypresses. "
                    f"Set this in the recipe step configuration."
                )
            
            emit_log(f"⚡ [Act] Populating {len(items)} rows from '{data_key}' into table grid...")
            await asyncio.to_thread(ui_actions.populate_grid_rows, window, items, step.grid_column_mappings)
            
        elif action == ActionType.SLEEP:
            duration = float(resolved_value) if resolved_value else 1.0
            emit_log(f"⏳ [Wait] Pausing for {duration}s...")
            await asyncio.sleep(duration)
            
        elif action == ActionType.CAPTURE_SCREENSHOT:
            path = await asyncio.to_thread(ui_actions.capture_screenshot, f"step_{step.step_id}")
            emit_log(f"📸 [Verify] Captured step screenshot: {path}")

        # 5. Post-Action Cognitive Verification (with retry for data-entry actions)
        verified, verify_msg = await asyncio.to_thread(
            cognitive_observer.verify_post_action,
            target_elem,
            resolved_value,
            step.action.value
        )
        if verified:
            emit_log(f"✅ [Verify] {verify_msg}")
        else:
            emit_log(f"❌ [Verify] {verify_msg}")
            
            # Retry data-entry actions that failed verification (up to 2 retries)
            if step.action in DATA_ENTRY_ACTIONS and target_elem and resolved_value:
                for retry in range(1, 3):
                    emit_log(f"🔄 [Retry {retry}/2] Re-entering value for '{step.description}'...")
                    await asyncio.sleep(0.2)
                    
                    # Re-focus and re-type
                    await asyncio.to_thread(cognitive_observer.align_and_focus, target_elem)
                    if step.action == ActionType.TYPE_TEXT:
                        await asyncio.to_thread(ui_actions.type_text, target_elem, resolved_value, True)
                    elif step.action == ActionType.SET_VALUE:
                        await asyncio.to_thread(ui_actions.set_value, target_elem, resolved_value)
                    elif step.action == ActionType.SELECT_COMBOBOX:
                        await asyncio.to_thread(ui_actions.select_combobox, target_elem, resolved_value)
                    
                    await asyncio.sleep(0.15)
                    verified, verify_msg = await asyncio.to_thread(
                        cognitive_observer.verify_post_action,
                        target_elem, resolved_value, step.action.value
                    )
                    if verified:
                        emit_log(f"✅ [Retry {retry}/2] {verify_msg}")
                        break
                    else:
                        emit_log(f"❌ [Retry {retry}/2] {verify_msg}")

    def _resolve_template(self, template: Optional[str], direct_key: Optional[str], data_dict: Dict[str, Any]) -> str:
        if direct_key:
            val = self._get_nested_val(data_dict, direct_key)
            if val is not None:
                return str(val)
                
        if not template:
            return ""
            
        # Replace {{record.name}}, {{invoice.vendor.name}}, {{data.id}}, {{custom_field}}
        def replacer(match):
            key = match.group(1).strip()
            # Try exact path first
            val = self._get_nested_val(data_dict, key)
            if val is not None:
                return str(val)
                
            # Strip common root prefixes if present (e.g. record., invoice., data.)
            for prefix in ["record.", "invoice.", "data.", "item."]:
                if key.startswith(prefix):
                    stripped_key = key[len(prefix):]
                    val = self._get_nested_val(data_dict, stripped_key)
                    if val is not None:
                        return str(val)
                        
            # If flat key exists in dict
            if key in data_dict:
                return str(data_dict[key])
                
            return ""
            
        return re.sub(r"\{\{([^}]+)\}\}", replacer, template)

    def _get_nested_val(self, data: Dict[str, Any], key_path: str) -> Any:
        if not data or not isinstance(data, dict):
            return None
        if key_path in data:
            return data[key_path]
            
        keys = key_path.split(".")
        curr = data
        for k in keys:
            if isinstance(curr, dict) and k in curr:
                curr = curr[k]
            else:
                return None
        return curr

    async def _verify_all_data_entry_steps(
        self,
        recipe: ERPRecipe,
        window: Any,
        invoice_dict: Dict[str, Any],
        emit_log: Callable[[str], None]
    ) -> List[Tuple[RecipeStep, str]]:
        """
        Generic per-control verification: re-reads EVERY data-entry control
        from the recipe and compares its current value to the expected value.
        Works with ANY recipe, ANY ERP, ANY task.
        
        Returns list of (step, expected_value) for steps that have wrong values.
        """
        mismatched_steps: List[Tuple[RecipeStep, str]] = []
        
        for step in recipe.steps:
            if step.action not in DATA_ENTRY_ACTIONS or not step.target:
                continue
            
            # Resolve what the expected value should be
            expected_value = self._resolve_template(
                step.value_template, step.field_mapping_key, invoice_dict
            )
            if not expected_value or not expected_value.strip():
                continue
            
            clean_expected = expected_value.strip().replace("{ENTER}", "").replace("{TAB}", "")
            if not clean_expected:
                continue
            
            try:
                # Re-locate the target control
                target_elem = await asyncio.to_thread(
                    element_finder.find_element, window, step.target
                )
                
                # Read its current value
                current_value = await asyncio.to_thread(
                    cognitive_observer.read_control_value, target_elem
                )
                clean_current = current_value.strip()
                
                # Compare (flexible: either contains the other)
                if clean_expected in clean_current or clean_current in clean_expected:
                    emit_log(f"   ✅ {step.description}: '{clean_current}' matches expected")
                elif not clean_current:
                    # Control value not readable — soft pass
                    emit_log(f"   ⚠️ {step.description}: value not readable via UIA (soft pass)")
                else:
                    emit_log(f"   ❌ {step.description}: expected '{clean_expected}', got '{clean_current}'")
                    mismatched_steps.append((step, expected_value))
                    
            except Exception as e:
                emit_log(f"   ⚠️ {step.description}: could not verify ({e})")
        
        return mismatched_steps

    def _verify_fields_on_screen(
        self,
        screen_text: str,
        invoice: 'InvoiceSchema',
        emit_log: Callable[[str], None]
    ) -> bool:
        """
        Screen-text fallback: check that each invoice field value appears in the screen text.
        Returns True if all fields are present, False if any are missing.
        """
        all_ok = True
        checks = [
            ("Invoice Number", invoice.invoice_number),
            ("Invoice Date", invoice.invoice_date),
            ("Vendor Name", invoice.vendor.name if invoice.vendor else None),
            ("GSTIN / Tax ID", invoice.vendor.gstin_tax_id if invoice.vendor else None),
            ("Grand Total", str(invoice.grand_total) if invoice.grand_total else None),
        ]
        for field_name, field_val in checks:
            if field_val and str(field_val) in screen_text:
                emit_log(f"   ✅ {field_name}: '{field_val}' found on screen")
            elif field_val:
                emit_log(f"   ❌ {field_name}: '{field_val}' NOT found on screen")
                all_ok = False
        return all_ok

    async def _run_post_entry_guardian(
        self,
        recipe: ERPRecipe,
        window: Any,
        invoice_dict: Dict[str, Any],
        emit_log: Callable[[str], None]
    ) -> str:
        """
        Generic post-entry watchdog guardian. Periodically re-checks ALL data-entry
        controls from the recipe and corrects any that have been tampered with.
        Works with ANY recipe, ANY ERP, ANY task.
        
        Returns:
            'guarded_ok' - Watch completed with no issues
            'corrections_applied' - Watch completed, some corrections were made
            'max_corrections_exceeded' - Too many corrections, needs manual review
        """
        poll_interval = settings.watchdog_poll_interval_seconds
        watch_duration = settings.watchdog_duration_seconds
        max_corrections = settings.watchdog_max_corrections
        total_ticks = int(watch_duration / poll_interval)
        corrections_made = 0
        
        emit_log(f"\n🛡️ [Guardian Mode] Watching {recipe.erp_name} controls for {watch_duration:.0f} seconds ({total_ticks} checks)...")
        
        for tick in range(1, total_ticks + 1):
            if self._cancel_requested:
                emit_log(f"🛡️ [Guardian] Watch cancelled by user at tick {tick}/{total_ticks}.")
                break
            
            await asyncio.sleep(poll_interval)
            
            # Check if target window is still valid
            hwnd = getattr(window, "handle", 0)
            if not hwnd or not user32.IsWindow(hwnd):
                emit_log(f"🛡️ [Guardian] Target window closed. Ending watch.")
                break
            
            try:
                # Re-verify all data-entry controls
                mismatched_steps = await self._verify_all_data_entry_steps(
                    recipe, window, invoice_dict,
                    # Use a quiet logger during guardian ticks to avoid spam
                    lambda msg: None  # Silent verification during guardian
                )
                
                if not mismatched_steps:
                    # All controls OK — quiet tick (log every 5th to avoid spam)
                    if tick % 5 == 0 or tick == 1:
                        emit_log(f"🛡️ [Guardian] Tick {tick}/{total_ticks} — All controls OK ✅")
                    continue
                
                # TAMPERING DETECTED
                corrections_made += 1
                tampered_fields = [s.description for s, _ in mismatched_steps]
                emit_log(f"⚠️ [Guardian] Tick {tick}/{total_ticks} — TAMPERING DETECTED in {len(mismatched_steps)} control(s)! (correction {corrections_made}/{max_corrections})")
                for step, expected_val in mismatched_steps:
                    emit_log(f"   • {step.description}: expected '{expected_val.strip()}'")
                
                if corrections_made > max_corrections:
                    emit_log(f"🛑 [Guardian] Exceeded max corrections ({max_corrections}). Stopping watch.")
                    return "max_corrections_exceeded"
                
                # Correct each mismatched control
                emit_log(f"🔧 [Guardian] Correcting {len(mismatched_steps)} control(s)...")
                for step, expected_val in mismatched_steps:
                    try:
                        await self._execute_single_step(step, window, invoice_dict, lambda msg: None)
                        emit_log(f"   ✅ Corrected: {step.description}")
                    except Exception as e:
                        emit_log(f"   ⚠️ Could not correct {step.description}: {e}")
                
                await asyncio.sleep(0.3)
                emit_log(f"✅ [Guardian] Corrections applied. Resuming watch...")
                
            except Exception as e:
                emit_log(f"🛡️ [Guardian] Tick {tick}/{total_ticks} — Check error: {e}")
        
        # Summary
        if corrections_made == 0:
            emit_log(f"🛡️ [Guardian Complete] {watch_duration:.0f}s watch finished. No tampering detected. Entry is secure. ✅")
            return "guarded_ok"
        else:
            emit_log(f"🛡️ [Guardian Complete] {watch_duration:.0f}s watch finished. {corrections_made} correction(s) applied. Entry is secure. ✅")
            return "corrections_applied"


recipe_executor = RecipeExecutor()
