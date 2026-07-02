"""Main API router aggregating all endpoint modules."""

from fastapi import APIRouter

from Backend.api.v1.endpoints import (
    auth,
    photos,
    edits,
    ai_auto,
    ai_detect,
    ai_mask,
    ai_generative,
    ai_culling,
    batch,
    presets,
    search,
    license,
    health,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(photos.router, prefix="/photos", tags=["Photos"])
api_router.include_router(edits.router, prefix="/edits", tags=["Edits"])
api_router.include_router(ai_auto.router, prefix="/ai/auto", tags=["AI Auto Edit"])
api_router.include_router(ai_detect.router, prefix="/ai/detect", tags=["AI Detection"])
api_router.include_router(ai_mask.router, prefix="/ai/mask", tags=["AI Masking"])
api_router.include_router(ai_generative.router, prefix="/ai/generative", tags=["Generative AI"])
api_router.include_router(ai_culling.router, prefix="/ai/culling", tags=["Photo Culling"])
api_router.include_router(batch.router, prefix="/batch", tags=["Batch Processing"])
api_router.include_router(presets.router, prefix="/presets", tags=["Presets"])
api_router.include_router(search.router, prefix="/search", tags=["Search"])
api_router.include_router(license.router, prefix="/license", tags=["License"])
api_router.include_router(health.router, prefix="/health", tags=["Health"])
