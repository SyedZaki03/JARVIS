import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app.security.permissions import PermissionLevel, PermissionManager
from app.tools.builtin.terminal_tool import RunTerminalCommandTool
from app.tools.registry import ToolRegistry


class TerminalCommandSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tool = RunTerminalCommandTool()

    def test_exact_allowlisted_command_is_safe(self):
        self.assertEqual(self.tool.classify_command("  NPM --VERSION  "), PermissionLevel.SAFE)

    def test_allowlisted_prefix_with_chained_command_requires_confirmation(self):
        command = "npm --version && echo injected"
        self.assertEqual(self.tool.classify_command(command), PermissionLevel.CONFIRM_REQUIRED)

    def test_allowlisted_prefix_with_extra_arguments_requires_confirmation(self):
        self.assertEqual(self.tool.classify_command("git status --short"), PermissionLevel.CONFIRM_REQUIRED)

    def test_dangerous_chained_command_is_blocked(self):
        command = "git status & del /f important.txt"
        self.assertEqual(self.tool.classify_command(command), PermissionLevel.DANGEROUS)

    def test_chained_command_never_reaches_shell_without_approval(self):
        self.tool.execute = AsyncMock()
        registry = ToolRegistry(permission_manager=PermissionManager(allow_dangerous=False))
        registry.register(self.tool)

        class NoopAuditLogger:
            async def log_event(self, **_kwargs):
                return None

        with patch("app.tools.registry.audit_logger", NoopAuditLogger()):
            result = asyncio.run(registry.execute(
                self.tool.name,
                {"command": "npm --version && echo injected"},
                user_confirmed=False,
            ))

        self.assertFalse(result.success)
        self.assertTrue(result.data["requires_confirmation"])
        self.tool.execute.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
