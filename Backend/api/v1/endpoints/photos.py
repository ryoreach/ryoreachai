"""Photo management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from typing import List, Optional

from Backend.database.session import get_session
from Backend.database.models import Photo, User
from Backend.schemas.photo import (
    PhotoCreate, PhotoUpdate, PhotoResponse, PhotoListResponse,
)
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("", response_model=PhotoResponse, status_code=201)
async def create_photo(
    photo_data: PhotoCreate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Register a new photo in the system."""
    photo = Photo(
        user_id=current_user.id,
        **photo_data.model_dump(),
    )
    session.add(photo)
    await session.flush()
    await session.refresh(photo)
    logger.info(f"Photo created: {photo.filename}")
    return photo


@router.get("", response_model=PhotoListResponse)
async def list_photos(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    rating_min: Optional[int] = Query(None, ge=0, le=5),
    is_flagged: Optional[bool] = None,
    is_rejected: Optional[bool] = None,
    format_filter: Optional[str] = Query(None, alias="format"),
    scene: Optional[str] = None,
    search: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """List photos with filtering and pagination."""
    query = select(Photo).where(Photo.user_id == current_user.id)

    if rating_min is not None:
        query = query.where(Photo.rating >= rating_min)
    if is_flagged is not None:
        query = query.where(Photo.is_flagged == is_flagged)
    if is_rejected is not None:
        query = query.where(Photo.is_rejected == is_rejected)
    if format_filter:
        query = query.where(Photo.format == format_filter.lower())
    if scene:
        query = query.where(Photo.detected_scenes.as_string().contains(scene))
    if search:
        search_filter = f"%{search}%"
        query = query.where(
            or_(
                Photo.filename.ilike(search_filter),
                Photo.caption.ilike(search_filter),
                Photo.title.ilike(search_filter),
            )
        )

    total_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(total_query)
    total = total_result.scalar()

    query = query.order_by(Photo.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await session.execute(query)
    photos = result.scalars().all()

    return PhotoListResponse(
        photos=list(photos),
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{photo_id}", response_model=PhotoResponse)
async def get_photo(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get a specific photo by ID."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    return photo


@router.patch("/{photo_id}", response_model=PhotoResponse)
async def update_photo(
    photo_id: str,
    photo_data: PhotoUpdate,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Update photo metadata."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    for field, value in photo_data.model_dump(exclude_unset=True).items():
        setattr(photo, field, value)

    await session.flush()
    await session.refresh(photo)
    return photo


@router.delete("/{photo_id}", status_code=204)
async def delete_photo(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Delete a photo record."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    await session.delete(photo)
    logger.info(f"Photo deleted: {photo_id}")


@router.post("/upload", response_model=PhotoResponse)
async def upload_photo(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Upload a photo file and create a record."""
    import aiofiles
    from pathlib import Path

    upload_dir = Path.home() / ".ryoreachai" / "uploads" / current_user.id
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / file.filename
    async with aiofiles.open(str(file_path), "wb") as f:
        content = await file.read()
        await f.write(content)

    photo = Photo(
        user_id=current_user.id,
        filename=file.filename,
        file_path=str(file_path),
        format=file.filename.split(".")[-1].lower(),
        file_size=len(content),
    )
    session.add(photo)
    await session.flush()
    await session.refresh(photo)

    logger.info(f"Photo uploaded: {file.filename}")
    return photo
