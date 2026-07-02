"""Tests for AI services."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from Backend.services.auto_edit import AutoEditService
from Backend.services.search_engine import SearchEngine
from Backend.ai.detection.scene_detector import SceneDetector
from Backend.ai.detection.object_detector import ObjectDetector
from Backend.ai.generative.content_generator import ContentGenerator
from Backend.ai.masking.mask_generator import MaskGenerator
from Backend.ai.culling.culling_engine import CullingEngine
from Backend.ai.editing.edit_engine import EditEngine


@pytest.mark.asyncio
async def test_auto_edit_service():
    """Test auto edit service suggestions."""
    service = AutoEditService()

    suggestions = await service.suggest_edits(
        image_path="/fake/path.jpg",
        scene_type="portrait",
        scene_data={"primary_scene": "portrait", "has_sky": False},
    )
    assert len(suggestions) > 0
    assert suggestions[0].edit_name == "Portrait Enhancement"

    params = service.get_default_parameters("landscape")
    assert "exposure" in params
    assert "contrast" in params
    assert "clarity" in params

    style_params = service.get_style_parameters("cinematic_look")
    assert "contrast" in style_params
    assert style_params["contrast"] == 20


@pytest.mark.asyncio
async def test_scene_detector():
    """Test scene detector with fallback logic."""
    detector = SceneDetector()

    result = await detector.detect_scene("test_portrait_photo.jpg")
    assert "primary_scene" in result
    assert result["primary_scene"] == "portrait"

    result = await detector.detect_scene("beach_sunset_photo.jpg")
    assert result["primary_scene"] in ("sunset", "beach")


@pytest.mark.asyncio
async def test_object_detector():
    """Test object detector fallback."""
    detector = ObjectDetector()
    objects = await detector.detect_objects("test_image.jpg")
    assert isinstance(objects, list)


@pytest.mark.asyncio
async def test_content_generator():
    """Test generative content."""
    generator = ContentGenerator()

    caption = await generator.generate(
        content_type="caption",
        image_path="/fake/path.jpg",
        detected_scenes=["sunset"],
        detected_objects=[{"class": "person", "confidence": 0.9}],
    )
    assert "content" in caption
    assert len(caption["content"]) > 0

    keywords = await generator.generate(
        content_type="keywords",
        image_path="/fake/path.jpg",
        detected_scenes=["landscape"],
    )
    assert "content" in keywords
    assert "photography" in keywords["content"]

    hashtags = await generator.generate(
        content_type="hashtags",
        image_path="/fake/path.jpg",
        detected_scenes=["portrait"],
    )
    assert "content" in hashtags
    assert "#" in hashtags["content"]


@pytest.mark.asyncio
async def test_mask_generator():
    """Test mask generation."""
    import numpy as np
    from PIL import Image
    from pathlib import Path
    import tempfile

    import os
    f = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    try:
        img = Image.fromarray(np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8))
        img.save(f.name)
        f.close()

        generator = MaskGenerator()
        sky_mask = await generator.generate_mask(f.name, "sky")
        assert "data" in sky_mask
        assert "confidence" in sky_mask
    finally:
        if os.path.exists(f.name):
            Path(f.name).unlink()


@pytest.mark.asyncio
async def test_culling_engine():
    """Test culling engine."""
    import numpy as np
    from PIL import Image
    from pathlib import Path
    import tempfile

    import os
    f = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    try:
        img = Image.fromarray(np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8))
        img.save(f.name)
        f.close()

        engine = CullingEngine()
        result = await engine.analyze(f.name)
        assert "overall_score" in result
        assert "is_blurry" in result
        assert "suggested_rating" in result
        assert 1 <= result["suggested_rating"] <= 5
    finally:
        if os.path.exists(f.name):
            Path(f.name).unlink()


@pytest.mark.asyncio
async def test_edit_engine():
    """Test edit engine."""
    import numpy as np
    from PIL import Image
    from pathlib import Path
    import tempfile

    import os
    f = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    out_f = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    try:
        img = Image.fromarray(np.ones((100, 100, 3), dtype=np.uint8) * 128)
        img.save(f.name)
        f.close()
        out_f.close()

        engine = EditEngine()
        result = await engine.apply_edits(
            f.name,
            parameters={"exposure": 0.5, "contrast": 10, "saturation": 5},
            output_path=out_f.name,
        )
        assert result["success"] is True
        assert result["output_path"] == out_f.name
        assert "parameters_applied" in result
    finally:
        if os.path.exists(out_f.name):
            Path(out_f.name).unlink()
        if os.path.exists(f.name):
            Path(f.name).unlink()


@pytest.mark.asyncio
async def test_search_engine_parse():
    """Test natural language query parsing."""
    engine = SearchEngine()

    result = await engine.parse_natural_query("Show me all sunset photos")
    assert "sunset" in result["scenes"]

    result = await engine.parse_natural_query("Show wedding photos with two people")
    assert "wedding" in result["scenes"]
    assert result["has_people"] is True
    assert result["people"] == "couple"

    result = await engine.parse_natural_query("Show me photos taken in Phnom Penh")
    assert result["location"] is not None
    assert "phnom penh" in result["location"].lower()

    result = await engine.parse_natural_query("Show me all best photos")
    assert result["min_rating"] == 5


@pytest.mark.asyncio
async def test_search_engine_suggestions():
    """Test search suggestions."""
    engine = SearchEngine()
    suggestions = await engine.get_suggestions("sun", "test_user")
    assert len(suggestions) > 0
    assert any("sunset" in s for s in suggestions)
