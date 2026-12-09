import asyncio
import json
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from app.core.config import settings
from app.core.logger import logger
from app.agent.orchestrator import orchestrator

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., description="User prompt message for JARVIS")
    model: Optional[str] = Field(default=None, description="Optional override model name")
    chat_history: Optional[List[Dict[str, str]]] = Field(default=None, description="Optional previous messages")
    user_confirmed: bool = Field(default=False, description="Whether user explicitly approved a pending action")
    approval_token: Optional[str] = Field(default=None, description="One-time token bound to a pending tool action")


class ChatResponse(BaseModel):
    success: bool
    message: str
    provider: str
    model: str
    requires_confirmation: bool = False
    permission_request: Optional[Dict[str, Any]] = None


@router.post("/chat", response_model=ChatResponse)
async def chat_with_jarvis(chat_request: ChatRequest, http_request: Request):
    """Processes user text prompt via JARVIS agent, evaluating tools and security policies."""
    user_prompt = chat_request.message.strip()
    if not user_prompt:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Prompt message cannot be empty."
        )

    target_model = chat_request.model

    async def wait_for_disconnect() -> None:
        while not await http_request.is_disconnected():
            await asyncio.sleep(0.15)

    chat_task = None
    disconnect_task = None
    try:
        chat_task = asyncio.create_task(orchestrator.chat(
            user_message=user_prompt,
            chat_history=chat_request.chat_history,
            model=chat_request.model,
            user_confirmed=chat_request.user_confirmed,
            approval_token=chat_request.approval_token,
        ))
        disconnect_task = asyncio.create_task(wait_for_disconnect())
        done, _ = await asyncio.wait(
            {chat_task, disconnect_task},
            return_when=asyncio.FIRST_COMPLETED,
        )

        if chat_task not in done:
            chat_task.cancel()
            await asyncio.gather(chat_task, return_exceptions=True)
            return ChatResponse(
                success=False,
                message="Request cancelled.",
                provider="ollama",
                model=target_model or settings.OLLAMA_MODEL,
            )

        disconnect_task.cancel()
        await asyncio.gather(disconnect_task, return_exceptions=True)
        res = await chat_task

        return ChatResponse(
            success=res.get("success", True),
            message=res.get("message", ""),
            provider=res.get("provider", "ollama"),
            model=res.get("model", target_model or settings.OLLAMA_MODEL),
            requires_confirmation=res.get("requires_confirmation", False),
            permission_request=res.get("permission_request")
        )
    except RuntimeError as re:
        logger.error("Chat execution failed (%s)", type(re).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The local model service is unavailable. Check that Ollama is running and try again."
        )
    except Exception:
        logger.exception("Unexpected chat endpoint exception")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected internal error occurred. Check the backend logs for details."
        )
    finally:
        background_tasks = [task for task in (chat_task, disconnect_task) if task is not None]
        for task in background_tasks:
            if not task.done():
                task.cancel()
        if background_tasks:
            await asyncio.gather(*background_tasks, return_exceptions=True)


@router.post("/chat/stream")
async def stream_chat_with_jarvis(chat_request: ChatRequest, http_request: Request):
    """Streams generated response text as newline-delimited JSON events."""
    user_prompt = chat_request.message.strip()
    if not user_prompt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Prompt message cannot be empty.")

    async def event_stream():
        event_queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue()

        async def publish_token(token: str) -> None:
            await event_queue.put({"type": "token", "text": token})

        async def publish_progress(stage: str, message: str, tool_name: Optional[str] = None) -> None:
            await event_queue.put({"type": "progress", "stage": stage, "message": message, "tool_name": tool_name})

        def encode(event: Dict[str, Any]) -> str:
            return json.dumps(event, ensure_ascii=False) + "\n"

        yield encode({"type": "status", "message": "Request received."})
        chat_task = asyncio.create_task(orchestrator.chat(
            user_message=user_prompt,
            chat_history=chat_request.chat_history,
            model=chat_request.model,
            user_confirmed=chat_request.user_confirmed,
            approval_token=chat_request.approval_token,
            on_token=publish_token,
            on_progress=publish_progress,
        ))
        try:
            while not chat_task.done() or not event_queue.empty():
                if await http_request.is_disconnected():
                    chat_task.cancel()
                    await asyncio.gather(chat_task, return_exceptions=True)
                    return
                try:
                    event = await asyncio.wait_for(event_queue.get(), timeout=0.15)
                    yield encode(event)
                except asyncio.TimeoutError:
                    continue

            result = await chat_task
            yield encode({"type": "complete", "response": result})
        except asyncio.CancelledError:
            chat_task.cancel()
            await asyncio.gather(chat_task, return_exceptions=True)
            raise
        except Exception as exc:
            logger.exception("Streaming chat execution failed")
            yield encode({"type": "progress", "stage": "error", "message": "The request failed before it could be completed."})
            yield encode({"type": "error", "message": "The request failed. Check the backend logs for details."})
        finally:
            if not chat_task.done():
                chat_task.cancel()
                await asyncio.gather(chat_task, return_exceptions=True)

    return StreamingResponse(event_stream(), media_type="application/x-ndjson")
