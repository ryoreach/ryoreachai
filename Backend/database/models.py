"""SQLAlchemy ORM models for Ryoreach AI."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text,
    JSON, ForeignKey, Enum as SAEnum, LargeBinary
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON

from Backend.database.session import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """User account model."""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    license_key = Column(String(255), nullable=True)
    license_expires = Column(DateTime, nullable=True)
    preferences = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    photos = relationship("Photo", back_populates="user", cascade="all, delete-orphan")
    presets = relationship("Preset", back_populates="user", cascade="all, delete-orphan")
    edit_history = relationship("EditHistory", back_populates="user", cascade="all, delete-orphan")


class Photo(Base):
    """Photo metadata and processing history."""
    __tablename__ = "photos"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=True)
    format = Column(String(10), nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    thumbnail_path = Column(String(1000), nullable=True)
    preview_path = Column(String(1000), nullable=True)
    hash = Column(String(64), nullable=True, index=True)
    is_raw = Column(Boolean, default=False)
    camera_model = Column(String(200), nullable=True)
    lens_model = Column(String(200), nullable=True)
    focal_length = Column(String(50), nullable=True)
    aperture = Column(String(20), nullable=True)
    shutter_speed = Column(String(20), nullable=True)
    iso = Column(Integer, nullable=True)
    taken_at = Column(DateTime, nullable=True)
    gps_latitude = Column(Float, nullable=True)
    gps_longitude = Column(Float, nullable=True)
    gps_altitude = Column(Float, nullable=True)
    rating = Column(Integer, default=0)
    flags = Column(Integer, default=0)
    color_label = Column(String(20), nullable=True)
    detected_scenes = Column(JSON, default=list)
    detected_objects = Column(JSON, default=list)
    ai_scores = Column(JSON, default=dict)
    caption = Column(Text, nullable=True)
    keywords = Column(JSON, default=list)
    title = Column(String(500), nullable=True)
    is_rejected = Column(Boolean, default=False)
    is_flagged = Column(Boolean, default=False)
    is_duplicate = Column(Boolean, default=False)
    blur_score = Column(Float, nullable=True)
    sharpness_score = Column(Float, nullable=True)
    exposure_score = Column(Float, nullable=True)
    composition_score = Column(Float, nullable=True)
    lighting_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="photos")
    edits = relationship("EditHistory", back_populates="photo", cascade="all, delete-orphan")
    masks = relationship("Mask", back_populates="photo", cascade="all, delete-orphan")


class EditHistory(Base):
    """Photo editing history."""
    __tablename__ = "edit_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    photo_id = Column(String(36), ForeignKey("photos.id"), nullable=False)
    edit_type = Column(String(50), nullable=False)
    edit_name = Column(String(200), nullable=True)
    parameters = Column(JSON, default=dict)
    before_image_path = Column(String(1000), nullable=True)
    after_image_path = Column(String(1000), nullable=True)
    is_favorite = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="edit_history")
    photo = relationship("Photo", back_populates="edits")


class Preset(Base):
    """User-defined editing presets."""
    __tablename__ = "presets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    parameters = Column(JSON, default=dict)
    thumbnail = Column(String(1000), nullable=True)
    is_default = Column(Boolean, default=False)
    is_ai_generated = Column(Boolean, default=False)
    use_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="presets")


class Mask(Base):
    """AI-generated masks for selective editing."""
    __tablename__ = "masks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    photo_id = Column(String(36), ForeignKey("photos.id"), nullable=False)
    mask_type = Column(String(50), nullable=False)
    mask_data = Column(JSON, default=dict)
    parameters = Column(JSON, default=dict)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    photo = relationship("Photo", back_populates="masks")


class BatchJob(Base):
    """Batch processing jobs."""
    __tablename__ = "batch_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    job_type = Column(String(50), nullable=False)
    status = Column(String(20), default="pending")
    total_items = Column(Integer, default=0)
    completed_items = Column(Integer, default=0)
    failed_items = Column(Integer, default=0)
    parameters = Column(JSON, default=dict)
    error_log = Column(JSON, default=list)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SearchHistory(Base):
    """Natural language search history."""
    __tablename__ = "search_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    query = Column(String(1000), nullable=False)
    query_embedding = Column(LargeBinary, nullable=True)
    results_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class ModelCache(Base):
    """AI model download and cache tracking."""
    __tablename__ = "model_cache"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    model_name = Column(String(200), nullable=False, index=True)
    model_version = Column(String(50), nullable=True)
    model_path = Column(String(1000), nullable=False)
    model_size_mb = Column(Float, nullable=True)
    downloaded_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class SystemLog(Base):
    """System activity and error logs."""
    __tablename__ = "system_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    level = Column(String(20), nullable=False)
    source = Column(String(200), nullable=True)
    message = Column(Text, nullable=False)
    details = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
