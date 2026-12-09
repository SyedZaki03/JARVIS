import re
import time
from typing import Optional, Set

import httpx

from app.core.config import settings
from app.core.logger import logger


class LocalModelRouter:
    """Selects an installed local model from the user's request intent."""

    CODING_HINTS = re.compile(
        r"\b(code|coding|program|programming|developer|debug|debugging|refactor|"
        r"function|class|script|repository|repo|compile|syntax|typescript|javascript|"
        r"python|java|c\+\+|rust|html|css|sql|api|backend|frontend|bug|stack trace)\b"
    )
    COMPUTER_ACTION_HINTS = re.compile(
        r"\b(open|launch|close|start|stop|restart|shutdown|run|execute|create|make|"
        r"delete|remove|copy|move|rename|edit|save|list|search|find|read|remember|forget|"
        r"remind|reminder|timer|screenshot|screen|browser|website|application|app|"
        r"webpage|page|url|folder|directory|file|workspace|project|task|note|system|"
        r"cpu|ram|disk|time|date)\b"
    )
    GENERAL_HINTS = re.compile(
        r"\b(explain|summari[sz]e|write|draft|rewrite|translate|brainstorm|compare|"
        r"describe|define|recommend|review|analy[sz]e|tell me|what is|who is|why|"
        r"how does|how do|help me understand)\b"
    )

    def __init__(self, cache_seconds: float = 30.0):
        self.cache_seconds = cache_seconds
        self._available_models: Optional[Set[str]] = None
        self._checked_at = 0.0

    @staticmethod
    def _model_is_available(candidate: str, available: Set[str]) -> bool:
        candidate = candidate.strip()
        return candidate in available or f"{candidate}:latest" in available

    async def _installed_models(self) -> Optional[Set[str]]:
        now = time.monotonic()
        if self._available_models is not None and now - self._checked_at < self.cache_seconds:
            return self._available_models

        try:
            async with httpx.AsyncClient(timeout=2.5) as client:
                response = await client.get(f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
                response.raise_for_status()
                models = {
                    item.get("name", "")
                    for item in response.json().get("models", [])
                    if item.get("name")
                }
            self._available_models = models
            self._checked_at = now
            return models
        except Exception as exc:
            logger.warning(f"Could not inspect local Ollama models; using configured default: {exc}")
            return None

    @classmethod
    def category_for(cls, prompt: str) -> str:
        text = prompt.lower()
        if cls.CODING_HINTS.search(text):
            return "coding"
        if cls.COMPUTER_ACTION_HINTS.search(text):
            return "default"
        if cls.GENERAL_HINTS.search(text):
            return "general"
        # Ordinary conversation is the general response path.
        return "general"

    @classmethod
    def requires_tool_decision(cls, prompt: str) -> bool:
        """Avoid the full tool-schema call for ordinary answers and code generation."""
        return bool(cls.COMPUTER_ACTION_HINTS.search(prompt.lower()))

    async def select_model(self, prompt: str) -> str:
        category = self.category_for(prompt)
        configured = {
            "coding": settings.OLLAMA_CODING_MODEL,
            "general": settings.OLLAMA_GENERAL_MODEL,
            "default": settings.OLLAMA_MODEL,
        }
        candidate = configured[category]
        available = await self._installed_models()

        if available is not None and not self._model_is_available(candidate, available):
            fallback = settings.OLLAMA_MODEL
            logger.warning(
                f"Local {category} model '{candidate}' is not installed; "
                f"falling back to '{fallback}'."
            )
            candidate = fallback

        logger.info(f"Automatic local model routing selected '{candidate}' for {category} request.")
        return candidate


model_router = LocalModelRouter()
