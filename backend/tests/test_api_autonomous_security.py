import unittest
from unittest.mock import AsyncMock, patch

from app.api.v1.endpoints.agent import AutonomousGoalRequest, execute_autonomous_goal
from app.api.v1.endpoints.security import emergency_stop
from app.security.permissions import permission_manager


class AutonomousApiSecurityTests(unittest.IsolatedAsyncioTestCase):
    async def test_request_boolean_cannot_preapprove_autonomous_actions(self):
        request = AutonomousGoalRequest.model_validate({"goal": "run an action", "user_confirmed": True})
        self.assertNotIn("user_confirmed", request.model_dump())

        with patch("app.agent.orchestrator.orchestrator.chat", new=AsyncMock(return_value={"success": True})) as chat:
            await execute_autonomous_goal(request)

        chat.assert_awaited_once_with(user_message="run an action")

    async def test_emergency_stop_activates_automation_kill_switch(self):
        from unittest.mock import patch

        permission_manager.set_kill_switch(False)
        with patch("app.api.v1.endpoints.security.process_manager.list_running_servers", return_value=[]), patch(
            "app.api.v1.endpoints.security.audit_logger.log_event", new=AsyncMock()
        ):
            await emergency_stop()

        self.assertTrue(permission_manager.kill_switch_active)
        permission_manager.set_kill_switch(False)


if __name__ == "__main__":
    unittest.main()
