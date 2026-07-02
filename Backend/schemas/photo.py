"""Pydantic schemas for photo operations."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class PhotoBase(BaseModel):
    filename: str
    file_path: str
    format: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    camera_model: Optional[str] = None


class PhotoCreate(PhotoBase):
    pass


class PhotoUpdate(BaseModel):
    rating: Optional[int] = None
    flags: Optional[int] = None
    color_label: Optional[str] = None
    caption: Optional[str] = None
    title: Optional[str] = None
    keywords: Optional[List[str]] = None
    is_rejected: Optional[bool] = None
    is_flagged: Optional[bool] = None


class PhotoResponse(PhotoBase):
    id: str
    user_id: str
    file_size: Optional[int] = None
    caption: Optional[str] = None
    title: Optional[str] = None
    thumbnail_path: Optional[str] = None
    preview_path: Optional[str] = None
    is_raw: bool = False
    detected_scenes: List[Any] = []
    detected_objects: List[Dict[str, Any]] = []
    ai_scores: Dict[str, Any] = {}
    rating: int = 0
    flags: int = 0
    color_label: Optional[str] = None
    keywords: List[str] = []
    is_rejected: bool = False
    is_flagged: bool = False
    is_duplicate: bool = False
    blur_score: Optional[float] = None
    sharpness_score: Optional[float] = None
    exposure_score: Optional[float] = None
    composition_score: Optional[float] = None
    lighting_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PhotoListResponse(BaseModel):
    photos: List[PhotoResponse]
    total: int
    page: int
    page_size: int


class BatchPhotoRequest(BaseModel):
    photo_ids: List[str]
    parameters: Dict[str, Any] = {}


class SearchPhotosRequest(BaseModel):
    query: str
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)


class SceneDetectionResponse(BaseModel):
    photo_id: str
    scenes: List[Dict[str, Any]]
    confidence_scores: Dict[str, float]


class EditParameters(BaseModel):
    exposure: Optional[float] = None
    contrast: Optional[float] = None
    highlights: Optional[float] = None
    shadows: Optional[float] = None
    whites: Optional[float] = None
    blacks: Optional[float] = None
    temperature: Optional[float] = None
    tint: Optional[float] = None
    texture: Optional[float] = None
    clarity: Optional[float] = None
    dehaze: Optional[float] = None
    vibrance: Optional[float] = None
    saturation: Optional[float] = None
    sharpening: Optional[float] = None
    noise_reduction: Optional[float] = None
    vignette: Optional[float] = None


class EditSuggestion(BaseModel):
    edit_type: str
    edit_name: str
    parameters: EditParameters
    confidence: float
    description: str


class AutoEditResponse(BaseModel):
    photo_id: str
    suggestions: List[EditSuggestion]
    applied_parameters: EditParameters
    scene_type: str
    processing_time_ms: float


class MaskCreateRequest(BaseModel):
    photo_id: str
    mask_type: str
    parameters: Dict[str, Any] = {}


class MaskResponse(BaseModel):
    id: str
    photo_id: str
    mask_type: str
    parameters: Dict[str, Any]
    confidence: float
    created_at: datetime

    model_config = {"from_attributes": True}


class GenerativeContentRequest(BaseModel):
    photo_id: str
    content_type: str = Field(..., pattern="^(caption|keywords|title|instagram_caption|seo_metadata|alt_text|hashtags|client_description)$")
    style: Optional[str] = None
    language: str = "en"


class GenerativeContentResponse(BaseModel):
    content_type: str
    content: str
    alternatives: List[str] = []
    processing_time_ms: float


class CullingResult(BaseModel):
    photo_id: str
    is_blurry: bool = False
    has_closed_eyes: bool = False
    is_out_of_focus: bool = False
    is_duplicate: bool = False
    best_smile_score: float = 0.0
    composition_score: float = 0.0
    lighting_score: float = 0.0
    sharpness_score: float = 0.0
    overall_score: float = 0.0
    suggested_rating: int = 0
    should_flag: bool = False
    should_reject: bool = False


class BatchJobResponse(BaseModel):
    job_id: str
    job_type: str
    status: str
    total_items: int
    completed_items: int
    failed_items: int
    progress: float
    created_at: datetime


class PresetCreate(BaseModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    parameters: Dict[str, Any] = {}
    thumbnail: Optional[str] = None


class PresetResponse(PresetCreate):
    id: str
    user_id: str
    is_default: bool = False
    is_ai_generated: bool = False
    use_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=8, max_length=255)


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class LicenseActivateRequest(BaseModel):
    license_key: str
    user_id: str


class LicenseResponse(BaseModel):
    valid: bool
    tier: str
    features: Dict[str, Any]
    expires_at: Optional[datetime] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    uptime: float
    gpu_available: bool
    models_loaded: int
    active_jobs: int
