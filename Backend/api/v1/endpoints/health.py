"""Health check API endpoint."""

import time
import psutil
import platform
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from Backend.database.session import get_session
from Backend.database.models import BatchJob, ModelCache
from Backend.core.config import settings
from Backend.schemas.photo import HealthResponse

router = APIRouter()
start_time = time.time()


@router.get("", response_model=HealthResponse)
async def health_check(session: AsyncSession = Depends(get_session)):
    """Comprehensive health check endpoint."""
    gpu_available = False
    try:
        import torch
        gpu_available = torch.cuda.is_available()
    except ImportError:
        pass

    if not gpu_available:
        try:
            import onnxruntime
            gpu_available = "CUDA" in onnxruntime.get_available_providers()
        except ImportError:
            pass

    models_count_result = await session.execute(
        select(func.count()).select_from(ModelCache)
    )
    models_loaded = models_count_result.scalar() or 0

    active_jobs_result = await session.execute(
        select(func.count()).select_from(
            select(BatchJob).where(BatchJob.status == "running").subquery()
        )
    )
    active_jobs = active_jobs_result.scalar() or 0

    uptime = time.time() - start_time

    return HealthResponse(
        status="healthy",
        version=settings.VERSION,
        uptime=round(uptime, 2),
        gpu_available=gpu_available,
        models_loaded=models_loaded,
        active_jobs=active_jobs,
    )


@router.get("/system")
async def system_info():
    """Get system information."""
    return {
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_count": psutil.cpu_count(),
        "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
        "memory_available_gb": round(psutil.virtual_memory().available / (1024**3), 2),
        "disk_total_gb": round(psutil.disk_usage("/").total / (1024**3), 2),
        "disk_free_gb": round(psutil.disk_usage("/").free / (1024**3), 2),
        "server_time": datetime.utcnow().isoformat(),
        "config": {
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
            "workers": settings.WORKERS,
            "ai_device": settings.AI_DEVICE,
            "ai_use_gpu": settings.AI_USE_GPU,
            "ai_use_onnx": settings.AI_USE_ONNX,
            "ai_use_tensorrt": settings.AI_USE_TENSORRT,
        },
    }
