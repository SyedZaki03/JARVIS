from enum import Enum
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
import uuid


class TaskPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class TaskStatus(str, Enum):
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class Task(BaseModel):
    """Personal Task item."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str
    description: str = ""
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.TODO
    due_date: Optional[str] = None  # ISO format string (e.g. 2026-09-10T20:00:00)
    created_date: str = Field(default_factory=lambda: datetime.now().isoformat())


class ReminderStatus(str, Enum):
    PENDING = "PENDING"
    TRIGGERED = "TRIGGERED"
    DISMISSED = "DISMISSED"


class Reminder(BaseModel):
    """Scheduled Reminder item."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    text: str
    remind_at: str  # ISO datetime string when reminder should fire
    status: ReminderStatus = ReminderStatus.PENDING
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class TimerStatus(str, Enum):
    RUNNING = "RUNNING"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class Timer(BaseModel):
    """Countdown Timer item."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    label: str = "Timer"
    duration_seconds: int
    start_time: str = Field(default_factory=lambda: datetime.now().isoformat())
    end_time: str  # Calculated ISO datetime string
    status: TimerStatus = TimerStatus.RUNNING


class Note(BaseModel):
    """Personal Note item."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str
    content: str
    tags: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
