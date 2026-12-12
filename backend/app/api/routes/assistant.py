import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession
from app.decision.scoring import ScoredComparison
from app.llm.client import GeminiClient, get_llm_client, get_optional_llm_client
from app.schemas.assistant import AssistantMessage, RequirementsResponse, RequirementsUpdate
from app.schemas.decision import DecideRequest, DecisionResponse
from app.schemas.journey import ActivityStep, JourneyRequest, JourneyResponse
from app.schemas.research import CompareRequest, ResearchResponse
from app.services.assistant_service import AssistantService
from app.services.journey_service import JourneyService

router = APIRouter(prefix="/assistant", tags=["assistant"])

LLM = Annotated[GeminiClient, Depends(get_llm_client)]
OptionalLLM = Annotated[GeminiClient | None, Depends(get_optional_llm_client)]


@router.post("/intent", response_model=RequirementsResponse)
def understand_request(payload: AssistantMessage, user: CurrentUser, db: DbSession, llm: LLM):
    """Intent Agent: turn the customer's words into structured requirements."""
    return AssistantService(db).submit_message(user, payload.message, payload.session_id, llm)


@router.post("/sessions", response_model=RequirementsResponse, status_code=201)
def start_from_form(payload: RequirementsUpdate, user: CurrentUser, db: DbSession):
    """Start a session from the customer's own form. Needs no AI: nothing is read or guessed."""
    return AssistantService(db).start_from_form(user, payload.requirements)


@router.get("/sessions/{session_id}", response_model=RequirementsResponse)
def get_requirements(session_id: uuid.UUID, user: CurrentUser, db: DbSession):
    service = AssistantService(db)
    return service.to_response(service.get_session(user, session_id))


@router.put("/sessions/{session_id}/requirements", response_model=RequirementsResponse)
def correct_requirements(session_id: uuid.UUID, payload: RequirementsUpdate, user: CurrentUser, db: DbSession):
    """The customer's own correction. Stored as a new snapshot; nothing is overwritten."""
    return AssistantService(db).correct(user, session_id, payload.requirements)


@router.post("/sessions/{session_id}/research", response_model=ResearchResponse)
def research(session_id: uuid.UUID, user: CurrentUser, db: DbSession, llm: OptionalLLM):
    """Research Agent: catalogue candidates with evidence; a written summary when Gemini is available."""
    return AssistantService(db).research(user, session_id, llm)


@router.post("/sessions/{session_id}/compare", response_model=ScoredComparison)
def compare_variants(session_id: uuid.UUID, payload: CompareRequest, user: CurrentUser, db: DbSession):
    """Deterministic comparison of 2 to 4 exact variants against this session's requirements."""
    return AssistantService(db).compare(user, session_id, payload.variant_ids)


@router.post("/sessions/{session_id}/decide", response_model=DecisionResponse)
def decide(session_id: uuid.UUID, payload: DecideRequest, user: CurrentUser, db: DbSession, llm: OptionalLLM):
    """Decision Agent: a rule-based verdict with its reasons; Gemini only words the explanation."""
    return AssistantService(db).decide(user, session_id, payload, llm)


@router.post("/journey", response_model=JourneyResponse)
def journey(payload: JourneyRequest, user: CurrentUser, db: DbSession, llm: OptionalLLM):
    """Run the request through the agent workflow. Partial progress and any error are reported."""
    return JourneyService(db).run(user, payload, llm)


@router.get("/sessions/{session_id}/activity", response_model=list[ActivityStep])
def session_activity(session_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """Which agents ran for this session, newest first, with how each step ended."""
    AssistantService(db).get_session(user, session_id)  # 404 unless it is the customer's own session
    return JourneyService(db).activity(session_id)
