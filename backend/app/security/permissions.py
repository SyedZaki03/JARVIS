from enum import Enum
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.logger import logger


class PermissionLevel(str, Enum):
    """Permission classification for system actions and tool executions.
    
    SAFE: Read-only operations, status queries, harmless computations.
    CONFIRM_REQUIRED: Operations that modify files, run apps, browse web, or change state.
    DANGEROUS: System shutdown, mass file deletion, elevated admin commands.
    """
    SAFE = "SAFE"
    CONFIRM_REQUIRED = "CONFIRM_REQUIRED"
    DANGEROUS = "DANGEROUS"


class ActionContext(BaseModel):
    """Context describing a tool action requesting authorization."""
    tool_name: str
    permission_level: PermissionLevel
    description: str
    arguments: Dict[str, Any] = Field(default_factory=dict)


class PermissionDecision(BaseModel):
    """Result of permission check evaluation."""
    authorized: bool
    requires_user_confirmation: bool
    reason: str
    permission_level: PermissionLevel


class PermissionManager:
    """Evaluates security permission policies prior to tool execution."""

    def __init__(self, allow_dangerous: Optional[bool] = None):
        # Dangerous actions must remain blocked unless explicitly enabled in config.
        self.allow_dangerous = (
            settings.ALLOW_DANGEROUS_ACTIONS if allow_dangerous is None else allow_dangerous
        )
        self._kill_switch_active: bool = False

    @property
    def kill_switch_active(self) -> bool:
        return self._kill_switch_active

    def set_kill_switch(self, active: bool) -> bool:
        """Sets the automation kill switch state. When active, all automated executions are halted."""
        self._kill_switch_active = active
        status = "ACTIVATED" if active else "DEACTIVATED"
        logger.warning(f"Automation Kill Switch has been {status}.")
        return self._kill_switch_active

    def evaluate(self, context: ActionContext) -> PermissionDecision:
        """Evaluates whether an action can execute automatically, requires confirmation, or is blocked."""
        logger.info(f"Evaluating permission for tool '{context.tool_name}' [{context.permission_level.value}]")

        # 1. Kill Switch Check - Instant hard block
        if self._kill_switch_active:
            return PermissionDecision(
                authorized=False,
                requires_user_confirmation=False,
                reason=f"AUTOMATION KILL SWITCH ACTIVE: Action '{context.tool_name}' blocked immediately.",
                permission_level=context.permission_level
            )

        # 2. SAFE Actions - Auto execution permitted
        if context.permission_level == PermissionLevel.SAFE:
            return PermissionDecision(
                authorized=True,
                requires_user_confirmation=False,
                reason="Safe operation auto-authorized.",
                permission_level=PermissionLevel.SAFE
            )

        # 3. CONFIRM_REQUIRED Actions - User confirmation mandatory
        if context.permission_level == PermissionLevel.CONFIRM_REQUIRED:
            return PermissionDecision(
                authorized=False,
                requires_user_confirmation=True,
                reason=f"Action '{context.description}' requires user confirmation before execution.",
                permission_level=PermissionLevel.CONFIRM_REQUIRED
            )

        # 4. DANGEROUS Actions - High risk, confirmation mandatory + additional safeguards
        if context.permission_level == PermissionLevel.DANGEROUS:
            if not self.allow_dangerous:
                return PermissionDecision(
                    authorized=False,
                    requires_user_confirmation=False,
                    reason=f"Dangerous action '{context.tool_name}' is blocked by system safety policy.",
                    permission_level=PermissionLevel.DANGEROUS
                )
            return PermissionDecision(
                authorized=False,
                requires_user_confirmation=True,
                reason=f"HIGH RISK WARNING: Dangerous action '{context.description}' requires explicit user confirmation.",
                permission_level=PermissionLevel.DANGEROUS
            )

        return PermissionDecision(
            authorized=False,
            requires_user_confirmation=True,
            reason="Unknown permission level. Confirmation required by default.",
            permission_level=PermissionLevel.CONFIRM_REQUIRED
        )


permission_manager = PermissionManager()

