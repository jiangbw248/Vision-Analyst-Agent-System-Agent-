"""LangGraph StateGraph builder — wires all nodes together."""
from __future__ import annotations

import json
from typing import Dict, Any, Optional, List

from state import AgentState
from settings import get_config
from orchestrator.dispatcher import get_expected_call_count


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

    The pipeline makes these LLM calls:
    - Plan: decides which experts to use (no image)
    - Experts: N parallel vision calls (with image)
    - Fuse: merges expert outputs (no image)
    - Verify: checks for contradictions (no image)
    - Report: generates final Markdown (no image)

    Total: 4 text calls + N vision calls
    With qwen-vl-max at ~8s each, 1 expert = ~40s, 2 experts = ~32s (parallel)
    """
    import time
    cfg = get_config()

    nodes = build_graph()
    max_loops = cfg.verification.max_loops

    state["correction_count"] = 0
    state["expert_outputs"] = {}
    state["tool_results"] = {}
    state["fused_facts"] = []
    state["verification_report"] = None

    # Step 1: Plan (1 LLM call, no image)
    t0 = time.time()
    state = nodes["plan"](state)
    print(f"[Pipeline] Plan done in {time.time()-t0:.1f}s, experts: {[t['expert'] for t in state.get('task_plan', [])]}")

    # Step 2: Dispatch → Fuse → Verify
    while True:
        t0 = time.time()
        state = nodes["dispatch"](state)
        dt = time.time() - t0
        print(f"[Pipeline] Experts done in {dt:.1f}s")

        if not state.get("expert_outputs"):
            state["error"] = "No expert outputs generated"
            state["final_report"] = "# Error\n\nNo expert outputs were generated."
            return state

        t0 = time.time()
        state = nodes["fuse"](state)
        print(f"[Pipeline] Fuse done in {time.time()-t0:.1f}s")

        t0 = time.time()
        state = nodes["verify"](state)
        print(f"[Pipeline] Verify done in {time.time()-t0:.1f}s")

        report = state.get("verification_report", {})
        if isinstance(report, str):
            try:
                report = json.loads(report)
            except json.JSONDecodeError:
                report = {"pass": True, "issues": []}

        if report.get("pass", True):
            break

        issues = report.get("issues", [])
        if not issues or state["correction_count"] >= max_loops:
            break

        for issue in issues:
            target_expert = issue.get("target_expert", "")
            correction_prompt = issue.get("correction_instruction", "")
            if target_expert and correction_prompt:
                state["task_plan"].append({
                    "expert": target_expert,
                    "prompt": correction_prompt,
                })

        state["correction_count"] += 1
        print(f"[Pipeline] Correction round {state['correction_count']}")

    # Step 3: Report
    t0 = time.time()
    state = nodes["report"](state)
    print(f"[Pipeline] Report done in {time.time()-t0:.1f}s")

    return state
