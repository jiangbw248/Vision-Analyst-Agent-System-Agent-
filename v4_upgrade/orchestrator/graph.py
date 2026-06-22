"""LangGraph StateGraph builder — wires all nodes together."""
from __future__ import annotations

import json
from typing import Dict, Any, Optional, List

from state import AgentState
from settings import get_config


def build_graph():
    """Build and return a LangGraph-compatible state graph.

    Since we want to avoid a hard dependency on langgraph (which may not
    be installed), we implement a lightweight manual graph runner that
    follows the same flow:

    START → plan → dispatch → fuse → verify → [loop?]
                                                 ↓ (no loop)
                                                report → END

    The conditional edge verify → dispatch fires if:
    - verification_report.pass == false
    - correction_count < max_loops (default: 2)
    """
    from orchestrator.planner import plan_task
    from orchestrator.dispatcher import dispatch_experts
    from fusion.fuser import fuse_information
    from fusion.verifier import verify_facts
    from report.generator import generate_report

    # Return nodes as a dict — the graph is run manually in run_agent()
    return {
        "plan": plan_task,
        "dispatch": dispatch_experts,
        "fuse": fuse_information,
        "verify": verify_facts,
        "report": generate_report,
    }


def run_agent(state: AgentState) -> AgentState:
    """Run the full pipeline on a state.

    This is the main entry point. It implements the graph flow manually
    to avoid requiring langgraph as a hard dependency.
    """
    cfg = get_config()

    nodes = build_graph()
    max_loops = cfg.verification.max_loops

    # Initialize counters
    state["correction_count"] = 0
    state["expert_outputs"] = {}
    state["tool_results"] = {}
    state["fused_facts"] = []
    state["verification_report"] = None

    # Step 1: Plan
    state = nodes["plan"](state)

    # Step 2: Dispatch → Fuse → Verify (with correction loop)
    while True:
        # Dispatch experts
        state = nodes["dispatch"](state)

        if not state.get("expert_outputs"):
            state["error"] = "No expert outputs generated"
            state["final_report"] = "# Error\n\nNo expert outputs were generated. Please check your VLM API configuration."
            return state

        # Fuse expert results
        state = nodes["fuse"](state)

        # Verify fused facts
        state = nodes["verify"](state)

        report = state.get("verification_report", {})
        if isinstance(report, str):
            try:
                report = json.loads(report)
            except json.JSONDecodeError:
                report = {"pass": True, "issues": []}

        if report.get("pass", True):
            # No issues — proceed to report
            break

        issues = report.get("issues", [])
        if not issues:
            break

        if state["correction_count"] >= max_loops:
            break

        # Re-dispatch: add correction instructions
        for issue in issues:
            target_expert = issue.get("target_expert", "")
            correction_prompt = issue.get("correction_instruction", "")
            if target_expert and correction_prompt:
                state["task_plan"].append({
                    "expert": target_expert,
                    "prompt": correction_prompt,
                })

        state["correction_count"] += 1

    # Step 3: Generate report
    state = nodes["report"](state)

    return state
