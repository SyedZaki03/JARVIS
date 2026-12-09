import os
import shutil
from pathlib import Path
from typing import Type, Any, Optional
from pydantic import BaseModel, Field
from app.security.permissions import PermissionLevel
from app.tools.base import BaseTool, ToolResult


# --- Tool 1: create_file ---
class CreateFileArgs(BaseModel):
    file_path: str = Field(..., description="Target file path to create (e.g. 'notes.txt', 'C:\\Users\\Public\\doc.md')")
    content: Optional[str] = Field(default="", description="Text content to write into the new file")


class CreateFileTool(BaseTool):
    """Tool to create a file with specified text content."""

    @property
    def name(self) -> str:
        return "create_file"

    @property
    def description(self) -> str:
        return "Create a file at a target path with specified text content."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CreateFileArgs

    async def execute(self, file_path: str, content: Optional[str] = "", **kwargs: Any) -> ToolResult:
        try:
            target = Path(file_path).resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            # Never silently replace an existing user file.
            with target.open("x", encoding="utf-8") as output:
                output.write(content or "")
            return ToolResult(
                success=True,
                message=f"File successfully created at '{target}' ({len(content or '')} bytes).",
                data={"file_path": str(target), "size_bytes": len(content or '')}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to create file at '{file_path}': {str(e)}",
                error=str(e)
            )


# --- Tool 2: create_folder ---
class CreateFolderArgs(BaseModel):
    folder_path: str = Field(..., description="Target directory path to create (e.g. 'JarvisTest', 'C:\\Projects\\NewApp')")


