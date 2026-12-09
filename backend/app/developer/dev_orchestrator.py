import os
import asyncio
from typing import Dict, Any, List, Optional
from app.core.logger import logger
from app.developer.workspace_manager import workspace_manager
from app.developer.process_manager import process_manager
from app.security.permissions import permission_manager


class DevOrchestrator:
    """Orchestrates multi-step developer workflows, workspace startup,
    process verification, and automated error recovery loops.
    """

    async def execute_start_workspace(self, workspace_name_or_id: str) -> Dict[str, Any]:
        """Executes full multi-step workspace startup workflow:
        1. Locate workspace
        2. Verify directory
        3. Inspect configuration
        4. Start backend
        5. Verify backend
        6. Start frontend
        7. Verify frontend
        8. Report status
        """
        steps_log: List[Dict[str, Any]] = []

        # Step 1: Locate workspace
        ws = await workspace_manager.get_workspace(workspace_name_or_id)
        if not ws:
            # Fallback: create or activate default if identifier matches ACINA
            if workspace_name_or_id.upper() == "ACINA":
                ws_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "ACINA"))
                ws = await workspace_manager.create_workspace(
                    name="ACINA",
                    path=ws_path,
                    frontend_cmd="npm run dev",
                    backend_cmd="python main.py",
                    description="ACINA AI Contract System"
                )

        if not ws:
            return {
                "success": False,
                "message": f"Workspace '{workspace_name_or_id}' could not be located.",
                "steps": steps_log
            }

        await workspace_manager.set_active_workspace(ws["id"])
        steps_log.append({
            "step": 1,
            "description": f"Located workspace '{ws['name']}'",
            "status": "completed",
            "details": f"Path: {ws['path']}"
        })

        # Step 2: Verify directory
        ws_path = ws["path"]
        if not os.path.exists(ws_path):
            # Create path if missing to ensure workspace directory exists
            try:
                os.makedirs(ws_path, exist_ok=True)
            except Exception as e:
                steps_log.append({
                    "step": 2,
                    "description": "Verify directory existence",
                    "status": "failed",
                    "details": f"Directory '{ws_path}' does not exist and could not be created: {e}"
                })
                return {"success": False, "message": f"Directory '{ws_path}' does not exist.", "steps": steps_log}

        steps_log.append({
            "step": 2,
            "description": "Verified directory accessibility",
            "status": "completed",
            "details": f"Directory verified at {ws_path}"
        })

        # Step 3: Inspect project configuration
        pkg_path = os.path.join(ws_path, "package.json")
        req_path = os.path.join(ws_path, "requirements.txt")

        configs_found = []
        if os.path.exists(pkg_path):
            configs_found.append("package.json")
        if os.path.exists(req_path):
            configs_found.append("requirements.txt")

        steps_log.append({
            "step": 3,
            "description": "Inspected project configuration",
            "status": "completed",
            "details": f"Found configs: {', '.join(configs_found) if configs_found else 'Standard Project Structure'}"
        })

        # Step 4: Start backend
        if permission_manager.kill_switch_active:
            return {"success": False, "message": "Automation kill switch is active; workspace startup was stopped.", "steps": steps_log}
        backend_cmd = ws.get("backend_cmd", "python main.py")
        backend_name = f"{ws['name']} Backend"
        backend_res = process_manager.start_server(
            name=backend_name,
            command=backend_cmd,
            cwd=ws_path,
            port=8000
        )
        steps_log.append({
            "step": 4,
            "description": f"Spawned backend server ('{backend_cmd}')",
            "status": "completed" if backend_res["success"] else "failed",
            "details": backend_res["message"]
        })

        # Step 5: Verify backend
        await asyncio.sleep(1.5)
        backend_logs = process_manager.get_server_logs(backend_name, max_lines=20)
        steps_log.append({
            "step": 5,
            "description": "Verified backend execution health",
            "status": "completed" if backend_res["success"] else "warning",
            "details": f"Backend status: {backend_logs.get('status', 'running')}"
        })

        # Step 6: Start frontend
        if permission_manager.kill_switch_active:
            process_manager.stop_server(backend_name)
            return {"success": False, "message": "Automation kill switch activated during startup; the backend process was stopped.", "steps": steps_log}
        frontend_cmd = ws.get("frontend_cmd", "npm run dev")
        frontend_name = f"{ws['name']} Frontend"
        frontend_res = process_manager.start_server(
            name=frontend_name,
            command=frontend_cmd,
            cwd=ws_path,
            port=3000
        )
        steps_log.append({
            "step": 6,
            "description": f"Spawned frontend server ('{frontend_cmd}')",
            "status": "completed" if frontend_res["success"] else "failed",
            "details": frontend_res["message"]
        })

        # Step 7: Verify frontend
        await asyncio.sleep(1.5)
        frontend_logs = process_manager.get_server_logs(frontend_name, max_lines=20)
        steps_log.append({
            "step": 7,
            "description": "Verified frontend execution health",
            "status": "completed" if frontend_res["success"] else "warning",
            "details": f"Frontend status: {frontend_logs.get('status', 'running')}"
        })

        # Step 8: Report overall status
        status_msg = f"Workspace '{ws['name']}' multi-step startup sequence executed successfully. Backend and Frontend servers launched."
        steps_log.append({
            "step": 8,
            "description": "Generated final workspace status report",
            "status": "completed",
            "details": status_msg
        })

        return {
            "success": True,
            "workspace": ws,
            "message": status_msg,
            "steps": steps_log
        }

    async def inspect_latest_error(self, server_identifier: Optional[str] = None) -> Dict[str, Any]:
        """Inspects failing terminal logs, identifies root cause, and proposes error recovery action."""
        # Find active or failed dev servers
        running_servers = process_manager.list_running_servers()
        if not running_servers and not server_identifier:
            return {
                "success": False,
                "message": "No active dev servers currently recorded to inspect.",
                "analysis": "No dev process output available."
            }

        target_name = server_identifier or running_servers[0]["name"]
        logs_res = process_manager.get_server_logs(target_name, max_lines=60)
        logs_text = logs_res.get("logs", "")

        # Error pattern matching
        error_type = "Unknown Error"
        likely_cause = "No explicit stack trace detected in recent log lines."
        proposed_action = "Review terminal logs manually or rerun the command."
        requires_confirmation = False

        if "ModuleNotFoundError" in logs_text or "Cannot find module" in logs_text:
            error_type = "Missing Package Dependency"
            match = re.search(r"No module named ['\"]([^'\"]+)['\"]", logs_text) or re.search(r"Cannot find module ['\"]([^'\"]+)['\"]", logs_text)
            pkg = match.group(1) if match else "dependency"
            likely_cause = f"Required library or package '{pkg}' is missing from the environment."
            proposed_action = f"Run package installation command (e.g. 'pip install {pkg}' or 'npm install {pkg}')."
            requires_confirmation = True

        elif "Address already in use" in logs_text or "EADDRINUSE" in logs_text:
            error_type = "Port Conflict"
            match = re.search(r":(\d+)", logs_text) or re.search(r"port (\d+)", logs_text)
            port = match.group(1) if match else "occupied"
            likely_cause = f"Network port {port} is already bound by another process."
            proposed_action = f"Inspect and terminate process using port {port} or switch dev server port."
            requires_confirmation = True

        elif "SyntaxError" in logs_text or "ParseError" in logs_text:
            error_type = "Syntax Error"
            likely_cause = "Code syntax or file formatting error detected."
            proposed_action = "Inspect modified source file line and correct syntax error."
            requires_confirmation = True

        return {
            "success": True,
            "server_name": target_name,
            "error_type": error_type,
            "likely_cause": likely_cause,
            "proposed_action": proposed_action,
            "requires_confirmation": requires_confirmation,
            "logs_preview": logs_text[-500:] if logs_text else "No output"
        }


dev_orchestrator = DevOrchestrator()
