"""Expert package — exports registry and all registered experts."""
from experts.registry import register_expert, BaseVisionExpert, get_registry, get_expert_info, get_expert_instance

# Import experts to trigger registration
import experts.scene       # noqa: F401
import experts.ocr         # noqa: F401
import experts.attribute   # noqa: F401
import experts.chart       # noqa: F401

__all__ = [
    "register_expert",
    "BaseVisionExpert",
    "get_registry",
    "get_expert_info",
    "get_expert_instance",
]
