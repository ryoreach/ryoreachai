"""Batch Processing API endpoints."""

import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict, Any

from Backend.database.session import get_session
from Backend.database.models import BatchJob, Photo, User
from Backend.schemas.photo import BatchPhotoRequest, BatchJobResponse
from Backend.api.v1.endpoints.auth import get_current_user
from Backend.services.batch_processor import BatchProcessor
from Backend.utils.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

batch_processor = BatchProcessor()


@router.post("/edit", response_model=BatchJobResponse)
async def batch_edit(
    request: BatchPhotoRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Apply edits to multiple photos."""
    job = BatchJob(
        user_id=current_user.id,
        job_type="edit",
        status="pending",
        total_items=len(request.photo_ids),
        parameters={"photo_ids": request.photo_ids, "edits": request.parameters},
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)

    background_tasks.add_task(
        batch_processor.process_edit_job, job.id, request.photo_ids,
        request.parameters, current_user.id
    )

    logger.info(f"Batch edit job created: {job.id}")
    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=0,
        failed_items=0,
        progress=0.0,
        created_at=job.created_at,
    )


@router.post("/export", response_model=BatchJobResponse)
async def batch_export(
    request: BatchPhotoRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Export multiple photos."""
    job = BatchJob(
        user_id=current_user.id,
        job_type="export",
        status="pending",
        total_items=len(request.photo_ids),
        parameters={"photo_ids": request.photo_ids, "export_params": request.parameters},
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)

    background_tasks.add_task(
        batch_processor.process_export_job, job.id, request.photo_ids,
        request.parameters, current_user.id
    )

    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=0,
        failed_items=0,
        progress=0.0,
        created_at=job.created_at,
    )


@router.post("/caption", response_model=BatchJobResponse)
async def batch_caption(
    request: BatchPhotoRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Generate captions for multiple photos."""
    job = BatchJob(
        user_id=current_user.id,
        job_type="caption",
        status="pending",
        total_items=len(request.photo_ids),
        parameters={"photo_ids": request.photo_ids, "style": request.parameters.get("style")},
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)

    background_tasks.add_task(
        batch_processor.process_caption_job, job.id, request.photo_ids,
        request.parameters, current_user.id
    )

    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=0,
        failed_items=0,
        progress=0.0,
        created_at=job.created_at,
    )


@router.post("/keyword", response_model=BatchJobResponse)
async def batch_keyword(
    request: BatchPhotoRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Generate keywords for multiple photos."""
    job = BatchJob(
        user_id=current_user.id,
        job_type="keyword",
        status="pending",
        total_items=len(request.photo_ids),
        parameters={"photo_ids": request.photo_ids},
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)

    background_tasks.add_task(
        batch_processor.process_keyword_job, job.id, request.photo_ids,
        current_user.id
    )

    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=0,
        failed_items=0,
        progress=0.0,
        created_at=job.created_at,
    )


@router.post("/metadata", response_model=BatchJobResponse)
async def batch_metadata(
    request: BatchPhotoRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Update metadata for multiple photos."""
    job = BatchJob(
        user_id=current_user.id,
        job_type="metadata",
        status="pending",
        total_items=len(request.photo_ids),
        parameters={"photo_ids": request.photo_ids, "metadata": request.parameters},
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)

    background_tasks.add_task(
        batch_processor.process_metadata_job, job.id, request.photo_ids,
        request.parameters, current_user.id
    )

    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=0,
        failed_items=0,
        progress=0.0,
        created_at=job.created_at,
    )


@router.post("/rename", response_model=BatchJobResponse)
async def batch_rename(
    request: BatchPhotoRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Rename multiple photos."""
    job = BatchJob(
        user_id=current_user.id,
        job_type="rename",
        status="pending",
        total_items=len(request.photo_ids),
        parameters={
            "photo_ids": request.photo_ids,
            "pattern": request.parameters.get("pattern", "photo_{index}"),
        },
    )
    session.add(job)
    await session.flush()
    await session.refresh(job)

    background_tasks.add_task(
        batch_processor.process_rename_job, job.id, request.photo_ids,
        request.parameters, current_user.id
    )

    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=0,
        failed_items=0,
        progress=0.0,
        created_at=job.created_at,
    )


@router.get("/jobs", response_model=List[BatchJobResponse])
async def list_jobs(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """List all batch jobs for the current user."""
    result = await session.execute(
        select(BatchJob)
        .where(BatchJob.user_id == current_user.id)
        .order_by(BatchJob.created_at.desc())
        .limit(50)
    )
    jobs = result.scalars().all()

    return [
        BatchJobResponse(
            job_id=job.id,
            job_type=job.job_type,
            status=job.status,
            total_items=job.total_items,
            completed_items=job.completed_items,
            failed_items=job.failed_items,
            progress=(job.completed_items / job.total_items * 100) if job.total_items > 0 else 0,
            created_at=job.created_at,
        )
        for job in jobs
    ]


@router.get("/jobs/{job_id}", response_model=BatchJobResponse)
async def get_job_status(
    job_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Get the status of a batch job."""
    result = await session.execute(
        select(BatchJob).where(
            BatchJob.id == job_id, BatchJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return BatchJobResponse(
        job_id=job.id,
        job_type=job.job_type,
        status=job.status,
        total_items=job.total_items,
        completed_items=job.completed_items,
        failed_items=job.failed_items,
        progress=(job.completed_items / job.total_items * 100) if job.total_items > 0 else 0,
        created_at=job.created_at,
    )


@router.post("/cancel/{job_id}")
async def cancel_job(
    job_id: str,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Cancel a running batch job."""
    result = await session.execute(
        select(BatchJob).where(
            BatchJob.id == job_id, BatchJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = "cancelled"
    await session.flush()
    return {"success": True, "job_id": job_id}
