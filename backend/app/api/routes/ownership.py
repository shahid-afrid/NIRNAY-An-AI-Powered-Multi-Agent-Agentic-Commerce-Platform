import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession
from app.llm.client import GeminiClient, get_optional_llm_client
from app.schemas.ownership import OwnershipAnswer, OwnershipOverview, OwnershipQuestion, OwnershipRead
from app.services.ownership_service import OwnershipService

router = APIRouter(prefix="/ownership", tags=["ownership"])
OptionalLLM = Annotated[GeminiClient | None, Depends(get_optional_llm_client)]


@router.get("", response_model=OwnershipOverview)
def overview(user: CurrentUser, db: DbSession):
    """Everything the customer owns: laptops with their cover, dates coming up, and gaps no source answers."""
    return OwnershipService(db).overview(user)


@router.get("/orders/{order_id}", response_model=OwnershipRead)
def ownership(order_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """An order's items, warranty and return periods (from sources only) and what has happened so far."""
    return OwnershipService(db).record(user, order_id)


@router.post("/orders/{order_id}/questions", response_model=OwnershipAnswer)
def ask(order_id: uuid.UUID, payload: OwnershipQuestion, user: CurrentUser, db: DbSession, llm: OptionalLLM):
    """Answer a question about the order from its record. Works without Gemini, with a plainer answer."""
    return OwnershipService(db, llm).ask(user, order_id, payload.question)
