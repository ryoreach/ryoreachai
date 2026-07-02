"""License management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from Backend.database.session import get_session
from Backend.database.models import User
from Backend.schemas.photo import LicenseActivateRequest, LicenseResponse
from Backend.security.license import license_manager
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/activate", response_model=LicenseResponse)
async def activate_license(
    request: LicenseActivateRequest,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Activate a license key."""
    result = license_manager.activate_license(request.license_key, request.user_id)

    if not result.get("valid"):
        raise HTTPException(status_code=400, detail=result.get("error", "Invalid license"))

    current_user.license_key = request.license_key
    await session.flush()

    logger.info(f"License activated for user {current_user.username}")
    return LicenseResponse(
        valid=True,
        tier=result.get("tier", "free"),
        features=result.get("features", {}),
    )


@router.get("/status", response_model=LicenseResponse)
async def get_license_status(
    current_user: User = Depends(get_current_user),
):
    """Get current license status."""
    license_data = license_manager.get_license()

    if license_data is None:
        return LicenseResponse(
            valid=False,
            tier="free",
            features=license_manager._get_tier_features("free"),
        )

    return LicenseResponse(
        valid=license_data.get("is_active", False),
        tier=license_data.get("tier", "free"),
        features=license_data.get("features", {}),
        expires_at=license_data.get("expires_at"),
    )


@router.post("/deactivate")
async def deactivate_license(
    current_user: User = Depends(get_current_user),
):
    """Deactivate the current license."""
    license_manager.deactivate_license()
    logger.info(f"License deactivated for user {current_user.username}")
    return {"success": True, "message": "License deactivated"}


@router.get("/features")
async def get_available_features(
    current_user: User = Depends(get_current_user),
):
    """Get available features based on current license."""
    license_data = license_manager.get_license()

    if license_data is None:
        return {"features": license_manager._get_tier_features("free")}

    return {"features": license_data.get("features", {})}


@router.post("/validate")
async def validate_license_key(license_key: str):
    """Validate a license key format without activating."""
    result = license_manager.validate_license_key(license_key)
    return result
