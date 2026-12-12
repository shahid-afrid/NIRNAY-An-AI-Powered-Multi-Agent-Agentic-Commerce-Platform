"""Import every model here so metadata (and Alembic) can see all tables."""

from app.models.commerce import Cart, CartItem, CheckoutApproval, Order, OrderItem, Payment
from app.models.decision import DecisionReceipt
from app.models.product import Product, ProductEvidence, ProductPrice, ProductVariant
from app.models.session import AgentExecutionLog, CustomerRequirement, ProductComparison, ShoppingSession
from app.models.user import User, UserProfile

__all__ = [
    "AgentExecutionLog",
    "Cart",
    "CartItem",
    "CheckoutApproval",
    "CustomerRequirement",
    "DecisionReceipt",
    "Order",
    "OrderItem",
    "Payment",
    "Product",
    "ProductComparison",
    "ProductEvidence",
    "ProductPrice",
    "ProductVariant",
    "ShoppingSession",
    "User",
    "UserProfile",
]
