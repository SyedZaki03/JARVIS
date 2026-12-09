from fastapi import APIRouter
from app.tools.registry import ToolRegistry

router = APIRouter()
# Instantiated registry container
tool_registry = ToolRegistry()


@router.get("/tools")
async def list_available_tools():
    """Lists registered tools and their permission classifications."""
    tools = tool_registry.list_tools()
    return {
        "count": len(tools),
        "tools": [
            {
                "name": tool.name,
                "description": tool.description,
                "permission_level": tool.permission_level.value,
                "schema": tool.args_schema.model_json_schema()
            }
            for tool in tools
        ]
    }
