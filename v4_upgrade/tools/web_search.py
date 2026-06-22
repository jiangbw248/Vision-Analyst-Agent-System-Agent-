"""Web search tool — optional external knowledge verification."""
from __future__ import annotations

from typing import Dict, Any, List, Optional


def search_web(query: str) -> Dict[str, Any]:
    """Search the web for fact verification.

    This is a lightweight implementation that uses duckduckgo or returns
    a note that web search is not configured.
    """
    try:
        # Try DuckDuckGo (no API key needed)
        from urllib.request import urlopen, Request
        from urllib.parse import quote
        import json as _json

        url = f"https://api.duckduckgo.com/?q={quote(query)}&format=json&no_html=1"
        req = Request(url, headers={"User-Agent": "VisionAgent/1.0"})
        with urlopen(req, timeout=10) as resp:
            data = _json.loads(resp.read().decode("utf-8"))

        results: List[Dict[str, str]] = []
        abstract = (data.get("AbstractText") or "").strip()
        if abstract:
            results.append({"title": "Abstract", "snippet": abstract, "url": data.get("AbstractURL", "")})

        for topic in data.get("RelatedTopics", [])[:3]:
            if isinstance(topic, dict):
                text = topic.get("Text", "")
                url_ = topic.get("FirstURL", "")
                if text:
                    results.append({"title": text[:60], "snippet": text, "url": url_})

        return {
            "query": query,
            "results": results,
            "result_count": len(results),
            "source": "duckduckgo",
        }
    except Exception as e:
        return {
            "query": query,
            "results": [],
            "result_count": 0,
            "source": "none",
            "error": str(e),
            "note": "Web search unavailable. Set enable_web_search=true and configure search API if needed.",
        }
