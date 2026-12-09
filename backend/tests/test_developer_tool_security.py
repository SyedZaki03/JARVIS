import asyncio
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from app.security.permissions import PermissionLevel
from app.tools.builtin.dev_tools import (
    InspectGitDiffTool,
    RunLintersTool,
    RunTestsTool,
    StartDevServerTool,
    StopDevServerTool,
)


class DeveloperToolSecurityTests(unittest.TestCase):
    def test_custom_executable_commands_require_confirmation(self):
        for tool in (RunTestsTool(), RunLintersTool(), StartDevServerTool(), StopDevServerTool()):
            with self.subTest(tool=tool.name):
                self.assertEqual(tool.permission_level, PermissionLevel.CONFIRM_REQUIRED)

    def test_git_diff_path_is_passed_as_data_without_a_shell(self):
        async def run():
            with tempfile.TemporaryDirectory() as workspace:
                with patch(
                    "app.tools.builtin.dev_tools.workspace_manager.get_active_workspace",
                    new=AsyncMock(return_value={"path": workspace}),
                ), patch("app.tools.builtin.dev_tools.subprocess.run") as run_process:
                    run_process.return_value.returncode = 0
                    run_process.return_value.stdout = ""
                    result = await InspectGitDiffTool().execute(file_path="file.txt & echo injected")

            self.assertTrue(result.success)
            self.assertEqual(run_process.call_args.args[0], ["git", "diff", "--", "file.txt & echo injected"])
            self.assertIs(run_process.call_args.kwargs["shell"], False)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
