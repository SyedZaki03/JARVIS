import json
from typing import Optional, Awaitable, Callable
from app.core.logger import logger
from app.llm.base import BaseLLMProvider, ChatMessage
from app.llm.factory import LLMProviderFactory
from app.tools.base import ToolResult


class AgentObserver:
    """Observes tool execution outputs and synthesizes natural, structured final answers."""

    def __init__(self, provider: Optional[BaseLLMProvider] = None):
        self.provider = provider or LLMProviderFactory.get_provider()

    async def synthesize_answer(
        self,
        user_prompt: str,
        tool_name: str,
        result: ToolResult,
        system_prompt: str,
        model: Optional[str] = None,
        on_token: Optional[Callable[[str], Awaitable[None]]] = None,
    ) -> str:
        """Translates tool output into clear natural language response matching JARVIS personality."""
        if not result.success:
            return f"I attempted to use the `{tool_name}` tool, but encountered an error: {result.message}"

        data_str = json.dumps(result.data, indent=2) if result.data else result.message

        synthesis_prompt = (
            f"User Prompt: \"{user_prompt}\"\n\n"
            f"Tool Executed: `{tool_name}`\n"
            f"Tool Output Data:\n```json\n{data_str}\n```\n\n"
            f"Instruction: Based strictly on the tool output data above, answer the user's prompt clearly, "
            f"concisely, and accurately. Maintain JARVIS's intelligent, calm, and professional personality."
        )

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=synthesis_prompt)
        ]

        try:
            if on_token:
                chunks = []
                async for chunk in self.provider.stream_chat(messages=messages, model=model):
                    chunks.append(chunk)
                    await on_token(chunk)
                return "".join(chunks).strip()
            res = await self.provider.chat(messages=messages, model=model)
            return res.content
        except Exception as e:
            logger.error(f"Failed to synthesize observation: {str(e)}")
            return f"Tool `{tool_name}` executed successfully. Result: {result.message}"
