import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession
from app.llm.client import GeminiClient, get_llm_client
from app.schemas.assistant import AssistantMessage, RequirementsResponse, RequirementsUpdate
from app.services.assistant_service import AssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])

LLM = Annotated[GeminiClient, Depends(get_llm_client)]


@router.post("/intent", response_model=RequirementsResponse)
def understand_request(payload: AssistantMessage, user: CurrentUser, db: DbSession, llm: LLM):
    """Intent Agent: turn the customer's words into structured requirements."""
    return AssistantService(db).submit_message(user, payload.message, payload.session_id, llm)


@router.get("/sessions/{session_id}", response_model=RequirementsResponse)
def get_requirements(session_id: uuid.UUID, user: CurrentUser, db: DbSession):
    service = AssistantService(db)
    return service.to_response(service.get_session(user, session_id))


@router.put("/sessions/{session_id}/requirements", response_model=RequirementsResponse)
def correct_requirements(session_id: uuid.UUID, payload: RequirementsUpdate, user: CurrentUser, db: DbSession):
    """The customer's own correction. Stored as a new snapshot; nothing is overwritten."""
    return AssistantService(db).correct(user, session_id, payload.requirements)
