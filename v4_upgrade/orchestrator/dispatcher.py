"""Dispatcher — runs selected experts in parallel via ThreadPoolExecutor."""
from __future__ import annotations

import concurrent.futures
from typing import Dict, Any

from state import AgentState
from experts.registry import get_expert_instance, get_registry


def dispatch_experts(state: AgentState) -> AgentState:
    """Run all planned experts in parallel, collect results into expert_outputs."""
    task_plan = state.get("task_plan", [])
    if not task_plan:
        state["expert_outputs"] = {}
        return state

    image_b64 = state.get("image_b64", "")
    tool_results = state.get("tool_results", {})

    registry = get_registry()

    def _run_one(expert_name: str, prompt: str) -> tuple:
        if expert_name not in registry:
            return (expert_name, {"error": f"Expert '{expert_name}' not registered"})
        try:
            instance = get_expert_instance(expert_name)
            result = instance.analyze(image_b64=image_b64, prompt=prompt, tools=tool_results)
            return (expert_name, result)
        except Exception as e:
            return (expert_name, {"error": str(e)})

    tasks_to_run = [
        t for t in task_plan
        if t.get("expert") in registry
    ]

    if not tasks_to_run:
        state["expert_outputs"] = {}
        return state

    outputs: Dict[str, Any] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(tasks_to_run), 4)) as executor:
        futures = {
            executor.submit(_run_one, t["expert"], t["prompt"]): t
            for t in tasks_to_run
        }
        for future in concurrent.futures.as_completed(futures):
            name, result = future.result()
            outputs[name] = result

    state["expert_outputs"] = outputs
    return state


def get_expected_call_count(state: AgentState) -> int:
    """Return how many LLM calls the pipeline will make."""
    task_count = len(state.get("task_plan", []))
    # plan(1) + experts(task_count) + fuse(1) + verify(1) + report(1)
    return 1 + task_count + 1 + 1 + 1
