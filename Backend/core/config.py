"""Application configuration management."""

import os
import json
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Project Info
    PROJECT_NAME: str = "Ryoreach AI"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI-Powered Adobe Lightroom Classic Plugin Backend"
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=False)

    # Server
    HOST: str = Field(default="127.0.0.1")
    PORT: int = Field(default=8765)
    WORKERS: int = Field(default=4)
    LOG_LEVEL: str = Field(default="INFO")

    # API
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] = ["*"]

    # Database
    DATABASE_URL: str = Field(
        default=f"sqlite+aiosqlite:///{Path.home() / '.ryoreachai' / 'ryoreachai.db'}"
    )
    DATABASE_ECHO: bool = Field(default=False)

    # Security
    SECRET_KEY: str = Field(default="change-me-in-production")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    JWT_REFRESH_EXPIRATION_DAYS: int = 30
    BCRYPT_ROUNDS: int = 12

    # AI Engine
    AI_MODEL_DIR: str = Field(
        default=str(Path.home() / ".ryoreachai" / "models")
    )
    AI_DEVICE: str = Field(default="cpu")
    AI_BATCH_SIZE: int = Field(default=4)
    AI_MAX_WORKERS: int = Field(default=4)
    AI_CACHE_SIZE: int = Field(default=100)
    AI_TIMEOUT_SECONDS: int = Field(default=300)
    AI_USE_GPU: bool = Field(default=False)
    AI_USE_ONNX: bool = Field(default=True)
    AI_USE_TENSORRT: bool = Field(default=False)

    # Lightroom Plugin
    LIGHTROOM_PLUGIN_PORT: int = Field(default=9876)
    LIGHTROOM_PLUGIN_HOST: str = Field(default="127.0.0.1")

    # Generative AI
    GENERATIVE_MODEL: str = "gpt2"
    GENERATIVE_MAX_LENGTH: int = 100
    GENERATIVE_TEMPERATURE: float = 0.7

    # License
    LICENSE_FILE_PATH: str = Field(
        default=str(Path.home() / ".ryoreachai" / "license.key")
    )

    # Logging
    LOG_DIR: str = Field(
        default=str(Path.home() / ".ryoreachai" / "logs")
    )
    LOG_MAX_SIZE_MB: int = 10
    LOG_BACKUP_COUNT: int = 5

    # Cache
    CACHE_DIR: str = Field(
        default=str(Path.home() / ".ryoreachai" / "cache")
    )
    CACHE_TTL_SECONDS: int = 3600

    # Photo Processing
    MAX_IMAGE_SIZE_MB: int = 100
    SUPPORTED_FORMATS: List[str] = [
        "jpg", "jpeg", "png", "tif", "tiff", "dng", "raw", "cr2", "nef", "arw"
    ]
    THUMBNAIL_SIZE: tuple = (256, 256)
    PREVIEW_SIZE: tuple = (1920, 1080)

    # Update
    UPDATE_CHECK_URL: str = "https://api.ryoreachai.com/updates"
    UPDATE_CHECK_INTERVAL_HOURS: int = 24

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": True}


settings = Settings()
