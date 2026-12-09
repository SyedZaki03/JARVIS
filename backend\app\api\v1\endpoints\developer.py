from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from app.developer.process_manager import process_manager
from app.developer.dev_orchestrator import dev_orchestrator

router = APIRouter()


class StartServerRequest(BaseModel):
    name: str = Field(..., description="Server name (e.g. 'ACINA Backend')")
    command: str = Field(..., description="Launch command string")
    cwd: Optional[str] = Field(None, description="Working directory")
    port: Optional[int] = Field(None, description="Port expected to listen")


class StopServerRequest(BaseModel):
    server_identifier: str = Field(..., description="Server name or ID to stop")


class StartWorkspaceRequest(BaseModel):
    workspace_identifier: str = Field(..., description="Workspace ID or name (e.g. 'ACINA')")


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
    res = process_manager.start_server(name=req.name, command=req.command, cwd=req.cwd or ".", port=req.port)
    return res


@router.post("/stop", response_model=Dict[str, Any])
async def stop_dev_server(req: StopServerRequest):
    """Stop a running development server."""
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
    res = await dev_orchestrator.execute_start_workspace(req.workspace_identifier)
    return res


@router.get("/errors/inspect", response_model=Dict[str, Any])
async def inspect_latest_error(server: Optional[str] = Query(None)):
    """Inspect failing logs and generate error recovery recommendations."""
    res = await dev_orchestrator.inspect_latest_error(server_identifier=server)
    return res
