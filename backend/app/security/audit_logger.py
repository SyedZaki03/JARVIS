import os
import json
import re
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
from pydantic import BaseModel, Field
from app.core.logger import logger
from app.db.mongo import db_manager


class AuditRecord(BaseModel):
    """Structured security audit record."""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    user_command: Optional[str] = None
    selected_tool: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    permission: str  # SAFE, CONFIRM_REQUIRED, DANGEROUS
    approval: str    # AUTO_APPROVED, USER_APPROVED, USER_REJECTED, KILL_SWITCH_BLOCKED, SYSTEM_BLOCKED
    result: str      # SUCCESS, FAILED, DENIED, BLOCKED, CANCELLED
    details: Optional[str] = None


class AuditLogger:
    """Audit logger managing persistent security logs with strict credential sanitization."""

    SENSITIVE_KEYS = ("password", "pass", "token", "api_key", "secret", "auth", "credential", "private_key", "bearer", "uri", "connection_string")

    def __init__(self, log_dir: Optional[str] = None):
        if log_dir is None:
            log_dir = str(Path(__file__).parent.parent.parent / "data")
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / "audit_logs.json"
        self._memory_records: List[AuditRecord] = []
        self._load_file_logs()

    def _sanitize_payload(self, obj: Any) -> Any:
        """Recursively sanitizes parameter dictionaries to strip any sensitive values."""
        if isinstance(obj, dict):
            sanitized = {}
            for key, val in obj.items():
                if any(sk in key.lower() for sk in self.SENSITIVE_KEYS):
                    sanitized[key] = "[REDACTED_CREDENTIAL]"
                else:
                    sanitized[key] = self._sanitize_payload(val)
            return sanitized
        elif isinstance(obj, list):
            return [self._sanitize_payload(item) for item in obj]
        elif isinstance(obj, str):
            # Scrub common inline credentials while retaining useful audit context.
            value = re.sub(
                r"(?i)(mongodb(?:\+srv)?://[^:/\s]+:)[^@/\s]+(@)",
                r"\1[REDACTED]\2",
                obj,
            )
            value = re.sub(
                r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*",
                r"\1[REDACTED]",
                value,
            )
            value = re.sub(
                r"(?i)\b(api[_-]?key|password|passwd|secret|access[_-]?token|client[_-]?secret)\s*([=:])\s*([^\s,;]+)",
                r"\1\2[REDACTED]",
                value,
            )
            return value
        return obj

    def _load_file_logs(self) -> None:
        """Loads historical audit records from JSON file on disk."""
        if self.log_file.exists():
            try:
                content = self.log_file.read_text(encoding="utf-8")
                if content.strip():
                    data = json.loads(content)
                    self._memory_records = [AuditRecord(**item) for item in data]
            except Exception as e:
                logger.error(f"Failed to load audit logs from disk: {e}")

    def _persist_file_logs(self) -> None:
        """Saves memory audit logs to disk."""
        try:
            dumpable = [rec.model_dump() for rec in self._memory_records]
            self.log_file.write_text(json.dumps(dumpable, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to persist audit logs to disk: {e}")

    async def log_event(
        self,
        selected_tool: str,
        parameters: Dict[str, Any],
        permission: str,
        approval: str,
        result: str,
        user_command: Optional[str] = None,
        details: Optional[str] = None
    ) -> AuditRecord:
        """Creates, sanitizes, and records an audit log entry."""
        sanitized_params = self._sanitize_payload(parameters)
        sanitized_cmd = self._sanitize_payload(user_command) if isinstance(user_command, str) else user_command

        record = AuditRecord(
            timestamp=datetime.now().isoformat(),
            user_command=sanitized_cmd,
            selected_tool=selected_tool,
            parameters=sanitized_params,
            permission=permission,
            approval=approval,
            result=result,
            details=self._sanitize_payload(details) if details else details
        )

        self._memory_records.append(record)
        self._persist_file_logs()

        # Mongo DB async persistence if available
        try:
            if db_manager and db_manager.db is not None:
                await db_manager.db["audit_logs"].insert_one(record.model_dump())
        except Exception as e:
            logger.warning("MongoDB audit log insert skipped (%s)", type(e).__name__)

        logger.info(
            f"Audit Log [{record.timestamp}] Tool: '{selected_tool}' | Permission: {permission} | "
            f"Approval: {approval} | Result: {result}"
        )
        return record

    def get_history(self, limit: int = 50, tool_filter: Optional[str] = None) -> List[AuditRecord]:
        """Retrieves audit records with optional tool filtering."""
        records = self._memory_records
        if tool_filter:
            records = [r for r in records if r.selected_tool.lower() == tool_filter.lower()]
        return records[-limit:]


audit_logger = AuditLogger()
