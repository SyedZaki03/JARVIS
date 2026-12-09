from fastapi import APIRouter
from typing import Dict, Any, Optional
from app.system.telemetry import telemetry_service

router = APIRouter()


@router.get("/telemetry", response_model=Dict[str, Any])
async def get_system_telemetry():
    """Returns real-time Windows hardware performance telemetry metrics."""
    return telemetry_service.get_telemetry()


@router.get("/active_task", response_model=Dict[str, Any])
async def get_active_task():
    """Returns real-time active task execution steps and status."""
    task = telemetry_service.get_active_task()
    return {
        "success": True,
        "task": task
    }
