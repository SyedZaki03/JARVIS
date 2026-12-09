from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, AsyncGenerator
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Standardized representation of a conversation message."""
    role: str = Field(description="Message role: user, assistant, system, or tool")
    content: str = Field(default="", description="Text content of the message")
    name: Optional[str] = Field(default=None, description="Optional name identifier for tool calls")
    images: Optional[List[str]] = Field(default=None, description="Base64 encoded image strings for vision models")
    tool_calls: Optional[List[Dict[str, Any]]] = Field(default=None, description="Optional tool call specs")


class LLMResponse(BaseModel):
    """Standardized response from an LLM provider."""
    content: str
    model: str
    finish_reason: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    usage: Optional[Dict[str, int]] = None


class BaseLLMProvider(ABC):
    """Abstract Base Class for all LLM providers (Ollama, local transformers, etc.).
    
    Ensures that the agent core remains independent of specific AI service implementations.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Returns the identifier name of the provider."""
        pass

    @abstractmethod
    async def chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
        **kwargs: Any
    ) -> LLMResponse:
        """Generates a completion response for a given list of chat messages."""
        pass

    @abstractmethod
    async def stream_chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
        **kwargs: Any
    ) -> AsyncGenerator[str, None]:
        """Streams text chunks for a given list of chat messages."""
        pass
