from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from app.developer.workspace_manager import workspace_manager

router = APIRouter()


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(..., description="Workspace name (e.g. 'ACINA')")
    path: str = Field(..., description="Absolute directory path on host system")
    frontend_cmd: str = Field("npm run dev", description="Command to launch frontend dev server")
    backend_cmd: str = Field("python main.py", description="Command to launch backend dev server")
    test_cmd: str = Field("npm test", description="Automated test command")
    lint_cmd: str = Field("npm run lint", description="Linter verification command")
    description: str = Field("", description="Workspace description")


class UpdateWorkspaceRequest(BaseModel):
    name: Optional[str] = None
    path: Optional[str] = None
    frontend_cmd: Optional[str] = None
    backend_cmd: Optional[str] = None
    test_cmd: Optional[str] = None
    lint_cmd: Optional[str] = None
    description: Optional[str] = None


@router.get("", response_model=Dict[str, Any])
async def list_workspaces():
    """List all configured workspaces."""
    workspaces = await workspace_manager.list_workspaces()
    active = await workspace_manager.get_active_workspace()
    return {
        "success": True,
        "count": len(workspaces),
        "active_workspace": active,
        "workspaces": workspaces
    }


@router.get("/{identifier}", response_model=Dict[str, Any])
async def get_workspace(identifier: str):
    """Get workspace configuration by ID or Name."""
    ws = await workspace_manager.get_workspace(identifier)
    if not ws:
        raise HTTPException(status_code=404, detail=f"Workspace '{identifier}' not found.")
    return {"success": True, "workspace": ws}


@router.post("", response_model=Dict[str, Any])
async def create_workspace(req: CreateWorkspaceRequest):
    """Create a new workspace configuration."""
    ws = await workspace_manager.create_workspace(
        name=req.name,
        path=req.path,
        frontend_cmd=req.frontend_cmd,
        backend_cmd=req.backend_cmd,
        test_cmd=req.test_cmd,
        lint_cmd=req.lint_cmd,
        description=req.description
    )
    return {"success": True, "message": f"Workspace '{req.name}' created.", "workspace": ws}


@router.put("/{identifier}", response_model=Dict[str, Any])
async def update_workspace(identifier: str, req: UpdateWorkspaceRequest):
    """Update an existing workspace configuration."""
    update_data = req.dict(exclude_unset=True)
    ws = await workspace_manager.update_workspace(identifier, update_data)
    if not ws:
        raise HTTPException(status_code=404, detail=f"Workspace '{identifier}' not found.")
    return {"success": True, "message": f"Workspace '{identifier}' updated.", "workspace": ws}


@router.delete("/{identifier}", response_model=Dict[str, Any])
async def delete_workspace(identifier: str):
    """Delete workspace configuration."""
    success = await workspace_manager.delete_workspace(identifier)
    if not success:
        raise HTTPException(status_code=404, detail=f"Workspace '{identifier}' not found.")
    return {"success": True, "message": f"Workspace '{identifier}' deleted."}


@router.post("/{identifier}/select", response_model=Dict[str, Any])
async def select_active_workspace(identifier: str):
    """Set the active workspace."""
    ws = await workspace_manager.set_active_workspace(identifier)
    if not ws:
        raise HTTPException(status_code=404, detail=f"Workspace '{identifier}' not found.")
    return {"success": True, "message": f"Active workspace set to '{ws['name']}'.", "workspace": ws}
