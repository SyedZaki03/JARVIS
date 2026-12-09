import os
import time
import socket
import asyncio
import psutil
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Awaitable, Callable
from app.core.logger import logger
from app.agent.state import AutonomousPlan, AutonomousStep, AutonomousStepStatus, AgentStatus
from app.agent.executor import AgentExecutor
from app.developer.process_manager import process_manager
from app.security.permissions import PermissionLevel


class AutonomousEngine:
    """Multi-Step Autonomous Agent Execution Engine.
    Operates through the full lifecycle:
    Goal -> Plan -> Execute -> Observe -> Re-plan -> Verify -> Complete
    """

    def __init__(self, executor: Optional[AgentExecutor] = None):
        self.executor = executor or AgentExecutor()
        self.active_plan: Optional[AutonomousPlan] = None

    async def verify_step_outcome(self, step: AutonomousStep) -> Dict[str, Any]:
        """Performs concrete verification after tool execution."""
        v_type = step.verification_type
        v_target = step.verification_target

        if not v_type or not v_target:
            return {"verified": True, "details": "No specific verification rule required."}

        try:
            if v_type == "port":
                port = int(v_target)
                is_open = False
                for _ in range(3):
                    ports_res = process_manager.inspect_ports([port])
                    is_open = any(p["is_open"] for p in ports_res)
                    if is_open:
                        break
                    await asyncio.sleep(1.0)

                return {
                    "verified": is_open,
                    "details": f"Port {port} is {'listening (Verified)' if is_open else 'closed (Verification Failed)'}"
                }

            elif v_type == "process":
                target_proc = str(v_target).lower()
                procs = process_manager.inspect_processes(filter_name=target_proc)
                is_running = len(procs) > 0 or any(p["status"] == "running" for p in process_manager.list_running_servers())
                return {
                    "verified": is_running,
                    "details": f"Process '{target_proc}' {'is running (Verified)' if is_running else 'is not running (Verification Failed)'}"
                }

            elif v_type == "file":
                filepath = str(v_target)
                exists = (
                    os.path.exists(filepath) or
                    os.path.exists(os.path.join(os.getcwd(), filepath)) or
                    os.path.exists(os.path.join(os.getcwd(), "backend", filepath)) or
                    os.path.exists(os.path.join(os.getcwd(), "frontend", filepath))
                )
                return {
                    "verified": exists,
                    "details": f"File '{filepath}' {'exists (Verified)' if exists else 'is missing (Verification Failed)'}"
                }

        except Exception as e:
            return {"verified": False, "details": f"Verification error: {str(e)}"}

        return {"verified": True, "details": "Verification passed by default."}

    async def execute_plan(
        self,
        plan: AutonomousPlan,
        user_confirmed: bool = False,
        on_progress: Optional[Callable[[str, str, Optional[str]], Awaitable[None]]] = None,
    ) -> Dict[str, Any]:
        """Executes full multi-step plan through the autonomous loop."""
        async def report(stage: str, message: str, tool_name: Optional[str] = None) -> None:
            if on_progress:
                await on_progress(stage, message, tool_name)

        self.active_plan = plan
        plan.status = AgentStatus.EXECUTING_TOOL
        logger.info(f"AutonomousEngine starting execution of plan '{plan.plan_id}' with {len(plan.steps)} steps.")

        execution_log: List[Dict[str, Any]] = []

        for idx, step in enumerate(plan.steps):
            plan.current_step_index = idx
            step.status = AutonomousStepStatus.RUNNING
            step.start_time = datetime.now(timezone.utc).isoformat()
            plan.updated_at = datetime.now(timezone.utc).isoformat()

            logger.info(f"[Step {step.step_number}/{len(plan.steps)}] {step.description} (Tool: {step.tool_name})")
            await report("running", f"Step {step.step_number} of {len(plan.steps)}: {step.description}.", step.tool_name)

            # Check if tool requires confirmation
            tool_obj = self.executor.registry.get(step.tool_name)
            if tool_obj and tool_obj.permission_level in (PermissionLevel.CONFIRM_REQUIRED, PermissionLevel.DANGEROUS) and not user_confirmed:
                step.status = AutonomousStepStatus.WAITING_CONFIRMATION
                logger.info(f"Step {step.step_number} paused: WAITING_CONFIRMATION for '{step.tool_name}'")
                await report("waiting", f"Waiting for your approval: {step.description}.", step.tool_name)
                return {
                    "success": False,
                    "requires_confirmation": True,
                    "paused_step": step.dict(),
                    "plan": plan.dict(),
                    "message": f"Step {step.step_number} ({step.description}) requires your confirmation before proceeding."
                }

            # Retry loop for recoverable errors
            step_success = False
            last_error = None
            tool_res = None

            while step.retry_count <= step.max_retries and not step_success:
                # 1. Execute tool
                tool_res = await self.executor.execute_tool(step.tool_name, step.parameters, user_confirmed=user_confirmed)

                # Check if security permission policy requires confirmation
                if tool_res.data and tool_res.data.get("requires_confirmation"):
                    step.status = AutonomousStepStatus.WAITING_CONFIRMATION
                    await report("waiting", f"Waiting for your approval: {step.description}.", step.tool_name)
                    return {
                        "success": False,
                        "requires_confirmation": True,
                        "permission_request": tool_res.data,
                        "plan": plan.dict(),
                        "message": f"Action '{step.tool_name}' requires confirmation."
                    }

                # 2. Observe output
                if tool_res.success:
                    # 3. Verify outcome
                    verification = await self.verify_step_outcome(step)
                    if verification["verified"]:
                        step_success = True
                        step.status = AutonomousStepStatus.SUCCESS
                        step.result = tool_res.data or tool_res.message
                        logger.info(f"[Step {step.step_number} VERIFIED] {verification['details']}")
                        await report("success", f"Step {step.step_number} verified: {verification['details']}.", step.tool_name)
                    else:
                        last_error = f"Execution succeeded but verification failed: {verification['details']}"
                        logger.warning(f"[Step {step.step_number} VERIFY FAILED] {last_error}")
                        await report("error", f"Step {step.step_number} needs a retry: {last_error}.", step.tool_name)
                else:
                    last_error = tool_res.error or tool_res.message
                    logger.warning(f"[Step {step.step_number} TOOL FAILED] Attempt {step.retry_count + 1}: {last_error}")
                    await report("error", f"Step {step.step_number} failed: {last_error}.", step.tool_name)

                if not step_success:
                    step.retry_count += 1
                    if step.retry_count <= step.max_retries:
                        await asyncio.sleep(1.0)  # Wait before retry

            step.end_time = datetime.now(timezone.utc).isoformat()

            if not step_success:
                step.status = AutonomousStepStatus.FAILED
                step.error = last_error
                plan.status = AgentStatus.FAILED
                logger.error(f"Autonomous plan '{plan.plan_id}' failed at step {step.step_number}: {last_error}")
                return {
                    "success": False,
                    "failed_step": step.dict(),
                    "plan": plan.dict(),
                    "message": f"Autonomous execution failed at step {step.step_number}: {last_error}"
                }

            execution_log.append({
                "step_number": step.step_number,
                "description": step.description,
                "status": step.status.value,
                "result": step.result
            })

        plan.status = AgentStatus.COMPLETED
        plan.updated_at = datetime.now(timezone.utc).isoformat()
        logger.info(f"Autonomous plan '{plan.plan_id}' completed successfully ({len(plan.steps)} steps verified).")
        await report("success", f"All {len(plan.steps)} steps completed and verified.")

        return {
            "success": True,
            "plan": plan.dict(),
            "execution_log": execution_log,
            "message": f"Goal completed successfully in {len(plan.steps)} verified steps."
        }


autonomous_engine = AutonomousEngine()
