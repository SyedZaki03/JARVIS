from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class MemoryEntry(BaseModel):
    """Single stored memory item."""
    id: Optional[str] = None
    session_id: str
    key: str
    value: Any
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: Optional[str] = None


class BaseMemoryManager(ABC):
    """Abstract Base Class for JARVIS short-term and long-term memory operations."""

    @abstractmethod
    async def add_working_memory(self, session_id: str, message: Dict[str, Any]) -> None:
        """Appends a message into ephemeral short-term session context."""
        pass

    @abstractmethod
    async def get_working_memory(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieves active conversation history for a session."""
        pass

    @abstractmethod
    async def store_long_term_fact(self, key: str, value: Any, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Stores a persistent user or environment fact into long-term database memory."""
        pass

    @abstractmethod
    async def query_long_term_memory(self, query: str, limit: int = 5) -> List[MemoryEntry]:
        """Queries long-term persistent memory store."""
        pass
