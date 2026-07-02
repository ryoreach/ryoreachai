"""Photo Culling AI API endpoints."""

import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from Backend.database.session import get_session
from Backend.database.models import Photo, User
from Backend.schemas.photo import CullingResult
from Backend.ai.culling.culling_engine import CullingEngine
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

culling_engine = CullingEngine()


@router.post("/analyze/{photo_id}", response_model=CullingResult)
async def analyze_photo(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Analyze a single photo for culling decisions."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()
    culling_result = await culling_engine.analyze(photo.file_path)
    processing_time = (time.time() - start_time) * 1000

    photo.blur_score = culling_result.get("blur_score")
    photo.sharpness_score = culling_result.get("sharpness_score")
    photo.exposure_score = culling_result.get("exposure_score")
    photo.composition_score = culling_result.get("composition_score")
    photo.lighting_score = culling_result.get("lighting_score")
    photo.is_rejected = culling_result.get("should_reject", False)
    photo.is_flagged = culling_result.get("should_flag", False)
    await session.flush()

    return CullingResult(
        photo_id=photo_id,
        is_blurry=culling_result.get("is_blurry", False),
        has_closed_eyes=culling_result.get("has_closed_eyes", False),
        is_out_of_focus=culling_result.get("is_out_of_focus", False),
        is_duplicate=culling_result.get("is_duplicate", False),
        best_smile_score=culling_result.get("best_smile_score", 0.0),
        composition_score=culling_result.get("composition_score", 0.0),
        lighting_score=culling_result.get("lighting_score", 0.0),
        sharpness_score=culling_result.get("sharpness_score", 0.0),
        overall_score=culling_result.get("overall_score", 0.0),
        suggested_rating=culling_result.get("suggested_rating", 0),
        should_flag=culling_result.get("should_flag", False),
        should_reject=culling_result.get("should_reject", False),
    )


@router.post("/batch-analyze")
async def batch_analyze_photos(
    photo_ids: List[str],
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Analyze multiple photos for culling."""
    results = []
    for photo_id in photo_ids:
        result = await session.execute(
            select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
        )
        photo = result.scalar_one_or_none()
        if photo is None:
            continue

        culling_result = await culling_engine.analyze(photo.file_path)
        photo.blur_score = culling_result.get("blur_score")
        photo.sharpness_score = culling_result.get("sharpness_score")
        photo.exposure_score = culling_result.get("exposure_score")
        photo.composition_score = culling_result.get("composition_score")
        photo.lighting_score = culling_result.get("lighting_score")
        photo.is_rejected = culling_result.get("should_reject", False)
        photo.is_flagged = culling_result.get("should_flag", False)

        results.append({
            "photo_id": photo_id,
            "filename": photo.filename,
            "overall_score": culling_result.get("overall_score", 0.0),
            "suggested_rating": culling_result.get("suggested_rating", 0),
            "should_flag": culling_result.get("should_flag", False),
            "should_reject": culling_result.get("should_reject", False),
        })

    await session.flush()
    return {
        "results": sorted(results, key=lambda x: x["overall_score"], reverse=True),
        "total": len(results),
    }


@router.post("/flag-good/{photo_id}")
async def flag_good_photo(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Flag a photo as good."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    photo.is_flagged = True
    photo.is_rejected = False
    await session.flush()
    return {"success": True, "photo_id": photo_id}


@router.post("/reject-bad/{photo_id}")
async def reject_bad_photo(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Reject a bad photo."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")
    photo.is_rejected = True
    photo.is_flagged = False
    await session.flush()
    return {"success": True, "photo_id": photo_id}
