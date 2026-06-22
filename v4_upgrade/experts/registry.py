"""Pluggable expert registry — decorator-based registration + base class.

Usage:
    @register_expert(
        name="v_scene",
        trigger_keywords=["场景", "环境", "室内", "outdoor"],
        description="Analyze image scene, objects, and layout"
    )
    class SceneExpert(BaseVisionExpert):
        def analyze(self, image_b64, prompt, tools):
            ...
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List, Any

# Global expert registry
_expert_registry: Dict[str, Dict[str, Any]] = {}


def register_expert(
    name: str,
    trigger_keywords: List[str],
    description: str = "",
):
    """Decorator: register a class as a vision expert."""
    def decorator(cls):
        _expert_registry[name] = {
            "class": cls,
            "keywords": trigger_keywords,
            "description": description,
        }
        return cls
    return decorator


class BaseVisionExpert(ABC):
    """All vision experts must implement this interface."""

    @abstractmethod
    def analyze(
        self,
        image_b64: str,
        prompt: str,
        tools: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Return structured analysis result as a dict."""
        ...


def get_registry() -> Dict[str, Dict[str, Any]]:
    """Return the current expert registry."""
    return dict(_expert_registry)


def get_expert_info() -> List[Dict[str, Any]]:
    """Return expert metadata for the planner (no class instances)."""
    return [
        {
            "name": name,
            "keywords": info["keywords"],
            "description": info["description"],
        }
        for name, info in _expert_registry.items()
    ]


def get_expert_instance(name: str) -> BaseVisionExpert:
    """Instantiate a registered expert by name."""
    if name not in _expert_registry:
        raise KeyError(f"Expert '{name}' not found. Available: {list(_expert_registry)}")
    return _expert_registry[name]["class"]()
