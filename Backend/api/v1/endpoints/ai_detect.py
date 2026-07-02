"""AI Scene and Object Detection API endpoints."""

import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from Backend.database.session import get_session
from Backend.database.models import Photo, User
from Backend.schemas.photo import SceneDetectionResponse
from Backend.ai.detection.scene_detector import SceneDetector
from Backend.ai.detection.object_detector import ObjectDetector
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

scene_detector = SceneDetector()
object_detector = ObjectDetector()


@router.post("/scene/{photo_id}", response_model=SceneDetectionResponse)
async def detect_scene(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Detect scene type(s) in a photo."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()
    detection = await scene_detector.detect_scene(photo.file_path)
    processing_time = (time.time() - start_time) * 1000

    photo.detected_scenes = detection.get("scenes", [])
    await session.flush()

    return SceneDetectionResponse(
        photo_id=photo_id,
        scenes=detection.get("scenes", []),
        confidence_scores=detection.get("confidence_scores", {}),
    )


@router.post("/objects/{photo_id}")
async def detect_objects(
    photo_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Detect objects in a photo."""
    result = await session.execute(
        select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()
    objects = await object_detector.detect_objects(photo.file_path)
    processing_time = (time.time() - start_time) * 1000

    photo.detected_objects = objects
    await session.flush()

    return {
        "photo_id": photo_id,
        "objects": objects,
        "object_count": len(objects),
        "processing_time_ms": round(processing_time, 2),
    }


@router.post("/batch-detect")
async def batch_detect_scenes(
    photo_ids: List[str],
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Detect scenes for multiple photos."""
    results = []
    for photo_id in photo_ids:
        result = await session.execute(
            select(Photo).where(Photo.id == photo_id, Photo.user_id == current_user.id)
        )
        photo = result.scalar_one_or_none()
        if photo is None:
            continue

        detection = await scene_detector.detect_scene(photo.file_path)
        photo.detected_scenes = detection.get("scenes", [])
        results.append({
            "photo_id": photo_id,
            "scenes": detection.get("scenes", []),
            "primary": detection.get("primary_scene", "unknown"),
        })

    await session.flush()
    return {"results": results, "total": len(results)}
