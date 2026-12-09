import asyncio
import unittest

from app.agent.orchestrator import AgentOrchestrator
from app.llm.ollama_provider import OllamaLLMProvider
from app.security.permissions import ActionContext, PermissionLevel, PermissionManager
from app.tools.base import ToolResult


class PermissionManagerTests(unittest.TestCase):
    def test_safe_action_is_authorized(self):
        manager = PermissionManager(allow_dangerous=False)
        decision = manager.evaluate(ActionContext(
            tool_name="read_file",
            permission_level=PermissionLevel.SAFE,
            description="Read a file",
        ))
        self.assertTrue(decision.authorized)
        self.assertFalse(decision.requires_user_confirmation)

    def test_dangerous_action_is_blocked_by_default(self):
        manager = PermissionManager(allow_dangerous=False)
        decision = manager.evaluate(ActionContext(
            tool_name="delete_file",
            permission_level=PermissionLevel.DANGEROUS,
            description="Delete a file",
        ))
        self.assertFalse(decision.authorized)
        self.assertFalse(decision.requires_user_confirmation)

    def test_kill_switch_blocks_safe_action(self):
        manager = PermissionManager(allow_dangerous=True)
        manager.set_kill_switch(True)
        decision = manager.evaluate(ActionContext(
            tool_name="read_file",
            permission_level=PermissionLevel.SAFE,
            description="Read a file",
        ))
        self.assertFalse(decision.authorized)


class _Executor:
    def __init__(self):
        self.calls = []

    async def execute_tool(self, tool_name, arguments, user_confirmed=False):
        self.calls.append((tool_name, arguments, user_confirmed))
        return ToolResult(success=True, message="Completed")


class _Observer:
    async def synthesize_answer(self, **_kwargs):
        return "Action completed."


class ApprovalTokenTests(unittest.IsolatedAsyncioTestCase):
    async def test_token_is_single_use_and_bound_to_pending_action(self):
        agent = AgentOrchestrator(provider=OllamaLLMProvider())
        executor = _Executor()
        agent.executor = executor
        agent.observer = _Observer()
        agent._pending_approvals["valid-token"] = {
            "tool_name": "open_application",
            "arguments": {"app_name": "notepad"},
            "user_prompt": "Open Notepad",
            "model": "llama3.2",
            "expires_at": 4102444800,
        }

        result = await agent.chat("Open Notepad", approval_token="valid-token")
        self.assertTrue(result["success"])
        self.assertEqual(executor.calls, [(
            "open_application", {"app_name": "notepad"}, True
        )])

        replay = await agent.chat("Open Notepad", approval_token="valid-token")
        self.assertFalse(replay["success"])
        self.assertEqual(len(executor.calls), 1)

    async def test_unknown_token_does_not_execute(self):
        agent = AgentOrchestrator(provider=OllamaLLMProvider())
        executor = _Executor()
        agent.executor = executor
        result = await agent.chat("Open Notepad", approval_token="unknown")
        self.assertFalse(result["success"])
        self.assertEqual(executor.calls, [])


if __name__ == "__main__":
    unittest.main()
