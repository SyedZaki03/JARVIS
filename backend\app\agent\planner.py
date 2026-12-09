import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.agent.brain import ToolDecision
from app.agent.state import AutonomousPlan, AutonomousStep, AutonomousStepStatus


class PlanStep(BaseModel):
    step_number: int
    description: str
    tool_name: str
    tool_arguments: dict


class ExecutionPlan(BaseModel):
    user_goal: str
    needs_tools: bool
    steps: List[PlanStep] = []


class AgentPlanner:
    """Planner creating structured multi-step execution plans with built-in verification rules."""

    def create_plan(self, user_goal: str, decision: ToolDecision) -> ExecutionPlan:
        """Single-step or basic plan generator for standard chat orchestrator compatibility."""
        if not decision.needs_tool or not decision.tool_name:
            return ExecutionPlan(user_goal=user_goal, needs_tools=False, steps=[])

        step = PlanStep(
            step_number=1,
            description=f"Execute tool '{decision.tool_name}'",
            tool_name=decision.tool_name,
            tool_arguments=decision.tool_arguments
        )

        return ExecutionPlan(
            user_goal=user_goal,
            needs_tools=True,
            steps=[step]
        )

    def create_autonomous_plan(self, user_goal: str, decision: Optional[ToolDecision] = None) -> AutonomousPlan:
        """Generates a structured multi-step autonomous plan for complex goals."""
        plan_id = f"plan-{uuid.uuid4().hex[:6]}"
        now = datetime.now(timezone.utc).isoformat()
        goal_lower = user_goal.lower()

        steps: List[AutonomousStep] = []

        # Complex Goal 1: Dev environment / workspace startup (e.g. "Prepare my development environment", "Start ACINA")
        if any(kw in goal_lower for kw in ["dev environment", "development environment", "start acina", "prepare environment", "workspace"]):
            ws_name = "ACINA" if "acina" in goal_lower else "JARVIS"

            steps.append(AutonomousStep(
                step_id=f"step-1",
                step_number=1,
                description=f"Locate and verify workspace files for '{ws_name}'",
                tool_name="list_directory",
                parameters={},
                verification_type="file",
                verification_target="backend"
            ))

            steps.append(AutonomousStep(
                step_id=f"step-2",
                step_number=2,
                description=f"Inspect package dependencies and requirements",
                tool_name="inspect_requirements_txt",
                parameters={},
                verification_type="file",
                verification_target="requirements.txt"
            ))

            steps.append(AutonomousStep(
                step_id=f"step-3",
                step_number=3,
                description=f"Start {ws_name} Backend server",
                tool_name="start_dev_server",
                parameters={"server_name": f"{ws_name} Backend", "command": "python main.py", "port": 8000},
                verification_type="port",
                verification_target=8000
            ))

            steps.append(AutonomousStep(
                step_id=f"step-4",
                step_number=4,
                description=f"Verify backend health and listening port 8000",
                tool_name="inspect_ports",
                parameters={"ports": [8000]},
                verification_type="port",
                verification_target=8000
            ))

            steps.append(AutonomousStep(
                step_id=f"step-5",
                step_number=5,
                description=f"Start {ws_name} Frontend server",
                tool_name="start_dev_server",
                parameters={"server_name": f"{ws_name} Frontend", "command": "npm run dev", "cwd": "frontend", "port": 5173},
                verification_type="process",
                verification_target="node"
            ))

            steps.append(AutonomousStep(
                step_id=f"step-6",
                step_number=6,
                description=f"Verify frontend status and active dev processes",
                tool_name="inspect_processes",
                parameters={"filter_name": "node"},
                verification_type="process",
                verification_target="node"
            ))

        # Complex Goal 2: System & Security Audit
        elif any(kw in goal_lower for kw in ["health audit", "system audit", "verify core"]):
            steps.append(AutonomousStep(
                step_id="step-1",
                step_number=1,
                description="Sample Windows hardware telemetry (CPU, RAM, Disk)",
                tool_name="get_system_information",
                parameters={}
            ))
            steps.append(AutonomousStep(
                step_id="step-2",
                step_number=2,
                description="Inspect active ports and process connections",
                tool_name="inspect_ports",
                parameters={"ports": [8000, 3000, 11434, 27017]},
                verification_type="port",
                verification_target=8000
            ))
            steps.append(AutonomousStep(
                step_id="step-3",
                step_number=3,
                description="Query persistent memory for workspace facts",
                tool_name="query_memory",
                parameters={}
            ))

        # Fallback Single-Tool Goal
        elif decision and decision.needs_tool and decision.tool_name:
            v_type = None
            v_target = None
            if decision.tool_name == "open_application":
                v_type = "process"
                v_target = decision.tool_arguments.get("app_name")
            elif decision.tool_name in ("create_file", "edit_source_file"):
                v_type = "file"
                v_target = decision.tool_arguments.get("file_path")
            elif decision.tool_name == "start_dev_server":
                v_type = "port"
                v_target = decision.tool_arguments.get("port", 8000)

            steps.append(AutonomousStep(
                step_id="step-1",
                step_number=1,
                description=f"Execute tool '{decision.tool_name}'",
                tool_name=decision.tool_name,
                parameters=decision.tool_arguments,
                verification_type=v_type,
                verification_target=v_target
            ))

        return AutonomousPlan(
            plan_id=plan_id,
            user_goal=user_goal,
            steps=steps,
            created_at=now,
            updated_at=now
        )
