import time
import asyncio
import threading
from datetime import datetime
from typing import Optional
from app.core.logger import logger
from app.assistant.assistant_service import assistant_service
from app.assistant.models import ReminderStatus, TimerStatus


class AssistantScheduler:
    """Background scheduler verifying due reminders and expiring timers every 2 seconds."""

    def __init__(self, check_interval: float = 2.0):
        self.check_interval = check_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Starts the scheduler thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info("Personal Assistant Background Scheduler started.")

    def stop(self) -> None:
        """Stops the scheduler loop."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None
        logger.info("Personal Assistant Background Scheduler stopped.")

    def _run_loop(self) -> None:
        """Periodic background evaluation loop."""
        while self._running:
            try:
                self.check_due_items()
            except Exception as e:
                logger.error(f"Error in AssistantScheduler tick: {e}")
            time.sleep(self.check_interval)

    def check_due_items(self) -> None:
        """Checks pending reminders and timers against current local system time."""
        now_iso = datetime.now().isoformat()

        # 1. Check due Reminders
        for reminder in assistant_service.reminders:
            if reminder.status == ReminderStatus.PENDING and reminder.remind_at <= now_iso:
                reminder.status = ReminderStatus.TRIGGERED
                assistant_service._save_to_disk()
                logger.warning(
                    f"🔔 REMINDER TRIGGERED: '{reminder.text}' (Scheduled for {reminder.remind_at})"
                )

        # 2. Check expiring Timers
        for timer in assistant_service.timers:
            if timer.status == TimerStatus.RUNNING and timer.end_time <= now_iso:
                timer.status = TimerStatus.EXPIRED
                assistant_service._save_to_disk()
                logger.warning(
                    f"⏱️ TIMER EXPIRED: '{timer.label}' ({timer.duration_seconds}s countdown completed)"
                )


assistant_scheduler = AssistantScheduler()
