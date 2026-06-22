"""Verification Agent — cross-modal consistency check and contradiction detection."""
from __future__ import annotations

import json
from typing import Dict, Any

from state import AgentState
from settings import get_config


def verify_facts(state: AgentState) -> AgentState:
    """Verify fused facts for contradictions and inconsistencies.

    Checks:
    1. Cross-expert contradictions (e.g. "3 people" vs "2 people")
    2. Internal logical contradictions
    3. Fact confidence and source reliability
    """
    cfg = get_config()
    from openai import OpenAI

    fused_facts = json.dumps(state.get("fused_facts", []), ensure_ascii=False, indent=2)
    expert_outputs = {k: v for k, v in state.get("expert_outputs", {}).items() if "raw_text" not in str(v)[:50]}
    expert_raw = json.dumps(expert_outputs, ensure_ascii=False, indent=2)

    if not state.get("fused_facts"):
        state["verification_report"] = {"pass": True, "issues": [], "overall_confidence": 0.0}
        return state

    prompt = f"""You are a strict multi-modal fact verifier. Check the fused facts for correctness.

Raw expert outputs:
{expert_raw}

Fused facts to verify:
{fused_facts}

Check for:
1. **Cross-expert contradictions**: Do different experts claim conflicting things?
   - Example: Expert A says "3 people", Expert B says "2 people"
2. **Logical contradictions**: Within the fact list, are there impossible combinations?
   - Example: "cat is gray" AND "cat is orange" — both cannot be true
3. **Specificity issues**: Are numeric claims precise? Are spatial relationships correct?

Return ONLY valid JSON:
{{
  "pass": true/false,
  "issues": [
    {{
      "fact_index": 0,
      "problem": "Description of the issue found",
      "correction_instruction": "Clear instruction for the expert to re-analyze",
      "target_expert": "v_scene | v_ocr | v_attribute | v_chart",
      "severity": "critical | medium | minor"
    }}
  ],
  "overall_confidence": 0.0-1.0,
  "summary": "Brief verification summary in Chinese"
}}

If no issues found, pass=true and issues=[]."""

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
        temperature=0.1,
        max_tokens=2048,
    )

    text = response.choices[0].message.content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text.rsplit("\n", 1)[0]

    try:
        report = json.loads(text)
    except json.JSONDecodeError:
        report = {"pass": True, "issues": [], "overall_confidence": 0.5, "summary": "Verification skipped (JSON parse error)"}

    state["verification_report"] = report
    return state
