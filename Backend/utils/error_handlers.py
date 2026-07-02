"""Global error handlers for the FastAPI application."""

import traceback
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class RyoreachAIException(Exception):
    """Base exception for Ryoreach AI application."""

    def __init__(self, message: str, status_code: int = 500, details: dict = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class ModelLoadError(RyoreachAIException):
    """Raised when an AI model fails to load."""

    def __init__(self, model_name: str, detail: str = ""):
        super().__init__(
            message=f"Failed to load model: {model_name}",
            status_code=500,
            details={"model_name": model_name, "detail": detail},
        )


class ImageProcessingError(RyoreachAIException):
    """Raised when image processing fails."""

    def __init__(self, detail: str = ""):
        super().__init__(
            message="Image processing failed",
            status_code=422,
            details={"detail": detail},
        )


class LicenseError(RyoreachAIException):
    """Raised when license validation fails."""

    def __init__(self, detail: str = ""):
        super().__init__(
            message="License validation failed",
            status_code=403,
            details={"detail": detail},
        )


class AuthenticationError(RyoreachAIException):
    """Raised when authentication fails."""

    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(message=detail, status_code=401)


class ResourceNotFoundError(RyoreachAIException):
    """Raised when a requested resource is not found."""

    def __init__(self, resource: str, resource_id: str = ""):
        super().__init__(
            message=f"{resource} not found",
            status_code=404,
            details={"resource": resource, "id": resource_id},
        )


def register_error_handlers(app: FastAPI) -> None:
    """Register all error handlers with the FastAPI application."""

    @app.exception_handler(RyoreachAIException)
    async def ryoreach_exception_handler(request: Request, exc: RyoreachAIException):
        logger.error(
            f"RyoreachAIException: {exc.message}",
            extra={"status_code": exc.status_code, "details": exc.details},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.message,
                "details": exc.details,
                "success": False,
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "success": False,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        return JSONResponse(
            status_code=422,
            content={
                "error": "Validation error",
                "details": exc.errors(),
                "success": False,
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {str(exc)}\n{traceback.format_exc()}")
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "success": False,
            },
        )
