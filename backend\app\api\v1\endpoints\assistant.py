from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.assistant.assistant_service import assistant_service
from app.assistant.models import Task, Reminder, Timer, Note

router = APIRouter()


class TaskCreatePayload(BaseModel):
    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(default="", description="Detailed description")
    priority: Optional[str] = Field(default="MEDIUM", description="LOW, MEDIUM, HIGH, URGENT")
    due_date: Optional[str] = Field(default=None, description="Due date string")


class TaskUpdatePayload(BaseModel):
    status: str = Field(..., description="TODO, IN_PROGRESS, COMPLETED, CANCELLED")


class ReminderCreatePayload(BaseModel):
    text: str = Field(..., description="Reminder text")
    remind_at: str = Field(..., description="Target time string or ISO string")


class TimerCreatePayload(BaseModel):
    duration_minutes: Optional[int] = None
    duration_seconds: Optional[int] = None
    label: Optional[str] = "Timer"


class NoteCreatePayload(BaseModel):
    title: str = Field(..., description="Note title")
    content: str = Field(..., description="Note content")
    tags: Optional[List[str]] = Field(default=None, description="List of tags")


# --- TASKS ENDPOINTS ---
@router.get("/tasks")
async def get_tasks(status: Optional[str] = None):
    tasks = assistant_service.list_tasks(status_filter=status)
    return {
        "success": True,
        "count": len(tasks),
        "tasks": [t.model_dump() for t in tasks]
    }


@router.post("/tasks")
async def create_task(payload: TaskCreatePayload):
    task = await assistant_service.create_task(
        title=payload.title,
        description=payload.description or "",
        priority=payload.priority or "MEDIUM",
        due_date=payload.due_date
    )
    return {
        "success": True,
        "task": task.model_dump()
    }


@router.put("/tasks/{task_id}")
async def update_task(task_id: str, payload: TaskUpdatePayload):
    updated = await assistant_service.update_task_status(task_id, payload.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "success": True,
        "task": updated.model_dump()
    }


@router.delete("/tasks/{task_id}")
async def delete_task(task_id: str):
    deleted = await assistant_service.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "success": True,
        "message": f"Task {task_id} deleted."
    }


# --- REMINDERS ENDPOINTS ---
@router.get("/reminders")
async def get_reminders(pending_only: bool = True):
    reminders = assistant_service.list_reminders(pending_only=pending_only)
    return {
        "success": True,
        "count": len(reminders),
        "reminders": [r.model_dump() for r in reminders]
    }


@router.post("/reminders")
async def create_reminder(payload: ReminderCreatePayload):
    reminder = await assistant_service.create_reminder(text=payload.text, remind_at_iso=payload.remind_at)
    return {
        "success": True,
        "reminder": reminder.model_dump()
    }


@router.post("/reminders/{reminder_id}/dismiss")
async def dismiss_reminder(reminder_id: str):
    reminder = await assistant_service.dismiss_reminder(reminder_id)
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found or already dismissed")
    return {"success": True, "reminder": reminder.model_dump()}


# --- TIMERS ENDPOINTS ---
@router.get("/timers")
async def get_timers(running_only: bool = True):
    timers = assistant_service.list_timers(running_only=running_only)
    return {
        "success": True,
        "count": len(timers),
        "timers": [tm.model_dump() for tm in timers]
    }


@router.post("/timers")
async def set_timer(payload: TimerCreatePayload):
    total_sec = (payload.duration_seconds or 0) + ((payload.duration_minutes or 0) * 60)
    if total_sec <= 0:
        total_sec = 600
    timer = await assistant_service.set_timer(duration_seconds=total_sec, label=payload.label or "Timer")
    return {
        "success": True,
        "timer": timer.model_dump()
    }


# --- NOTES ENDPOINTS ---
@router.get("/notes")
async def get_notes(query: Optional[str] = None):
    notes = assistant_service.list_notes(query=query)
    return {
        "success": True,
        "count": len(notes),
        "notes": [n.model_dump() for n in notes]
    }


@router.post("/notes")
async def create_note(payload: NoteCreatePayload):
    note = await assistant_service.create_note(title=payload.title, content=payload.content, tags=payload.tags)
    return {
        "success": True,
        "note": note.model_dump()
    }


# --- DAILY BRIEFING ENDPOINT ---
@router.get("/briefing")
async def get_briefing():
    briefing = assistant_service.get_daily_briefing()
    return {
        "success": True,
        "briefing": briefing
    }
