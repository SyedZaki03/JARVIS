import os
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from app.developer.process_manager import process_manager
from app.developer.dev_orchestrator import dev_orchestrator
from app.developer.workspace_manager import workspace_manager
from app.security.approvals import OneTimeApprovalStore
from app.security.permissions import permission_manager

router = APIRouter()


class StartServerRequest(BaseModel):
    name: str = Field(..., description="Server name (e.g. 'ACINA Backend')")
    command: str = Field(..., description="Launch command string")
    cwd: Optional[str] = Field(None, description="Working directory")
    port: Optional[int] = Field(None, description="Port expected to listen")
    approval_token: Optional[str] = Field(None, description="One-time approval token returned by the first request")


class StopServerRequest(BaseModel):
    server_identifier: str = Field(..., description="Server name or ID to stop")
    approval_token: Optional[str] = Field(None, description="One-time approval token returned by the first request")


class StartWorkspaceRequest(BaseModel):
    workspace_identifier: str = Field(..., description="Workspace ID or name (e.g. 'ACINA')")
    approval_token: Optional[str] = Field(None, description="One-time approval token returned by the first request")


developer_approval_store = OneTimeApprovalStore()


def _approval_response(action: str, arguments: Dict[str, Any], token: Optional[str], title: str):
    if not token:
        approval_token = developer_approval_store.issue(action, arguments)
        return {
            "success": False,
            "requires_confirmation": True,
            "permission_request": {
                "tool_name": action,
                **arguments,
                "approval_token": approval_token,
            },
            "message": f"Review and approve this action to continue: {title}",
        }
    if not developer_approval_store.consume(token, action, arguments):
        raise HTTPException(status_code=403, detail="Approval token is invalid, expired, already used, or bound to a different action.")
    return None


async def _workspace_start_arguments(identifier: str) -> Dict[str, Any]:
    workspace = await workspace_manager.get_workspace(identifier)
    if workspace:
        return {
            "workspace_identifier": identifier,
            "workspace_id": workspace["id"],
            "name": workspace["name"],
            "path": os.path.abspath(workspace["path"]),
            "backend_command": workspace.get("backend_cmd", "python main.py"),
            "frontend_command": workspace.get("frontend_cmd", "npm run dev"),
        }

    if identifier.strip().upper() == "ACINA":
        default_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "ACINA"))
        return {
            "workspace_identifier": identifier,
            "workspace_id": None,
            "name": "ACINA",
            "path": default_path,
            "backend_command": "python main.py",
            "frontend_command": "npm run dev",
        }
    raise HTTPException(status_code=404, detail=f"Workspace '{identifier}' not found.")


@router.get("/processes", response_model=Dict[str, Any])
async def list_processes(filter: Optional[str] = Query(None)):
    """List running system dev processes and managed dev servers."""
    managed = process_manager.list_running_servers()
    system = process_manager.inspect_processes(filter_name=filter)
    return {
        "success": True,
        "managed_servers": managed,
        "system_processes": system
    }


@router.get("/ports", response_model=Dict[str, Any])
async def inspect_ports(ports: Optional[str] = Query(None)):
    """Inspect status of network ports."""
    port_list = [int(p.strip()) for p in ports.split(",")] if ports else None
    res = process_manager.inspect_ports(ports=port_list)
    return {"success": True, "ports": res}


@router.post("/start", response_model=Dict[str, Any])
async def start_dev_server(req: StartServerRequest):
    """Start a development server background process."""
    if permission_manager.kill_switch_active:
        raise HTTPException(status_code=423, detail="Automation kill switch is active.")
    arguments = {
        "name": req.name,
        "command": req.command,
        "cwd": os.path.abspath(req.cwd or "."),
        "port": req.port,
    }
    approval = _approval_response("developer.start_server", arguments, req.approval_token, f"run {req.command} in {arguments['cwd']}")
    if approval:
        return approval
    if permission_manager.kill_switch_active:
        raise HTTPException(status_code=423, detail="Automation kill switch is active.")
    res = process_manager.start_server(name=req.name, command=req.command, cwd=arguments["cwd"], port=req.port)
    return res


@router.post("/stop", response_model=Dict[str, Any])
async def stop_dev_server(req: StopServerRequest):
    """Stop a running development server."""
    arguments = {"server_identifier": req.server_identifier}
    approval = _approval_response("developer.stop_server", arguments, req.approval_token, f"stop {req.server_identifier}")
    if approval:
        return approval
    res = process_manager.stop_server(identifier=req.server_identifier)
    return res


@router.get("/terminal/{server_identifier}", response_model=Dict[str, Any])
async def get_terminal_logs(server_identifier: str, max_lines: int = Query(50)):
    """Get live terminal output buffer logs for a dev server."""
    res = process_manager.get_server_logs(identifier=server_identifier, max_lines=max_lines)
    return res


@router.post("/workspace/start", response_model=Dict[str, Any])
async def start_workspace_orchestration(req: StartWorkspaceRequest):
    """Trigger multi-step workspace startup workflow."""
    if permission_manager.kill_switch_active:
        raise HTTPException(status_code=423, detail="Automation kill switch is active.")
    arguments = await _workspace_start_arguments(req.workspace_identifier)
    approval = _approval_response(
        "developer.start_workspace",
        arguments,
        req.approval_token,
        f"start {arguments['name']} at {arguments['path']} using backend command '{arguments['backend_command']}' and frontend command '{arguments['frontend_command']}'",
    )
    if approval:
        return approval
    if permission_manager.kill_switch_active:
        raise HTTPException(status_code=423, detail="Automation kill switch is active.")
    res = await dev_orchestrator.execute_start_workspace(req.workspace_identifier)
    return res


@router.get("/errors/inspect", response_model=Dict[str, Any])
async def inspect_latest_error(server: Optional[str] = Query(None)):
    """Inspect failing logs and generate error recovery recommendations."""
    res = await dev_orchestrator.inspect_latest_error(server_identifier=server)
    return res
