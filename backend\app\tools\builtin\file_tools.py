import os
import glob
from typing import Type, Any, Optional, List
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel
from app.tools.base import BaseTool, ToolResult


# --- Tool 3: get_current_directory ---
class GetCurrentDirectoryArgs(BaseModel):
    pass


class GetCurrentDirectoryTool(BaseTool):
    """Tool to retrieve active working directory path."""

    @property
    def name(self) -> str:
        return "get_current_directory"

    @property
    def description(self) -> str:
        return "Get the current working directory path of the system environment."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return GetCurrentDirectoryArgs

    async def execute(self, **kwargs: Any) -> ToolResult:
        cwd = os.getcwd()
        return ToolResult(
            success=True,
            message=f"Current working directory is: {cwd}",
            data={"current_directory": cwd}
        )


# --- Tool 4: list_directory ---
class ListDirectoryArgs(BaseModel):
    directory_path: Optional[str] = Field(
        default=None,
        description="Optional absolute or relative target directory path. Defaults to current directory if omitted."
    )


class ListDirectoryTool(BaseTool):
    """Tool to list files and folders inside a specified directory."""

    @property
    def name(self) -> str:
        return "list_directory"

    @property
    def description(self) -> str:
        return "List files, subdirectories, sizes, and item counts inside a specified target directory path."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ListDirectoryArgs

    async def execute(self, directory_path: Optional[str] = None, **kwargs: Any) -> ToolResult:
        target_path = directory_path or os.getcwd()

        if not os.path.exists(target_path):
            return ToolResult(
                success=False,
                message=f"Directory path does not exist: '{target_path}'",
                error="Path not found"
            )

        if not os.path.isdir(target_path):
            return ToolResult(
                success=False,
                message=f"Path is a file, not a directory: '{target_path}'",
                error="Not a directory"
            )

        try:
            items: List[dict] = []
            for entry in os.scandir(target_path):
                stat = entry.stat()
                items.append({
                    "name": entry.name,
                    "is_directory": entry.is_dir(),
                    "size_bytes": stat.st_size if not entry.is_dir() else 0,
                    "path": os.path.abspath(entry.path)
                })

            items.sort(key=lambda x: (not x["is_directory"], x["name"].lower()))

            return ToolResult(
                success=True,
                message=f"Listed {len(items)} items in '{target_path}'",
                data={
                    "directory_path": os.path.abspath(target_path),
                    "total_items": len(items),
                    "items": items
                }
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to list directory contents: {str(e)}",
                error=str(e)
            )


# --- Tool 5: search_files ---
class SearchFilesArgs(BaseModel):
    query: str = Field(..., description="Keyword or filename pattern to search for")
    root_path: Optional[str] = Field(
        default=None,
        description="Optional root directory path to search within. Defaults to current directory."
    )
    max_results: int = Field(default=25, description="Maximum number of search results to return")


class SearchFilesTool(BaseTool):
    """Tool to search for files matching a keyword/query pattern in a directory tree."""

    @property
    def name(self) -> str:
        return "search_files"

    @property
    def description(self) -> str:
        return "Search for files and directories matching a keyword, project name, or file pattern within a target root folder."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return SearchFilesArgs

    async def execute(
        self,
        query: str,
        root_path: Optional[str] = None,
        max_results: int = 25,
        **kwargs: Any
    ) -> ToolResult:
        search_root = root_path or os.getcwd()
        query_lower = query.lower()

        if not os.path.exists(search_root):
            return ToolResult(
                success=False,
                message=f"Search root path does not exist: '{search_root}'",
                error="Path not found"
            )

        matches: List[dict] = []
        try:
            for root, dirs, files in os.walk(search_root):
                # Search directory names
                for d in dirs:
                    if query_lower in d.lower():
                        full_path = os.path.join(root, d)
                        matches.append({
                            "name": d,
                            "is_directory": True,
                            "path": os.path.abspath(full_path)
                        })
                        if len(matches) >= max_results:
                            break

                if len(matches) >= max_results:
                    break

                # Search file names
                for f in files:
                    if query_lower in f.lower():
                        full_path = os.path.join(root, f)
                        stat = os.stat(full_path)
                        matches.append({
                            "name": f,
                            "is_directory": False,
                            "size_bytes": stat.st_size,
                            "path": os.path.abspath(full_path)
                        })
                        if len(matches) >= max_results:
                            break

                if len(matches) >= max_results:
                    break

            return ToolResult(
                success=True,
                message=f"Found {len(matches)} matches for '{query}' in '{search_root}'",
                data={
                    "query": query,
                    "search_root": os.path.abspath(search_root),
                    "total_matches": len(matches),
                    "matches": matches
                }
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Error searching files: {str(e)}",
                error=str(e)
            )
