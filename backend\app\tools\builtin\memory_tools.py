from typing import Optional, Dict, Any, Type
from pydantic import BaseModel, Field
from app.tools.base import BaseTool, ToolResult
from app.security.permissions import PermissionLevel
from app.db.memory_store import memory_store


# --- 1. Remember Fact / Preference Tool ---
class RememberFactInput(BaseModel):
    fact: str = Field(..., description="Fact, preference, or information to remember (e.g. 'I prefer dark themes', 'ACINA is my contract AI project')")
    category: str = Field("fact", description="Category of memory: 'fact', 'preference', 'long_term', 'task', or 'conversation'")
    key: Optional[str] = Field(None, description="Optional key descriptor (e.g. 'theme', 'project')")
    value: Optional[str] = Field(None, description="Optional value descriptor (e.g. 'dark', 'ACINA')")


class RememberFactTool(BaseTool):
    name: str = "remember_fact"
    description: str = "Stores an important user fact, preference, or long-term instruction in persistent memory."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = RememberFactInput

    async def execute(
        self,
        fact: str,
        category: str = "fact",
        key: Optional[str] = None,
        value: Optional[str] = None
    ) -> ToolResult:
        try:
            item = await memory_store.add_memory(
                category=category,
                content=fact,
                key=key,
                value=value,
                source="user_prompt"
            )
            return ToolResult(
                success=True,
                message=f"Successfully remembered: '{item['content']}' (Category: {item['category']})",
                data=item
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to save memory: {str(e)}", error=str(e))


# --- 2. Query Memory Tool ---
class QueryMemoryInput(BaseModel):
    query: Optional[str] = Field(None, description="Optional search term to filter memories (e.g. 'theme', 'project')")
    category: Optional[str] = Field(None, description="Optional category filter: 'fact', 'preference', 'long_term', 'task'")


class QueryMemoryTool(BaseTool):
    name: str = "query_memory"
    description: str = "Queries and retrieves stored user facts, preferences, and persistent memories."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = QueryMemoryInput

    async def execute(self, query: Optional[str] = None, category: Optional[str] = None) -> ToolResult:
        try:
            memories = await memory_store.get_memories(category=category, search_query=query)
            if not memories:
                return ToolResult(
                    success=True,
                    message="No matching persistent memories found.",
                    data={"memories": []}
                )

            formatted = "\n".join(f"• [{m['category'].upper()}] {m['content']} (Saved: {m['created_at'][:10]})" for m in memories[:15])
            return ToolResult(
                success=True,
                message=f"Retrieved {len(memories)} persistent memories:\n{formatted}",
                data={"memories": memories, "count": len(memories)}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to query memories: {str(e)}", error=str(e))


# --- 3. Forget Fact Tool ---
class ForgetFactInput(BaseModel):
    memory_id: Optional[str] = Field(None, description="Specific memory ID to delete (e.g. 'mem_123456')")
    search_term: Optional[str] = Field(None, description="Search term of fact/preference to forget (e.g. 'dark theme')")


class ForgetFactTool(BaseTool):
    name: str = "forget_fact"
    description: str = "Deletes a specific or most recently recorded memory from persistent store."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = ForgetFactInput

    async def execute(self, memory_id: Optional[str] = None, search_term: Optional[str] = None) -> ToolResult:
        try:
            if memory_id:
                deleted = await memory_store.delete_memory(memory_id)
                if deleted:
                    return ToolResult(success=True, message=f"Successfully deleted memory '{memory_id}'.")
                return ToolResult(success=False, message=f"Memory ID '{memory_id}' not found.")

            if search_term:
                memories = await memory_store.get_memories(search_query=search_term)
                if memories:
                    target = memories[0]
                    await memory_store.delete_memory(target["id"])
                    return ToolResult(success=True, message=f"Forgot memory: '{target['content']}'")

            # Default: forget latest memory
            latest = await memory_store.delete_latest_memory()
            if latest:
                return ToolResult(success=True, message=f"Forgot recent memory: '{latest['content']}'")

            return ToolResult(success=True, message="No memories found to forget.")
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to delete memory: {str(e)}", error=str(e))
