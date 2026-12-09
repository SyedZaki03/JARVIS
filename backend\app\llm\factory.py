from app.core.config import settings
from app.core.logger import logger
from app.llm.base import BaseLLMProvider
from app.llm.ollama_provider import OllamaLLMProvider


class LLMProviderFactory:
    """Factory for selecting and instantiating the active LLM provider."""

    @staticmethod
    def get_provider(provider_name: str = None) -> BaseLLMProvider:
        name = (provider_name or settings.LLM_PROVIDER).lower()

        if name == "ollama":
            logger.info(f"Initializing LLM Provider: Ollama ({settings.OLLAMA_BASE_URL})")
            return OllamaLLMProvider()
        else:
            logger.warning(f"Unknown LLM provider '{name}'. Falling back to Ollama.")
            return OllamaLLMProvider()
