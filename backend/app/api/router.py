from fastapi import APIRouter

from app.api.routes import assistant, auth, cart, catalogue, checkout, dashboard, health, orders, ownership, receipts

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(catalogue.router)
api_router.include_router(assistant.router)
api_router.include_router(receipts.router)
api_router.include_router(cart.router)
api_router.include_router(checkout.router)
api_router.include_router(orders.router)
api_router.include_router(ownership.router)
