"""Tool executor — dispatches tool calls from experts/agents."""
from __future__ import annotations

from typing import Dict, Any, Optional

from tools.crop import crop_region
from tools.web_search import search_web


def execute_tool_call(
    tool_name: str,
    arguments: Dict[str, Any],
) -> Dict[str, Any]:
    """Execute a single tool call by name.

    Returns the tool result as a dict.
    """
    if tool_name == "crop_region":
        image_b64 = arguments.get("image_b64", "")
        bbox = arguments.get("bbox", [0, 0, 1, 1])
        return crop_region(image_b64, bbox)

    elif tool_name == "search_web":
        query = arguments.get("query", "")
        return search_web(query)

    else:
        return {"error": f"Unknown tool: {tool_name}", "available": ["crop_region", "search_web"]}
