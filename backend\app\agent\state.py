from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    IDLE = "IDLE"
    PLANNING = "PLANNING"
    AWAITING_PERMISSION = "AWAITING_PERMISSION"
    EXECUTING_TOOL = "EXECUTING_TOOL"
    OBSERVING = "OBSERVING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class AutonomousStepStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    WAITING_CONFIRMATION = "WAITING_CONFIRMATION"


class AutonomousStep(BaseModel):
    """Structured step representation for multi-step autonomous execution engine."""
    step_id: str
    step_number: int
    description: str
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    status: AutonomousStepStatus = AutonomousStepStatus.PENDING
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 2
    verification_type: Optional[str] = None  # e.g., 'port', 'process', 'file', 'http'
    verification_target: Optional[Any] = None


class AutonomousPlan(BaseModel):
    """Complete goal-directed multi-step autonomous plan."""
    plan_id: str
    user_goal: str
    status: AgentStatus = AgentStatus.PLANNING
    steps: List[AutonomousStep] = Field(default_factory=list)
    current_step_index: int = 0
    created_at: str
    updated_at: str


class ExecutionStep(BaseModel):
    """Single step in an agent plan execution cycle."""
    step_number: int
    tool_name: str
    arguments: Dict[str, Any]
    status: str = "PENDING"
    observation: Optional[str] = None
    error: Optional[str] = None


class AgentState(BaseModel):
    """Maintains state for a running agent request session."""
    session_id: str
    user_query: str
    status: AgentStatus = AgentStatus.IDLE
    plan_steps: List[ExecutionStep] = Field(default_factory=list)
    current_step_index: int = 0
    history_messages: List[Dict[str, Any]] = Field(default_factory=list)
    pending_permission_request: Optional[Dict[str, Any]] = None
    final_response: Optional[str] = None
