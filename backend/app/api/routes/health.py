from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def root() -> dict[str, str]:
    return {"name": "CyberLab Manager API", "docs": "/docs", "health": "/api/v1/health"}


@router.get("/api/v1/health")
@router.get("/api/health", include_in_schema=False)
def health() -> dict[str, str]:
    """Return only a minimal public liveness response."""
    return {"status": "ok"}
