from fastapi import APIRouter

from .routes import alerts, audit, dashboard, health, networks, resources, vms
from .v1.auth import router as auth_router
from .v1.hypervisors import router as hypervisors_router
from .v1.inventory import router as inventory_router
from .v1.jobs import router as jobs_router
from .v1.monitoring import router as monitoring_router

api_router = APIRouter()
for feature_router in (health.router, dashboard.router, vms.router, resources.router, alerts.router, networks.router, audit.router):
    api_router.include_router(feature_router)
api_router.include_router(auth_router)
api_router.include_router(hypervisors_router)
api_router.include_router(inventory_router)
api_router.include_router(jobs_router)
api_router.include_router(monitoring_router)
