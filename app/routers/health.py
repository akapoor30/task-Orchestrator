"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter
from redis import Redis

from app.config import get_settings
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Check system health — Redis, DB, and LLM mode."""
    settings = get_settings()

    # Check Redis
    redis_status = "unhealthy"
    try:
        r = Redis.from_url(settings.REDIS_URL)
        r.ping()
        redis_status = "healthy"
    except Exception:
        redis_status = "unreachable"

    # Check DB
    db_status = "healthy"
    try:
        from sqlalchemy import text
        from app.database import sync_engine
        with sync_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"

    llm_mode = "mock" if settings.USE_MOCK_LLM else "azure_openai"

    return HealthResponse(
        status="ok" if redis_status == "healthy" else "degraded",
        redis=redis_status,
        database=db_status,
        llm_mode=llm_mode,
    )
