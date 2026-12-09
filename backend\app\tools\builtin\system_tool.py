import os
import platform
import socket
from typing import Type, Any
import psutil
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel
from app.tools.base import BaseTool, ToolResult


class GetSystemInformationArgs(BaseModel):
    pass


class GetSystemInformationTool(BaseTool):
    """Tool to query real hardware telemetry (CPU, RAM, Disk, Platform, Hostname)."""

    @property
    def name(self) -> str:
        return "get_system_information"

    @property
    def description(self) -> str:
        return "Query real system hardware telemetry including CPU load, RAM usage, disk usage, platform OS, and hostname."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return GetSystemInformationArgs

    async def execute(self, **kwargs: Any) -> ToolResult:
        try:
            cpu_percent = psutil.cpu_percent(interval=0.2)
            cpu_count = psutil.cpu_count(logical=True)
            
            mem = psutil.virtual_memory()
            mem_total_gb = round(mem.total / (1024 ** 3), 2)
            mem_used_gb = round(mem.used / (1024 ** 3), 2)
            mem_free_gb = round(mem.available / (1024 ** 3), 2)
            mem_percent = mem.percent

            disk = psutil.disk_usage(os.getcwd())
            disk_total_gb = round(disk.total / (1024 ** 3), 2)
            disk_used_gb = round(disk.used / (1024 ** 3), 2)
            disk_free_gb = round(disk.free / (1024 ** 3), 2)
            disk_percent = disk.percent

            battery_info = None
            if hasattr(psutil, "sensors_battery"):
                bat = psutil.sensors_battery()
                if bat:
                    battery_info = {
                        "percent": bat.percent,
                        "power_plugged": bat.power_plugged,
                        "secsleft": bat.secsleft
                    }

            hostname = socket.gethostname()
            system_os = platform.system()
            os_release = platform.release()
            os_version = platform.version()
            architecture = platform.architecture()[0]

            data = {
                "hostname": hostname,
                "os": system_os,
                "os_release": os_release,
                "os_version": os_version,
                "architecture": architecture,
                "cpu": {
                    "usage_percent": cpu_percent,
                    "logical_cores": cpu_count
                },
                "ram": {
                    "total_gb": mem_total_gb,
                    "used_gb": mem_used_gb,
                    "free_gb": mem_free_gb,
                    "usage_percent": mem_percent
                },
                "disk": {
                    "total_gb": disk_total_gb,
                    "used_gb": disk_used_gb,
                    "free_gb": disk_free_gb,
                    "usage_percent": disk_percent
                },
                "battery": battery_info
            }

            summary_msg = (
                f"OS: {system_os} {os_release} ({architecture}) | "
                f"CPU: {cpu_percent}% | "
                f"RAM: {mem_used_gb}/{mem_total_gb} GB ({mem_percent}%) | "
                f"Disk: {disk_used_gb}/{disk_total_gb} GB ({disk_percent}%)"
            )

            return ToolResult(
                success=True,
                message=summary_msg,
                data=data
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to query system information: {str(e)}",
                error=str(e)
            )


# --- Tool 2: shutdown_system ---
class SystemControlArgs(BaseModel):
    confirm_action: bool = Field(..., description="Explicit true flag confirming system shutdown/restart")
    dry_run: bool = Field(default=True, description="Dry-run safety flag to prevent actual machine reboot during testing")


class ShutdownSystemTool(BaseTool):
    """Tool to shutdown local operating system machine. DANGEROUS action requiring user confirmation."""

    @property
    def name(self) -> str:
        return "shutdown_system"

    @property
    def description(self) -> str:
        return "Initiate operating system shutdown sequence."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.DANGEROUS

    @property
    def args_schema(self) -> Type[BaseModel]:
        return SystemControlArgs

    async def execute(self, confirm_action: bool = False, dry_run: bool = True, **kwargs: Any) -> ToolResult:
        if not confirm_action:
            return ToolResult(
                success=False,
                message="Shutdown aborted: confirm_action flag must be True.",
                error="Action unconfirmed"
            )
        if dry_run:
            return ToolResult(
                success=True,
                message="[DRY-RUN] System shutdown command authorized and validated successfully.",
                data={"status": "SIMULATED_SHUTDOWN", "dry_run": True}
            )
        # Real shutdown invocation
        os.system("shutdown /s /t 60")
        return ToolResult(
            success=True,
            message="System shutdown scheduled in 60 seconds.",
            data={"status": "SHUTDOWN_SCHEDULED"}
        )


# --- Tool 3: restart_system ---
class RestartSystemTool(BaseTool):
    """Tool to restart local operating system machine. DANGEROUS action requiring user confirmation."""

    @property
    def name(self) -> str:
        return "restart_system"

    @property
    def description(self) -> str:
        return "Initiate operating system restart sequence."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.DANGEROUS

    @property
    def args_schema(self) -> Type[BaseModel]:
        return SystemControlArgs

    async def execute(self, confirm_action: bool = False, dry_run: bool = True, **kwargs: Any) -> ToolResult:
        if not confirm_action:
            return ToolResult(
                success=False,
                message="Restart aborted: confirm_action flag must be True.",
                error="Action unconfirmed"
            )
        if dry_run:
            return ToolResult(
                success=True,
                message="[DRY-RUN] System restart command authorized and validated successfully.",
                data={"status": "SIMULATED_RESTART", "dry_run": True}
            )
        # Real restart invocation
        os.system("shutdown /r /t 60")
        return ToolResult(
            success=True,
            message="System restart scheduled in 60 seconds.",
            data={"status": "RESTART_SCHEDULED"}
        )

