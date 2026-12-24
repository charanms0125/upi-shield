from fastapi import APIRouter, Depends

from app.core.rate_limiter import rate_limit
from app.schemas.analysis import AssistantRequest, AssistantResponse
from app.services.assistant_service import assistant_service

router = APIRouter(prefix="/assistant", tags=["AI Security Assistant"])


@router.get("/status")
def get_assistant_status():
    return assistant_service.get_status()


@router.post(
    "/chat",
    response_model=AssistantResponse,
    dependencies=[Depends(rate_limit("assistant_chat", max_requests=25, window_seconds=60))],
)
async def chat_with_assistant(payload: AssistantRequest):
    history = [turn.model_dump() for turn in (payload.history or [])]
    return await assistant_service.chat(
        message=payload.message,
        language=payload.language,
        scan_context=payload.scan_context,
        history=history,
    )
