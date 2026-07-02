"""Edit history and management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional

from Backend.database.session import get_session
from Backend.database.models import EditHistory, Photo, User
from Backend.schemas.photo import EditParameters
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/history/{photo_id}")
async def get_edit_history(
    photo_id: str,
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get edit history for a photo."""
    result = await session.execute(
        select(EditHistory)
        .where(
            EditHistory.photo_id == photo_id,
            EditHistory.user_id == current_user.id,
        )
        .order_by(EditHistory.created_at.desc())
        .limit(limit)
    )
    history = result.scalars().all()
    return {"history": history, "total": len(history)}


@router.post("/apply/{photo_id}")
async def apply_edit(
    photo_id: str,
    edit_name: str,
    parameters: EditParameters,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Apply an edit to a photo and record in history."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    history_entry = EditHistory(
        user_id=current_user.id,
        photo_id=photo_id,
        edit_type="manual",
        edit_name=edit_name,
        parameters=parameters.model_dump(exclude_none=True),
    )
    session.add(history_entry)
    await session.flush()

    logger.info(f"Edit applied: {edit_name} to photo {photo_id}")
    return {"success": True, "edit_id": history_entry.id}


@router.delete("/history/{edit_id}", status_code=204)
async def delete_edit_history(
    edit_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Delete an edit history entry."""
    result = await session.execute(
        select(EditHistory).where(
            EditHistory.id == edit_id,
            EditHistory.user_id == current_user.id,
        )
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Edit history entry not found")
    await session.delete(entry)


@router.post("/undo/{photo_id}")
async def undo_last_edit(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Undo the last edit applied to a photo."""
    result = await session.execute(
        select(EditHistory)
        .where(
            EditHistory.photo_id == photo_id,
            EditHistory.user_id == current_user.id,
        )
        .order_by(EditHistory.created_at.desc())
        .limit(1)
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="No edits to undo")
    await session.delete(entry)
    return {"success": True, "undone_edit": entry.edit_name}


@router.post("/favorite/{edit_id}")
async def toggle_edit_favorite(
    edit_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Toggle favorite status of an edit."""
    result = await session.execute(
        select(EditHistory).where(
            EditHistory.id == edit_id,
            EditHistory.user_id == current_user.id,
        )
    )
    entry = result.scalar_one_or_none()
    if entry is None:
        raise HTTPException(status_code=404, detail="Edit history entry not found")
    entry.is_favorite = not entry.is_favorite
    await session.flush()
    return {"success": True, "is_favorite": entry.is_favorite}
