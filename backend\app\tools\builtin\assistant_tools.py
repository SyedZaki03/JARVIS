from typing import Type, Any, Optional, List
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel
from app.tools.base import BaseTool, ToolResult
from app.assistant.assistant_service import assistant_service


# --- Tool 1: create_task ---
class CreateTaskArgs(BaseModel):
    title: str = Field(..., description="Short title of the task")
    description: Optional[str] = Field(default="", description="Detailed description or steps for the task")
    priority: Optional[str] = Field(default="MEDIUM", description="Task priority level: LOW, MEDIUM, HIGH, URGENT")
    due_date: Optional[str] = Field(default=None, description="Due date string or ISO format (e.g. '2026-09-10T20:00:00')")


class CreateTaskTool(BaseTool):
    """Tool to create a personal task in JARVIS task manager."""

    @property
    def name(self) -> str:
        return "create_task"

    @property
    def description(self) -> str:
        return "Create a new task with title, description, priority (LOW, MEDIUM, HIGH, URGENT), and due date."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CreateTaskArgs

    async def execute(self, title: str, description: Optional[str] = "", priority: Optional[str] = "MEDIUM", due_date: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            task = await assistant_service.create_task(
                title=title,
                description=description or "",
                priority=priority or "MEDIUM",
                due_date=due_date
            )
            return ToolResult(
                success=True,
                message=f"Task '{task.title}' created successfully (ID: {task.id}, Priority: {task.priority.value}).",
                data=task.model_dump()
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to create task '{title}': {str(e)}",
                error=str(e)
            )


# --- Tool 2: list_tasks ---
class ListTasksArgs(BaseModel):
    status_filter: Optional[str] = Field(default=None, description="Optional status filter: TODO, IN_PROGRESS, COMPLETED, CANCELLED")


class ListTasksTool(BaseTool):
    """Tool to list personal tasks."""

    @property
    def name(self) -> str:
        return "list_tasks"

    @property
    def description(self) -> str:
        return "List all personal tasks or filter by status (TODO, IN_PROGRESS, COMPLETED, CANCELLED)."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ListTasksArgs

    async def execute(self, status_filter: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            tasks = assistant_service.list_tasks(status_filter=status_filter)
            dumped = [t.model_dump() for t in tasks]
            summary = f"Found {len(tasks)} tasks" + (f" matching status '{status_filter}'" if status_filter else "") + "."
            return ToolResult(
                success=True,
                message=summary,
                data={"tasks": dumped, "count": len(tasks)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to list tasks: {str(e)}",
                error=str(e)
            )


# --- Tool 3: update_task_status ---
class UpdateTaskStatusArgs(BaseModel):
    task_id: str = Field(..., description="ID or exact title of the task to update")
    status: str = Field(..., description="New status: TODO, IN_PROGRESS, COMPLETED, CANCELLED")


class UpdateTaskStatusTool(BaseTool):
    """Tool to update status of a task."""

    @property
    def name(self) -> str:
        return "update_task_status"

    @property
    def description(self) -> str:
        return "Update the status of an existing task to TODO, IN_PROGRESS, COMPLETED, or CANCELLED."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return UpdateTaskStatusArgs

    async def execute(self, task_id: str, status: str, **kwargs: Any) -> ToolResult:
        try:
            updated = await assistant_service.update_task_status(task_id, status)
            if updated:
                return ToolResult(
                    success=True,
                    message=f"Task '{updated.title}' updated to status '{updated.status.value}'.",
                    data=updated.model_dump()
                )
            return ToolResult(
                success=False,
                message=f"Task '{task_id}' not found.",
                error="Task not found"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to update task status: {str(e)}",
                error=str(e)
            )


# --- Tool 4: delete_task ---
class DeleteTaskArgs(BaseModel):
    task_id: str = Field(..., description="ID or title of the task to delete")


class DeleteTaskTool(BaseTool):
    """Tool to delete a task."""

    @property
    def name(self) -> str:
        return "delete_task"

    @property
    def description(self) -> str:
        return "Delete a task from the task manager."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return DeleteTaskArgs

    async def execute(self, task_id: str, **kwargs: Any) -> ToolResult:
        try:
            deleted = await assistant_service.delete_task(task_id)
            if deleted:
                return ToolResult(
                    success=True,
                    message=f"Task '{task_id}' deleted successfully."
                )
            return ToolResult(
                success=False,
                message=f"Task '{task_id}' not found.",
                error="Task not found"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to delete task: {str(e)}",
                error=str(e)
            )


# --- Tool 5: create_reminder ---
class CreateReminderArgs(BaseModel):
    text: str = Field(..., description="Reminder message (e.g. 'Work on ACINA', 'Drink water')")
    remind_at: str = Field(..., description="Target time string (e.g. '8 PM', '20:00', or ISO datetime string)")


class CreateReminderTool(BaseTool):
    """Tool to set a scheduled reminder."""

    @property
    def name(self) -> str:
        return "create_reminder"

    @property
    def description(self) -> str:
        return "Set a scheduled reminder for a future time."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CreateReminderArgs

    async def execute(self, text: str, remind_at: str, **kwargs: Any) -> ToolResult:
        try:
            now = datetime.now()
            target_iso = remind_at

            # Helper parsing for relative/simple time strings like '8 PM', '20:00', etc.
            remind_lower = remind_at.strip().lower()
            if "pm" in remind_lower or "am" in remind_lower or ":" in remind_lower:
                try:
                    clean_t = remind_lower.replace("at", "").strip()
                    if "pm" in clean_t:
                        clean_t = clean_t.replace("pm", "").strip()
                        parts = clean_t.split(":")
                        hour = int(parts[0]) + (12 if int(parts[0]) < 12 else 0)
                        minute = int(parts[1]) if len(parts) > 1 else 0
                    elif "am" in clean_t:
                        clean_t = clean_t.replace("am", "").strip()
                        parts = clean_t.split(":")
                        hour = int(parts[0]) % 12
                        minute = int(parts[1]) if len(parts) > 1 else 0
                    else:
                        parts = clean_t.split(":")
                        hour = int(parts[0])
                        minute = int(parts[1])
                    
                    target_dt = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if target_dt < now:
                        target_dt += timedelta(days=1)
                    target_iso = target_dt.isoformat()
                except Exception:
                    pass

            reminder = await assistant_service.create_reminder(text, target_iso)
            return ToolResult(
                success=True,
                message=f"Reminder set: '{reminder.text}' for {reminder.remind_at}.",
                data=reminder.model_dump()
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to create reminder: {str(e)}",
                error=str(e)
            )


# --- Tool 6: list_reminders ---
class ListRemindersArgs(BaseModel):
    pending_only: bool = Field(default=True, description="True to list pending reminders only")


class ListRemindersTool(BaseTool):
    """Tool to list scheduled reminders."""

    @property
    def name(self) -> str:
        return "list_reminders"

    @property
    def description(self) -> str:
        return "List scheduled reminders."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ListRemindersArgs

    async def execute(self, pending_only: bool = True, **kwargs: Any) -> ToolResult:
        try:
            reminders = assistant_service.list_reminders(pending_only=pending_only)
            dumped = [r.model_dump() for r in reminders]
            return ToolResult(
                success=True,
                message=f"Found {len(reminders)} reminders.",
                data={"reminders": dumped, "count": len(reminders)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to list reminders: {str(e)}",
                error=str(e)
            )


# --- Tool 7: set_timer ---
class SetTimerArgs(BaseModel):
    duration_minutes: Optional[int] = Field(default=None, description="Timer duration in minutes (e.g. 10)")
    duration_seconds: Optional[int] = Field(default=None, description="Timer duration in seconds (e.g. 600)")
    label: Optional[str] = Field(default="Timer", description="Label for the timer")


class SetTimerTool(BaseTool):
    """Tool to set a countdown timer."""

    @property
    def name(self) -> str:
        return "set_timer"

    @property
    def description(self) -> str:
        return "Set a countdown timer for a specified duration in minutes or seconds."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return SetTimerArgs

    async def execute(self, duration_minutes: Optional[int] = None, duration_seconds: Optional[int] = None, label: Optional[str] = "Timer", **kwargs: Any) -> ToolResult:
        try:
            total_sec = 0
            if duration_seconds:
                total_sec += duration_seconds
            if duration_minutes:
                total_sec += duration_minutes * 60
            if total_sec <= 0:
                total_sec = 600  # Default 10 mins

            timer = await assistant_service.set_timer(total_sec, label or "Timer")
            mins = total_sec // 60
            secs = total_sec % 60
            time_str = f"{mins} minute(s)" if mins > 0 else f"{secs} second(s)"
            return ToolResult(
                success=True,
                message=f"Timer set for {time_str} ('{timer.label}').",
                data=timer.model_dump()
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to set timer: {str(e)}",
                error=str(e)
            )


# --- Tool 8: list_timers ---
class ListTimersArgs(BaseModel):
    running_only: bool = Field(default=True, description="True to list active running timers only")


class ListTimersTool(BaseTool):
    """Tool to list countdown timers."""

    @property
    def name(self) -> str:
        return "list_timers"

    @property
    def description(self) -> str:
        return "List countdown timers."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ListTimersArgs

    async def execute(self, running_only: bool = True, **kwargs: Any) -> ToolResult:
        try:
            timers = assistant_service.list_timers(running_only=running_only)
            dumped = [tm.model_dump() for tm in timers]
            return ToolResult(
                success=True,
                message=f"Found {len(timers)} timers.",
                data={"timers": dumped, "count": len(timers)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to list timers: {str(e)}",
                error=str(e)
            )


# --- Tool 9: create_note ---
class CreateNoteArgs(BaseModel):
    title: str = Field(..., description="Title or summary of the note")
    content: str = Field(..., description="Main text content of the note")
    tags: Optional[List[str]] = Field(default=None, description="Optional list of tag strings")


class CreateNoteTool(BaseTool):
    """Tool to save a note."""

    @property
    def name(self) -> str:
        return "create_note"

    @property
    def description(self) -> str:
        return "Create and save a personal note."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CreateNoteArgs

    async def execute(self, title: str, content: str, tags: Optional[List[str]] = None, **kwargs: Any) -> ToolResult:
        try:
            note = await assistant_service.create_note(title=title, content=content, tags=tags)
            return ToolResult(
                success=True,
                message=f"Note '{note.title}' created and saved successfully (ID: {note.id}).",
                data=note.model_dump()
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to create note: {str(e)}",
                error=str(e)
            )


# --- Tool 10: list_notes ---
class ListNotesArgs(BaseModel):
    query: Optional[str] = Field(default=None, description="Optional search query string")


class ListNotesTool(BaseTool):
    """Tool to list or search notes."""

    @property
    def name(self) -> str:
        return "list_notes"

    @property
    def description(self) -> str:
        return "List saved notes or search notes by text query."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ListNotesArgs

    async def execute(self, query: Optional[str] = None, **kwargs: Any) -> ToolResult:
        try:
            notes = assistant_service.list_notes(query=query)
            dumped = [n.model_dump() for n in notes]
            return ToolResult(
                success=True,
                message=f"Found {len(notes)} notes.",
                data={"notes": dumped, "count": len(notes)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to list notes: {str(e)}",
                error=str(e)
            )


# --- Tool 11: get_daily_briefing ---
class GetDailyBriefingArgs(BaseModel):
    pass


class GetDailyBriefingTool(BaseTool):
    """Tool to generate executive daily briefing summary."""

    @property
    def name(self) -> str:
        return "get_daily_briefing"

    @property
    def description(self) -> str:
        return "Generate an executive daily briefing including date, pending tasks, due reminders, running timers, and recent notes."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return GetDailyBriefingArgs

    async def execute(self, **kwargs: Any) -> ToolResult:
        try:
            briefing = assistant_service.get_daily_briefing()
            return ToolResult(
                success=True,
                message=briefing["briefing_text"],
                data=briefing
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to generate daily briefing: {str(e)}",
                error=str(e)
            )
