"""Scene Expert — analyzes overall scene, objects, and layout."""
from __future__ import annotations

import json
from typing import Dict, Any

from experts.registry import register_expert, BaseVisionExpert
from settings import get_config


@register_expert(
    name="v_scene",
    trigger_keywords=["场景", "环境", "在哪", "室内", "室外", "scene", "indoor", "outdoor",
                       "room", "place", "where", "describe", "描述", "有什么", "what is"],
    description="Analyze image scene type, main objects, spatial layout, and environment",
)
class SceneExpert(BaseVisionExpert):
    def analyze(
        self,
        image_b64: str,
        prompt: str,
        tools: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        from openai import OpenAI
        import httpx

        cfg = get_config()
        client = OpenAI(
            api_key=cfg.llm.api_key,
            base_url=cfg.llm.base_url,
            http_client=httpx.Client(trust_env=False),
        )

        system_prompt = (
            "You are a visual scene analyst. Examine the image and return a structured JSON analysis. "
            "Describe the scene type (indoor/outdoor), the environment, all visible objects, "
            "spatial layout, and any notable relationships between objects. Be precise and factual."
        )

        user_text = (
            f"{prompt}\n\n"
            "Return ONLY valid JSON (no markdown fences) with this structure:\n"
            '{"scene_type": "indoor|outdoor|mixed", '
            '"environment": "office|street|home|nature|etc", '
            '"main_objects": ["object1", "object2", ...], '
            '"spatial_layout": "brief description of layout", '
            '"relationships": ["obj1 is on obj2", ...], '
            '"description": "concise overall description in Chinese"}'
        )

        response = client.chat.completions.create(
            model=cfg.llm.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
                    ],
                },
            ],
            temperature=cfg.llm.temperature,
            max_tokens=cfg.llm.max_tokens,
        )

        text = response.choices[0].message.content.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"raw_text": text, "scene_type": "unknown", "error": "JSON parse failed"}
