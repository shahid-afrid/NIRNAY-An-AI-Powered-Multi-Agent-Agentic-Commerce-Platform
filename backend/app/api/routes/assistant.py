from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession
from app.llm.client import GeminiClient, get_llm_client
from app.schemas.assistant import AssistantMessage, RequirementsResponse
from app.services.assistant_service import AssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])

LLM = Annotated[GeminiClient, Depends(get_llm_client)]


@router.post("/intent", response_model=RequirementsResponse)
def understand_request(payload: AssistantMessage, user: CurrentUser, db: DbSession, llm: LLM):
    """Intent Agent: turn the customer's words into structured requirements."""
    return AssistantService(db).submit_message(user, payload.message, payload.session_id, llm)
