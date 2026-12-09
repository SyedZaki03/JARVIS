from typing import Optional, Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from app.core.logger import logger

router = APIRouter()


class UserPromptRequest(BaseModel):
    user_input: str = Field(..., description="User command or prompt for JARVIS")
    session_id: str = Field(default="default_session", description="Conversation session ID")


class AutonomousGoalRequest(BaseModel):
    goal: str = Field(..., description="Multi-step goal or prompt for JARVIS")


class PermissionConfirmationRequest(BaseModel):
    session_id: str
    tool_name: str
    approved: bool
    arguments: Dict[str, Any] = Field(default_factory=dict)


@router.post("/autonomous")
async def execute_autonomous_goal(request: AutonomousGoalRequest):
    """Executes a multi-step autonomous goal through Goal->Plan->Execute->Observe->Verify->Complete loop."""
    from app.agent.orchestrator import orchestrator
    # Approval is granted only through short-lived, action-bound tokens returned
    # by the chat flow. A request boolean must never authorize automation.
    res = await orchestrator.chat(user_message=request.goal)
    return res


@router.post("/prompt")
async def process_prompt(request: UserPromptRequest):
    """Processes user text prompt via JARVIS agent orchestrator."""
    logger.info("Received prompt (%d characters)", len(request.user_input))
    return {
        "session_id": request.session_id,
        "status": "PROCESSING",
        "message": "Prompt submitted to JARVIS Agent orchestrator.",
        "user_input": request.user_input
    }


@router.post("/confirm")
async def confirm_permission(request: PermissionConfirmationRequest):
    """Submits user approval/denial for a CONFIRM_REQUIRED or DANGEROUS action."""
    action_str = "APPROVED" if request.approved else "DENIED"
    logger.info(f"User {action_str} tool execution '{request.tool_name}' for session {request.session_id}")
    return {
        "session_id": request.session_id,
        "tool_name": request.tool_name,
        "approved": request.approved,
        "status": "CONFIRMATION_RECEIVED"
    }


@router.websocket("/ws/{session_id}")
async def agent_websocket(websocket: WebSocket, session_id: str):
    """Real-time WebSocket endpoint streaming agent thoughts, plans, and confirmation prompts."""
    await websocket.accept()
    logger.info(f"WebSocket connected for session: {session_id}")
    try:
        await websocket.send_json({
            "event": "CONNECTED",
            "session_id": session_id,
            "message": "Connected to JARVIS Agent real-time stream."
        })
        while True:
            data = await websocket.receive_json()
            logger.info("Received WebSocket event for session %s", session_id)
            # Echo state update structure
            await websocket.send_json({
                "event": "ACK",
                "session_id": session_id,
                "received": data
            })
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session: {session_id}")
