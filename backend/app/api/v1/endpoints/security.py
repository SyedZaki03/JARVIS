from typing import Optional, Dict, Any, List
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.core.logger import logger
from app.security.permissions import permission_manager
from app.security.audit_logger import audit_logger, AuditRecord
from app.developer.process_manager import process_manager
from app.agent.autonomous_engine import autonomous_engine

router = APIRouter()


class KillSwitchRequest(BaseModel):
    active: bool = Field(..., description="True to enable automation kill switch, False to disable")


@router.post("/emergency-stop")
async def emergency_stop():
    """Emergency control endpoint to immediately halt active tasks and stop running development servers safely."""
    logger.warning("CRITICAL: Emergency Stop requested by user.")
    # Prevent the active plan from dispatching any subsequent tool calls while
    # managed child processes are being terminated.
    permission_manager.set_kill_switch(True)
    
    # 1. Stop active agent autonomous execution plan
    autonomous_engine.active_plan = None

    # 2. Stop all running dev servers managed by ProcessManager
    running_devs = process_manager.list_running_servers()
    stopped_processes = []
    for proc_info in running_devs:
        s_id = proc_info.get("server_id") or proc_info.get("name")
        if s_id:
            res = process_manager.stop_server(s_id)
            stopped_processes.append({"name": s_id, "stopped": res.get("success", False)})

    # 3. Log audit entry
    await audit_logger.log_event(
        selected_tool="EMERGENCY_STOP",
        parameters={"stopped_processes": stopped_processes},
        permission="DANGEROUS",
        approval="USER_APPROVED",
        result="SUCCESS",
        details="Emergency stop executed manually. All active background tasks and servers terminated."
    )

    return {
        "status": "STOPPED",
        "message": "EMERGENCY STOP EXECUTED SAFELY: All active tasks and dev servers halted.",
        "stopped_processes": stopped_processes
    }


@router.post("/kill-switch")
async def set_kill_switch(request: KillSwitchRequest):
    """Sets or toggles the Automation Kill Switch."""
    active_state = permission_manager.set_kill_switch(request.active)
    
    await audit_logger.log_event(
        selected_tool="KILL_SWITCH_TOGGLE",
        parameters={"active": active_state},
        permission="DANGEROUS",
        approval="USER_APPROVED",
        result="SUCCESS",
        details=f"Automation Kill Switch set to {active_state}"
    )

    return {
        "kill_switch_active": active_state,
        "message": f"Automation Kill Switch is now {'ACTIVATED' if active_state else 'DEACTIVATED'}."
    }


@router.get("/kill-switch")
async def get_kill_switch():
    """Gets current status of Automation Kill Switch."""
    return {
        "kill_switch_active": permission_manager.kill_switch_active
    }


@router.get("/audit-logs", response_model=List[AuditRecord])
async def get_audit_logs(limit: int = 50, tool: Optional[str] = None):
    """Retrieves security audit execution logs."""
    return audit_logger.get_history(limit=limit, tool_filter=tool)
