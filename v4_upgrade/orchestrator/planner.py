"""Planner node — LLM decides which experts to invoke based on user query."""
from __future__ import annotations

import json
from typing import Dict, Any, List

from state import AgentState
from experts.registry import get_expert_info
from settings import get_config


def plan_task(state: AgentState) -> AgentState:
    """Analyze user query and decide which experts to invoke."""
    cfg = get_config()
    from openai import OpenAI

    expert_info = get_expert_info()

    if not expert_info:
        # No experts registered, use defaults
        state["task_plan"] = [
            {"expert": "v_scene", "prompt": state["user_query"]},
        ]
        return state

    expert_list = json.dumps(expert_info, ensure_ascii=False, indent=2)

    # Build memory context if available
    memory_note = ""
    if state.get("memory_context"):
        memory_note = f"\n\nHistorical context from previous similar images:\n{state['memory_context']}"

    prompt = f"""You are a task planner for a multi-expert vision analysis system.

User question: "{state['user_query']}"
{memory_note}

Available experts:
{expert_list}

Based on the user's question keywords and intent, select which experts are needed.
Only select experts that are truly necessary for answering the question.

Return ONLY valid JSON (no markdown fences) — a list of tasks:
[{{"expert": "v_xxx", "prompt": "Specific analysis instruction for this expert"}}]

Example: If user asks "这个房间里有几个人？他们的表情如何？", you would select:
[{{"expert": "v_scene", "prompt": "描述场景，识别房间内所有人物"}},
 {{"expert": "v_attribute", "prompt": "分析每个人的面部表情和情绪状态"}}]"""

    import httpx

    client = OpenAI(
        api_key=cfg.llm.api_key,
        base_url=cfg.llm.base_url,
        http_client=httpx.Client(trust_env=False),
    )
    response = client.chat.completions.create(
        model=cfg.llm.model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        max_tokens=1024,
    )

    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text.rsplit("\n", 1)[0]

    try:
        plan = json.loads(text)
        if isinstance(plan, list) and len(plan) > 0:
            state["task_plan"] = plan
        else:
            state["task_plan"] = _default_plan(state)
    except json.JSONDecodeError:
        state["task_plan"] = _default_plan(state)

    return state


def _default_plan(state: AgentState) -> List[Dict[str, str]]:
    """Fallback: always use scene expert."""
    return [
        {"expert": "v_scene", "prompt": state["user_query"]},
    ]
