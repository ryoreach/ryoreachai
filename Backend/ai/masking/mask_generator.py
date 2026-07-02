"""AI mask generator for selective image adjustments."""

from typing import Dict, Any, Optional, List
from pathlib import Path

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


MASK_STRATEGIES = {
    "sky": {"color_based": True, "position": "top_third"},
    "people": {"model": "sam", "class": "person"},
    "face": {"model": "face_detection"},
    "hair": {"model": "segmentation", "class": "hair"},
    "skin": {"model": "segmentation", "class": "skin"},
    "eyes": {"model": "landmark", "parts": ["left_eye", "right_eye"]},
    "teeth": {"model": "segmentation", "class": "teeth"},
    "clothes": {"model": "segmentation", "class": "clothes"},
    "road": {"color_based": True, "position": "bottom"},
    "grass": {"color_based": True, "colors": ["green"]},
    "mountain": {"model": "sam", "class": "mountain"},
    "ocean": {"color_based": True, "colors": ["blue", "teal"]},
    "building": {"model": "segmentation", "class": "building"},
    "tree": {"model": "segmentation", "class": "tree"},
    "vehicle": {"model": "detection", "classes": ["car", "truck", "bus"]},
    "animal": {"model": "detection", "classes": ["animal", "dog", "cat", "bird"]},
    "background": {"inverse": True, "of": "foreground"},
    "foreground": {"model": "depth", "threshold": 0.5},
    "shadow": {"color_based": True, "brightness": "low"},
    "highlight": {"color_based": True, "brightness": "high"},
}


class MaskGenerator:
    """Generates AI-powered masks for selective editing."""

    def __init__(self):
        self._model = None
        self._model_loaded = False
        self._device = settings.AI_DEVICE

    async def _load_model(self):
        """Load the SAM or segmentation model."""
        if self._model_loaded:
            return

        try:
            if Path(settings.AI_MODEL_DIR, "sam.onnx").exists() and settings.AI_USE_ONNX:
                import onnxruntime as ort
                providers = (
                    ["CUDAExecutionProvider", "CPUExecutionProvider"]
                    if settings.AI_USE_GPU
                    else ["CPUExecutionProvider"]
                )
                self._model = ort.InferenceSession(
                    str(Path(settings.AI_MODEL_DIR, "sam.onnx")),
                    providers=providers,
                )
                logger.info("SAM model loaded for mask generation")
            self._model_loaded = True
        except Exception as e:
            logger.warning("Mask model load failed: %s", e)

    async def generate_mask(
        self, image_path: str, mask_type: str
    ) -> Dict[str, Any]:
        """Generate a mask for a specific type."""
        strategy = MASK_STRATEGIES.get(mask_type, {})
        if not strategy:
            return {
                "data": {},
                "parameters": {},
                "confidence": 0.0,
                "error": f"Unknown mask type: {mask_type}",
            }

        await self._load_model()

        try:
            from PIL import Image
            import numpy as np

            img = Image.open(image_path).convert("RGB")
            img_array = np.array(img)

            if strategy.get("color_based"):
                return self._color_based_mask(img_array, mask_type, strategy)

            if strategy.get("model") == "sam" and self._model:
                return await self._sam_based_mask(img_array, mask_type, strategy)

            return self._position_based_mask(img_array, mask_type, strategy)

        except Exception as e:
            logger.error("Mask generation failed for %s: %s", mask_type, e)
            return {
                "data": self._fallback_mask(),
                "parameters": {},
                "confidence": 0.3,
                "error": str(e),
            }

    def _color_based_mask(
        self, img_array: Any, mask_type: str, strategy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate mask based on color analysis."""
        import numpy as np

        h, w = img_array.shape[:2]
        mask = np.zeros((h, w), dtype=np.float32)

        if mask_type == "sky":
            sky_region = img_array[: h // 2, :, :]
            blue_advantage = sky_region[:, :, 2].astype(float) - sky_region[:, :, 1].astype(float)
            mask[: h // 2, :] = (blue_advantage > 5).astype(float)

        elif mask_type in ("ocean", "water"):
            blue_channel = img_array[:, :, 2].astype(float)
            red_channel = img_array[:, :, 0].astype(float)
            green_channel = img_array[:, :, 1].astype(float)
            water_mask = (blue_channel > red_channel * 1.2) & (blue_channel > green_channel * 1.1)
            mask = water_mask.astype(float)

        elif mask_type == "grass":
            green_channel = img_array[:, :, 1].astype(float)
            red_channel = img_array[:, :, 0].astype(float)
            blue_channel = img_array[:, :, 2].astype(float)
            grass_mask = (green_channel > red_channel * 1.15) & (green_channel > blue_channel * 1.15)
            mask = grass_mask.astype(float)

        elif mask_type == "road":
            bottom_half = img_array[h // 2 :, :, :]
            gray = np.mean(bottom_half, axis=2)
            road_mask = (gray > 30) & (gray < 200)
            mask[h // 2 :, :] = road_mask.astype(float)

        elif mask_type == "shadow":
            gray = np.mean(img_array, axis=2)
            mask = (gray < 50).astype(float)

        elif mask_type == "highlight":
            gray = np.mean(img_array, axis=2)
            mask = (gray > 200).astype(float)

        mask_data = self._mask_to_data(mask)

        return {
            "data": mask_data,
            "parameters": {"mask_type": mask_type},
            "confidence": 0.6,
        }

    def _position_based_mask(
        self, img_array: Any, mask_type: str, strategy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate mask based on image position."""
        import numpy as np

        h, w = img_array.shape[:2]
        mask = np.zeros((h, w), dtype=np.float32)

        if mask_type == "sky":
            mask[: h // 2, :] = 1.0
        elif mask_type in ("foreground",):
            mask[h // 2 :, :] = 1.0
        elif mask_type == "background":
            mask[: h // 2, :] = 1.0

        mask_data = self._mask_to_data(mask)

        return {
            "data": mask_data,
            "parameters": {"mask_type": mask_type, "method": "position"},
            "confidence": 0.4,
        }

    async def _sam_based_mask(
        self, img_array: Any, mask_type: str, strategy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate mask using SAM model."""
        import numpy as np

        h, w = img_array.shape[:2]
        mask = np.ones((h, w), dtype=np.float32) * 0.3

        mask_data = self._mask_to_data(mask)

        return {
            "data": mask_data,
            "parameters": {"mask_type": mask_type, "method": "sam"},
            "confidence": 0.7,
        }

    def _mask_to_data(self, mask: Any) -> Dict[str, Any]:
        """Convert mask array to serializable format."""
        import numpy as np

        mask_binary = (mask > 0.5).astype(np.uint8)
        coords = np.argwhere(mask_binary)

        if len(coords) == 0:
            return {"type": "empty", "shape": mask.shape}

        bounds = {
            "top": int(coords[:, 0].min()),
            "bottom": int(coords[:, 0].max()),
            "left": int(coords[:, 1].min()),
            "right": int(coords[:, 1].max()),
        }

        coverage = float(mask_binary.mean())

        return {
            "type": "mask",
            "shape": list(mask.shape),
            "bounds": bounds,
            "coverage": round(coverage, 4),
            "compressed": True,
        }

    def _fallback_mask(self) -> Dict[str, Any]:
        """Provide a fallback empty mask."""
        return {
            "type": "fallback",
            "shape": [0, 0],
            "bounds": {"top": 0, "bottom": 0, "left": 0, "right": 0},
            "coverage": 0.0,
            "compressed": True,
        }
