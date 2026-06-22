"""Image crop tool — crops a region from a base64 image."""
from __future__ import annotations

import base64
import io
from typing import Dict, Any, Tuple

from PIL import Image


def _decode_image(image_b64: str) -> Image.Image:
    """Decode base64 to PIL Image."""
    if image_b64.startswith("data:"):
        # Strip data URI prefix
        image_b64 = image_b64.split(",", 1)[1]
    data = base64.b64decode(image_b64)
    return Image.open(io.BytesIO(data)).convert("RGB")


def _encode_image(img: Image.Image, fmt: str = "JPEG") -> str:
    """Encode PIL Image to base64 string."""
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def crop_region(
    image_b64: str,
    bbox: Tuple[float, float, float, float] | list,
) -> Dict[str, Any]:
    """Crop a region from an image.

    Args:
        image_b64: Base64-encoded image string.
        bbox: [x1, y1, x2, y2] in normalized coordinates (0.0-1.0).

    Returns:
        Dict with "cropped_b64" (base64 string), "width", "height".
    """
    img = _decode_image(image_b64)
    w, h = img.size

    x1 = max(0, int(bbox[0] * w))
    y1 = max(0, int(bbox[1] * h))
    x2 = min(w, int(bbox[2] * w))
    y2 = min(h, int(bbox[3] * h))

    if x2 <= x1 or y2 <= y1:
        return {"error": f"Invalid crop region: bbox={bbox}, size={w}x{h}", "cropped_b64": "", "width": 0, "height": 0}

    cropped = img.crop((x1, y1, x2, y2))
    cropped_b64 = _encode_image(cropped)

    return {
        "cropped_b64": cropped_b64,
        "width": cropped.width,
        "height": cropped.height,
        "original_size": (w, h),
        "crop_region": [x1, y1, x2, y2],
    }
