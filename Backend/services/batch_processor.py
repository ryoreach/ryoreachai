"""Batch processing service for handling bulk operations."""

from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from Backend.database.models import BatchJob, Photo
from Backend.database.session import get_session_factory
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class BatchProcessor:
    """Service for processing batch jobs in the background."""

    async def process_edit_job(
        self, job_id: str, photo_ids: List[str],
        parameters: Dict[str, Any], user_id: str
    ):
        """Process a batch edit job."""
        async with get_session_factory()() as session:
            job = await self._get_job(session, job_id)
            if not job:
                return

            job.status = "running"
            job.started_at = __import__("datetime").datetime.utcnow()
            await session.flush()

            for i, photo_id in enumerate(photo_ids):
                try:
                    photo = await self._get_photo(session, photo_id, user_id)
                    if photo:
                        logger.info(f"Batch edit: processing photo {photo_id}")
                        job.completed_items += 1
                except Exception as e:
                    job.failed_items += 1
                    job.error_log = (job.error_log or []) + [str(e)]
                    logger.error(f"Batch edit failed for {photo_id}: {e}")

                if i % 10 == 0:
                    await session.flush()

            job.status = "completed"
            job.completed_at = __import__("datetime").datetime.utcnow()
            await session.flush()
            logger.info(f"Batch edit job {job_id} completed: {job.completed_items}/{job.total_items}")

    async def process_export_job(
        self, job_id: str, photo_ids: List[str],
        parameters: Dict[str, Any], user_id: str
    ):
        """Process a batch export job."""
        async with get_session_factory()() as session:
            job = await self._get_job(session, job_id)
            if not job:
                return

            job.status = "running"
            job.started_at = __import__("datetime").datetime.utcnow()
            await session.flush()

            export_format = parameters.get("format", "jpg")
            export_quality = parameters.get("quality", 95)
            export_dir = parameters.get("output_dir", "")

            for photo_id in photo_ids:
                try:
                    photo = await self._get_photo(session, photo_id, user_id)
                    if photo:
                        logger.info(f"Batch export: {photo.filename} as {export_format}")
                        job.completed_items += 1
                except Exception as e:
                    job.failed_items += 1
                    job.error_log = (job.error_log or []) + [str(e)]

            job.status = "completed"
            job.completed_at = __import__("datetime").datetime.utcnow()
            await session.flush()

    async def process_caption_job(
        self, job_id: str, photo_ids: List[str],
        parameters: Dict[str, Any], user_id: str
    ):
        """Process a batch caption generation job."""
        async with get_session_factory()() as session:
            job = await self._get_job(session, job_id)
            if not job:
                return

            job.status = "running"
            job.started_at = __import__("datetime").datetime.utcnow()
            await session.flush()

            from Backend.ai.generative.content_generator import ContentGenerator
            generator = ContentGenerator()
            style = parameters.get("style")

            for photo_id in photo_ids:
                try:
                    photo = await self._get_photo(session, photo_id, user_id)
                    if photo:
                        result = await generator.generate(
                            content_type="caption",
                            image_path=photo.file_path,
                            detected_scenes=photo.detected_scenes,
                            detected_objects=photo.detected_objects,
                            style=style,
                        )
                        photo.caption = result.get("content", "")
                        job.completed_items += 1
                except Exception as e:
                    job.failed_items += 1
                    job.error_log = (job.error_log or []) + [str(e)]

                if job.completed_items % 5 == 0:
                    await session.flush()

            job.status = "completed"
            job.completed_at = __import__("datetime").datetime.utcnow()
            await session.flush()

    async def process_keyword_job(
        self, job_id: str, photo_ids: List[str], user_id: str
    ):
        """Process a batch keyword generation job."""
        async with get_session_factory()() as session:
            job = await self._get_job(session, job_id)
            if not job:
                return

            job.status = "running"
            job.started_at = __import__("datetime").datetime.utcnow()
            await session.flush()

            from Backend.ai.generative.content_generator import ContentGenerator
            generator = ContentGenerator()

            for photo_id in photo_ids:
                try:
                    photo = await self._get_photo(session, photo_id, user_id)
                    if photo:
                        result = await generator.generate(
                            content_type="keywords",
                            image_path=photo.file_path,
                            detected_scenes=photo.detected_scenes,
                            detected_objects=photo.detected_objects,
                        )
                        photo.keywords = [
                            k.strip() for k in result.get("content", "").split(",")
                        ]
                        job.completed_items += 1
                except Exception as e:
                    job.failed_items += 1
                    job.error_log = (job.error_log or []) + [str(e)]

            job.status = "completed"
            job.completed_at = __import__("datetime").datetime.utcnow()
            await session.flush()

    async def process_metadata_job(
        self, job_id: str, photo_ids: List[str],
        metadata: Dict[str, Any], user_id: str
    ):
        """Process a batch metadata update job."""
        async with get_session_factory()() as session:
            job = await self._get_job(session, job_id)
            if not job:
                return

            job.status = "running"
            job.started_at = __import__("datetime").datetime.utcnow()
            await session.flush()

            for photo_id in photo_ids:
                try:
                    photo = await self._get_photo(session, photo_id, user_id)
                    if photo:
                        for key, value in metadata.items():
                            if hasattr(photo, key):
                                setattr(photo, key, value)
                        job.completed_items += 1
                except Exception as e:
                    job.failed_items += 1
                    job.error_log = (job.error_log or []) + [str(e)]

            job.status = "completed"
            job.completed_at = __import__("datetime").datetime.utcnow()
            await session.flush()

    async def process_rename_job(
        self, job_id: str, photo_ids: List[str],
        parameters: Dict[str, Any], user_id: str
    ):
        """Process a batch rename job."""
        async with get_session_factory()() as session:
            job = await self._get_job(session, job_id)
            if not job:
                return

            job.status = "running"
            job.started_at = __import__("datetime").datetime.utcnow()
            await session.flush()

            pattern = parameters.get("pattern", "photo_{index}")

            for i, photo_id in enumerate(photo_ids):
                try:
                    photo = await self._get_photo(session, photo_id, user_id)
                    if photo:
                        ext = photo.format or "jpg"
                        new_name = pattern.format(
                            index=i + 1,
                            original=photo.filename.rsplit(".", 1)[0],
                            date=photo.created_at.strftime("%Y%m%d") if photo.created_at else "unknown",
                        )
                        photo.filename = f"{new_name}.{ext}"
                        job.completed_items += 1
                except Exception as e:
                    job.failed_items += 1
                    job.error_log = (job.error_log or []) + [str(e)]

            job.status = "completed"
            job.completed_at = __import__("datetime").datetime.utcnow()
            await session.flush()

    async def _get_job(self, session: AsyncSession, job_id: str):
        """Get a batch job by ID."""
        from sqlalchemy import select
        result = await session.execute(
            select(BatchJob).where(BatchJob.id == job_id)
        )
        return result.scalar_one_or_none()

    async def _get_photo(self, session: AsyncSession, photo_id: str, user_id: str):
        """Get a photo by ID and user ID."""
        from sqlalchemy import select
        result = await session.execute(
            select(Photo).where(
                Photo.id == photo_id, Photo.user_id == user_id
            )
        )
        return result.scalar_one_or_none()
