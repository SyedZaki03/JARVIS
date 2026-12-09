from abc import ABC, abstractmethod
from typing import Dict, Any, Type, Optional
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel, ActionContext


class ToolResult(BaseModel):
    """Standardized result schema returned by all JARVIS tools."""
    success: bool
    message: str = ""
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class BaseTool(ABC):
    """Abstract Base Class for all tools available to the JARVIS Agent.
    
    Every tool must define its name, description, permission level, schema model,
    and async execution method.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique string identifier of the tool."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Human and LLM readable description of tool capabilities."""
        pass

    @property
    @abstractmethod
    def permission_level(self) -> PermissionLevel:
        """Security permission level required to execute this tool."""
        pass

    @property
    @abstractmethod
    def args_schema(self) -> Type[BaseModel]:
        """Pydantic model class defining parameters expected by this tool."""
        pass

    def get_action_context(self, arguments: Dict[str, Any]) -> ActionContext:
        """Creates an ActionContext for security evaluation."""
        return ActionContext(
            tool_name=self.name,
            permission_level=self.permission_level,
            description=self.description,
            arguments=arguments
        )

    def to_ollama_tool_schema(self) -> Dict[str, Any]:
        """Converts tool definition to OpenAI/Ollama function call schema format."""
        schema = self.args_schema.model_json_schema()
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": schema,
            }
        }

    @abstractmethod
    async def execute(self, **kwargs: Any) -> ToolResult:
        """Executes tool logic asynchronously given validated keyword arguments."""
        pass
