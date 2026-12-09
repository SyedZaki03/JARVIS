import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from app.api.v1.endpoints.developer import (
    StartServerRequest,
    StartWorkspaceRequest,
    start_dev_server,
    start_workspace_orchestration,
)
from app.security.permissions import permission_manager


class DeveloperApiApprovalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        permission_manager.set_kill_switch(False)

    async def asyncTearDown(self):
        permission_manager.set_kill_switch(False)

    async def test_direct_server_start_requires_exact_one_time_approval(self):
        request = StartServerRequest(name="Demo", command="npm run dev", cwd="C:\\Projects\\Demo", port=5173)
        with patch(
            "app.api.v1.endpoints.developer.process_manager.start_server",
            return_value={"success": True, "message": "started"},
        ) as start:
            pending = await start_dev_server(request)
            self.assertTrue(pending["requires_confirmation"])
            start.assert_not_called()

            token = pending["permission_request"]["approval_token"]
            approved = await start_dev_server(request.model_copy(update={"approval_token": token}))
            self.assertTrue(approved["success"])
            start.assert_called_once()

            with self.assertRaises(HTTPException) as error:
                await start_dev_server(request.model_copy(update={"approval_token": token}))
            self.assertEqual(error.exception.status_code, 403)
            start.assert_called_once()

    async def test_workspace_start_requires_approval_and_shows_commands(self):
        workspace = {
            "id": "ws-demo",
            "name": "Demo",
            "path": "C:\\Projects\\Demo",
            "backend_cmd": "python server.py",
            "frontend_cmd": "npm run dev",
        }
        with patch(
            "app.api.v1.endpoints.developer.workspace_manager.get_workspace",
            new=AsyncMock(return_value=workspace),
        ), patch(
            "app.api.v1.endpoints.developer.dev_orchestrator.execute_start_workspace",
            new=AsyncMock(return_value={"success": True, "message": "started", "steps": []}),
        ) as start:
            pending = await start_workspace_orchestration(StartWorkspaceRequest(workspace_identifier="Demo"))
            self.assertTrue(pending["requires_confirmation"])
            self.assertEqual(pending["permission_request"]["backend_command"], "python server.py")
            start.assert_not_awaited()

            token = pending["permission_request"]["approval_token"]
            result = await start_workspace_orchestration(
                StartWorkspaceRequest(workspace_identifier="Demo", approval_token=token)
            )
            self.assertTrue(result["success"])
            start.assert_awaited_once_with("Demo")

    async def test_kill_switch_blocks_direct_server_start(self):
        permission_manager.set_kill_switch(True)
        with patch("app.api.v1.endpoints.developer.process_manager.start_server") as start:
            with self.assertRaises(HTTPException) as error:
                await start_dev_server(StartServerRequest(name="Demo", command="python server.py"))
        self.assertEqual(error.exception.status_code, 423)
        start.assert_not_called()


if __name__ == "__main__":
    unittest.main()
