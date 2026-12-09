import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.core.logger import logger
from app.db.mongo import db_manager


def sanitize_privacy(text: str) -> str:
    """Redacts sensitive information like passwords, API keys, tokens, and secret headers."""
    if not text:
        return text

    # Redact API keys, JWT tokens, Bearer tokens, passwords
    text = re.sub(r'(api[_\-]?key|secret|password|passwd|token|bearer)\s*[:=]\s*["\']?[a-zA-Z0-9_\-\.]{8,}["\']?', r'\1: [REDACTED_SENSITIVE]', text, flags=re.IGNORECASE)
    text = re.sub(r'eyJ[a-zA-Z0-9_\-]{10,}\.[a-zA-Z0-9_\-]{10,}\.[a-zA-Z0-9_\-]{10,}', '[REDACTED_JWT_TOKEN]', text)
    text = re.sub(r'sk-[a-zA-Z0-9]{20,}', '[REDACTED_API_KEY]', text)
    return text


class PersistentMemoryStore:
    """Persistent Memory Engine supporting MongoDB Async Motor database operations
    with seamless local file JSON persistence fallback.
    
    Categories:
    - preference (e.g. theme preference, UI settings)
    - fact (e.g. project details, facts about user)
    - long_term (e.g. strategic instructions, long term goals)
    - task (e.g. active tasks and step history)
    - conversation (e.g. chat summaries)
    """

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.file_path = self.data_dir / "jarvis_memory.json"
        self._local_store: Dict[str, List[Dict[str, Any]]] = {
            "users": [],
            "conversations": [],
            "messages": [],
            "memories": [],
            "tasks": [],
            "audit_logs": [],
            "workspace_configs": []
        }
        self._load_local_file()

    def _load_local_file(self) -> None:
        """Loads persistent JSON storage from disk if present."""
        if self.file_path.exists():
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for k in self._local_store.keys():
                        if k in data and isinstance(data[k], list):
                            self._local_store[k] = data[k]
                logger.info(f"Loaded {len(self._local_store['memories'])} persistent memories from local JSON file.")
            except Exception as e:
                logger.error(f"Failed to parse local memory file '{self.file_path}': {str(e)}")

    def _save_local_file(self) -> None:
        """Saves memory state to disk."""
        try:
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(self._local_store, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to write persistent memory file '{self.file_path}': {str(e)}")

    async def add_memory(
        self,
        category: str,
        content: str,
        key: Optional[str] = None,
        value: Optional[str] = None,
        source: str = "user_prompt"
    ) -> Dict[str, Any]:
        """Adds a memory item, scrubbing sensitive information before persisting."""
        clean_content = sanitize_privacy(content)
        clean_val = sanitize_privacy(value) if value else value

        memory_id = f"mem_{uuid.uuid4().hex[:8]}"
        timestamp = datetime.utcnow().isoformat() + "Z"

        item = {
            "id": memory_id,
            "category": category.lower(),
            "content": clean_content,
            "key": key,
            "value": clean_val,
            "source": source,
            "created_at": timestamp
        }

        # 1. MongoDB insertion if database connected
        if db_manager.db:
            try:
                await db_manager.db["memories"].insert_one(item.copy())
            except Exception as e:
                logger.warning(f"MongoDB memory insertion failed; utilizing file store: {str(e)}")

        # 2. Local JSON store insertion
        self._local_store["memories"].insert(0, item)
        self._save_local_file()
        logger.info(f"Stored persistent memory [{item['category']}]: '{clean_content}'")

        return item

    async def get_memories(
        self,
        category: Optional[str] = None,
        search_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Retrieves memories, optionally filtered by category or search term."""
        memories: List[Dict[str, Any]] = []

        if db_manager.db:
            try:
                query: Dict[str, Any] = {}
                if category:
                    query["category"] = category.lower()
                if search_query:
                    query["$or"] = [
                        {"content": {"$regex": search_query, "$options": "i"}},
                        {"key": {"$regex": search_query, "$options": "i"}},
                        {"value": {"$regex": search_query, "$options": "i"}}
                    ]
                cursor = db_manager.db["memories"].find(query).sort("created_at", -1)
                async for doc in cursor:
                    doc["_id"] = str(doc.get("_id", ""))
                    memories.append(doc)
                if memories:
                    return memories
            except Exception as e:
                logger.warning(f"MongoDB query failed; reading from local store: {str(e)}")

        # Fallback to local store
        filtered = self._local_store["memories"]
        if category:
            filtered = [m for m in filtered if m.get("category") == category.lower()]
        if search_query:
            sq = search_query.lower()
            filtered = [
                m for m in filtered
                if sq in m.get("content", "").lower()
                or (m.get("key") and sq in m.get("key", "").lower())
                or (m.get("value") and sq in m.get("value", "").lower())
            ]
        return filtered

    async def delete_memory(self, memory_id: str) -> bool:
        """Deletes a memory item by ID."""
        deleted = False

        if db_manager.db:
            try:
                res = await db_manager.db["memories"].delete_one({"id": memory_id})
                if res.deleted_count > 0:
                    deleted = True
            except Exception as e:
                logger.warning(f"MongoDB deletion failed: {str(e)}")

        original_count = len(self._local_store["memories"])
        self._local_store["memories"] = [m for m in self._local_store["memories"] if m.get("id") != memory_id]
        if len(self._local_store["memories"]) < original_count:
            deleted = True
            self._save_local_file()

        return deleted

    async def delete_latest_memory(self, category: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Deletes the most recently created memory item."""
        memories = await self.get_memories(category=category)
        if not memories:
            return None

        target = memories[0]
        success = await self.delete_memory(target["id"])
        return target if success else None

    async def clear_memories(self) -> int:
        """Clears all stored memories."""
        count = len(self._local_store["memories"])

        if db_manager.db:
            try:
                await db_manager.db["memories"].delete_many({})
            except Exception:
                pass

        self._local_store["memories"] = []
        self._save_local_file()
        logger.info(f"Cleared all {count} persistent memories.")
        return count

    async def get_memory_summary() -> str:
        """Generates a summary string of remembered user facts and preferences for AI context."""
        memories = await self.get_memories()
        if not memories:
            return "No persistent user memories recorded yet."

        facts = [m['content'] for m in memories if m.get('category') in ('fact', 'preference', 'long_term')]
        if not facts:
            return "No user preferences or key facts recorded."

        return "User Facts & Preferences:\n" + "\n".join(f"- {f}" for f in facts[:10])


memory_store = PersistentMemoryStore()
