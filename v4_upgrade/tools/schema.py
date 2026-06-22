"""OpenAI function-call compatible tool definitions."""
from __future__ import annotations

from typing import List, Dict, Any

TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "crop_region",
            "description": "Crop a specific region of the image for closer inspection. Returns cropped base64 image.",
            "parameters": {
                "type": "object",
                "properties": {
                    "image_b64": {"type": "string", "description": "Base64 encoded image"},
                    "bbox": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": "[x1, y1, x2, y2] normalized coordinates (0.0-1.0)",
                    },
                    "reason": {"type": "string", "description": "Why this region needs inspection"},
                },
                "required": ["image_b64", "bbox"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web to verify facts about entities (landmarks, celebrities, products, brands).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query string"},
                    "reason": {"type": "string", "description": "Why this search is needed for verification"},
                },
                "required": ["query"],
            },
        },
    },
]


def get_tool_schemas() -> List[Dict[str, Any]]:
    """Return available tool schemas."""
    return TOOL_SCHEMAS
