import hashlib
import hmac
import json
import secrets
import threading
import time
from typing import Any, Dict


class OneTimeApprovalStore:
    """Short-lived, single-use approvals bound to an action and exact arguments."""

    def __init__(self, ttl_seconds: int = 300, max_pending: int = 512):
        self.ttl_seconds = ttl_seconds
        self.max_pending = max_pending
        self._pending: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _fingerprint(action: str, arguments: Dict[str, Any]) -> bytes:
        payload = json.dumps(
            {"action": action, "arguments": arguments},
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        return hashlib.sha256(payload).digest()

    def issue(self, action: str, arguments: Dict[str, Any]) -> str:
        now = time.time()
        fingerprint = self._fingerprint(action, arguments)
        with self._lock:
            self._pending = {
                token: entry for token, entry in self._pending.items()
                if entry["expires_at"] >= now
            }
            while len(self._pending) >= self.max_pending:
                self._pending.pop(next(iter(self._pending)))
            token = secrets.token_urlsafe(32)
            self._pending[token] = {
                "fingerprint": fingerprint,
                "expires_at": now + self.ttl_seconds,
            }
        return token

    def consume(self, token: str, action: str, arguments: Dict[str, Any]) -> bool:
        with self._lock:
            entry = self._pending.pop(token, None)
        if not entry or entry["expires_at"] < time.time():
            return False
        expected = self._fingerprint(action, arguments)
        return hmac.compare_digest(entry["fingerprint"], expected)
