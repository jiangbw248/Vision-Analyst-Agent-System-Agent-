"""Central AgentState — shared LangGraph state across all nodes."""
from __future__ import annotations

from typing import TypedDict, List, Dict, Any, Optional


class AgentState(TypedDict, total=False):
    # --- Input ---
    user_query: str                # User's question (text)
    image_b64: Optional[str]       # Base64-encoded input image
    image_path: Optional[str]      # Original image path (if uploaded from disk)

    # --- Modality routing ---
    modality: str                  # "text", "image", "mixed"

    # --- Task planning ---
    task_plan: List[Dict[str, str]]  # [{"expert": "v_scene", "prompt": "..."}]

    # --- Expert outputs ---
    expert_outputs: Dict[str, Any]   # {expert_name: structured_output}

    # --- Tool calls ---
    tool_calls: List[Dict[str, Any]]  # pending tool call requests
    tool_results: Dict[str, Any]      # completed tool results

    # --- Verification ---
    fused_facts: List[Dict[str, Any]]          # Fused fact list
    verification_report: Optional[Dict[str, Any]]  # Verification report
    correction_count: int                        # Correction loop count

    # --- Memory ---
    session_id: str                              # Session identifier
    memory_context: Optional[str]                # Retrieved historical facts
    long_term_hits: List[Dict[str, Any]]          # Long-term memory matches

    # --- Final output ---
    final_report: Optional[str]                  # Final Markdown report
    error: Optional[str]                         # Error message if any
