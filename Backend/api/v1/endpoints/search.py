"""Natural Language Search API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from typing import List

from Backend.database.session import get_session
from Backend.database.models import Photo, User, SearchHistory
from Backend.schemas.photo import SearchPhotosRequest, PhotoListResponse, PhotoResponse
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.services.search_engine import SearchEngine
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

search_engine = SearchEngine()


@router.post("/photos", response_model=PhotoListResponse)
async def search_photos(
    request: SearchPhotosRequest,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Natural language search for photos."""
    start_time = __import__("time").time()

    search_results = await search_engine.search(
        query=request.query,
        user_id=current_user.id,
        page=request.page,
        page_size=request.page_size,
    )

    processing_time = (__import__("time").time() - start_time) * 1000

    history = SearchHistory(
        user_id=current_user.id,
        query=request.query,
        results_count=len(search_results.get("results", [])),
    )
    session.add(history)
    await session.flush()

    return PhotoListResponse(
        photos=search_results.get("results", []),
        total=search_results.get("total", 0),
        page=request.page,
        page_size=request.page_size,
    )


@router.get("/suggestions")
async def get_search_suggestions(
    query: str = Query(..., min_length=2),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get search suggestions based on partial input."""
    suggestions = await search_engine.get_suggestions(query, current_user.id)
    return {"suggestions": suggestions}


@router.get("/history")
async def get_search_history(
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get recent search history."""
    result = await session.execute(
        select(SearchHistory)
        .where(SearchHistory.user_id == current_user.id)
        .order_by(SearchHistory.created_at.desc())
        .limit(limit)
    )
    history = result.scalars().all()
    return {
        "history": [
            {
                "id": h.id,
                "query": h.query,
                "results_count": h.results_count,
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ]
    }


@router.delete("/history", status_code=204)
async def clear_search_history(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Clear search history."""
    result = await session.execute(
        select(SearchHistory).where(SearchHistory.user_id == current_user.id)
    )
    history = result.scalars().all()
    for h in history:
        await session.delete(h)


@router.post("/natural")
async def natural_language_search(
    query: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Process natural language queries like 'Show me sunset photos'."""
    parsed = await search_engine.parse_natural_query(query)

    db_query = select(Photo).where(Photo.user_id == current_user.id)

    if parsed.get("scenes"):
        for scene in parsed["scenes"]:
            db_query = db_query.where(
                Photo.detected_scenes.as_string().ilike(f"%{scene}%")
            )

    if parsed.get("people"):
        if parsed["people"] == "single":
            db_query = db_query.where(
                Photo.detected_objects.as_string().contains("person")
            )
        elif parsed["people"] == "multiple" or parsed["people"] == "couple":
            db_query = db_query.where(
                Photo.detected_objects.as_string().contains("person")
            )

    if parsed.get("min_rating"):
        db_query = db_query.where(Photo.rating >= parsed["min_rating"])

    if parsed.get("is_flagged"):
        db_query = db_query.where(Photo.is_flagged == True)

    if parsed.get("time_of_day"):
        pass

    if parsed.get("location"):
        location = parsed["location"].lower()
        db_query = db_query.where(
            or_(
                Photo.caption.ilike(f"%{location}%"),
                Photo.title.ilike(f"%{location}%"),
                Photo.keywords.as_string().ilike(f"%{location}%"),
            )
        )

    db_query = db_query.order_by(Photo.created_at.desc()).limit(50)
    result = await session.execute(db_query)
    photos = result.scalars().all()

    history = SearchHistory(
        user_id=current_user.id,
        query=query,
        results_count=len(photos),
    )
    session.add(history)
    await session.flush()

    return {
        "query": query,
        "parsed": parsed,
        "results": [PhotoResponse.model_validate(p) for p in photos],
        "total": len(photos),
    }
