from fastapi import APIRouter
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.crops import router as crops_router
from backend.app.api.routes.markets import router as markets_router
from backend.app.api.routes.prices import router as prices_router
from backend.app.api.routes.demand import router as demand_router
from backend.app.api.routes.buyers import router as buyers_router
from backend.app.api.routes.enquiries import router as enquiries_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(crops_router)
api_router.include_router(markets_router)
api_router.include_router(prices_router)
api_router.include_router(demand_router)
api_router.include_router(buyers_router)
api_router.include_router(enquiries_router)
