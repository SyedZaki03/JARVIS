from typing import Dict, List, Optional, Any
from pydantic import ValidationError
from app.core.logger import logger
from app.security.permissions import PermissionManager, PermissionDecision, permission_manager as default_perm_manager
from app.security.audit_logger import audit_logger
from app.tools.base import BaseTool, ToolResult
from app.tools.logger import tool_logger
from app.tools.builtin.time_tool import GetCurrentTimeTool
from app.tools.builtin.system_tool import (
    GetSystemInformationTool,
    ShutdownSystemTool,
    RestartSystemTool
)
from app.tools.builtin.file_tools import (
    GetCurrentDirectoryTool,
    ListDirectoryTool,
    SearchFilesTool
)
from app.tools.builtin.app_tools import (
    OpenApplicationTool,
    CloseApplicationTool,
    IsApplicationRunningTool
)
from app.tools.builtin.terminal_tool import RunTerminalCommandTool
from app.tools.builtin.file_ops_tools import (
    CreateFileTool,
    CreateFolderTool,
    CopyFileTool,
    MoveFileTool,
    RenameFileTool,
    ReadFileTool,
    DeleteFileTool
)
from app.tools.builtin.browser_tools import (
    OpenBrowserTool,
    NavigateTool,
    SearchWebTool,
    ReadPageTool,
    ClickTool,
    TypeTextTool,
    PressKeyTool,
    GetPageTextTool,
    TakeBrowserScreenshotTool
)
from app.tools.builtin.memory_tools import (
    RememberFactTool,
    QueryMemoryTool,
    ForgetFactTool
)
from app.tools.builtin.vision_tools import (
    TakeScreenshotTool,
    AnalyzeScreenTool
)
from app.tools.builtin.dev_tools import (
    ReadSourceFileTool,
    SearchSourceCodeTool,
    InspectPackageJsonTool,
    InspectRequirementsTxtTool,
    InspectGitStatusTool,
    InspectGitDiffTool,
    RunTestsTool,
    RunLintersTool,
    InspectProcessesTool,
    InspectPortsTool,
    StartDevServerTool,
    StopDevServerTool,
    ReadTerminalOutputTool,
    EditSourceFileTool
)
from app.tools.builtin.assistant_tools import (
    CreateTaskTool,
    ListTasksTool,
    UpdateTaskStatusTool,
    DeleteTaskTool,
    CreateReminderTool,
    ListRemindersTool,
    SetTimerTool,
    ListTimersTool,
    CreateNoteTool,
    ListNotesTool,
    GetDailyBriefingTool
)


