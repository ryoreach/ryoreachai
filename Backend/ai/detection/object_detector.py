"""AI-powered object detection using YOLO/ONNX."""

from typing import List, Dict, Any, Optional
from pathlib import Path

from Backend.core.config import settings
from Backend.utils.logger import get_logger

logger = get_logger(__name__)


OBJECT_CLASSES = [
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck",
    "boat", "traffic light", "fire hydrant", "stop sign", "parking meter", "bench",
    "bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra",
    "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
    "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove",
    "skateboard", "surfboard", "tennis racket", "bottle", "wine glass", "cup",
    "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange",
    "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
    "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
    "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
    "toothbrush",
]


class ObjectDetector:
    """Detects objects in photographs using computer vision."""

    def __init__(self):
        self.model = None
        self._model_loaded = False
        self._device = settings.AI_DEVICE

    async def _load_model(self):
        """Load the object detection model."""
        if self._model_loaded:
            return

        try:
            model_path = Path(settings.AI_MODEL_DIR) / "yolov8.onnx"
            if model_path.exists() and settings.AI_USE_ONNX:
                import onnxruntime as ort

                providers = (
                    ["CUDAExecutionProvider", "CPUExecutionProvider"]
                    if settings.AI_USE_GPU
                    else ["CPUExecutionProvider"]
                )
                self.model = ort.InferenceSession(str(model_path), providers=providers)
                logger.info("YOLO model loaded with ONNX Runtime")
            else:
                logger.info("No YOLO model found, using lightweight detection")
            self._model_loaded = True
        except Exception as e:
            logger.warning("Object detection model load failed: %s", e)

    async def detect_objects(self, image_path: str) -> List[Dict[str, Any]]:
        """Detect objects in an image."""
        await self._load_model()

        objects = self._color_based_detection(image_path)

        if self.model:
            try:
                ai_objects = await self._onnx_detection(image_path)
                if ai_objects:
                    objects = ai_objects
            except Exception as e:
                logger.debug("ONNX detection failed: %s", e)

        return objects

    def _color_based_detection(self, image_path: str) -> List[Dict[str, Any]]:
        """Lightweight color-based object detection fallback."""
        try:
            from PIL import Image
            import numpy as np

            img = Image.open(image_path).convert("RGB")
            img_array = np.array(img)

            avg_color = img_array.mean(axis=(0, 1))
            r, g, b = avg_color[0], avg_color[1], avg_color[2]

            objects = []

            if self._is_landscape(img_array):
                objects.append({
                    "class": "landscape",
                    "confidence": 0.6,
                    "bbox": [0, 0, img.width, img.height],
                })

            if self._has_sky(img_array):
                objects.append({
                    "class": "sky",
                    "confidence": 0.5,
                    "bbox": [0, 0, img.width, int(img.height * 0.4)],
                })

            return objects
        except Exception as e:
            logger.debug("Color detection fallback error: %s", e)
            return []

    async def _onnx_detection(self, image_path: str) -> Optional[List[Dict[str, Any]]]:
        """Run ONNX-based object detection."""
        try:
            from PIL import Image
            import numpy as np

            img = Image.open(image_path).convert("RGB")
            img_resized = img.resize((640, 640))
            img_array = np.array(img_resized).astype(np.float32) / 255.0
            img_array = np.transpose(img_array, (2, 0, 1))
            img_array = np.expand_dims(img_array, axis=0)

            inputs = {self.model.get_inputs()[0].name: img_array}
            outputs = self.model.run(None, inputs)

            return self._process_yolo_output(outputs[0])
        except Exception as e:
            logger.error("ONNX detection error: %s", e)
            return None

    def _process_yolo_output(self, output: Any) -> List[Dict[str, Any]]:
        """Process YOLO model output into structured results."""
        import numpy as np

        objects = []
        boxes = output[0] if isinstance(output, list) else output

        for detection in boxes:
            confidence = float(detection[4])
            if confidence < 0.5:
                continue

            class_id = int(detection[5])
            class_name = OBJECT_CLASSES[class_id] if class_id < len(OBJECT_CLASSES) else "unknown"

            objects.append({
                "class": class_name,
                "confidence": round(confidence, 3),
                "bbox": [float(x) for x in detection[:4]],
            })

        return objects

    def _is_landscape(self, img_array) -> bool:
        """Check if image is likely a landscape scene."""
        import numpy as np
        h, w = img_array.shape[:2]
        return w > h

    def _has_sky(self, img_array) -> bool:
        """Check if image likely contains sky."""
        import numpy as np
        top_third = img_array[:img_array.shape[0] // 3, :, :]
        avg_top_blue = top_third[:, :, 2].mean()
        avg_top_green = top_third[:, :, 1].mean()
        return avg_top_blue > avg_top_green * 1.1
