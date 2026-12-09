import io
import base64
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, status, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from app.core.logger import logger
from app.voice.speech_to_text import WhisperSTT
from app.voice.text_to_speech import WindowsSapiTTS
from app.agent.orchestrator import orchestrator

router = APIRouter()
stt_engine = WhisperSTT()
tts_engine = WindowsSapiTTS()


class TTSSynthesizeRequest(BaseModel):
    text: str = Field(..., description="Text content to convert to spoken speech")
    voice_id: Optional[str] = Field(default=None, description="Optional voice identifier")


@router.post("/transcribe")
async def transcribe_audio_endpoint(file: UploadFile = File(...)):
    """Uploads raw speech audio recording file, transcribes to text via local STT engine."""
    try:
        audio_content = await file.read()
        if not audio_content or len(audio_content) < 50:
            return {
                "success": False,
                "text": "",
                "message": "Audio recording was empty or too short. Please speak clearly into your microphone.",
                "filename": file.filename
            }

        transcribed_text = await stt_engine.transcribe_audio(audio_content)
        return {
            "success": True,
            "text": transcribed_text,
            "filename": file.filename
        }
    except ValueError as ve:
        # For silence or unrecognized speech, return structured response instead of HTTP 400
        logger.info(f"STT Notice: {str(ve)}")
        return {
            "success": False,
            "text": "",
            "message": str(ve),
            "filename": file.filename
        }
    except Exception as e:
        logger.error(f"Voice Transcribe Endpoint Error: {str(e)}")
        return {
            "success": False,
            "text": "",
            "message": f"Speech transcription failed: {str(e)}",
            "filename": file.filename
        }


@router.post("/synthesize")
async def synthesize_speech_endpoint(request: TTSSynthesizeRequest):
    """Synthesizes text into spoken WAV audio waveform stream."""
    clean_text = request.text.strip()
    if not clean_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text payload for speech synthesis cannot be empty."
        )

    try:
        audio_bytes = await tts_engine.synthesize_speech(clean_text, voice_id=request.voice_id)
        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={
                "Content-Disposition": "attachment; filename=jarvis_speech.wav"
            }
        )
    except Exception as e:
        logger.error(f"Voice Synthesize Endpoint Error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Speech synthesis failed: {str(e)}"
        )


@router.post("/pipeline")
async def voice_pipeline_endpoint(file: UploadFile = File(...)):
    """Complete Voice Pipeline: Audio input ➔ STT Transcribe ➔ Agent & Tool Loop ➔ Response Text & TTS Audio."""
    try:
        audio_content = await file.read()
        user_prompt = await stt_engine.transcribe_audio(audio_content)

        agent_result = await orchestrator.chat(user_message=user_prompt)
        response_text = agent_result.get("message", "")

        tts_audio = await tts_engine.synthesize_speech(response_text)
        audio_b64 = base64.b64encode(tts_audio).decode("utf-8")

        return {
            "success": True,
            "user_prompt": user_prompt,
            "agent_response": response_text,
            "requires_confirmation": agent_result.get("requires_confirmation", False),
            "permission_request": agent_result.get("permission_request"),
            "audio_base64": audio_b64
        }
    except Exception as e:
        logger.error(f"Voice Pipeline Endpoint Error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Voice pipeline processing failed: {str(e)}"
        )
