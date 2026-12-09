import os
import json
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from app.core.logger import logger
from app.db.mongo import db_manager

LOCAL_STORAGE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "workspace_configs.json")


class WorkspaceManager:
    """Manages developer workspace configurations with MongoDB persistence
    and local JSON fallback.
    """

    def __init__(self):
        self._ensure_local_dir()

    def _ensure_local_dir(self):
        os.makedirs(os.path.dirname(LOCAL_STORAGE_PATH), exist_ok=True)
        if not os.path.exists(LOCAL_STORAGE_PATH):
            default_workspaces = [
                {
                    "id": "ws-jarvis",
                    "name": "JARVIS",
                    "path": os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")),
                    "frontend_cmd": "npm run dev",
                    "backend_cmd": "python -m uvicorn app.main:app --port 8000",
                    "test_cmd": "pytest",
                    "lint_cmd": "flake8",
                    "description": "JARVIS AI Assistant Core Workspace",
                    "is_active": True,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                },
                {
                    "id": "ws-acina",
                    "name": "ACINA",
                    "path": os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "ACINA")),
                    "frontend_cmd": "npm run dev",
                    "backend_cmd": "python main.py",
                    "test_cmd": "pytest",
                    "lint_cmd": "flake8",
                    "description": "ACINA AI Contract System Workspace",
                    "is_active": False,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            ]
            try:
                with open(LOCAL_STORAGE_PATH, "w", encoding="utf-8") as f:
                    json.dump(default_workspaces, f, indent=2)
            except Exception as e:
                logger.error(f"Failed to write default workspaces JSON: {e}")

    def _read_local_workspaces(self) -> List[Dict[str, Any]]:
        self._ensure_local_dir()
        try:
            with open(LOCAL_STORAGE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read local workspaces file: {e}")
            return []

    def _write_local_workspaces(self, workspaces: List[Dict[str, Any]]) -> bool:
        self._ensure_local_dir()
        try:
            with open(LOCAL_STORAGE_PATH, "w", encoding="utf-8") as f:
                json.dump(workspaces, f, indent=2)
            return True
        except Exception as e:
            logger.error(f"Failed to save local workspaces file: {e}")
            return False

    async def list_workspaces(self) -> List[Dict[str, Any]]:
        """Returns all configured workspaces."""
        if db_manager.db is not None:
            try:
                cursor = db_manager.db["workspace_configs"].find({}, {"_id": 0})
                items = await cursor.to_list(length=100)
                if items:
                    return items
            except Exception as e:
                logger.warning(f"MongoDB query failed for workspace_configs: {e}")
        
        return self._read_local_workspaces()

    async def get_workspace(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Gets workspace by ID or Name (case-insensitive)."""
        workspaces = await self.list_workspaces()
        ident_lower = identifier.strip().lower()

        for ws in workspaces:
            if ws.get("id", "").lower() == ident_lower or ws.get("name", "").lower() == ident_lower:
                return ws
        return None

    async def get_active_workspace(self) -> Optional[Dict[str, Any]]:
        """Gets the currently active workspace."""
        workspaces = await self.list_workspaces()
        for ws in workspaces:
            if ws.get("is_active"):
                return ws
        return workspaces[0] if workspaces else None

    async def set_active_workspace(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Sets active workspace by ID or Name."""
        workspaces = await self.list_workspaces()
        ident_lower = identifier.strip().lower()
        target_ws = None

        for ws in workspaces:
            if ws.get("id", "").lower() == ident_lower or ws.get("name", "").lower() == ident_lower:
                ws["is_active"] = True
                target_ws = ws
            else:
                ws["is_active"] = False

        if target_ws:
            self._write_local_workspaces(workspaces)
            if db_manager.db is not None:
                try:
                    await db_manager.db["workspace_configs"].update_many({}, {"$set": {"is_active": False}})
                    await db_manager.db["workspace_configs"].update_one(
                        {"id": target_ws["id"]},
                        {"$set": {"is_active": True}}
                    )
                except Exception as e:
                    logger.warning(f"Failed to update active workspace in Mongo: {e}")
            return target_ws

        return None

    async def create_workspace(
        self,
        name: str,
        path: str,
        frontend_cmd: str = "npm run dev",
        backend_cmd: str = "python main.py",
        test_cmd: str = "npm test",
        lint_cmd: str = "npm run lint",
        description: str = ""
    ) -> Dict[str, Any]:
        """Creates a new workspace configuration."""
        ws_id = f"ws-{name.lower().replace(' ', '-')}-{uuid.uuid4().hex[:4]}"
        now = datetime.now(timezone.utc).isoformat()

        new_ws = {
            "id": ws_id,
            "name": name.strip(),
            "path": os.path.abspath(path.strip()),
            "frontend_cmd": frontend_cmd.strip(),
            "backend_cmd": backend_cmd.strip(),
            "test_cmd": test_cmd.strip(),
            "lint_cmd": lint_cmd.strip(),
            "description": description.strip(),
            "is_active": False,
            "created_at": now,
            "updated_at": now,
        }

        workspaces = self._read_local_workspaces()
        workspaces.append(new_ws)
        self._write_local_workspaces(workspaces)

        if db_manager.db is not None:
            try:
                await db_manager.db["workspace_configs"].insert_one(new_ws)
            except Exception as e:
                logger.warning(f"Failed to insert workspace in Mongo: {e}")

        logger.info(f"Created workspace: '{name}' at '{path}'")
        return new_ws

    async def update_workspace(self, identifier: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Updates an existing workspace."""
        workspaces = self._read_local_workspaces()
        ident_lower = identifier.strip().lower()
        target_ws = None

        for ws in workspaces:
            if ws.get("id", "").lower() == ident_lower or ws.get("name", "").lower() == ident_lower:
                for k, v in update_data.items():
                    if k in ["name", "path", "frontend_cmd", "backend_cmd", "test_cmd", "lint_cmd", "description", "is_active"]:
                        ws[k] = v
                ws["updated_at"] = datetime.now(timezone.utc).isoformat()
                target_ws = ws
                break

        if target_ws:
            self._write_local_workspaces(workspaces)
            if db_manager.db is not None:
                try:
                    clean_update = {k: v for k, v in target_ws.items() if k != "_id"}
                    await db_manager.db["workspace_configs"].replace_one(
                        {"id": target_ws["id"]},
                        clean_update,
                        upsert=True
                    )
                except Exception as e:
                    logger.warning(f"Failed to update workspace in Mongo: {e}")
            return target_ws

        return None

    async def delete_workspace(self, identifier: str) -> bool:
        """Deletes a workspace by ID or Name."""
        workspaces = self._read_local_workspaces()
        ident_lower = identifier.strip().lower()
        initial_count = len(workspaces)

        filtered = [ws for ws in workspaces if not (ws.get("id", "").lower() == ident_lower or ws.get("name", "").lower() == ident_lower)]

        if len(filtered) < initial_count:
            self._write_local_workspaces(filtered)
            if db_manager.db is not None:
                try:
                    await db_manager.db["workspace_configs"].delete_many(
                        {"$or": [{"id": ident_lower}, {"name": {"$regex": f"^{ident_lower}$", "$options": "i"}}]}
                    )
                except Exception as e:
                    logger.warning(f"Failed to delete workspace in Mongo: {e}")
            return True

        return False


workspace_manager = WorkspaceManager()
