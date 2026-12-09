from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.logger import logger
from app.db.mongo import db_manager
from app.api.v1.router import api_router
from app.api.health import router as root_health_router
from app.api.chat import router as chat_router
from app.security.api_access import LocalApiAccessMiddleware


from app.system.tray import tray_manager
from app.assistant.scheduler import assistant_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifespan events."""
    logger.info(f"Starting {settings.APP_NAME} Backend Engine (ENV: {settings.JARVIS_ENV})")
    logger.info("Configured local Ollama model: %s", settings.OLLAMA_MODEL)

    # Start system tray presence & assistant scheduler
    tray_manager.start_tray()
    assistant_scheduler.start()

    # Database setup if URI provided
    if settings.MONGODB_URI or settings.MONGODB_URL:
        await db_manager.connect()

    yield

    # Cleanup shutdown
    logger.info(f"Shutting down {settings.APP_NAME} Backend Engine")
    assistant_scheduler.stop()
    tray_manager.stop_tray()
    if db_manager.client:
        await db_manager.close()



app = FastAPI(
    title=settings.APP_NAME,
    description="Personal AI Assistant for Windows - FastAPI Backend",
    version="0.1.0",
    lifespan=lifespan
)

# CORS middleware configuration for local React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# All API routes remain local-only by default. Remote clients must provide the
# configured bearer token; CORS is not an authentication mechanism.
app.add_middleware(
    LocalApiAccessMiddleware,
    api_auth_token=settings.API_AUTH_TOKEN or "",
)

# Mount Health Endpoint at /api/health directly
app.include_router(root_health_router, prefix="/api", tags=["Health"])

# Mount Chat Endpoint at /api/chat directly
app.include_router(chat_router, prefix="/api", tags=["Chat"])

# Mount API v1 Router at /api/v1
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "success": True,
        "service": settings.APP_NAME,
        "status": "online",
        "environment": settings.JARVIS_ENV,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_model": settings.OLLAMA_MODEL,
        "health_endpoint": "/api/health",
        "chat_endpoint": "/api/chat",
        "api_v1": "/api/v1"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
