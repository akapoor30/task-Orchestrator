"""SQLAlchemy async engine and session management."""

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# ── Async engine (for FastAPI) ─────────────────────────────
async_engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(
    bind=async_engine, class_=AsyncSession, expire_on_commit=False
)

# ── Sync engine (for Celery workers) ──────────────────────
sync_engine = create_engine(settings.DATABASE_URL_SYNC, echo=False)
SyncSessionLocal = sessionmaker(bind=sync_engine, class_=Session, expire_on_commit=False)


async def get_async_session():
    """FastAPI dependency – yields an async DB session."""
    async with AsyncSessionLocal() as session:
        yield session


def get_sync_session() -> Session:
    """Celery helper – returns a sync DB session."""
    return SyncSessionLocal()


async def init_db():
    """Create all tables on startup."""
    from app.models import Base  # noqa: F811

    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
