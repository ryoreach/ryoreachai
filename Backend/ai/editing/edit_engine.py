"""AI editing engine that processes images with computed parameters."""

from typing import Dict, Any, Optional
from pathlib import Path

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class EditEngine:
    """Engine for applying AI-computed edits to images."""

    def __init__(self):
        self._device = settings.AI_DEVICE

    async def apply_edits(
        self,
        image_path: str,
        parameters: Dict[str, Any],
        output_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Apply editing parameters to an image."""
        try:
            from PIL import Image, ImageEnhance, ImageFilter
            import numpy as np

            img = Image.open(image_path).convert("RGB")
            original_size = img.size
            original_mode = img.mode

            img_array = np.array(img).astype(np.float32)

            img_array = self._apply_exposure(img_array, parameters.get("exposure", 0))
            img_array = self._apply_contrast(img_array, parameters.get("contrast", 0))
            img_array = self._apply_saturation(img_array, parameters.get("saturation", 0))
            img_array = self._apply_sharpening(img_array, parameters.get("sharpening", 0))
            img_array = self._apply_temperature(img_array, parameters.get("temperature", 0))
            img_array = self._apply_brightness(img_array, parameters.get("vibrance", 0))
            img_array = self._apply_noise_reduction(img_array, parameters.get("noise_reduction", 0))

            img_array = np.clip(img_array, 0, 255).astype(np.uint8)
            result_img = Image.fromarray(img_array, mode="RGB")

            if output_path:
                output_path_obj = Path(output_path)
                output_path_obj.parent.mkdir(parents=True, exist_ok=True)
                result_img.save(str(output_path_obj), quality=95)

            return {
                "success": True,
                "output_path": output_path or "",
                "original_size": original_size,
                "parameters_applied": parameters,
            }

        except Exception as e:
            logger.error("Edit application failed: %s", e)
            return {"success": False, "error": str(e)}

    def _apply_exposure(self, img_array: Any, exposure: float) -> Any:
        """Apply exposure adjustment."""
        if exposure == 0:
            return img_array
        factor = 2.0 ** exposure
        return img_array * factor

    def _apply_contrast(self, img_array: Any, contrast: float) -> Any:
        """Apply contrast adjustment."""
        if contrast == 0:
            return img_array
        import numpy as np
        factor = 1.0 + contrast / 100.0
        mean = np.mean(img_array, axis=(0, 1), keepdims=True)
        return (img_array - mean) * factor + mean

    def _apply_saturation(self, img_array: Any, saturation: float) -> Any:
        """Apply saturation adjustment."""
        if saturation == 0:
            return img_array
        import numpy as np
        factor = 1.0 + saturation / 100.0
        gray = np.mean(img_array, axis=2, keepdims=True)
        return gray + (img_array - gray) * factor

    def _apply_sharpening(self, img_array: Any, sharpening: float) -> Any:
        """Apply sharpening filter."""
        if sharpening == 0:
            return img_array
        from PIL import Image
        import numpy as np

        img = Image.fromarray(img_array.astype(np.uint8))
        factor = sharpening / 50.0
        sharpened = img.filter(ImageFilter.UnsharpMask(radius=2, percent=int(factor * 100), threshold=0))
        return np.array(sharpened).astype(np.float32)

    def _apply_temperature(self, img_array: Any, temperature: float) -> Any:
        """Apply color temperature adjustment."""
        if temperature == 0:
            return img_array
        warms = img_array[:, :, 0].copy()
        warms += temperature * 2
        cools = img_array[:, :, 2].copy()
        cools -= temperature * 2
        result = img_array.copy()
        result[:, :, 0] = np.clip(warms, 0, 255)
        result[:, :, 2] = np.clip(cools, 0, 255)
        return result

    def _apply_brightness(self, img_array: Any, brightness: float) -> Any:
        """Apply brightness/vibrance adjustment."""
        if brightness == 0:
            return img_array
        factor = 1.0 + brightness / 100.0
        return img_array * factor

    def _apply_noise_reduction(self, img_array: Any, noise_reduction: float) -> Any:
        """Apply noise reduction."""
        if noise_reduction == 0:
            return img_array
        from PIL import Image, ImageFilter

        img = Image.fromarray(img_array.astype(np.uint8))
        radius = max(1, int(noise_reduction / 20))
        denoised = img.filter(ImageFilter.MedianFilter(size=radius))
        return np.array(denoised).astype(np.float32)
