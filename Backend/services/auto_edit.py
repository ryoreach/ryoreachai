"""AI Auto Edit service for suggesting and applying photo edits."""

from typing import Dict, Any, List
from dataclasses import dataclass
from Backend.schemas.photo import EditSuggestion
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ScenePreset:
    """Preset editing parameters for a specific scene type."""
    name: str
    parameters: Dict[str, float]
    description: str


class AutoEditService:
    """Service for AI-powered automatic photo editing."""

    def __init__(self):
        self._scene_presets: Dict[str, ScenePreset] = {}
        self._style_presets: Dict[str, ScenePreset] = {}
        self._initialize_presets()

    def _initialize_presets(self):
        """Initialize scene-based and style-based editing presets."""
        self._scene_presets = {
            "portrait": ScenePreset(
                name="Portrait Enhancement",
                parameters={
                    "exposure": 0.3, "contrast": 5, "highlights": -15,
                    "shadows": 20, "whites": 5, "blacks": -5,
                    "texture": 25, "clarity": 10, "dehaze": 5,
                    "vibrance": 10, "saturation": -5, "sharpening": 40,
                    "noise_reduction": 15, "temperature": -2, "tint": 2,
                },
                description="Softens skin, enhances eyes, and balances skin tones",
            ),
            "landscape": ScenePreset(
                name="Landscape Enhancement",
                parameters={
                    "exposure": 0.2, "contrast": 15, "highlights": -20,
                    "shadows": 25, "whites": 10, "blacks": -10,
                    "texture": 30, "clarity": 25, "dehaze": 20,
                    "vibrance": 30, "saturation": 15, "sharpening": 50,
                    "noise_reduction": 10, "temperature": 5, "tint": -2,
                },
                description="Enriches colors, enhances details, and improves dynamic range",
            ),
            "sunset": ScenePreset(
                name="Sunset Enhancement",
                parameters={
                    "exposure": -0.3, "contrast": 20, "highlights": -30,
                    "shadows": 15, "whites": 5, "blacks": -5,
                    "temperature": 15, "tint": 10, "vibrance": 35,
                    "saturation": 20, "clarity": 15, "dehaze": 10,
                    "sharpening": 30,
                },
                description="Enhances warm golden and red tones in sunset scenes",
            ),
            "sunrise": ScenePreset(
                name="Sunrise Enhancement",
                parameters={
                    "exposure": 0.0, "contrast": 15, "highlights": -25,
                    "shadows": 20, "whites": 8, "blacks": -8,
                    "temperature": 10, "tint": 5, "vibrance": 30,
                    "saturation": 15, "clarity": 20, "dehaze": 15,
                    "sharpening": 35,
                },
                description="Enhances soft warm tones and morning atmosphere",
            ),
            "beach": ScenePreset(
                name="Beach Enhancement",
                parameters={
                    "exposure": 0.5, "contrast": 10, "highlights": -20,
                    "shadows": 15, "whites": 15, "blacks": -5,
                    "temperature": 3, "tint": -5, "vibrance": 25,
                    "saturation": 10, "clarity": 20, "dehaze": 25,
                    "sharpening": 40,
                },
                description="Brightens and enhances tropical colors",
            ),
            "mountain": ScenePreset(
                name="Mountain Enhancement",
                parameters={
                    "exposure": 0.1, "contrast": 20, "highlights": -25,
                    "shadows": 30, "whites": 10, "blacks": -15,
                    "texture": 40, "clarity": 35, "dehaze": 30,
                    "vibrance": 25, "saturation": 10, "sharpening": 60,
                    "noise_reduction": 10,
                },
                description="Enhances detail and texture in mountain scenes",
            ),
            "city": ScenePreset(
                name="City Enhancement",
                parameters={
                    "exposure": 0.2, "contrast": 15, "highlights": -15,
                    "shadows": 20, "whites": 10, "blacks": -10,
                    "texture": 30, "clarity": 25, "dehaze": 20,
                    "vibrance": 20, "saturation": 10, "sharpening": 50,
                    "noise_reduction": 15,
                },
                description="Enhances urban details and architecture",
            ),
            "street": ScenePreset(
                name="Street Enhancement",
                parameters={
                    "exposure": 0.3, "contrast": 20, "highlights": -10,
                    "shadows": 25, "whites": 5, "blacks": -15,
                    "texture": 35, "clarity": 30, "dehaze": 15,
                    "vibrance": 15, "saturation": 5, "sharpening": 45,
                    "noise_reduction": 20,
                },
                description="Gives street photography a vibrant, contrasty look",
            ),
            "night": ScenePreset(
                name="Night Enhancement",
                parameters={
                    "exposure": 0.8, "contrast": 25, "highlights": -40,
                    "shadows": 50, "whites": 5, "blacks": -30,
                    "temperature": -5, "tint": 5, "clarity": 20,
                    "dehaze": 15, "vibrance": 20, "saturation": 10,
                    "sharpening": 30, "noise_reduction": 50,
                },
                description="Brightens and reduces noise in night scenes",
            ),
            "food": ScenePreset(
                name="Food Enhancement",
                parameters={
                    "exposure": 0.4, "contrast": 10, "highlights": -10,
                    "shadows": 15, "whites": 8, "blacks": -5,
                    "temperature": 5, "tint": 3, "texture": 30,
                    "clarity": 20, "vibrance": 30, "saturation": 20,
                    "sharpening": 45,
                },
                description="Makes food look vibrant and appetizing",
            ),
            "animal": ScenePreset(
                name="Wildlife Enhancement",
                parameters={
                    "exposure": 0.2, "contrast": 15, "highlights": -15,
                    "shadows": 20, "whites": 10, "blacks": -5,
                    "texture": 40, "clarity": 25, "dehaze": 10,
                    "vibrance": 20, "saturation": 10, "sharpening": 60,
                    "noise_reduction": 20,
                },
                description="Enhances animal fur, feathers, and natural colors",
            ),
            "product": ScenePreset(
                name="Product Enhancement",
                parameters={
                    "exposure": 0.5, "contrast": 10, "highlights": -5,
                    "shadows": 10, "whites": 15, "blacks": -20,
                    "texture": 35, "clarity": 30, "dehaze": 10,
                    "vibrance": 15, "saturation": 5, "sharpening": 70,
                    "temperature": 0, "tint": 0,
                },
                description="Clean, professional product presentation",
            ),
            "wedding": ScenePreset(
                name="Wedding Enhancement",
                parameters={
                    "exposure": 0.3, "contrast": 5, "highlights": -10,
                    "shadows": 15, "whites": 8, "blacks": -3,
                    "texture": 20, "clarity": 10, "dehaze": 5,
                    "vibrance": 10, "saturation": -5, "sharpening": 30,
                    "temperature": 3, "tint": 2,
                },
                description="Soft, romantic look for wedding photos",
            ),
            "sports": ScenePreset(
                name="Sports Enhancement",
                parameters={
                    "exposure": 0.2, "contrast": 20, "highlights": -15,
                    "shadows": 15, "whites": 15, "blacks": -10,
                    "texture": 40, "clarity": 35, "dehaze": 10,
                    "vibrance": 25, "saturation": 15, "sharpening": 60,
                    "noise_reduction": 25,
                },
                description="Dynamic, high-impact look for sports photos",
            ),
        }

        self._style_presets = {
            "film_look": ScenePreset(
                name="Film Look",
                parameters={
                    "contrast": 10, "highlights": -20, "shadows": 25,
                    "whites": 5, "blacks": -15, "clarity": 5,
                    "dehaze": -5, "vibrance": 10, "saturation": -10,
                    "temperature": 5, "tint": 5, "grain": 30,
                },
                description="Classic film aesthetic with muted colors and grain",
            ),
            "hdr_look": ScenePreset(
                name="HDR Look",
                parameters={
                    "exposure": 0.0, "contrast": 30, "highlights": -40,
                    "shadows": 40, "whites": 15, "blacks": -20,
                    "texture": 50, "clarity": 45, "dehaze": 30,
                    "vibrance": 30, "saturation": 15, "sharpening": 60,
                },
                description="High dynamic range with extreme detail",
            ),
            "cinematic_look": ScenePreset(
                name="Cinematic Look",
                parameters={
                    "contrast": 20, "highlights": -25, "shadows": 30,
                    "whites": 5, "blacks": -20, "clarity": 15,
                    "dehaze": 5, "vibrance": 5, "saturation": -15,
                    "temperature": -5, "tint": 5,
                },
                description="Wide color gamut cinematic grading",
            ),
            "moody_look": ScenePreset(
                name="Moody Look",
                parameters={
                    "exposure": -0.5, "contrast": 25, "highlights": -30,
                    "shadows": 20, "whites": -10, "blacks": -25,
                    "clarity": 20, "dehaze": 15, "vibrance": 5,
                    "saturation": -20, "temperature": -5,
                },
                description="Dark, atmospheric moody aesthetic",
            ),
            "natural_look": ScenePreset(
                name="Natural Look",
                parameters={
                    "exposure": 0.0, "contrast": 5, "highlights": -5,
                    "shadows": 5, "whites": 3, "blacks": -3,
                    "texture": 10, "clarity": 5, "dehaze": 0,
                    "vibrance": 5, "saturation": 0, "sharpening": 20,
                },
                description="True-to-life natural appearance",
            ),
            "golden_hour_look": ScenePreset(
                name="Golden Hour Look",
                parameters={
                    "temperature": 20, "tint": 10, "exposure": 0.2,
                    "contrast": 10, "highlights": -20, "shadows": 15,
                    "vibrance": 25, "saturation": 15, "clarity": 10,
                },
                description="Warm golden hour sunlight effect",
            ),
            "vintage_look": ScenePreset(
                name="Vintage Look",
                parameters={
                    "contrast": 5, "highlights": -15, "shadows": 20,
                    "whites": -5, "blacks": -10, "clarity": -10,
                    "dehaze": -10, "vibrance": -10, "saturation": -20,
                    "temperature": 10, "tint": 5,
                },
                description="Retro vintage film aesthetic",
            ),
            "modern_look": ScenePreset(
                name="Modern Look",
                parameters={
                    "contrast": 15, "highlights": -10, "shadows": 15,
                    "whites": 10, "blacks": -10, "texture": 25,
                    "clarity": 20, "dehaze": 10, "vibrance": 15,
                    "saturation": 5, "sharpening": 35,
                },
                description="Clean, contemporary photographic style",
            ),
        }

    async def suggest_edits(
        self, image_path: str, scene_type: str, scene_data: Dict[str, Any]
    ) -> List[EditSuggestion]:
        """Generate edit suggestions based on scene detection."""
        suggestions = []

        if scene_type in self._scene_presets:
            preset = self._scene_presets[scene_type]
            suggestions.append(
                EditSuggestion(
                    edit_type="scene_enhance",
                    edit_name=preset.name,
                    parameters=preset.parameters,
                    confidence=0.85,
                    description=preset.description,
                )
            )

        light_level = scene_data.get("light_level", "unknown")
        if light_level == "low":
            suggestions.append(
                EditSuggestion(
                    edit_type="exposure",
                    edit_name="Low Light Correction",
                    parameters={"exposure": 1.0, "noise_reduction": 40},
                    confidence=0.75,
                    description="Brightens and denoises low-light images",
                )
            )

        if scene_type in ("portrait", "wedding"):
            suggestions.append(
                EditSuggestion(
                    edit_type="portrait",
                    edit_name="Portrait Softening",
                    parameters={"texture": 20, "clarity": 5, "sharpening": 25},
                    confidence=0.80,
                    description="Subtle skin softening and eye enhancement",
                )
            )

        if scene_data.get("has_sky", False):
            suggestions.append(
                EditSuggestion(
                    edit_type="sky",
                    edit_name="Sky Enhancement",
                    parameters={"dehaze": 15, "clarity": 10, "vibrance": 15},
                    confidence=0.70,
                    description="Enhances sky colors and cloud detail",
                )
            )

        return suggestions

    def get_default_parameters(self, scene_type: str) -> Dict[str, float]:
        """Get default editing parameters for a scene type."""
        if scene_type in self._scene_presets:
            return self._scene_presets[scene_type].parameters
        return {
            "exposure": 0.0, "contrast": 10, "highlights": -10,
            "shadows": 10, "whites": 5, "blacks": -5,
            "texture": 15, "clarity": 10, "dehaze": 5,
            "vibrance": 15, "saturation": 5, "sharpening": 30,
        }

    def get_one_click_parameters(self, scene_type: str) -> Dict[str, float]:
        """Get one-click enhancement parameters for a scene type."""
        base = self.get_default_parameters(scene_type)
        base["exposure"] = (base.get("exposure", 0) + 0.2)
        base["contrast"] = (base.get("contrast", 10) + 5)
        base["vibrance"] = (base.get("vibrance", 15) + 5)
        return base

    def get_style_parameters(self, style: str) -> Dict[str, float]:
        """Get parameters for a specific photographic style."""
        if style in self._style_presets:
            return self._style_presets[style].parameters
        return self.get_default_parameters("landscape")
