from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/health")
async def get_health():
    """Structured health check endpoint for JARVIS backend connection test."""
    return {
        "success": True,
        "service": settings.APP_NAME,
        "status": "online"
    }
