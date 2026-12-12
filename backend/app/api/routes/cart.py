import uuid

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.agents.shopping_agent import PriceInsight, ShoppingAgent
from app.api.deps import CurrentUser, DbSession
from app.schemas.cart import CartView
from app.services.cart_service import MAX_QUANTITY, CartService

router = APIRouter(prefix="/cart", tags=["cart"])


class AddToCart(BaseModel):
    variant_id: uuid.UUID
    receipt_id: uuid.UUID | None = None


class QuantityUpdate(BaseModel):
    quantity: int = Field(ge=1, le=MAX_QUANTITY)


@router.get("", response_model=CartView)
def get_cart(user: CurrentUser, db: DbSession):
    """The customer's cart with today's prices beside the price when each laptop was added."""
    return CartService(db).view(user)


@router.post("/items", response_model=CartView, status_code=201)
def add_item(payload: AddToCart, user: CurrentUser, db: DbSession):
    """Add a laptop. Adding one that is already in the cart changes nothing."""
    return ShoppingAgent(db).add(user, payload.variant_id, payload.receipt_id)


@router.patch("/items/{item_id}", response_model=CartView)
def change_quantity(item_id: uuid.UUID, payload: QuantityUpdate, user: CurrentUser, db: DbSession):
    return ShoppingAgent(db).set_quantity(user, item_id, payload.quantity)


@router.delete("/items/{item_id}", response_model=CartView)
def remove_item(item_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return ShoppingAgent(db).remove(user, item_id)


@router.get("/items/{item_id}/price", response_model=PriceInsight)
def price_check(item_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """Observed shop offers for a cart item and whether its price is a real deal."""
    item = CartService(db).item(user, item_id)
    return ShoppingAgent(db).insight(item.variant_id)
