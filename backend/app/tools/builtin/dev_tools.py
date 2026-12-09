import os
import json
import re
import difflib
import subprocess
from typing import Type, Any, Optional, Dict, List
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel, ActionContext
from app.tools.base import BaseTool, ToolResult
from app.developer.workspace_manager import workspace_manager
from app.developer.process_manager import process_manager


# ==========================================
# 1. READ SOURCE FILE TOOL
# ==========================================
class ReadSourceFileArgs(BaseModel):
    file_path: str = Field(..., description="Path to source file (relative to active workspace or absolute).")
    start_line: Optional[int] = Field(None, description="Starting line number (1-indexed).")
    end_line: Optional[int] = Field(None, description="Ending line number (1-indexed).")


class ReadSourceFileTool(BaseTool):
    """Tool to read source code file content safely with line numbers."""

    @property
    def name(self) -> str:
        return "read_source_file"

    @property
    def description(self) -> str:
        return "Read contents of a source code file with optional line range."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ReadSourceFileArgs

    async def execute(self, file_path: str, start_line: Optional[int] = None, end_line: Optional[int] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            base_dir = ws["path"] if (ws and os.path.exists(ws["path"])) else os.getcwd()
            full_path = file_path if os.isabs(file_path) else os.path.normpath(os.path.join(base_dir, file_path))

            if not os.path.isfile(full_path):
                alt_path = os.path.normpath(os.path.join(os.getcwd(), file_path))
                if os.path.isfile(alt_path):
                    full_path = alt_path
                else:
                    return ToolResult(
                        success=False,
                        message=f"Source file not found at '{full_path}'.",
                        data={"file_path": full_path, "content": ""},
                        error="File not found"
                    )

            with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()

            total_lines = len(lines)
            s_idx = (start_line - 1) if start_line and start_line > 0 else 0
            e_idx = end_line if end_line and end_line <= total_lines else total_lines

            selected_lines = lines[s_idx:e_idx]
            numbered = [f"{s_idx + i + 1:4d} | {line}" for i, line in enumerate(selected_lines)]
            content = "".join(numbered)

            return ToolResult(
                success=True,
                message=f"Successfully read {len(selected_lines)} lines from '{os.path.basename(full_path)}' (lines {s_idx + 1}-{e_idx} of {total_lines}).",
                data={
                    "file_path": full_path,
                    "total_lines": total_lines,
                    "content": content
                }
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to read source file: {str(e)}", data={}, error=str(e))


# ==========================================
# 2. SEARCH SOURCE CODE TOOL
# ==========================================
class SearchSourceCodeArgs(BaseModel):
    query: str = Field(..., description="Search pattern or string to locate in codebase.")
    path: Optional[str] = Field(None, description="Subdirectory or file path to search within.")


class SearchSourceCodeTool(BaseTool):
    """Tool to search for text patterns across source code files in active workspace."""

    @property
    def name(self) -> str:
        return "search_source_code"

    @property
    def description(self) -> str:
        return "Search source code files for a string or pattern within workspace."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return SearchSourceCodeArgs

    async def execute(self, query: str, path: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = ws["path"] if (ws and os.path.exists(ws["path"])) else os.getcwd()
            search_dir = os.path.join(root_dir, path) if path else root_dir

            if not os.path.exists(search_dir):
                search_dir = os.getcwd()

            matches = []
            regex = re.compile(query, re.IGNORECASE)
            skip_dirs = {'.git', 'node_modules', '__pycache__', 'venv', '.venv', 'dist', 'build'}

            for current_root, dirs, files in os.walk(search_dir):
                dirs[:] = [d for d in dirs if d not in skip_dirs]
                for file in files:
                    ext = os.path.splitext(file)[1].lower()
                    if ext in ['.py', '.ts', '.tsx', '.js', '.jsx', '.json', '.html', '.css', '.md', '.txt', '.toml', '.env']:
                        fpath = os.path.join(current_root, file)
                        rel_path = os.path.relpath(fpath, root_dir)
                        try:
                            with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                                for lnum, line in enumerate(f, 1):
                                    if regex.search(line):
                                        matches.append({
                                            "file": rel_path,
                                            "line": lnum,
                                            "content": line.strip()
                                        })
                                        if len(matches) >= 100:
                                            break
                        except Exception:
                            pass
                    if len(matches) >= 100:
                        break
                if len(matches) >= 100:
                    break

            summary = f"Found {len(matches)} match(es) for '{query}' in workspace."
            return ToolResult(
                success=True,
                message=summary,
                data={"query": query, "count": len(matches), "matches": matches}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Search failed: {str(e)}", data={"query": query, "count": 0, "matches": []}, error=str(e))


# ==========================================
# 3. INSPECT PACKAGE JSON TOOL
# ==========================================
class InspectPackageJsonArgs(BaseModel):
    workspace_path: Optional[str] = Field(None, description="Path to project directory containing package.json.")


class InspectPackageJsonTool(BaseTool):
    """Tool to inspect JavaScript/TypeScript package.json configuration."""

    @property
    def name(self) -> str:
        return "inspect_package_json"

    @property
    def description(self) -> str:
        return "Inspect package.json dependencies, scripts, and project metadata."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return InspectPackageJsonArgs

    async def execute(self, workspace_path: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = workspace_path or (ws["path"] if (ws and os.path.exists(ws["path"])) else os.getcwd())
            pkg_path = os.path.normpath(os.path.join(root_dir, "package.json"))

            if not os.path.isfile(pkg_path):
                alt_pkg = os.path.normpath(os.path.join(root_dir, "frontend", "package.json"))
                if os.path.isfile(alt_pkg):
                    pkg_path = alt_pkg
                else:
                    return ToolResult(
                        success=False,
                        message=f"package.json not found in '{root_dir}'.",
                        data={"scripts": {}, "dependencies": {}},
                        error="package.json missing"
                    )

            with open(pkg_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            parsed = {
                "name": data.get("name"),
                "version": data.get("version"),
                "scripts": data.get("scripts", {}),
                "dependencies": data.get("dependencies", {}),
                "devDependencies": data.get("devDependencies", {})
            }

            return ToolResult(
                success=True,
                message=f"Parsed package.json for '{data.get('name', 'project')}' ({len(data.get('scripts', {}))} scripts, {len(data.get('dependencies', {}))} dependencies).",
                data=parsed
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to inspect package.json: {str(e)}", data={}, error=str(e))


# ==========================================
# 4. INSPECT REQUIREMENTS TXT TOOL
# ==========================================
class InspectRequirementsTxtArgs(BaseModel):
    workspace_path: Optional[str] = Field(None, description="Path to Python project directory.")


class InspectRequirementsTxtTool(BaseTool):
    """Tool to inspect Python project requirements.txt dependencies."""

    @property
    def name(self) -> str:
        return "inspect_requirements_txt"

    @property
    def description(self) -> str:
        return "Inspect Python project requirements.txt dependencies and versions."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return InspectRequirementsTxtArgs

    async def execute(self, workspace_path: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = workspace_path or (ws["path"] if (ws and os.path.exists(ws["path"])) else os.getcwd())
            req_path = os.path.normpath(os.path.join(root_dir, "requirements.txt"))

            if not os.path.isfile(req_path):
                alt_req = os.path.normpath(os.path.join(root_dir, "backend", "requirements.txt"))
                if os.path.isfile(alt_req):
                    req_path = alt_req
                else:
                    return ToolResult(
                        success=False,
                        message=f"requirements.txt not found in '{root_dir}'.",
                        data={"packages_count": 0, "packages": []},
                        error="requirements.txt missing"
                    )

            with open(req_path, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]

            return ToolResult(
                success=True,
                message=f"Parsed requirements.txt ({len(lines)} packages found).",
                data={"packages_count": len(lines), "packages": lines}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to inspect requirements.txt: {str(e)}", data={}, error=str(e))


# ==========================================
# 5. INSPECT GIT STATUS TOOL
# ==========================================
class InspectGitStatusArgs(BaseModel):
    workspace_path: Optional[str] = Field(None, description="Path to git workspace directory.")


class InspectGitStatusTool(BaseTool):
    """Tool to inspect git branch, modified files, and staging status."""

    @property
    def name(self) -> str:
        return "inspect_git_status"

    @property
    def description(self) -> str:
        return "Inspect current workspace git status, branch, modified and untracked files."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return InspectGitStatusArgs

    async def execute(self, workspace_path: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = workspace_path or (ws["path"] if (ws and os.path.exists(ws["path"])) else os.getcwd())
            if not os.path.exists(root_dir):
                root_dir = os.getcwd()

            res = subprocess.run(["git", "status", "--short", "--branch"], shell=False, cwd=root_dir, capture_output=True, text=True)
            if res.returncode != 0:
                return ToolResult(success=False, message=f"Git error or not a git repository in '{root_dir}'.", data={"workspace_path": root_dir, "output": ""}, error=res.stderr)

            output = res.stdout.strip()
            return ToolResult(
                success=True,
                message=f"Git status for workspace at '{os.path.basename(root_dir)}':",
                data={"workspace_path": root_dir, "output": output}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to inspect git status: {str(e)}", error=str(e))


# ==========================================
# 6. INSPECT GIT DIFF TOOL
# ==========================================
class InspectGitDiffArgs(BaseModel):
    file_path: Optional[str] = Field(None, description="Optional specific file to diff.")


class InspectGitDiffTool(BaseTool):
    """Tool to inspect git diff output for modified files."""

    @property
    def name(self) -> str:
        return "inspect_git_diff"

    @property
    def description(self) -> str:
        return "Inspect git diff of workspace modifications."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return InspectGitDiffArgs

    async def execute(self, file_path: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = ws["path"] if ws else os.getcwd()
            cmd = ["git", "diff"]
            if file_path:
                cmd.extend(["--", file_path])

            res = subprocess.run(cmd, shell=False, cwd=root_dir, capture_output=True, text=True)
            output = res.stdout.strip()

            return ToolResult(
                success=True,
                message=f"Git diff inspection complete ({len(output.splitlines())} lines).",
                data={"diff": output or "No uncommitted git changes detected."}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to inspect git diff: {str(e)}", error=str(e))


# ==========================================
# 7. RUN TESTS TOOL
# ==========================================
class RunTestsArgs(BaseModel):
    test_command: Optional[str] = Field(None, description="Custom test command (e.g. 'pytest', 'npm test').")


class RunTestsTool(BaseTool):
    """Tool to execute test suites for the active workspace."""

    @property
    def name(self) -> str:
        return "run_tests"

    @property
    def description(self) -> str:
        return "Run software automated unit and integration tests."

    @property
    def permission_level(self) -> PermissionLevel:
        # A workspace's test command is executable code and may be arbitrary.
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return RunTestsArgs

    async def execute(self, test_command: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = ws["path"] if ws else os.getcwd()
            cmd = test_command or (ws.get("test_cmd") if ws else "pytest")

            res = subprocess.run(cmd, shell=True, cwd=root_dir, capture_output=True, text=True, timeout=60.0)
            success = (res.returncode == 0)

            return ToolResult(
                success=success,
                message=f"Tests execution completed with exit code {res.returncode}.",
                data={"command": cmd, "stdout": res.stdout, "stderr": res.stderr},
                error=res.stderr if not success else None
            )
        except subprocess.TimeoutExpired:
            return ToolResult(success=False, message="Test execution timed out after 60 seconds.", error="Timeout")
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to run tests: {str(e)}", error=str(e))


# ==========================================
# 8. RUN LINTERS TOOL
# ==========================================
class RunLintersArgs(BaseModel):
    lint_command: Optional[str] = Field(None, description="Custom linter command (e.g. 'npm run lint', 'flake8').")


class RunLintersTool(BaseTool):
    """Tool to execute code formatters and linters."""

    @property
    def name(self) -> str:
        return "run_linters"

    @property
    def description(self) -> str:
        return "Run code linters and style verifications."

    @property
    def permission_level(self) -> PermissionLevel:
        # A workspace's lint command is executable code and may be arbitrary.
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return RunLintersArgs

    async def execute(self, lint_command: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = ws["path"] if ws else os.getcwd()
            cmd = lint_command or (ws.get("lint_cmd") if ws else "npm run lint")

            res = subprocess.run(cmd, shell=True, cwd=root_dir, capture_output=True, text=True, timeout=45.0)
            success = (res.returncode == 0)

            return ToolResult(
                success=success,
                message=f"Linter execution finished with exit code {res.returncode}.",
                data={"command": cmd, "output": res.stdout or res.stderr},
                error=res.stderr if not success else None
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Linter execution failed: {str(e)}", error=str(e))


# ==========================================
# 9. INSPECT PROCESSES TOOL
# ==========================================
class InspectProcessesArgs(BaseModel):
    filter_name: Optional[str] = Field(None, description="Optional process name filter (e.g. 'node', 'python').")


class InspectProcessesTool(BaseTool):
    """Tool to inspect running processes on host system."""

    @property
    def name(self) -> str:
        return "inspect_processes"

    @property
    def description(self) -> str:
        return "Inspect active processes and managed dev servers on host system."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return InspectProcessesArgs

    async def execute(self, filter_name: Optional[str] = None, **kwargs: Any) -> ToolResult:
        procs = process_manager.inspect_processes(filter_name=filter_name)
        managed = process_manager.list_running_servers()
        return ToolResult(
            success=True,
            message=f"Inspected system processes ({len(procs)} matched, {len(managed)} managed dev servers).",
            data={"managed_servers": managed, "system_processes": procs}
        )


# ==========================================
# 10. INSPECT PORTS TOOL
# ==========================================
class InspectPortsArgs(BaseModel):
    ports: Optional[List[int]] = Field(None, description="List of ports to check (default: [3000, 5000, 5173, 8000, 8080]).")


class InspectPortsTool(BaseTool):
    """Tool to inspect active listening network ports."""

    @property
    def name(self) -> str:
        return "inspect_ports"

    @property
    def description(self) -> str:
        return "Inspect network port statuses to verify if dev servers are running."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return InspectPortsArgs

    async def execute(self, ports: Optional[List[int]] = None, **kwargs: Any) -> ToolResult:
        results = process_manager.inspect_ports(ports=ports)
        listening = [p for p in results if p["is_open"]]
        return ToolResult(
            success=True,
            message=f"Port inspection complete: {len(listening)} port(s) listening ({', '.join(str(p['port']) for p in listening)}).",
            data={"ports": results}
        )


# ==========================================
# 11. START DEV SERVER TOOL
# ==========================================
class StartDevServerArgs(BaseModel):
    server_name: str = Field(..., description="Server identifier or name (e.g. 'ACINA Backend', 'ACINA Frontend').")
    command: str = Field(..., description="Dev server shell command (e.g. 'npm run dev', 'python main.py').")
    cwd: Optional[str] = Field(None, description="Working directory path for server execution.")
    port: Optional[int] = Field(None, description="Expected listening network port.")


class StartDevServerTool(BaseTool):
    """Tool to launch a background development server asynchronously."""

    @property
    def name(self) -> str:
        return "start_dev_server"

    @property
    def description(self) -> str:
        return "Start a background development server (e.g. backend or frontend)."

    @property
    def permission_level(self) -> PermissionLevel:
        # The command is intentionally flexible, so require approval before launch.
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return StartDevServerArgs

    async def execute(self, server_name: str, command: str, cwd: Optional[str] = None, port: Optional[int] = None, **kwargs: Any) -> ToolResult:
        ws = await workspace_manager.get_active_workspace()
        target_dir = cwd or (ws["path"] if ws else os.getcwd())

        res = process_manager.start_server(name=server_name, command=command, cwd=target_dir, port=port)
        return ToolResult(
            success=res["success"],
            message=res["message"],
            data=res
        )


# ==========================================
# 12. STOP DEV SERVER TOOL
# ==========================================
class StopDevServerArgs(BaseModel):
    server_identifier: str = Field(..., description="Name or server ID of the dev server to stop.")


class StopDevServerTool(BaseTool):
    """Tool to stop a running background development server."""

    @property
    def name(self) -> str:
        return "stop_dev_server"

    @property
    def description(self) -> str:
        return "Stop a running development server process."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return StopDevServerArgs

    async def execute(self, server_identifier: str, **kwargs: Any) -> ToolResult:
        res = process_manager.stop_server(identifier=server_identifier)
        return ToolResult(
            success=res["success"],
            message=res["message"],
            data=res
        )


# ==========================================
# 13. READ TERMINAL OUTPUT TOOL
# ==========================================
class ReadTerminalOutputArgs(BaseModel):
    server_identifier: str = Field(..., description="Name or server ID of dev process.")
    max_lines: int = Field(50, description="Maximum log lines to read from end of buffer.")


class ReadTerminalOutputTool(BaseTool):
    """Tool to read live terminal output buffers from background processes."""

    @property
    def name(self) -> str:
        return "read_terminal_output"

    @property
    def description(self) -> str:
        return "Read live output logs from background dev server terminal."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ReadTerminalOutputArgs

    async def execute(self, server_identifier: str, max_lines: int = 50, **kwargs: Any) -> ToolResult:
        res = process_manager.get_server_logs(identifier=server_identifier, max_lines=max_lines)
        return ToolResult(
            success=res["success"],
            message=res["message"] if not res["success"] else f"Retrieved logs for '{server_identifier}' ({res.get('log_lines_count', 0)} lines).",
            data=res
        )


# ==========================================
# 14. EDIT SOURCE FILE TOOL (CONTROLLED EDITING)
# ==========================================
class EditSourceFileArgs(BaseModel):
    file_path: str = Field(..., description="Path to source file to edit.")
    replacement_content: str = Field(..., description="New file content or replacement text block.")
    target_content: Optional[str] = Field(None, description="Original text block to replace. If omitted, file is rewritten.")
    reason: str = Field(..., description="Explicit explanation and architectural rationale for the code modification.")


class EditSourceFileTool(BaseTool):
    """Controlled source code file editor with diff preview and confirmation requirements."""

    @property
    def name(self) -> str:
        return "edit_source_file"

    @property
    def description(self) -> str:
        return "Edit source code file with controlled diff preview and confirmation."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    def get_action_context(self, arguments: Dict[str, Any]) -> ActionContext:
        file_path = arguments.get("file_path", "")
        reason = arguments.get("reason", "Code maintenance modification")
        return ActionContext(
            tool_name=self.name,
            permission_level=PermissionLevel.CONFIRM_REQUIRED,
            description=f"Edit source file '{os.path.basename(file_path)}' (Reason: {reason})",
            arguments=arguments
        )

    @property
    def args_schema(self) -> Type[BaseModel]:
        return EditSourceFileArgs

    async def execute(self, file_path: str, replacement_content: str, reason: str, target_content: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            ws = await workspace_manager.get_active_workspace()
            root_dir = ws["path"] if (ws and os.path.exists(ws["path"])) else os.getcwd()
            full_path = file_path if os.isabs(file_path) else os.path.normpath(os.path.join(root_dir, file_path))
            full_path = os.path.normpath(full_path)

            old_content = ""
            if os.path.isfile(full_path):
                with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                    old_content = f.read()

            old_norm = old_content.replace("\r\n", "\n")
            if target_content:
                target_norm = target_content.replace("\r\n", "\n")
                if target_norm not in old_norm:
                    return ToolResult(
                        success=False,
                        message=f"Target content snippet to replace was not found in '{os.path.basename(full_path)}'.",
                        data={"file_path": full_path, "reason": reason, "diff": ""},
                        error="Target text mismatch"
                    )
                new_content = old_norm.replace(target_norm, replacement_content.replace("\r\n", "\n"), 1)
            else:
                new_content = replacement_content.replace("\r\n", "\n")

            # Generate unified diff
            old_lines = old_content.splitlines(keepends=True)
            new_lines = new_content.splitlines(keepends=True)
            diff = "".join(difflib.unified_diff(
                old_lines, new_lines,
                fromfile=f"a/{os.path.basename(full_path)}",
                tofile=f"b/{os.path.basename(full_path)}"
            ))

            # Apply edit to disk
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(new_content)

            return ToolResult(
                success=True,
                message=f"Successfully updated '{os.path.basename(full_path)}'. Reason: {reason}",
                data={
                    "file_path": full_path,
                    "reason": reason,
                    "diff": diff or "File modified."
                }
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to edit source file: {str(e)}", error=str(e))
