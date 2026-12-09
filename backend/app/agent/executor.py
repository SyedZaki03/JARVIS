from typing import Dict, Any
from app.core.logger import logger
from app.tools.base import ToolResult
from app.tools.registry import ToolRegistry, default_tool_registry


class AgentExecutor:
    """Dispatches tool calls to the central Tool Registry."""

    def __init__(self, registry: ToolRegistry = None):
        self.registry = registry or default_tool_registry

    async def execute_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        user_confirmed: bool = False
    ) -> ToolResult:
        logger.info("AgentExecutor dispatching tool '%s' with argument keys %s", tool_name, sorted(arguments))
        result = await self.registry.execute(tool_name, arguments, user_confirmed)
        return result
