"""Ryoreach AI - Main Application Entry Point."""

import os
from pathlib import Path
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from Backend.core.config import settings
from Backend.api.v1.router import api_router
from Backend.database.session import get_engine, Base
from Backend.utils.logger import setup_logging
from Backend.utils.error_handlers import register_error_handlers


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle handler."""
    setup_logging()
    db_path = Path.home() / ".ryoreachai"
    db_path.mkdir(parents=True, exist_ok=True)
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


def create_application() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION,
        lifespan=lifespan,
        docs_url="/api/docs" if settings.ENVIRONMENT != "production" else None,
        redoc_url="/api/redoc" if settings.ENVIRONMENT != "production" else None,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @application.get("/health")
    async def root_health_check():
        """Root health check endpoint."""
        return {"status": "healthy", "version": settings.VERSION}

    register_error_handlers(application)

    return application


app = create_application()


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=settings.WORKERS,
        log_level=settings.LOG_LEVEL,
    )
