from fastapi import APIRouter

from .routes import alerts, audit, dashboard, health, networks, resources, vms
from .v1.auth import router as auth_router

api_router = APIRouter()
for feature_router in (health.router, dashboard.router, vms.router, resources.router, alerts.router, networks.router, audit.router):
    api_router.include_router(feature_router)
api_router.include_router(auth_router)
