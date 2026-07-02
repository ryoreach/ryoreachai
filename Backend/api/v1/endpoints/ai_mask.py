"""AI Masking API endpoints."""

import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from Backend.database.session import get_session
from Backend.database.models import Photo, Mask, User
from Backend.schemas.photo import MaskCreateRequest, MaskResponse
from Backend.ai.masking.mask_generator import MaskGenerator
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

mask_generator = MaskGenerator()


@router.post("/generate/{photo_id}", response_model=List[MaskResponse])
async def generate_masks(
    photo_id: str,
    mask_types: List[str],
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Generate AI masks for a photo."""
    valid_mask_types = {
        "sky", "people", "face", "hair", "skin", "eyes", "teeth",
        "clothes", "road", "grass", "mountain", "ocean", "building",
        "tree", "vehicle", "animal", "background", "foreground",
        "shadow", "highlight",
    }

    invalid = set(mask_types) - valid_mask_types
    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mask types: {', '.join(invalid)}",
        )

    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    masks = []
    for mask_type in mask_types:
        mask_data = await mask_generator.generate_mask(
            photo.file_path, mask_type
        )
        mask = Mask(
            photo_id=photo_id,
            mask_type=mask_type,
            mask_data=mask_data.get("data", {}),
            parameters=mask_data.get("parameters", {}),
            confidence=mask_data.get("confidence", 0.0),
        )
        session.add(mask)
        masks.append(mask)

    await session.flush()
    for mask in masks:
        await session.refresh(mask)

    logger.info(f"Generated {len(masks)} masks for photo {photo_id}")
    return [MaskResponse.model_validate(m) for m in masks]


@router.get("/{photo_id}", response_model=List[MaskResponse])
async def get_photo_masks(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get all masks for a photo."""
    result = await session.execute(
        select(Mask).where(
            Mask.photo_id == photo_id,
            Mask.photo.has(user_id=current_user.id),
        )
    )
    masks = result.scalars().all()
    return [MaskResponse.model_validate(m) for m in masks]


@router.delete("/{mask_id}", status_code=204)
async def delete_mask(
    mask_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Delete a specific mask."""
    result = await session.execute(
        select(Mask).where(
            Mask.id == mask_id,
            Mask.photo.has(user_id=current_user.id),
        )
    )
    mask = result.scalar_one_or_none()
    if mask is None:
        raise HTTPException(status_code=404, detail="Mask not found")
    await session.delete(mask)
