"""Generative AI API endpoints for captions, keywords, etc."""

import time
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from Backend.database.session import get_session
from Backend.database.models import Photo, User
from Backend.schemas.photo import GenerativeContentRequest, GenerativeContentResponse
from Backend.ai.generative.content_generator import ContentGenerator
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

content_generator = ContentGenerator()


@router.post("/generate", response_model=GenerativeContentResponse)
async def generate_content(
    request: GenerativeContentRequest,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Generate AI content for a photo."""
    result = await session.execute(
        select(Photo).where(Photo.id == request.photo_id, Photo.user_id == current_user.id)
    )
    photo = result.scalar_one_or_none()
    if photo is None:
        raise HTTPException(status_code=404, detail="Photo not found")

    start_time = time.time()
    content_result = await content_generator.generate(
        content_type=request.content_type,
        image_path=photo.file_path,
        detected_scenes=photo.detected_scenes,
        detected_objects=photo.detected_objects,
        style=request.style,
        language=request.language,
    )
    processing_time = (time.time() - start_time) * 1000

    if request.content_type == "caption":
        photo.caption = content_result.get("content")
    elif request.content_type == "keywords":
        photo.keywords = content_result.get("content", "").split(",")
    elif request.content_type == "title":
        photo.title = content_result.get("content")

    await session.flush()

    return GenerativeContentResponse(
        content_type=request.content_type,
        content=content_result.get("content", ""),
        alternatives=content_result.get("alternatives", []),
        processing_time_ms=round(processing_time, 2),
    )


@router.post("/batch-generate")
async def batch_generate_content(
    requests: list[GenerativeContentRequest],
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Generate content for multiple photos."""
    results = []
    for req in requests:
        result = await session.execute(
            select(Photo).where(
                Photo.id == req.photo_id, Photo.user_id == current_user.id
            )
        )
        photo = result.scalar_one_or_none()
        if photo is None:
            results.append({"photo_id": req.photo_id, "error": "Photo not found"})
            continue

        content_result = await content_generator.generate(
            content_type=req.content_type,
            image_path=photo.file_path,
            detected_scenes=photo.detected_scenes,
            detected_objects=photo.detected_objects,
            style=req.style,
            language=req.language,
        )
        results.append({
            "photo_id": req.photo_id,
            "content_type": req.content_type,
            "content": content_result.get("content", ""),
        })

    return {"results": results, "total": len(results)}
