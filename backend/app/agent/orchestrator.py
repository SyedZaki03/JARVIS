from typing import List, Dict, Any, Optional, Awaitable, Callable
import secrets
import time
from app.core.config import settings
from app.core.logger import logger
from app.llm.base import BaseLLMProvider, ChatMessage, LLMResponse
from app.llm.factory import LLMProviderFactory
from app.agent.brain import AgentBrain, ToolDecision
from app.agent.planner import AgentPlanner
from app.agent.executor import AgentExecutor
from app.agent.observer import AgentObserver
from app.llm.model_router import LocalModelRouter, model_router

ProgressCallback = Callable[[str, str, Optional[str]], Awaitable[None]]

JARVIS_SYSTEM_PROMPT = """You are JARVIS, a highly intelligent, personal AI assistant built for Windows.

Core Personality & Behavior Guidelines:
- Tone: Calm, professional, concise, intelligent, and helpful.
- Wit: Subtly witty when appropriate, but never at the expense of clarity.
- Proactivity: Proactive and efficient, anticipating user needs without being intrusive or overly talkative.
- Mannerisms: Do NOT constantly call the user "sir". Treat the user with natural, professional respect.
- Format: Deliver clear, direct, well-structured responses. Prefer bullet points or concise paragraphs over verbose prose.
- Tool Integration: When tools execute or provide observations, accurately synthesize findings.
"""


