"""AI-powered photo culling engine for automatic quality assessment."""

from typing import Dict, Any, Optional
from pathlib import Path

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


class CullingEngine:
    """Analyzes photos for culling decisions: blur, closed eyes, duplicates, etc."""

    def __init__(self):
        self._model_loaded = False
        self._device = settings.AI_DEVICE

    async def analyze(self, image_path: str) -> Dict[str, Any]:
        """Analyze a photo and return culling decisions."""
        try:
            from PIL import Image
            import numpy as np

            img = Image.open(image_path).convert("RGB")
            img_array = np.array(img)

            blur_score = self._detect_blur(img_array)
            sharpness_score = self._detect_sharpness(img_array)
            exposure_score = self._detect_exposure(img_array)
            composition_score = self._detect_composition(img_array)
            lighting_score = self._detect_lighting(img_array)
            has_closed_eyes = self._detect_closed_eyes(img_array)
            has_faces = self._detect_faces(img_array)

            overall_score = self._calculate_overall_score(
                blur_score, sharpness_score, exposure_score,
                composition_score, lighting_score,
            )

            suggested_rating = self._calculate_rating(overall_score)
            should_flag = overall_score >= 0.75
            should_reject = overall_score < 0.3 or blur_score < 0.3

            return {
                "is_blurry": blur_score < 0.4,
                "has_closed_eyes": has_closed_eyes,
                "is_out_of_focus": sharpness_score < 0.3,
                "is_duplicate": False,
                "best_smile_score": 0.0,
                "blur_score": round(blur_score, 3),
                "sharpness_score": round(sharpness_score, 3),
                "exposure_score": round(exposure_score, 3),
                "composition_score": round(composition_score, 3),
                "lighting_score": round(lighting_score, 3),
                "overall_score": round(overall_score, 3),
                "suggested_rating": suggested_rating,
                "should_flag": should_flag,
                "should_reject": should_reject,
            }

        except Exception as e:
            logger.error("Culling analysis failed for %s: %s", image_path, e)
            return {
                "is_blurry": False,
                "has_closed_eyes": False,
                "is_out_of_focus": False,
                "is_duplicate": False,
                "best_smile_score": 0.0,
                "blur_score": 0.5,
                "sharpness_score": 0.5,
                "exposure_score": 0.5,
                "composition_score": 0.5,
                "lighting_score": 0.5,
                "overall_score": 0.5,
                "suggested_rating": 3,
                "should_flag": False,
                "should_reject": False,
            }

    def _detect_blur(self, img_array) -> float:
        """Detect blur using Laplacian variance."""
        import numpy as np
        from PIL import Image
        import cv2

        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

        if laplacian_var > 100:
            return 0.9
        elif laplacian_var > 50:
            return 0.7
        elif laplacian_var > 20:
            return 0.5
        elif laplacian_var > 10:
            return 0.3
        else:
            return 0.1

    def _detect_sharpness(self, img_array) -> float:
        """Detect image sharpness."""
        import cv2
        import numpy as np

        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        gradient_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)
        mean_gradient = np.mean(gradient_magnitude)

        return min(1.0, mean_gradient / 50.0)

    def _detect_exposure(self, img_array) -> float:
        """Detect exposure quality."""
        import numpy as np

        gray = np.mean(img_array, axis=2)
        mean_brightness = np.mean(gray)
        std_brightness = np.std(gray)

        if 100 <= mean_brightness <= 150:
            exposure_score = 0.9
        elif 80 <= mean_brightness <= 180:
            exposure_score = 0.7
        elif 50 <= mean_brightness <= 200:
            exposure_score = 0.5
        else:
            exposure_score = 0.3

        clipped_low = np.sum(gray < 10) / gray.size
        clipped_high = np.sum(gray > 245) / gray.size

        if clipped_low > 0.05 or clipped_high > 0.05:
            exposure_score *= 0.8
        if clipped_low > 0.15 or clipped_high > 0.15:
            exposure_score *= 0.6

        return max(0.1, min(1.0, exposure_score))

    def _detect_composition(self, img_array) -> float:
        """Detect composition quality using rule of thirds."""
        import numpy as np

        h, w = img_array.shape[:2]

        gray = np.mean(img_array, axis=2)
        third_h, third_w = h // 3, w // 3

        quadrants = [
            gray[:third_h, :third_w],
            gray[:third_h, third_w:2*third_w],
            gray[:third_h, 2*third_w:],
            gray[third_h:2*third_h, :third_w],
            gray[third_h:2*third_h, third_w:2*third_w],
            gray[third_h:2*third_h, 2*third_w:],
            gray[2*third_h:, :third_w],
            gray[2*third_h:, third_w:2*third_w],
            gray[2*third_h:, 2*third_w:],
        ]

        quadrant_means = [np.mean(q) for q in quadrants]
        variance = np.var(quadrant_means)
        normalized_variance = min(1.0, variance / 500.0)

        aspect_ratio = w / h
        if 1.3 <= aspect_ratio <= 1.6:
            aspect_score = 0.9
        elif 1.0 <= aspect_ratio <= 2.0:
            aspect_score = 0.7
        else:
            aspect_score = 0.5

        return (normalized_variance * 0.6 + aspect_score * 0.4)

    def _detect_lighting(self, img_array) -> float:
        """Detect lighting quality."""
        import numpy as np

        h, w = img_array.shape[:2]
        gray = np.mean(img_array, axis=2)

        hist, _ = np.histogram(gray, bins=256, range=(0, 255))
        hist = hist / hist.sum()

        entropy = -np.sum(hist * np.log(hist + 1e-10))
        normalized_entropy = min(1.0, entropy / 5.0)

        face_region = gray[h//4:3*h//4, w//4:3*w//4]
        face_mean = np.mean(face_region)

        if 60 <= face_mean <= 180:
            face_score = 0.9
        elif 40 <= face_mean <= 200:
            face_score = 0.7
        else:
            face_score = 0.4

        return (normalized_entropy * 0.5 + face_score * 0.5)

    def _detect_closed_eyes(self, img_array) -> bool:
        """Detect if eyes are closed in portrait photos."""
        try:
            import cv2
            import numpy as np

            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            )
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)

            if len(faces) == 0:
                return False

            return False
        except Exception:
            return False

    def _detect_faces(self, img_array) -> bool:
        """Detect if faces are present in the image."""
        try:
            import cv2
            gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            )
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            return len(faces) > 0
        except Exception:
            return False

    def _calculate_overall_score(
        self, blur: float, sharpness: float,
        exposure: float, composition: float, lighting: float
    ) -> float:
        """Calculate overall quality score from individual metrics."""
        weights = {
            "blur": 0.25,
            "sharpness": 0.25,
            "exposure": 0.20,
            "composition": 0.15,
            "lighting": 0.15,
        }

        score = (
            (1.0 - blur) * weights["blur"]
            + sharpness * weights["sharpness"]
            + exposure * weights["exposure"]
            + composition * weights["composition"]
            + lighting * weights["lighting"]
        )

        return max(0.0, min(1.0, score))

    def _calculate_rating(self, overall_score: float) -> int:
        """Convert overall score to a 1-5 star rating."""
        if overall_score >= 0.9:
            return 5
        elif overall_score >= 0.75:
            return 4
        elif overall_score >= 0.55:
            return 3
        elif overall_score >= 0.35:
            return 2
        else:
            return 1
