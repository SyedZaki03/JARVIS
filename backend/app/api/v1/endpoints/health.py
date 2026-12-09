from fastapi import APIRouter
import httpx
from app.core.config import settings
from app.db.mongo import db_manager

router = APIRouter()


@router.get("/health")
async def health_check():
    """Report local readiness without relying on an internet connection."""
    ollama_online = False
    installed_models = []
    ollama_error = None
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                ollama_online = True
                installed_models = [
                    item.get("name", "") for item in resp.json().get("models", [])
                    if item.get("name")
                ]
            else:
                ollama_error = f"Ollama returned HTTP {resp.status_code}"
    except Exception:
        ollama_online = False
        ollama_error = "Cannot reach local Ollama service"

    model = settings.OLLAMA_MODEL
    model_installed = any(
        installed == model or installed == f"{model}:latest"
        for installed in installed_models
    )
    def installed(name: str) -> bool:
        return any(item == name or item == f"{name}:latest" for item in installed_models)

    mongo_online = db_manager.db is not None

    return {
        "status": "online",
        "app": settings.APP_NAME,
        "environment": settings.JARVIS_ENV,
        "llm_provider": settings.LLM_PROVIDER,
        "ollama": {
            "url": settings.OLLAMA_BASE_URL,
            "online": ollama_online,
            "default_model": model,
            "model_installed": model_installed,
            "installed_models": installed_models,
            "ready": ollama_online and model_installed,
            "error": ollama_error,
            "model_routing": {
                "coding": {"model": settings.OLLAMA_CODING_MODEL, "installed": installed(settings.OLLAMA_CODING_MODEL)},
                "general": {"model": settings.OLLAMA_GENERAL_MODEL, "installed": installed(settings.OLLAMA_GENERAL_MODEL)},
                "default": {"model": settings.OLLAMA_MODEL, "installed": model_installed},
            }
        },
        "database": {
            "connected": mongo_online,
            "name": settings.MONGODB_DATABASE
        }
    }
