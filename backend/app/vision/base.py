from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel


class ScreenshotAnalysis(BaseModel):
    """Result of screen visual capture & context analysis."""
    image_base64: str
    active_window_title: Optional[str] = None
    description: Optional[str] = None
    detected_elements: Dict[str, Any] = {}


class BaseVisionEngine(ABC):
    """Abstract Base Class for Screen Vision and Analysis engine."""

    @abstractmethod
    async def capture_screen(self, monitor_index: int = 0) -> bytes:
        """Captures active screen snapshot returning raw PNG image bytes."""
        pass

    @abstractmethod
    async def analyze_screen_context(self, prompt: Optional[str] = None) -> ScreenshotAnalysis:
        """Captures screen and generates visual context summary for LLM planning."""
        pass
