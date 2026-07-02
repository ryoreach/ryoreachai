"""AI Auto Edit API endpoints."""

import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from Backend.database.session import get_session
from Backend.database.models import Photo, User
from Backend.schemas.photo import AutoEditResponse, EditSuggestion
from Backend.services.auto_edit import AutoEditService
from Backend.ai.detection.scene_detector import SceneDetector
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

auto_edit_service = AutoEditService()
scene_detector = SceneDetector()


@router.post("/{photo_id}", response_model=AutoEditResponse)
async def auto_edit_photo(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Automatically analyze and suggest edits for a photo."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()

    scene_result = await scene_detector.detect_scene(photo.file_path)
    scene_type = scene_result.get("primary_scene", "unknown")

    edit_suggestions = await auto_edit_service.suggest_edits(
        photo.file_path, scene_type, scene_result
    )

    applied_params = auto_edit_service.get_default_parameters(scene_type)
    processing_time = (time.time() - start_time) * 1000

    photo.detected_scenes = scene_result.get("scenes", [])
    await session.flush()

    logger.info(f"Auto edit completed for photo {photo_id}: {scene_type}")

    return AutoEditResponse(
        photo_id=photo_id,
        suggestions=edit_suggestions,
        applied_parameters=applied_params,
        scene_type=scene_type,
        processing_time_ms=round(processing_time, 2),
    )


@router.post("/oneclick/{photo_id}", response_model=AutoEditResponse)
async def one_click_enhance(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """One-click enhancement using AI."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()

    scene_result = await scene_detector.detect_scene(photo.file_path)
    scene_type = scene_result.get("primary_scene", "unknown")
    edit_suggestions = await auto_edit_service.suggest_edits(
        photo.file_path, scene_type, scene_result
    )

    one_click_params = auto_edit_service.get_one_click_parameters(scene_type)
    processing_time = (time.time() - start_time) * 1000

    return AutoEditResponse(
        photo_id=photo_id,
        suggestions=edit_suggestions,
        applied_parameters=one_click_params,
        scene_type=scene_type,
        processing_time_ms=round(processing_time, 2),
    )


@router.post("/specialized/{photo_id}")
async def specialized_enhance(
    photo_id: str,
    style: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Apply specialized enhancement based on photography style."""
    valid_styles = [
        "portrait", "landscape", "wildlife", "wedding", "product",
        "night", "street", "travel", "food", "drone", "architecture",
        "sports", "macro", "real_estate",
    ]
    if style not in valid_styles:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid style. Must be one of: {', '.join(valid_styles)}",
        )

    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()
    style_params = auto_edit_service.get_style_parameters(style)
    processing_time = (time.time() - start_time) * 1000

    return AutoEditResponse(
        photo_id=photo_id,
        suggestions=[],
        applied_parameters=style_params,
        scene_type=style,
        processing_time_ms=round(processing_time, 2),
    )
