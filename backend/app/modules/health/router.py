from fastapi import APIRouter

from app.core.database import SessionDep
from app.modules.health import service
from app.modules.health.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
async def live() -> HealthResponse:
    """The process is running. Does not touch the database, so an outage cannot cause restarts."""
    return HealthResponse()


@router.get("/ready")
async def ready(session: SessionDep) -> HealthResponse:
    """The app can serve requests that need the database."""
    await service.check_readiness(session)
    return HealthResponse()
