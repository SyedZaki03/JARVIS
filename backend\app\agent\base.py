from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, Optional
from app.agent.state import AgentState
from app.llm.base import BaseLLMProvider
from app.tools.registry import ToolRegistry


class BaseAgent(ABC):
    """Abstract Base Class for the JARVIS Agent Orchestrator.
    
    Coordinates planning, tool selection, security authorization,
    execution observation, re-planning, and final response generation.
    """

    def __init__(
        self,
        llm_provider: BaseLLMProvider,
        tool_registry: ToolRegistry
    ):
        self.llm_provider = llm_provider
        self.tool_registry = tool_registry

    @abstractmethod
    async def process_user_request(
        self,
        user_input: str,
        session_id: str,
        user_confirmed_action: Optional[Dict[str, Any]] = None
    ) -> AgentState:
        """Processes a user prompt through the complete ReAct planning & execution loop."""
        pass

    @abstractmethod
    async def stream_agent_execution(
        self,
        user_input: str,
        session_id: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Streams real-time step events (planning, tool execution, permission prompts) to the UI."""
        pass
