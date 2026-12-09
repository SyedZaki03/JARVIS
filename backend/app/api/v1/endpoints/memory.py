from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.db.memory_store import memory_store
from app.core.logger import logger

router = APIRouter()


class MemoryCreateRequest(BaseModel):
    category: str = Field("fact", description="Category: 'fact', 'preference', 'long_term', 'task', 'conversation'")
    content: str = Field(..., description="Memory content description")
    key: Optional[str] = None
    value: Optional[str] = None
    source: str = "manual_input"


class MemoryResponse(BaseModel):
    success: bool = True
    message: str
    data: Optional[Any] = None


@router.get("", response_model=Dict[str, Any])
async def list_memories(
    category: Optional[str] = Query(None, description="Category filter"),
    query: Optional[str] = Query(None, description="Search term filter")
):
    """Retrieves all stored persistent memories."""
    memories = await memory_store.get_memories(category=category, search_query=query)
    return {
        "success": True,
        "count": len(memories),
        "memories": memories
    }


@router.post("", response_model=Dict[str, Any])
async def add_memory(req: MemoryCreateRequest):
    """Manually records a new persistent memory item."""
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="Memory content cannot be empty.")

    item = await memory_store.add_memory(
        category=req.category,
        content=req.content,
        key=req.key,
        value=req.value,
        source=req.source
    )
    return {
        "success": True,
        "message": f"Memory saved under category '{item['category']}'",
        "memory": item
    }


@router.delete("/{memory_id}", response_model=Dict[str, Any])
async def delete_memory(memory_id: str):
    """Deletes a specific memory item by ID."""
    deleted = await memory_store.delete_memory(memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Memory item with ID '{memory_id}' not found.")

    return {
        "success": True,
        "message": f"Memory '{memory_id}' deleted successfully.",
        "deleted_id": memory_id
    }


@router.delete("", response_model=Dict[str, Any])
async def clear_all_memories():
    """Clears all stored persistent memories."""
    count = await memory_store.clear_memories()
    return {
        "success": True,
        "message": f"Cleared all {count} persistent memories.",
        "count": count
    }
