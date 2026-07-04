"""Database session factory and dependency injection for FastAPI."""

from __future__ import annotations

from typing import AsyncGenerator

import structlog
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings
from app.db.base import Base

logger = structlog.get_logger(__name__)

settings = get_settings()

async_engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
)

async_session_maker = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an ``AsyncSession`` for the request lifecycle.

    The session is rolled back on unhandled exceptions and always closed at
    the end of the request to guarantee connections are returned to the pool.
    """
    session: AsyncSession = async_session_maker()
    try:
        yield session
    except Exception:
        logger.exception("db_session_rollback")
        await session.rollback()
        raise
    finally:
        await session.close()


async def init_db() -> None:
    """Initialize the database schema.

    Intended to be called at application startup. In production, migrations
    should be applied via Alembic; this helper is primarily useful for local
    development, tests, and bootstrapping fresh environments.
    """
    logger.info("db_init_start", database_url=str(async_engine.url).split("@")[-1])
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("db_init_complete")
    except Exception as exc:
        logger.exception("db_init_failed", error=str(exc))
        raise
