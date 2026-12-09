from typing import List, Dict, Any, Optional, AsyncGenerator
import httpx
from app.core.config import settings
from app.core.logger import logger
from app.llm.base import BaseLLMProvider, ChatMessage, LLMResponse


class OllamaLLMProvider(BaseLLMProvider):
    """Local Ollama LLM provider implementation.
    
    Operates without paid API keys, interfacing directly with local Ollama server.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None
    ):
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.default_model = default_model or settings.OLLAMA_MODEL

    @property
    def provider_name(self) -> str:
        return "ollama"

    async def chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
        **kwargs: Any
    ) -> LLMResponse:
        model = kwargs.get("model", self.default_model)
        url = f"{self.base_url}/api/chat"

        payload: Dict[str, Any] = {
            "model": model,
            "messages": [msg.model_dump(exclude_none=True) for msg in messages],
            "options": {"temperature": temperature},
            "stream": False,
        }
        if tools:
            payload["tools"] = tools

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(url, json=payload)

                if response.status_code == 404:
                    raise RuntimeError(
                        f"Model '{model}' is not available in Ollama. "
                        f"Please run 'ollama pull {model}' in your terminal."
                    )

                response.raise_for_status()
                data = response.json()

            message_data = data.get("message", {})
            content = message_data.get("content", "").strip()

            if not content:
                content = "No content received from model response."

            return LLMResponse(
                content=content,
                model=model,
                finish_reason=data.get("done_reason", "stop"),
                tool_calls=message_data.get("tool_calls"),
                usage={"total_duration": data.get("total_duration", 0)}
            )
        except httpx.ConnectError as ce:
            logger.error("Ollama connection error (%s)", type(ce).__name__)
            raise RuntimeError("Ollama is not running. Please start Ollama and try again.") from ce
        except httpx.TimeoutException as te:
            logger.error("Ollama request timed out after 90 seconds")
            raise RuntimeError(f"Ollama request timed out while generating response with model '{model}'.") from te
        except Exception as e:
            if isinstance(e, RuntimeError):
                raise e
            logger.error("Unhandled Ollama communication error (%s)", type(e).__name__)
            raise RuntimeError(f"Ollama provider error ({type(e).__name__}).") from e

    async def stream_chat(
        self,
        messages: List[ChatMessage],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.7,
        **kwargs: Any
    ) -> AsyncGenerator[str, None]:
        model = kwargs.get("model", self.default_model)
        url = f"{self.base_url}/api/chat"

        payload = {
            "model": model,
            "messages": [msg.model_dump(exclude_none=True) for msg in messages],
            "options": {"temperature": temperature},
            "stream": True,
        }
        if tools:
            payload["tools"] = tools

        try:
            async with httpx.AsyncClient(timeout=90.0) as client:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code == 404:
                        raise RuntimeError(f"Model '{model}' is not available in Ollama.")
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if line:
                            import json
                            data = json.loads(line)
                            content = data.get("message", {}).get("content", "")
                            if content:
                                yield content
        except httpx.ConnectError as ce:
            raise RuntimeError("Ollama is not running. Please start Ollama and try again.") from ce
        except Exception as e:
            raise RuntimeError(f"Ollama streaming error: {str(e)}") from e
