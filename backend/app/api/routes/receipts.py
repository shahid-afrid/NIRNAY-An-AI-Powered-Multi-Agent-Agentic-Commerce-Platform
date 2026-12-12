import uuid

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.receipt import ReceiptRead, ReceiptSummary
from app.services.receipt_service import ReceiptService

router = APIRouter(prefix="/receipts", tags=["receipts"])


@router.get("", response_model=list[ReceiptSummary])
def list_receipts(user: CurrentUser, db: DbSession):
    """The signed-in customer's receipts, newest first."""
    return ReceiptService(db).list_for(user)


@router.get("/{receipt_id}", response_model=ReceiptRead)
def get_receipt(receipt_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """One receipt as it was saved, plus what has changed in the catalogue since."""
    return ReceiptService(db).get_for(user, receipt_id)
