from fastapi import APIRouter
from app.api.v1.endpoints import health, agent, tools, voice, wakeword, memory, vision, system_telemetry, workspaces, developer, security, assistant

api_router = APIRouter()

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(agent.router, prefix="/agent", tags=["Agent"])
api_router.include_router(tools.router, prefix="/system", tags=["Tools"])
api_router.include_router(system_telemetry.router, prefix="/system", tags=["System Telemetry"])
api_router.include_router(voice.router, prefix="/voice", tags=["Voice"])
api_router.include_router(wakeword.router, prefix="/wakeword", tags=["WakeWord"])
api_router.include_router(memory.router, prefix="/memory", tags=["Memory"])
api_router.include_router(vision.router, prefix="/vision", tags=["Vision"])
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["Workspaces"])
api_router.include_router(developer.router, prefix="/developer", tags=["Developer"])
api_router.include_router(security.router, prefix="/security", tags=["Security"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["Assistant"])






