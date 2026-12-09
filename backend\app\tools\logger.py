from datetime import datetime
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from app.core.logger import logger


class ToolExecutionRecord(BaseModel):
    """Log record for a single tool execution."""
    timestamp: str
    tool_name: str
    arguments: Dict[str, Any]
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ToolExecutionLogger:
    """Logs and maintains history of tool executions without leaking sensitive credentials."""

    def __init__(self):
        self._history: List[ToolExecutionRecord] = []

    def _sanitize_args(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Removes or masks sensitive keyword parameters (passwords, tokens, keys)."""
        sanitized = {}
        for k, v in args.items():
            if any(secret_kw in k.lower() for secret_kw in ("password", "secret", "token", "api_key", "auth")):
                sanitized[k] = "********"
            else:
                sanitized[k] = v
        return sanitized

    def log_execution(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        success: bool,
        message: str = "",
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ) -> ToolExecutionRecord:
        record = ToolExecutionRecord(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            tool_name=tool_name,
            arguments=self._sanitize_args(arguments),
            success=success,
            message=message,
            data=data,
            error=error
        )
        self._history.append(record)

        log_level_func = logger.info if success else logger.error
        log_level_func(
            f"Tool Execution Record [{record.timestamp}] "
            f"Tool: '{tool_name}' | Success: {success} | Message: '{message}'"
        )
        return record

    def get_history(self, limit: int = 20) -> List[ToolExecutionRecord]:
        return self._history[-limit:]


tool_logger = ToolExecutionLogger()
