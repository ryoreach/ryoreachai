"""Database session management with SQLAlchemy async support."""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from typing import Optional

from Backend.core.config import settings


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


_engine = None
_async_session_factory = None


def get_engine():
    """Get or create the database engine."""
    global _engine
    if _engine is None:
        engine_kwargs = {
            "echo": settings.DATABASE_ECHO,
            "pool_pre_ping": True,
        }
        if "sqlite" not in settings.DATABASE_URL:
            engine_kwargs["pool_size"] = 10
            engine_kwargs["max_overflow"] = 20
        _engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)
    return _engine


def get_session_factory():
    """Get or create the session factory."""
    global _async_session_factory
    if _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _async_session_factory


def reset_engine():
    """Reset the engine (used for testing)."""
    global _engine, _async_session_factory
    if _engine:
        import asyncio
        try:
            asyncio.get_event_loop().run_until_complete(_engine.dispose())
        except Exception:
            pass
    _engine = None
    _async_session_factory = None


async def get_session() -> AsyncSession:
    """Dependency that provides a database session."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
