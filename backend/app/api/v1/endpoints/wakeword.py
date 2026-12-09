from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List
from app.voice.wake_word import default_wake_word_engine
from app.core.logger import logger

router = APIRouter()


class WakeWordStatusResponse(BaseModel):
    success: bool = True
    is_listening: bool
    wake_phrases: List[str]


class ToggleWakeWordRequest(BaseModel):
    enable: Optional[bool] = None


@router.get("/status", response_model=WakeWordStatusResponse)
async def get_wakeword_status():
    """Returns current status of background wake-word listening."""
    return WakeWordStatusResponse(
        success=True,
        is_listening=default_wake_word_engine.is_listening,
        wake_phrases=default_wake_word_engine.wake_phrases
    )


@router.post("/toggle", response_model=WakeWordStatusResponse)
async def toggle_wakeword(payload: Optional[ToggleWakeWordRequest] = None):
    """Toggles background wake-word listening on or off."""
    target_state: bool
    if payload and payload.enable is not None:
        target_state = payload.enable
    else:
        target_state = not default_wake_word_engine.is_listening

    if target_state:
        default_wake_word_engine.start_listening(
            callback=lambda phrase: logger.info(f"API WakeWord Triggered: '{phrase}'")
        )
    else:
        default_wake_word_engine.stop_listening()

    return WakeWordStatusResponse(
        success=True,
        is_listening=default_wake_word_engine.is_listening,
        wake_phrases=default_wake_word_engine.wake_phrases
    )
