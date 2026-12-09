import subprocess
from typing import Type, Any, Optional, Dict
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel, ActionContext
from app.tools.base import BaseTool, ToolResult

# Only these complete command strings are allowed to execute without confirmation.
# Do not broaden this to prefixes: execution uses cmd.exe on Windows, so a suffix
# may contain another command or a shell control operator.
SAFE_COMMANDS = (
    "npm --version", "npm -v",
    "node --version", "node -v",
    "python --version", "python -V",
    "git status", "git log", "git diff", "git branch",
    "dir", "pwd", "ls", "echo",
    "tasklist", "whoami", "hostname", "ver", "systeminfo",
    "netstat", "ipconfig"
)

CONFIRM_REQUIRED_KEYWORDS = (
    "npm install", "npm i ", "yarn add", "pip install",
    "git checkout", "git pull", "git push", "git merge",
    "mkdir", "touch", "copy", "move"
)

DANGEROUS_KEYWORDS = (
    "rmdir", "del /", "del /f", "rm -rf", "format", "diskpart",
    "reg delete", "reg add", "shutdown", "restart", "stop-computer",
    "remove-item -recurse", "userdel", "net user"
)


class RunTerminalCommandArgs(BaseModel):
    command: str = Field(..., description="Terminal shell command string to execute (e.g. 'npm --version', 'git status', 'tasklist')")


class RunTerminalCommandTool(BaseTool):
    """Tool to execute controlled terminal shell commands."""

    @property
    def name(self) -> str:
        return "run_terminal_command"

    @property
    def description(self) -> str:
        return "Execute a terminal shell command on Windows (e.g. 'npm --version', 'git status', 'python --version', 'dir')."

    @property
    def permission_level(self) -> PermissionLevel:
        # Dynamic default classification; actual evaluation happens per command in get_action_context
        return PermissionLevel.CONFIRM_REQUIRED

    def classify_command(self, command: str) -> PermissionLevel:
        """Classifies command string into SAFE, CONFIRM_REQUIRED, or DANGEROUS."""
        cmd_strip = command.strip().lower()

        # Check dangerous first
        if any(kw in cmd_strip for kw in DANGEROUS_KEYWORDS):
            return PermissionLevel.DANGEROUS

        # The complete string must match. Arguments, chaining, redirection, and
        # suffixes all fall through to CONFIRM_REQUIRED.
        if cmd_strip in SAFE_COMMANDS:
            return PermissionLevel.SAFE

        # Check confirmation required
        if any(kw in cmd_strip for kw in CONFIRM_REQUIRED_KEYWORDS):
            return PermissionLevel.CONFIRM_REQUIRED

        # Default fallback
        return PermissionLevel.CONFIRM_REQUIRED

    def get_action_context(self, arguments: Dict[str, Any]) -> ActionContext:
        cmd = arguments.get("command", "")
        level = self.classify_command(cmd)
        return ActionContext(
            tool_name=self.name,
            permission_level=level,
            description=f"Execute terminal command: '{cmd}'",
            arguments=arguments
        )

    @property
    def args_schema(self) -> Type[BaseModel]:
        return RunTerminalCommandArgs

    async def execute(self, command: str, **kwargs: Any) -> ToolResult:
        cmd = command.strip()
        if not cmd:
            return ToolResult(
                success=False,
                message="Terminal command cannot be empty.",
                error="Empty command"
            )

        try:
            completed = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30.0
            )

            stdout = completed.stdout.strip()
            stderr = completed.stderr.strip()
            exit_code = completed.returncode

            output_combined = stdout
            if stderr:
                output_combined += f"\n[stderr]: {stderr}" if stdout else stderr

            success = (exit_code == 0)
            msg = f"Terminal command '{cmd}' executed with exit code {exit_code}."

            return ToolResult(
                success=success,
                message=msg,
                data={
                    "command": cmd,
                    "exit_code": exit_code,
                    "stdout": stdout,
                    "stderr": stderr,
                    "output": output_combined
                },
                error=stderr if not success else None
            )
        except subprocess.TimeoutExpired:
            return ToolResult(
                success=False,
                message=f"Terminal command '{cmd}' timed out after 30 seconds.",
                error="Execution timeout"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to execute command '{cmd}': {str(e)}",
                error=str(e)
            )
