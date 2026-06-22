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
    With typical API at ~8s each, 1 expert = ~40s, 2 experts = ~32s (parallel)
    """
    import time, sys
    cfg = get_config()

    nodes = build_graph()
    max_loops = cfg.verification.max_loops

    state["correction_count"] = 0
    state["expert_outputs"] = {}
    state["tool_results"] = {}
    state["fused_facts"] = []
    state["verification_report"] = None

    total_calls = 1 + len(state.get("task_plan", [])) + 1 + 1 + 1
    print(f"\n Pipeline: {total_calls} LLM calls ({len(state.get('task_plan', []))} vision, {total_calls - len(state.get('task_plan', []))} text)")
    sys.stdout.flush()

    # Step 1: Plan (1 LLM call, no image)
    t0 = time.time()
    state = nodes["plan"](state)
    print(f"[1] Plan - {time.time()-t0:.1f}s")
    sys.stdout.flush()

    # Step 2: Dispatch → Fuse → Verify
    while True:
        t0 = time.time()
        state = nodes["dispatch"](state)
        print(f"[2] Experts - {time.time()-t0:.1f}s")
        sys.stdout.flush()

        if not state.get("expert_outputs"):
            state["error"] = "No expert outputs generated"
            state["final_report"] = "# Error\n\nNo expert outputs were generated."
            return state

        t0 = time.time()
        state = nodes["fuse"](state)
        print(f"[3] Fuse - {time.time()-t0:.1f}s")
        sys.stdout.flush()

        t0 = time.time()
        state = nodes["verify"](state)
        print(f"[4] Verify - {time.time()-t0:.1f}s")
        sys.stdout.flush()

        report = state.get("verification_report", {})
        if isinstance(report, str):
            try: report = json.loads(report)
            except json.JSONDecodeError: report = {"pass": True, "issues": []}

        if report.get("pass", True): break
        issues = report.get("issues", [])
        if not issues or state["correction_count"] >= max_loops: break

        for issue in issues:
            t_expert = issue.get("target_expert", "")
            c_prompt = issue.get("correction_instruction", "")
            if t_expert and c_prompt:
                state["task_plan"].append({"expert": t_expert, "prompt": c_prompt})
        state["correction_count"] += 1

    # Step 3: Report
    t0 = time.time()
    state = nodes["report"](state)
    print(f"[5] Report - {time.time()-t0:.1f}s")
    print(f" Done: total {time.time()-t0+1:.0f}s\n")
    sys.stdout.flush()

    return state
