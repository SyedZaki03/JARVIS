from typing import Optional, Dict, Any, Type
from pydantic import BaseModel, Field
from app.tools.base import BaseTool, ToolResult
from app.security.permissions import PermissionLevel
from app.vision.screenshot_service import screenshot_service
from app.vision.vision_service import vision_service


# --- 1. Take Screenshot Tool ---
class TakeScreenshotInput(BaseModel):
    path: Optional[str] = Field(None, description="Optional target PNG file path for saving screenshot")


class TakeScreenshotTool(BaseTool):
    name: str = "take_screenshot"
    description: str = "Captures a desktop screenshot of the computer screen."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = TakeScreenshotInput

    async def execute(self, path: Optional[str] = None) -> ToolResult:
        try:
            res = screenshot_service.capture_screenshot(output_path=path)
            return ToolResult(
                success=True,
                message=f"Desktop screenshot captured successfully: '{res['filepath']}' ({res['width']}x{res['height']})",
                data=res
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to capture screenshot: {str(e)}", error=str(e))


# --- 2. Analyze Screen Tool ---
class AnalyzeScreenInput(BaseModel):
    prompt: Optional[str] = Field("What is on my screen?", description="Question or prompt for vision analysis (e.g. 'explain this error', 'what does this webpage show?')")


class AnalyzeScreenTool(BaseTool):
    name: str = "analyze_screen"
    description: str = "Inspects the computer screen using local computer vision and returns a detailed analysis."
    permission_level: PermissionLevel = PermissionLevel.SAFE
    args_schema: Type[BaseModel] = AnalyzeScreenInput

    async def execute(self, prompt: Optional[str] = "What is on my screen?") -> ToolResult:
        try:
            # 1. Take fresh desktop screenshot
            shot = screenshot_service.capture_screenshot()
            
            # 2. Analyze via VisionService
            user_prompt = prompt or "What is on my screen?"
            res = await vision_service.analyze_screen(shot["filepath"], prompt=user_prompt)
            
            analysis_text = res.get("analysis", "No vision analysis generated.")
            return ToolResult(
                success=True,
                message=f"Screen Vision Analysis Completed ({shot['filename']}):\n{analysis_text}",
                data={
                    "screenshot": shot,
                    "vision_result": res,
                    "analysis": analysis_text
                }
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to analyze screen: {str(e)}", error=str(e))
