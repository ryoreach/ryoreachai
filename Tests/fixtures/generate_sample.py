"""Generate sample test images."""

from PIL import Image
import numpy as np
from pathlib import Path


def generate_sample_image(path: Path, width: int = 800, height: int = 600):
    """Generate a sample image for testing."""
    arr = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
    img = Image.fromarray(arr)
    img.save(str(path))
    return path


def generate_gradient_image(path: Path, width: int = 800, height: int = 600):
    """Generate a gradient image for testing."""
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    for i in range(width):
        arr[:, i] = [int(i * 255 / width), int(i * 128 / width), int(255 - i * 255 / width)]
    img = Image.fromarray(arr)
    img.save(str(path))
    return path


if __name__ == "__main__":
    fixtures_dir = Path(__file__).parent
    generate_sample_image(fixtures_dir / "sample.jpg")
    generate_gradient_image(fixtures_dir / "gradient.jpg")
    print("Sample images generated.")