class CreateFolderTool(BaseTool):
    """Tool to create a new folder directory."""

    @property
    def name(self) -> str:
        return "create_folder"

    @property
    def description(self) -> str:
        return "Create a new folder or directory path."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CreateFolderArgs

    async def execute(self, folder_path: str, **kwargs: Any) -> ToolResult:
        try:
            target = Path(folder_path).resolve()
            target.mkdir(parents=True, exist_ok=True)
            return ToolResult(
                success=True,
                message=f"Folder successfully created at '{target}'.",
                data={"folder_path": str(target)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to create folder '{folder_path}': {str(e)}",
                error=str(e)
            )


# --- Tool 3: copy_file ---
class CopyFileArgs(BaseModel):
    source_path: str = Field(..., description="Source file or directory path")
    destination_path: str = Field(..., description="Destination target path")


class CopyFileTool(BaseTool):
    """Tool to copy a file or directory tree."""

    @property
    def name(self) -> str:
        return "copy_file"

    @property
    def description(self) -> str:
        return "Copy a file or directory from a source path to a destination path."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return CopyFileArgs

    async def execute(self, source_path: str, destination_path: str, **kwargs: Any) -> ToolResult:
        try:
            src = Path(source_path).resolve()
            dst = Path(destination_path).resolve()

            if not src.exists():
                return ToolResult(
                    success=False,
                    message=f"Source path does not exist: '{src}'",
                    error="Source not found"
                )

            if dst.exists():
                return ToolResult(
                    success=False,
                    message=f"Destination already exists; refusing to overwrite: '{dst}'",
                    error="Destination exists"
                )
            if src.is_dir() and (dst == src or src in dst.parents):
                return ToolResult(
                    success=False,
                    message="Cannot copy a directory into itself or one of its subdirectories.",
                    error="Invalid destination"
                )

            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

            return ToolResult(
                success=True,
                message=f"Copied '{src}' to '{dst}' successfully.",
                data={"source": str(src), "destination": str(dst)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to copy '{source_path}' to '{destination_path}': {str(e)}",
                error=str(e)
            )


# --- Tool 4: move_file ---
class MoveFileArgs(BaseModel):
    source_path: str = Field(..., description="Source file or directory path")
    destination_path: str = Field(..., description="Destination target path")


class MoveFileTool(BaseTool):
    """Tool to move a file or directory."""

    @property
    def name(self) -> str:
        return "move_file"

    @property
    def description(self) -> str:
        return "Move a file or directory from a source path to a destination path."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return MoveFileArgs

    async def execute(self, source_path: str, destination_path: str, **kwargs: Any) -> ToolResult:
        try:
            src = Path(source_path).resolve()
            dst = Path(destination_path).resolve()

            if not src.exists():
                return ToolResult(
                    success=False,
                    message=f"Source path does not exist: '{src}'",
                    error="Source not found"
                )

            if dst.exists():
                return ToolResult(
                    success=False,
                    message=f"Destination already exists; refusing to overwrite: '{dst}'",
                    error="Destination exists"
                )
            if src.is_dir() and (dst == src or src in dst.parents):
                return ToolResult(
                    success=False,
                    message="Cannot move a directory into itself or one of its subdirectories.",
                    error="Invalid destination"
                )

            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))

            return ToolResult(
                success=True,
                message=f"Moved '{src}' to '{dst}' successfully.",
                data={"source": str(src), "destination": str(dst)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to move '{source_path}' to '{destination_path}': {str(e)}",
                error=str(e)
            )


# --- Tool 5: rename_file ---
class RenameFileArgs(BaseModel):
    current_path: str = Field(..., description="Current path of the file or directory")
    new_name: str = Field(..., description="New file or directory name")


class RenameFileTool(BaseTool):
    """Tool to rename a file or directory."""

    @property
    def name(self) -> str:
        return "rename_file"

    @property
    def description(self) -> str:
        return "Rename an existing file or directory."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.CONFIRM_REQUIRED

    @property
    def args_schema(self) -> Type[BaseModel]:
        return RenameFileArgs

    async def execute(self, current_path: str, new_name: str, **kwargs: Any) -> ToolResult:
        try:
            src = Path(current_path).resolve()
            if not src.exists():
                return ToolResult(
                    success=False,
                    message=f"Target path does not exist: '{src}'",
                    error="Path not found"
                )

            if not new_name.strip() or Path(new_name).name != new_name or new_name in (".", ".."):
                return ToolResult(
                    success=False,
                    message="New name must be a single file or folder name, without a path.",
                    error="Invalid name"
                )
            dst = src.parent / new_name
            if dst.exists():
                return ToolResult(
                    success=False,
                    message=f"A file or folder already exists at '{dst}'.",
                    error="Destination exists"
                )
            os.rename(src, dst)

            return ToolResult(
                success=True,
                message=f"Renamed '{src.name}' to '{new_name}' successfully.",
                data={"old_path": str(src), "new_path": str(dst)}
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to rename '{current_path}': {str(e)}",
                error=str(e)
            )


# --- Tool 6: read_file ---
class ReadFileArgs(BaseModel):
    file_path: str = Field(..., description="Target file path to read")
    max_chars: int = Field(default=5000, description="Maximum characters to read")


class ReadFileTool(BaseTool):
    """Tool to safely read text content from a file."""

    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return "Read text content from a file path."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.SAFE

    @property
    def args_schema(self) -> Type[BaseModel]:
        return ReadFileArgs

    async def execute(self, file_path: str, max_chars: int = 5000, **kwargs: Any) -> ToolResult:
        try:
            target = Path(file_path).resolve()
            if not target.exists():
                return ToolResult(
                    success=False,
                    message=f"File not found: '{target}'",
                    error="File not found"
                )

            if target.is_dir():
                return ToolResult(
                    success=False,
                    message=f"Target is a directory, not a file: '{target}'",
                    error="Is directory"
                )

            content = target.read_text(encoding="utf-8", errors="replace")
            truncated = content[:max_chars]
            was_truncated = len(content) > max_chars

            return ToolResult(
                success=True,
                message=f"Read {len(truncated)} characters from '{target.name}'.",
                data={
                    "file_name": target.name,
                    "file_path": str(target),
                    "total_length": len(content),
                    "content": truncated,
                    "was_truncated": was_truncated
                }
            )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to read file '{file_path}': {str(e)}",
                error=str(e)
            )


# --- Tool 7: delete_file ---
class DeleteFileArgs(BaseModel):
    file_path: str = Field(..., description="Target file path to permanently delete")


class DeleteFileTool(BaseTool):
    """Tool to permanently delete a target file. DANGEROUS action requiring explicit approval."""

    @property
    def name(self) -> str:
        return "delete_file"

    @property
    def description(self) -> str:
        return "Permanently delete a target file from disk."

    @property
    def permission_level(self) -> PermissionLevel:
        return PermissionLevel.DANGEROUS

    @property
    def args_schema(self) -> Type[BaseModel]:
        return DeleteFileArgs

    async def execute(self, file_path: str, **kwargs: Any) -> ToolResult:
        try:
            target = Path(file_path).resolve()
            if not target.exists():
                return ToolResult(
                    success=False,
                    message=f"Cannot delete. File not found: '{target}'",
                    error="File not found"
                )

            if target.is_dir():
                shutil.rmtree(target)
                return ToolResult(
                    success=True,
                    message=f"Successfully deleted directory tree '{target}'.",
                    data={"file_path": str(target), "is_dir": True}
                )
            else:
                target.unlink()
                return ToolResult(
                    success=True,
                    message=f"Successfully deleted file '{target}'.",
                    data={"file_path": str(target), "is_dir": False}
                )
        except Exception as e:
            return ToolResult(
                success=False,
                message=f"Failed to delete '{file_path}': {str(e)}",
                error=str(e)
            )

