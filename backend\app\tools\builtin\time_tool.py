from datetime import datetime
from typing import Type, Any
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel
from app.tools.base import BaseTool, ToolResult


class GetCurrentTimeArgs(BaseModel):
    format: str = Field(
        default="%Y-%m-%d %H:%M:%S",
        description="Optional datetime strftime format pattern"
    )


class GetCurrentTimeTool(BaseTool):
    """Tool to retrieve current system date, time, timezone, and weekday."""

    @property
    def name(self) -> str:
        return "get_current_time"

    @property
    def description(self) -> str:
        return "Get the current real-time system date, clock time, timezone, and weekday."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return GetCurrentTimeArgs

    async def execute(self, format: str = "%Y-%m-%d %H:%M:%S", **kwargs: Any) -> ToolResult:
        now = datetime.now()
        formatted_time = now.strftime(format)
        iso_str = now.isoformat()
        weekday_str = now.strftime("%A")

        data = {
            "formatted_time": formatted_time,
            "iso_timestamp": iso_str,
            "weekday": weekday_str,
            "year": now.year,
            "month": now.month,
            "day": now.day,
            "hour": now.hour,
            "minute": now.minute,
            "second": now.second
        }

        return ToolResult(
            success=True,
            message=f"Current time is {formatted_time} ({weekday_str})",
            data=data
        )
