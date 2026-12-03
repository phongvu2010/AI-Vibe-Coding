"""API v1 Router aggregator (`src.backend.app.api.v1.router`).
Register new feature routers here following the Clean Layered Architecture.
"""

from fastapi import APIRouter
from src.backend.app.api.v1 import health

api_router = APIRouter()

# Core system health check
api_router.include_router(health.router, tags=["system"])

# Register your feature endpoints here:
# from src.backend.app.api.v1.endpoints import items
# api_router.include_router(items.router, prefix="/items", tags=["items"])