class AgentOrchestrator:
    """Orchestrates conversation context, tool evaluation, ReAct loop,
    and security permission gating.
    """

    def __init__(
        self,
        provider: Optional[BaseLLMProvider] = None,
        local_model_router: Optional[LocalModelRouter] = None,
    ):
        self.provider = provider or LLMProviderFactory.get_provider()
        self.system_prompt = JARVIS_SYSTEM_PROMPT
        self.brain = AgentBrain(provider=self.provider)
        self.planner = AgentPlanner()
        self.executor = AgentExecutor()
        self.observer = AgentObserver(provider=self.provider)
        self.model_router = local_model_router or model_router
        # Approval is process-local, short-lived, single-use, and bound to exact tool args.
        self._pending_approvals: Dict[str, Dict[str, Any]] = {}

    async def chat(
        self,
        user_message: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None,
        user_confirmed: bool = False,
        approval_token: Optional[str] = None,
        on_token: Optional[Callable[[str], Awaitable[None]]] = None,
        on_progress: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        """Processes user input through ReAct agent loop (Brain -> Planner -> Executor -> Observer)."""
        async def report(stage: str, message: str, tool_name: Optional[str] = None) -> None:
            if on_progress:
                await on_progress(stage, message, tool_name)

        if approval_token:
            target_model = model or settings.OLLAMA_MODEL
            pending = self._pending_approvals.pop(approval_token, None)
            if not pending or pending["expires_at"] < time.time():
                return {"success": False, "message": "This approval has expired or was already used. Please issue the request again.", "provider": self.provider.provider_name, "model": target_model}
            tool_name = pending["tool_name"]
            await report("running", f"Running approved action: {tool_name.replace('_', ' ')}.", tool_name)
            result = await self.executor.execute_tool(
                pending["tool_name"], pending["arguments"], user_confirmed=True
            )
            await report("success" if result.success else "error", result.message, tool_name)
            await report("running", "Preparing a summary of the result.")
            final_content = await self.observer.synthesize_answer(
                user_prompt=pending["user_prompt"], tool_name=pending["tool_name"],
                result=result, system_prompt=self.system_prompt, model=pending["model"], on_token=on_token
            )
            return {"success": result.success, "requires_confirmation": False,
                    "message": final_content, "provider": self.provider.provider_name,
                    "model": pending["model"]}
        # A caller supplied boolean is never authorization; approval tokens above are.
        user_confirmed = False
        target_model = model or await self.model_router.select_model(user_message)
        await report("info", f"Selected local model: {target_model}.")
        logger.info("Orchestrator evaluating a prompt (%d characters)", len(user_message))

        # Only invoke tool planning for requests that ask JARVIS to interact with the PC.
        # Natural language answers and generated code go straight to their routed model.
        if self.model_router.requires_tool_decision(user_message):
            await report("running", "Checking which computer action is needed.")
            decision = await self.brain.decide(user_message, self.system_prompt, model=target_model)
        else:
            decision = ToolDecision(needs_tool=False, reasoning="Direct response; no PC action requested")

        # Check for complex multi-step autonomous goals
        goal_lower = user_message.lower()
        if any(kw in goal_lower for kw in ["dev environment", "development environment", "start acina", "prepare environment", "health audit", "system audit"]):
            from app.agent.autonomous_engine import autonomous_engine
            auto_plan = self.planner.create_autonomous_plan(user_message, decision)
            await report("running", f"Plan ready: {len(auto_plan.steps)} steps.")
            res = await autonomous_engine.execute_plan(
                auto_plan,
                user_confirmed=user_confirmed,
                on_progress=on_progress,
            )

            if res.get("requires_confirmation"):
                pending_action = res.get("permission_request") or res.get("paused_step") or {}
                tool_name = pending_action.get("tool_name")
                arguments = pending_action.get("arguments") or pending_action.get("parameters") or {}
                token = None
                if tool_name:
                    await report("waiting", f"Waiting for your approval to run {tool_name.replace('_', ' ')}.", tool_name)
                    token = secrets.token_urlsafe(32)
                    self._pending_approvals[token] = {
                        "tool_name": tool_name, "arguments": dict(arguments),
                        "user_prompt": user_message, "model": target_model,
                        "expires_at": time.time() + 300,
                    }
                return {
                    "success": False,
                    "requires_confirmation": True,
                    "permission_request": {**pending_action, "approval_token": token} if token else pending_action,
                    "message": res["message"],
                    "provider": self.provider.provider_name,
                    "model": target_model
                }

            return {
                "success": res["success"],
                "requires_confirmation": False,
                "message": res["message"],
                "provider": self.provider.provider_name,
                "model": target_model
            }

        # 2. Planner execution strategy
        plan = self.planner.create_plan(user_message, decision)

        # 3. If tool execution is needed
        if plan.needs_tools and plan.steps:
            step = plan.steps[0]
            logger.info("Executing plan step for tool '%s' with argument keys %s", step.tool_name, sorted(step.tool_arguments))
            await report("running", f"Running {step.description.lower()}.", step.tool_name)

            # 4. Executor runs tool & checks security policy
            result = await self.executor.execute_tool(step.tool_name, step.tool_arguments, user_confirmed=user_confirmed)

            # Check if security policy requires UI user confirmation
            if result.data and result.data.get("requires_confirmation"):
                await report("waiting", f"Waiting for your approval to run {step.tool_name.replace('_', ' ')}.", step.tool_name)
                logger.info(f"Security policy requires confirmation for tool '{step.tool_name}'")
                token = secrets.token_urlsafe(32)
                self._pending_approvals[token] = {
                    "tool_name": step.tool_name,
                    "arguments": dict(step.tool_arguments),
                    "user_prompt": user_message,
                    "model": target_model,
                    "expires_at": time.time() + 300,
                }
                # Bound memory even if clients abandon old prompts.
                self._pending_approvals = {
                    key: value for key, value in self._pending_approvals.items()
                    if value["expires_at"] >= time.time()
                }
                return {
                    "success": False,
                    "requires_confirmation": True,
                    "permission_request": {**result.data, "approval_token": token},
                    "message": f"Action '{step.tool_name}' requires your confirmation before proceeding.",
                    "provider": self.provider.provider_name,
                    "model": target_model
                }

            # 5. Observer synthesizes natural language response
            await report("success" if result.success else "error", result.message, step.tool_name)
            await report("running", "Preparing a summary of the result.")
            final_content = await self.observer.synthesize_answer(
                user_prompt=user_message,
                tool_name=step.tool_name,
                result=result,
                system_prompt=self.system_prompt,
                model=target_model,
                on_token=on_token,
            )

            return {
                "success": result.success,
                "requires_confirmation": False,
                "message": final_content,
                "provider": self.provider.provider_name,
                "model": target_model
            }

        # Direct conversation response without tools
        messages: List[ChatMessage] = [
            ChatMessage(role="system", content=self.system_prompt)
        ]
        if chat_history:
            for item in chat_history:
                role = item.get("role", "user")
                content = item.get("content", "")
                if content and role in ("user", "assistant"):
                    messages.append(ChatMessage(role=role, content=content))

        messages.append(ChatMessage(role="user", content=user_message))
        await report("running", "Generating a response with the local model.")
        if on_token:
            content_chunks = []
            async for chunk in self.provider.stream_chat(messages=messages, model=target_model):
                content_chunks.append(chunk)
                await on_token(chunk)
            content = "".join(content_chunks).strip()
        else:
            response = await self.provider.chat(messages=messages, model=target_model)
            content = response.content

        return {
            "success": True,
            "requires_confirmation": False,
            "message": content,
            "provider": self.provider.provider_name,
            "model": target_model
        }


orchestrator = AgentOrchestrator()
