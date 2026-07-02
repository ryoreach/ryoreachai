"""AI-powered scene detection using CLIP and ONNX runtime."""

import os
from typing import Dict, Any, List, Optional
from pathlib import Path

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


SCENE_CATEGORIES = [
    "portrait", "landscape", "sunset", "sunrise", "beach", "mountain",
    "city", "street", "indoor", "outdoor", "animal", "bird", "food",
    "car", "motorcycle", "building", "night", "day", "snow", "rain",
    "forest", "waterfall", "flower", "product", "fashion", "sports",
    "wedding", "party", "festival",
]


class SceneDetector:
    """Detects scene types in photographs using computer vision."""

    def __init__(self):
        self.model = None
        self.processor = None
        self._model_loaded = False
        self._device = settings.AI_DEVICE

    async def _load_model(self):
        """Load the scene detection model."""
        if self._model_loaded:
            return

        try:
            if settings.AI_USE_ONNX:
                import onnxruntime as ort

                model_path = Path(settings.AI_MODEL_DIR) / "scene_detection.onnx"
                if model_path.exists():
                    providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if settings.AI_USE_GPU else ["CPUExecutionProvider"]
                    self.model = ort.InferenceSession(str(model_path), providers=providers)
                    logger.info("Scene detection model loaded with ONNX Runtime")
                else:
                    logger.warning("ONNX model not found at %s, using rule-based detection", model_path)
            else:
                import torch
                import clip

                self.model, self.processor = clip.load("ViT-B/32", device=self._device)
                logger.info("CLIP model loaded on %s", self._device)

            self._model_loaded = True
        except ImportError as e:
            logger.warning("Model dependencies not available: %s. Using rule-based detection.", e)
        except Exception as e:
            logger.error("Failed to load scene detection model: %s", e)

    async def detect_scene(self, image_path: str) -> Dict[str, Any]:
        """Detect the primary scene type and related information."""
        import time
        start_time = time.time()

        await self._load_model()

        scenes = self._rule_based_detection(image_path)

        if self._model_loaded and self.processor:
            try:
                clip_scenes = await self._clip_based_detection(image_path)
                if clip_scenes:
                    scenes = clip_scenes
            except Exception as e:
                logger.debug("CLIP detection failed: %s", e)

        primary_scene = scenes[0] if scenes else "unknown"
        confidence_scores = {s: 1.0 / (i + 1) for i, s in enumerate(scenes)}

        detection = {
            "primary_scene": primary_scene,
            "scenes": [
                {"scene": s, "confidence": confidence_scores.get(s, 0.0)}
                for s in scenes[:3]
            ],
            "confidence_scores": confidence_scores,
            "light_level": self._estimate_light_level(image_path),
            "has_sky": primary_scene in ("landscape", "sunset", "sunrise", "beach", "mountain", "city"),
            "processing_time_ms": round((time.time() - start_time) * 1000, 2),
        }

        return detection

    def _rule_based_detection(self, image_path: str) -> List[str]:
        """Rule-based scene detection using filename and metadata heuristics."""
        import os

        filename = os.path.basename(image_path).lower()
        candidates = []

        keyword_map = {
            "portrait": ["portrait", "headshot", "profile", "selfie", "face", "people"],
            "sunset": ["sunset", "dusk", "twilight", "golden"],
            "sunrise": ["sunrise", "dawn"],
            "beach": ["beach", "coast", "shore", "sand", "ocean", "sea", "waves"],
            "mountain": ["mountain", "hill", "peak", "alpine"],
            "city": ["city", "urban", "downtown", "skyline"],
            "street": ["street", "road", "alley"],
            "night": ["night", "dark", "evening"],
            "food": ["food", "meal", "dish", "cuisine"],
            "animal": ["animal", "wildlife", "pet", "dog", "cat", "bird"],
            "flower": ["flower", "bloom", "blossom", "garden", "floral"],
            "waterfall": ["waterfall", "cascade"],
            "forest": ["forest", "woods", "jungle", "trees", "woodland"],
            "snow": ["snow", "winter", "snowy", "frost"],
            "rain": ["rain", "rainy", "storm"],
            "building": ["building", "architecture"],
            "car": ["car", "vehicle", "automotive"],
            "product": ["product", "commercial", "still_life"],
            "wedding": ["wedding", "bride", "groom", "engagement"],
            "sports": ["sports", "game", "match", "athlete"],
            "indoor": ["indoor", "inside", "interior", "room"],
            "outdoor": ["outdoor", "outside", "nature", "scenery", "landscape"],
        }

        for scene, keywords in keyword_map.items():
            for kw in keywords:
                if kw in filename:
                    candidates.append(scene)
                    break

        if not candidates:
            candidates.append("landscape")

        return candidates

    async def _clip_based_detection(self, image_path: str) -> Optional[List[str]]:
        """Use CLIP model for scene detection."""
        try:
            from PIL import Image
            import torch

            image = Image.open(image_path).convert("RGB")
            image_input = self.processor(image).unsqueeze(0).to(self._device)

            text_inputs = torch.cat([
                self.processor(f"a photo of {scene}" for scene in SCENE_CATEGORIES)
            ]).to(self._device)

            with torch.no_grad():
                image_features = self.model.encode_image(image_input)
                text_features = self.model.encode_text(text_inputs)

                image_features /= image_features.norm(dim=-1, keepdim=True)
                text_features /= text_features.norm(dim=-1, keepdim=True)

                similarity = (image_features @ text_features.T).squeeze(0)
                probs = similarity.softmax(dim=-1)

            top_indices = probs.argsort(descending=True)[:5]
            return [SCENE_CATEGORIES[i] for i in top_indices]

        except Exception as e:
            logger.error("CLIP detection error: %s", e)
            return None

    def _estimate_light_level(self, image_path: str) -> str:
        """Estimate the light level of an image."""
        try:
            from PIL import Image
            import numpy as np

            img = Image.open(image_path).convert("L")
            img_array = np.array(img)
            avg_brightness = np.mean(img_array)

            if avg_brightness < 50:
                return "very_low"
            elif avg_brightness < 100:
                return "low"
            elif avg_brightness < 180:
                return "normal"
            else:
                return "bright"
        except Exception:
            return "unknown"
