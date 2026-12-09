import os
import subprocess
from typing import Type, Any, Optional, List
import psutil
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel
from app.tools.base import BaseTool, ToolResult


# Common Windows executable name aliases
APP_NAME_MAP = {
    "vscode": "code.cmd",
    "vs code": "code.cmd",
    "code": "code.cmd",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "notepad": "notepad.exe",
    "spotify": "spotify.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "terminal": "wt.exe",
    "cmd": "cmd.exe",
    "powershell": "powershell.exe",
}

APP_PROCESS_NAMES = {
    "vscode": {"code.exe"}, "vs code": {"code.exe"}, "code": {"code.exe"},
    "chrome": {"chrome.exe"}, "google chrome": {"chrome.exe"},
    "calculator": {"calculatorapp.exe", "calculator.exe", "calc.exe"},
    "calc": {"calculatorapp.exe", "calculator.exe", "calc.exe"},
    "notepad": {"notepad.exe"}, "spotify": {"spotify.exe"},
    "explorer": {"explorer.exe"}, "file explorer": {"explorer.exe"},
    "terminal": {"windowsterminal.exe", "wt.exe"},
}


def _process_names_for(app_name: str) -> set[str]:
    normalized = app_name.strip().lower()
    mapped = APP_PROCESS_NAMES.get(normalized)
    if mapped:
        return mapped
    executable = os.path.basename(APP_NAME_MAP.get(normalized, app_name)).lower()
    return {executable}


# --- Tool 1: open_application ---
class OpenApplicationArgs(BaseModel):
    app_name: str = Field(..., description="Name or executable of the application to launch (e.g. 'VS Code', 'Chrome', 'Calculator', 'Notepad', 'Spotify')")


class OpenApplicationTool(BaseTool):
    """Tool to launch applications on Windows."""

    @property
    def name(self) -> str:
        return "open_application"

    @property
    def description(self) -> str:
        return "Launch an application on Windows (e.g. VS Code, Chrome, Calculator, Notepad, Spotify)."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return OpenApplicationArgs

    async def execute(self, app_name: str, **kwargs: Any) -> ToolResult:
        normalized = app_name.strip().lower()
        target_exe = APP_NAME_MAP.get(normalized, app_name)

        try:
            # Use the Windows shell association when available; never pass app names
            # through cmd.exe where metacharacters could become executable commands.
            startfile = getattr(os, "startfile", None)
            if startfile:
                startfile(target_exe)
                return ToolResult(
                    success=True, message=f"Application '{app_name}' opened via Windows shell.",
                    data={"app_name": app_name, "executable": target_exe}
                )
            proc = subprocess.Popen([target_exe], shell=False)
            return ToolResult(
                success=True,
                message=f"Application '{app_name}' launched successfully (PID: {proc.pid}).",
                data={"app_name": app_name, "pid": proc.pid, "executable": target_exe}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to open application '{app_name}': {str(e)}",
                error=str(e)
            )


# --- Tool 2: close_application ---
class CloseApplicationArgs(BaseModel):
    app_name: str = Field(..., description="Name of the application or process to close (e.g. 'Spotify', 'Chrome', 'Notepad')")


class CloseApplicationTool(BaseTool):
    """Tool to close matching application processes on Windows using psutil."""

    @property
    def name(self) -> str:
        return "close_application"

    @property
    def description(self) -> str:
        return "Terminate running process matching an application name."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CloseApplicationArgs

    async def execute(self, app_name: str, **kwargs: Any) -> ToolResult:
        target = app_name.strip().lower()
        if "explorer.exe" in _process_names_for(target):
            return ToolResult(
                success=False,
                message="Closing Windows Explorer is disabled because it can stop the desktop shell.",
                error="Protected system process"
            )
        target_names = _process_names_for(target)

        closed_count = 0
        closed_pids: List[int] = []

        try:
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    pname = proc.info['name'].lower() if proc.info['name'] else ""
                    if pname in target_names:
                        proc.terminate()
                        closed_count += 1
                        closed_pids.append(proc.info['pid'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            if closed_count > 0:
                return ToolResult(
                    success=True,
                    message=f"Closed {closed_count} instances of application '{app_name}'. PIDs terminated: {closed_pids}",
                    data={"app_name": app_name, "closed_count": closed_count, "terminated_pids": closed_pids}
                )
            else:
                return ToolResult(
                    success=False,
                    message=f"No running process matching application '{app_name}' was found.",
                    error="Process not running"
                )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to close application '{app_name}': {str(e)}",
                error=str(e)
            )


# --- Tool 3: is_application_running ---
class IsApplicationRunningArgs(BaseModel):
    app_name: str = Field(..., description="Name or process identifier of the application (e.g. 'VS Code', 'Chrome', 'Spotify')")


class IsApplicationRunningTool(BaseTool):
    """Tool to check whether an application is currently running."""

    @property
    def name(self) -> str:
        return "is_application_running"

    @property
    def description(self) -> str:
        return "Check active process table to verify whether a specific application is currently running."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return IsApplicationRunningArgs

    async def execute(self, app_name: str, **kwargs: Any) -> ToolResult:
        target = app_name.strip().lower()
        target_names = _process_names_for(target)

        matching_procs: List[dict] = []

        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
                try:
                    pname = proc.info['name'].lower() if proc.info['name'] else ""
                    if pname in target_names:
                        mem_mb = round(proc.info['memory_info'].rss / (1024 * 1024), 1) if proc.info['memory_info'] else 0
                        matching_procs.append({
                            "pid": proc.info['pid'],
                            "name": proc.info['name'],
                            "memory_mb": mem_mb
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            is_running = len(matching_procs) > 0
            if is_running:
                status_str = f"Application '{app_name}' IS currently running ({len(matching_procs)} process instances active)."
            else:
                status_str = f"Application '{app_name}' is NOT currently running."

            return ToolResult(
                success=True,
                message=status_str,
                data={
                    "app_name": app_name,
                    "is_running": is_running,
                    "active_instances_count": len(matching_procs),
                    "processes": matching_procs[:10]
                }
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to query application status: {str(e)}",
                error=str(e)
            )
