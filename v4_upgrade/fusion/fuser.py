"""Fusion Agent — merges multi-expert outputs into a consistent fact list."""
from __future__ import annotations

import json
from typing import Dict, Any, List

from state import AgentState
from settings import get_config


def fuse_information(state: AgentState) -> AgentState:
    """Merge all expert outputs into a non-contradictory fact list."""
    cfg = get_config()
    from openai import OpenAI

    expert_outputs = json.dumps(state.get("expert_outputs", {}), ensure_ascii=False, indent=2)

    if not state.get("expert_outputs"):
        state["fused_facts"] = []
        return state

    prompt = f"""You are a multi-modal information fusion engine. Below are analysis results from different vision experts.

Expert outputs:
{expert_outputs}

Merge all findings into a coherent, non-contradictory fact list. Each fact should be:
- Atomic: one claim per fact
- Sourced: which expert(s) support it
- Confidenced: 0.0-1.0 based on specificity and expert agreement

Return ONLY valid JSON — a list of fact objects:
[
  {{
    "statement": "Clear factual claim",
    "source": "v_scene | v_ocr | v_attribute | v_chart",
    "confidence": 0.0-1.0,
    "evidence": "What in the image supports this claim"
  }}
]

Rules:
- If two experts disagree on a fact, lower its confidence
- Prefer OCR expert for text-related facts
- Prefer attribute expert for color/material/emotion facts
- Prefer chart expert for data/chart facts"""

    from openai import OpenAI
    import httpx

    client = OpenAI(
        api_key=cfg.llm.api_key,
        base_url=cfg.llm.base_url,
        http_client=httpx.Client(trust_env=False),
    )
    response = client.chat.completions.create(
        model=cfg.llm.model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=2048,
    )

    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text.rsplit("\n", 1)[0]

    try:
        facts = json.loads(text)
        state["fused_facts"] = facts if isinstance(facts, list) else []
    except json.JSONDecodeError:
        state["fused_facts"] = _fallback_facts(state["expert_outputs"])

    return state


def _fallback_facts(expert_outputs: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate simple facts directly from expert outputs."""
    facts = []
    for name, output in expert_outputs.items():
        if isinstance(output, dict):
            if "description" in output:
                facts.append({
                    "statement": output["description"],
                    "source": name,
                    "confidence": 0.5,
                    "evidence": "Direct expert output",
                })
            elif "summary" in output:
                facts.append({
                    "statement": output["summary"],
                    "source": name,
                    "confidence": 0.5,
                    "evidence": "Expert summary",
                })
    return facts