class ToolRegistry:
    """Central registry maintaining available tools, executing authorization checks,
    and recording execution logs.
    """

    def __init__(self, permission_manager: Optional[PermissionManager] = None):
        self._tools: Dict[str, BaseTool] = {}
        self.permission_manager = permission_manager or default_perm_manager
        self._register_builtin_tools()

    def _register_builtin_tools(self) -> None:
        """Automatically registers built-in safe, system, and dangerous tools."""
        # Initial Safe Tools
        self.register(GetCurrentTimeTool())
        self.register(GetSystemInformationTool())
        self.register(GetCurrentDirectoryTool())
        self.register(ListDirectoryTool())
        self.register(SearchFilesTool())

        # System Control & Dangerous Tools
        self.register(ShutdownSystemTool())
        self.register(RestartSystemTool())

        # Application Management Tools
        self.register(OpenApplicationTool())
        self.register(CloseApplicationTool())
        self.register(IsApplicationRunningTool())

        # Controlled Terminal Tool
        self.register(RunTerminalCommandTool())

        # File Operation Tools
        self.register(CreateFileTool())
        self.register(CreateFolderTool())
        self.register(CopyFileTool())
        self.register(MoveFileTool())
        self.register(RenameFileTool())
        self.register(ReadFileTool())
        self.register(DeleteFileTool())

        # Persistent Memory Tools
        self.register(RememberFactTool())
        self.register(QueryMemoryTool())
        self.register(ForgetFactTool())

        # Personal Assistant & Task Tools
        self.register(CreateTaskTool())
        self.register(ListTasksTool())
        self.register(UpdateTaskStatusTool())
        self.register(DeleteTaskTool())
        self.register(CreateReminderTool())
        self.register(ListRemindersTool())
        self.register(SetTimerTool())
        self.register(ListTimersTool())
        self.register(CreateNoteTool())
        self.register(ListNotesTool())
        self.register(GetDailyBriefingTool())

        # Vision & Screen Inspection Tools
        self.register(TakeScreenshotTool())
        self.register(AnalyzeScreenTool())

        # Developer Mode & Workspace Tools
        self.register(ReadSourceFileTool())
        self.register(SearchSourceCodeTool())
        self.register(InspectPackageJsonTool())
        self.register(InspectRequirementsTxtTool())
        self.register(InspectGitStatusTool())
        self.register(InspectGitDiffTool())
        self.register(RunTestsTool())
        self.register(RunLintersTool())
        self.register(InspectProcessesTool())
        self.register(InspectPortsTool())
        self.register(StartDevServerTool())
        self.register(StopDevServerTool())
        self.register(ReadTerminalOutputTool())
        self.register(EditSourceFileTool())

        # Browser Automation Tools (Playwright)
        self.register(OpenBrowserTool())
        self.register(NavigateTool())
        self.register(SearchWebTool())
        self.register(ReadPageTool())
        self.register(ClickTool())
        self.register(TypeTextTool())
        self.register(PressKeyTool())
        self.register(GetPageTextTool())
        self.register(TakeBrowserScreenshotTool())

    def register(self, tool: BaseTool) -> None:
        """Registers a tool instance into the registry."""
        if tool.name in self._tools:
            logger.warning(f"Overwriting existing tool registration for '{tool.name}'")
        self._tools[tool.name] = tool
        logger.info(f"Registered tool '{tool.name}' [{tool.permission_level.value}]")

    def get(self, name: str) -> Optional[BaseTool]:
        """Retrieves a registered tool by name."""
        return self._tools.get(name)

    def list(self) -> List[BaseTool]:
        """Lists all registered tools."""
        return list(self._tools.values())

    def export_ollama_tools(self) -> List[Dict[str, Any]]:
        """Exports all registered tools into Ollama / OpenAI function specification schemas."""
        return [tool.to_ollama_tool_schema() for tool in self._tools.values()]

    async def execute(
        self,
        name: str,
        arguments: Dict[str, Any],
        user_confirmed: bool = False,
        user_command: Optional[str] = None
    ) -> ToolResult:
        """Validates arguments, checks permission policy, executes target tool, and logs execution."""
        tool = self.get(name)
        if not tool:
            res = ToolResult(
                success=False,
                message=f"Tool '{name}' is not registered in JARVIS Tool Registry.",
                error="Tool not found"
            )
            tool_logger.log_execution(name, arguments, False, res.message, error=res.error)
            await audit_logger.log_event(
                selected_tool=name,
                parameters=arguments,
                permission="UNKNOWN",
                approval="SYSTEM_BLOCKED",
                result="FAILED",
                user_command=user_command,
                details=res.message
            )
            return res

        # Permission evaluation
        action_ctx = tool.get_action_context(arguments)
        decision: PermissionDecision = self.permission_manager.evaluate(action_ctx)
        perm_level = decision.permission_level.value

        # Check Kill Switch Hard Block
        if self.permission_manager.kill_switch_active:
            res = ToolResult(
                success=False,
                message=f"BLOCKED: {decision.reason}",
                error="Kill Switch Active"
            )
            tool_logger.log_execution(name, arguments, False, res.message, error=res.error)
            await audit_logger.log_event(
                selected_tool=name,
                parameters=arguments,
                permission=perm_level,
                approval="KILL_SWITCH_BLOCKED",
                result="BLOCKED",
                user_command=user_command,
                details=res.message
            )
            return res

        # Check Confirmation Required
        if decision.requires_user_confirmation and not user_confirmed:
            res = ToolResult(
                success=False,
                message=f"PERMISSION_DENIED: {decision.reason}",
                data={
                    "requires_confirmation": True,
                    "permission_level": perm_level,
                    "tool_name": name,
                    "arguments": arguments,
                    "action": f"Execute tool '{name}'",
                    "risk": "HIGH" if perm_level == "DANGEROUS" else ("MEDIUM" if perm_level == "CONFIRM_REQUIRED" else "LOW")
                },
                error="User confirmation required"
            )
            tool_logger.log_execution(name, arguments, False, res.message, error=res.error)
            await audit_logger.log_event(
                selected_tool=name,
                parameters=arguments,
                permission=perm_level,
                approval="USER_REJECTED",
                result="DENIED",
                user_command=user_command,
                details=res.message
            )
            return res

        if not decision.authorized and not decision.requires_user_confirmation:
            res = ToolResult(
                success=False,
                message=f"BLOCKED: {decision.reason}",
                error="Policy block"
            )
            tool_logger.log_execution(name, arguments, False, res.message, error=res.error)
            await audit_logger.log_event(
                selected_tool=name,
                parameters=arguments,
                permission=perm_level,
                approval="SYSTEM_BLOCKED",
                result="BLOCKED",
                user_command=user_command,
                details=res.message
            )
            return res

        # Validate arguments schema
        try:
            validated_args = tool.args_schema(**arguments).model_dump()
        except ValidationError as ve:
            res = ToolResult(
                success=False,
                message=f"Invalid arguments for tool '{name}': {str(ve)}",
                error=str(ve)
            )
            tool_logger.log_execution(name, arguments, False, res.message, error=res.error)
            await audit_logger.log_event(
                selected_tool=name,
                parameters=arguments,
                permission=perm_level,
                approval="USER_APPROVED" if user_confirmed else "AUTO_APPROVED",
                result="FAILED",
                user_command=user_command,
                details=res.message
            )
            return res

        # Execute logic
        try:
            logger.info("Executing tool '%s' with argument keys %s", name, sorted(validated_args))
            result = await tool.execute(**validated_args)
            approval_type = "USER_APPROVED" if (decision.requires_user_confirmation or user_confirmed) else "AUTO_APPROVED"
            tool_logger.log_execution(
                name,
                validated_args,
                result.success,
                result.message,
                data=result.data,
                error=result.error
            )
            await audit_logger.log_event(
                selected_tool=name,
                parameters=validated_args,
                permission=perm_level,
                approval=approval_type,
                result="SUCCESS" if result.success else "FAILED",
                user_command=user_command,
                details=result.message
            )
            return result
        except Exception as e:
            logger.error("Execution error in tool '%s' (%s)", name, type(e).__name__)
            res = ToolResult(
                success=False,
                message=f"Unhandled exception during tool execution: {str(e)}",
                error=str(e)
            )
            tool_logger.log_execution(name, arguments, False, res.message, error=res.error)
            approval_type = "USER_APPROVED" if (decision.requires_user_confirmation or user_confirmed) else "AUTO_APPROVED"
            await audit_logger.log_event(
                selected_tool=name,
                parameters=arguments,
                permission=perm_level,
                approval=approval_type,
                result="FAILED",
                user_command=user_command,
                details=res.message
            )
            return res


default_tool_registry = ToolRegistry()

