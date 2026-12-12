"""The customer's cart. Adding is idempotent: the same laptop is never added twice by accident."""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError, ConflictError, NotFoundError
from app.db.transaction import transaction
from app.models import Cart, CartItem, DecisionReceipt, ProductVariant, User
from app.schemas.cart import CartLine, CartView
from app.services.inventory_service import stock_problem

# A laptop is rarely bought in bulk; a low cap stops a slipped digit from becoming a large order.
MAX_QUANTITY = 3


class CartService:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create(self, user: User) -> Cart:
        cart = self.db.scalar(
            select(Cart).where(Cart.user_id == user.id).options(selectinload(Cart.items))
        )
        if cart is None:
            cart = Cart(user_id=user.id)
            with transaction(self.db):
                self.db.add(cart)
        return cart

    def add(self, user: User, variant_id: uuid.UUID, receipt_id: uuid.UUID | None = None) -> CartView:
        variant = self.db.get(ProductVariant, variant_id)
        if variant is None:
            raise NotFoundError("Laptop configuration not found.")
        if variant.availability == "out_of_stock":
            raise ConflictError("This laptop is out of stock, so it cannot be added.", code="out_of_stock")
        if receipt_id is not None:
            receipt = self.db.get(DecisionReceipt, receipt_id)
            if receipt is None or receipt.user_id != user.id:
                raise AppError("That decision receipt is not yours.", code="invalid_receipt")
        cart = self.get_or_create(user)
        existing = next((i for i in cart.items if i.variant_id == variant.id), None)
        if existing is None:
            with transaction(self.db):
                cart.items.append(
                    CartItem(variant_id=variant.id, quantity=1, price_at_add=variant.listed_price, receipt_id=receipt_id)
                )
        return self.view(user)

    def item(self, user: User, item_id: uuid.UUID) -> CartItem:
        item = self.db.get(CartItem, item_id)
        if item is None or item.cart.user_id != user.id:
            raise NotFoundError("That item is not in your cart.")
        return item

    def set_quantity(self, user: User, item_id: uuid.UUID, quantity: int) -> CartView:
        if not 1 <= quantity <= MAX_QUANTITY:
            raise AppError(f"Choose a quantity from 1 to {MAX_QUANTITY}.", code="invalid_quantity")
        item = self.item(user, item_id)
        variant = self.db.get(ProductVariant, item.variant_id)
        problem = stock_problem(variant, quantity)
        if problem and variant.sandbox_stock_units:  # only refuse more than is left; checkout reports the rest
            raise ConflictError(problem, code="insufficient_stock")
        with transaction(self.db):
            item.quantity = quantity
        return self.view(user)

    def remove(self, user: User, item_id: uuid.UUID) -> CartView:
        item = self.item(user, item_id)
        with transaction(self.db):
            self.db.delete(item)
        self.db.expire_all()
        return self.view(user)

    def view(self, user: User) -> CartView:
        cart = self.get_or_create(user)
        lines, total, unknown = [], Decimal(0), 0
        for item in sorted(cart.items, key=lambda i: i.created_at):
            variant = self.db.get(ProductVariant, item.variant_id)
            current = variant.listed_price
            if current is None:
                unknown += 1
            else:
                total += current * item.quantity
            lines.append(CartLine(
                item_id=item.id,
                variant_id=variant.id,
                sku=variant.sku,
                name=f"{variant.product.brand} {variant.product.family} {variant.product.model} ({variant.variant_name})",
                quantity=item.quantity,
                price_at_add=item.price_at_add,
                current_price=current,
                availability=variant.availability,
                price_changed=item.price_at_add != current,
                receipt_id=item.receipt_id,
            ))
        return CartView(cart_id=cart.id, items=lines, item_count=sum(i.quantity for i in cart.items),
                        known_total=total, unknown_prices=unknown)
