from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from app.vision.screenshot_service import screenshot_service
from app.vision.vision_service import vision_service
from app.core.logger import logger

router = APIRouter()


class ScreenshotRequest(BaseModel):
    path: Optional[str] = None


class VisionAnalyzeRequest(BaseModel):
    prompt: Optional[str] = Field("What is on my screen?", description="Prompt or query for screen vision analysis")


@router.post("/screenshot", response_model=Dict[str, Any])
async def capture_screenshot(req: Optional[ScreenshotRequest] = None):
    """Captures a desktop screenshot."""
    try:
        path = req.path if req else None
        res = screenshot_service.capture_screenshot(output_path=path)
        return {
            "success": True,
            "message": f"Screenshot captured: {res['filename']}",
            "screenshot": res
        }
    except Exception as e:
        logger.error(f"Screenshot API error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_screen(req: Optional[VisionAnalyzeRequest] = None):
    """Captures desktop screenshot and performs vision inspection analysis."""
    try:
        prompt_text = req.prompt if (req and req.prompt) else "What is on my screen?"
        shot = screenshot_service.capture_screenshot()
        vision_res = await vision_service.analyze_screen(shot["filepath"], prompt=prompt_text)
        
        return {
            "success": True,
            "prompt": prompt_text,
            "screenshot": shot,
            "analysis": vision_res.get("analysis", ""),
            "provider": vision_res.get("provider", "LocalVision")
        }
    except Exception as e:
        logger.error(f"Vision Analysis API error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
