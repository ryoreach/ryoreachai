"""Shared test fixtures and configuration."""

import pytest
import asyncio
import os
import tempfile
from pathlib import Path
from typing import AsyncGenerator
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport


_TEST_DB_PATH = None


def _get_test_db_path():
    global _TEST_DB_PATH
    if _TEST_DB_PATH is None:
        f = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
        f.close()
        _TEST_DB_PATH = f.name
    return _TEST_DB_PATH


def _cleanup_test_db():
    global _TEST_DB_PATH
    if _TEST_DB_PATH and os.path.exists(_TEST_DB_PATH):
        try:
            os.unlink(_TEST_DB_PATH)
        except PermissionError:
            pass
    _TEST_DB_PATH = None


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


def _import_models():
    """Import all models so they register with Base.metadata."""
    import Backend.database.models  # noqa: F401


def _create_tables():
    """Synchronously create all database tables."""
    _import_models()
    from Backend.database.session import get_engine, Base
    engine = get_engine()
    async def _do():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_do())
    finally:
        loop.close()


def _drop_tables():
    """Synchronously drop all database tables."""
    _import_models()
    from Backend.database.session import get_engine, Base
    engine = get_engine()
    async def _do():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_do())
    finally:
        loop.close()


@pytest.fixture(autouse=True)
def patch_settings():
    """Patch settings for testing with a temporary database."""
    db_path = _get_test_db_path()
    db_url = f"sqlite+aiosqlite:///{db_path}"
    with patch("Backend.core.config.settings.DATABASE_URL", db_url):
        with patch("Backend.core.config.settings.ENVIRONMENT", "test"):
            with patch("Backend.core.config.settings.DEBUG", False):
                from Backend.database.session import reset_engine
                reset_engine()
                _create_tables()
                yield
                _drop_tables()


@pytest.fixture(scope="session", autouse=True)
def cleanup_db():
    """Clean up the temporary database file at the end of the session."""
    yield
    _cleanup_test_db()


@pytest.fixture
async def db_session():
    """Provide a database session for testing."""
    from Backend.database.session import get_session_factory
    factory = get_session_factory()
    async with factory() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def app() -> FastAPI:
    """Create the FastAPI application for testing."""
    from Backend.app import create_application
    return create_application()


@pytest.fixture
async def client(app: FastAPI) -> AsyncGenerator:
    """Provide an async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def test_client(app: FastAPI) -> TestClient:
    """Provide a synchronous test client."""
    return TestClient(app)


@pytest.fixture
def sample_image_path() -> Path:
    """Path to a sample image for testing."""
    return Path(__file__).parent / "fixtures" / "sample.jpg"


@pytest.fixture
def test_user_data():
    """Sample user data for testing."""
    return {
        "username": "testuser",
        "email": "test@ryoreachai.com",
        "password": "SecurePass123!",
    }


@pytest.fixture
async def auth_headers(client: AsyncClient, test_user_data: dict) -> dict:
    """Get authentication headers for testing."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)
    assert response.status_code == 201, f"Registration failed: {response.text}"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
