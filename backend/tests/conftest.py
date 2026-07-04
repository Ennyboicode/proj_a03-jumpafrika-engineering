"""Pytest configuration and shared fixtures for all tests."""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.db.base import Base
from app.db.session import get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Session-scoped event loop for async tests.

    A single loop is reused across the session so that fixtures sharing async
    resources (like the test database engine) remain consistent.
    """
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def test_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Async database session bound to an in-memory SQLite database.

    Each test gets a fresh schema; tables are created before the test runs
    and dropped afterwards to guarantee isolation.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, future=True)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_maker() as session:
        try:
            yield session
        finally:
            await session.rollback()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def override_get_db(
    test_db_session: AsyncSession,
) -> AsyncGenerator[AsyncSession, None]:
    """Dependency override that yields the test database session.

    Install this into the FastAPI ``dependency_overrides`` mapping so route
    handlers resolve to the isolated test session instead of the production
    session factory.
    """
    async def _override() -> AsyncGenerator[AsyncSession, None]:
        yield test_db_session

    app.dependency_overrides[get_db] = _override
    try:
        yield test_db_session
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture(scope="function")
def client() -> Generator[TestClient, None, None]:
    """Synchronous FastAPI test client for endpoint-level tests.

    Uses ``fastapi.testclient.TestClient`` which internally drives the ASGI
    application. Suitable for both sync and async route handlers.
    """
    with TestClient(app) as test_client:
        yield test_client
