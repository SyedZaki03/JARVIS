import os
import json
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from pathlib import Path
from app.core.logger import logger
from app.db.mongo import db_manager
from app.assistant.models import (
    Task, TaskPriority, TaskStatus,
    Reminder, ReminderStatus,
    Timer, TimerStatus,
    Note
)


class AssistantService:
    """Service managing Tasks, Reminders, Timers, Notes, and Daily Briefing generation."""

    def __init__(self, data_dir: Optional[str] = None):
        if data_dir is None:
            data_dir = str(Path(__file__).parent.parent.parent / "data")
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file_path = self.data_dir / "personal_assistant.json"

        self.tasks: List[Task] = []
        self.reminders: List[Reminder] = []
        self.timers: List[Timer] = []
        self.notes: List[Note] = []

        self._load_from_disk()

    def _load_from_disk(self) -> None:
        """Loads state from local JSON file."""
        if self.file_path.exists():
            try:
                content = self.file_path.read_text(encoding="utf-8")
                if content.strip():
                    data = json.loads(content)
                    self.tasks = [Task(**item) for item in data.get("tasks", [])]
                    self.reminders = [Reminder(**item) for item in data.get("reminders", [])]
                    self.timers = [Timer(**item) for item in data.get("timers", [])]
                    self.notes = [Note(**item) for item in data.get("notes", [])]
            except Exception as e:
                logger.error(f"Failed to load personal assistant data from disk: {e}")

    def _save_to_disk(self) -> None:
        """Saves current state to local JSON file."""
        try:
            payload = {
                "tasks": [t.model_dump() for t in self.tasks],
                "reminders": [r.model_dump() for r in self.reminders],
                "timers": [tm.model_dump() for tm in self.timers],
                "notes": [n.model_dump() for n in self.notes],
            }
            self.file_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to save personal assistant data to disk: {e}")

    async def _sync_mongo(self, collection_name: str, item_dict: Dict[str, Any]) -> None:
        """Persists item asynchronously to MongoDB if connected."""
        try:
            if db_manager and db_manager.db is not None:
                await db_manager.db[collection_name].update_one(
                    {"id": item_dict["id"]},
                    {"$set": item_dict},
                    upsert=True
                )
        except Exception as e:
            logger.warning(f"MongoDB sync error for '{collection_name}': {e}")

    # --- TASK METHODS ---
    async def create_task(
        self,
        title: str,
        description: str = "",
        priority: str = "MEDIUM",
        due_date: Optional[str] = None
    ) -> Task:
        p_enum = TaskPriority.MEDIUM
        try:
            p_enum = TaskPriority[priority.upper()]
        except KeyError:
            pass

        task = Task(
            title=title,
            description=description,
            priority=p_enum,
            status=TaskStatus.TODO,
            due_date=due_date
        )
        self.tasks.append(task)
        self._save_to_disk()
        await self._sync_mongo("assistant_tasks", task.model_dump())
        logger.info(f"Task created: '{title}' [{p_enum.value}]")
        return task

    def list_tasks(self, status_filter: Optional[str] = None) -> List[Task]:
        if status_filter:
            sf_upper = status_filter.upper()
            return [t for t in self.tasks if t.status.value == sf_upper]
        return self.tasks

    async def update_task_status(self, task_id: str, new_status: str) -> Optional[Task]:
        st_enum = TaskStatus.TODO
        try:
            st_enum = TaskStatus[new_status.upper()]
        except KeyError:
            return None

        for t in self.tasks:
            if t.id == task_id or t.title.lower() == task_id.lower():
                t.status = st_enum
                self._save_to_disk()
                await self._sync_mongo("assistant_tasks", t.model_dump())
                logger.info(f"Task '{t.title}' status updated to {st_enum.value}")
                return t
        return None

    async def delete_task(self, task_id: str) -> bool:
        initial_len = len(self.tasks)
        self.tasks = [t for t in self.tasks if t.id != task_id and t.title.lower() != task_id.lower()]
        if len(self.tasks) < initial_len:
            self._save_to_disk()
            try:
                if db_manager and db_manager.db is not None:
                    await db_manager.db["assistant_tasks"].delete_one({"id": task_id})
            except Exception:
                pass
            return True
        return False

    # --- REMINDER METHODS ---
    async def create_reminder(self, text: str, remind_at_iso: str) -> Reminder:
        reminder = Reminder(
            text=text,
            remind_at=remind_at_iso,
            status=ReminderStatus.PENDING
        )
        self.reminders.append(reminder)
        self._save_to_disk()
        await self._sync_mongo("assistant_reminders", reminder.model_dump())
        logger.info(f"Reminder set: '{text}' at {remind_at_iso}")
        return reminder

    def list_reminders(self, pending_only: bool = True) -> List[Reminder]:
        if pending_only:
            return [r for r in self.reminders if r.status == ReminderStatus.PENDING]
        return self.reminders

    async def dismiss_reminder(self, reminder_id: str) -> Optional[Reminder]:
        for reminder in self.reminders:
            if reminder.id == reminder_id and reminder.status != ReminderStatus.DISMISSED:
                reminder.status = ReminderStatus.DISMISSED
                self._save_to_disk()
                await self._sync_mongo("assistant_reminders", reminder.model_dump())
                return reminder
        return None

    # --- TIMER METHODS ---
    async def set_timer(self, duration_seconds: int, label: str = "Timer") -> Timer:
        now_dt = datetime.now()
        end_dt_iso = datetime.fromtimestamp(now_dt.timestamp() + duration_seconds).isoformat()
        timer = Timer(
            label=label,
            duration_seconds=duration_seconds,
            start_time=now_dt.isoformat(),
            end_time=end_dt_iso,
            status=TimerStatus.RUNNING
        )
        self.timers.append(timer)
        self._save_to_disk()
        await self._sync_mongo("assistant_timers", timer.model_dump())
        logger.info(f"Timer set: {duration_seconds}s for '{label}'")
        return timer

    def list_timers(self, running_only: bool = True) -> List[Timer]:
        if running_only:
            return [tm for tm in self.timers if tm.status == TimerStatus.RUNNING]
        return self.timers

    # --- NOTE METHODS ---
    async def create_note(self, title: str, content: str, tags: Optional[List[str]] = None) -> Note:
        note = Note(
            title=title,
            content=content,
            tags=tags or []
        )
        self.notes.append(note)
        self._save_to_disk()
        await self._sync_mongo("assistant_notes", note.model_dump())
        logger.info(f"Note created: '{title}'")
        return note

    def list_notes(self, query: Optional[str] = None) -> List[Note]:
        if query:
            q_lower = query.lower()
            return [n for n in self.notes if q_lower in n.title.lower() or q_lower in n.content.lower()]
        return self.notes

    # --- DAILY BRIEFING GENERATION ---
    def get_daily_briefing(self) -> Dict[str, Any]:
        """Generates executive daily briefing summary."""
        now = datetime.now()
        date_str = now.strftime("%A, %B %d, %Y")
        time_str = now.strftime("%I:%M %p")

        today_iso = now.date().isoformat()
        pending_tasks = [t for t in self.tasks if t.status in (TaskStatus.TODO, TaskStatus.IN_PROGRESS)]
        today_tasks = [t for t in pending_tasks if t.due_date and t.due_date.startswith(today_iso)]
        high_prio_tasks = [t for t in pending_tasks if t.priority in (TaskPriority.HIGH, TaskPriority.URGENT)]

        upcoming_reminders = [r for r in self.reminders if r.status == ReminderStatus.PENDING]
        active_timers = [tm for tm in self.timers if tm.status == TimerStatus.RUNNING]
        recent_notes = self.notes[-3:]

        briefing_text = (
            f"Good day! Here is your Daily Briefing for {date_str} ({time_str}):\n\n"
            f"- Pending Tasks: {len(pending_tasks)} ({len(today_tasks)} due today, {len(high_prio_tasks)} high priority)\n"
            f"- Active Reminders: {len(upcoming_reminders)}\n"
            f"- Running Timers: {len(active_timers)}\n"
            f"- Total Notes Saved: {len(self.notes)}\n"
        )

        return {
            "date": date_str,
            "time": time_str,
            "briefing_text": briefing_text,
            "pending_tasks_count": len(pending_tasks),
            "today_tasks": [t.model_dump() for t in today_tasks],
            "high_priority_tasks": [t.model_dump() for t in high_prio_tasks],
            "upcoming_reminders": [r.model_dump() for r in upcoming_reminders],
            "running_timers": [tm.model_dump() for tm in active_timers],
            "recent_notes": [n.model_dump() for n in recent_notes],
        }


assistant_service = AssistantService()
