"""Preset management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional

from Backend.database.session import get_session
from Backend.database.models import Preset, User
from Backend.schemas.photo import PresetCreate, PresetResponse
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("", response_model=PresetResponse, status_code=201)
async def create_preset(
    preset_data: PresetCreate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Create a new editing preset."""
    preset = Preset(
        user_id=current_user.id,
        **preset_data.model_dump(),
    )
    session.add(preset)
    await session.flush()
    await session.refresh(preset)
    logger.info(f"Preset created: {preset.name}")
    return preset


@router.get("", response_model=List[PresetResponse])
async def list_presets(
    category: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """List all presets for the current user."""
    query = select(Preset).where(Preset.user_id == current_user.id)
    if category:
        query = query.where(Preset.category == category)
    query = query.order_by(Preset.use_count.desc(), Preset.name.asc())
    result = await session.execute(query)
    presets = result.scalars().all()
    return [PresetResponse.model_validate(p) for p in presets]


@router.get("/{preset_id}", response_model=PresetResponse)
async def get_preset(
    preset_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get a specific preset."""
    result = await session.execute(
        select(Preset).where(
            Preset.id == preset_id, Preset.user_id == current_user.id
        )
    )
    preset = result.scalar_one_or_none()
    if preset is None:
        raise HTTPException(status_code=404, detail="Preset not found")
    return preset


@router.put("/{preset_id}", response_model=PresetResponse)
async def update_preset(
    preset_id: str,
    preset_data: PresetCreate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Update an existing preset."""
    result = await session.execute(
        select(Preset).where(
            Preset.id == preset_id, Preset.user_id == current_user.id
        )
    )
    preset = result.scalar_one_or_none()
    if preset is None:
        raise HTTPException(status_code=404, detail="Preset not found")

    for field, value in preset_data.model_dump(exclude_unset=True).items():
        setattr(preset, field, value)

    await session.flush()
    await session.refresh(preset)
    return preset


@router.delete("/{preset_id}", status_code=204)
async def delete_preset(
    preset_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Delete a preset."""
    result = await session.execute(
        select(Preset).where(
            Preset.id == preset_id, Preset.user_id == current_user.id
        )
    )
    preset = result.scalar_one_or_none()
    if preset is None:
        raise HTTPException(status_code=404, detail="Preset not found")
    await session.delete(preset)


@router.post("/{preset_id}/apply/{photo_id}")
async def apply_preset(
    preset_id: str,
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Apply a preset to a photo (increments use count)."""
    from Backend.database.models import Photo

    result = await session.execute(
        select(Preset).where(
            Preset.id == preset_id, Preset.user_id == current_user.id
        )
    )
    preset = result.scalar_one_or_none()
    if preset is None:
        raise HTTPException(status_code=404, detail="Preset not found")

    photo_result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = photo_result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    preset.use_count = (preset.use_count or 0) + 1
    await session.flush()

    return {
        "success": True,
        "preset_name": preset.name,
        "photo_id": photo_id,
        "parameters": preset.parameters,
    }


@router.get("/ai-generated", response_model=List[PresetResponse])
async def get_ai_presets(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get all AI-generated presets."""
    result = await session.execute(
        select(Preset).where(
            Preset.user_id == current_user.id,
            Preset.is_ai_generated == True,
        ).order_by(Preset.created_at.desc())
    )
    presets = result.scalars().all()
    return [PresetResponse.model_validate(p) for p in presets]
