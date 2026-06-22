"""Attribute Expert — fine-grained color, material, emotion, weather, lighting analysis."""
from __future__ import annotations

import json
from typing import Dict, Any

from experts.registry import register_expert, BaseVisionExpert
from settings import get_config


@register_expert(
    name="v_attribute",
    trigger_keywords=["颜色", "材质", "表情", "情绪", "天气", "光照", "color", "material",
                       "emotion", "weather", "lighting", "mood", "texture", "质感",
                       "亮度", "对比", "色调", "bright"],
    description="Fine-grained attribute recognition: color, emotion, material, lighting, weather",
)
class AttributeExpert(BaseVisionExpert):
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
            "You are a visual attribute analyst. Examine the image and identify fine-grained attributes: "
            "dominant colors, materials/textures, emotions/facial expressions of people, "
            "weather conditions (if outdoor), lighting direction/quality, time of day, "
            "and any other notable visual properties. Be specific and precise."
        )

        user_text = (
            f"{prompt}\n\n"
            "Return ONLY valid JSON with this structure:\n"
            '{"colors": {"dominant": ["#hex_or_name", ...], "palette": "warm|cool|neutral|mixed"}, '
            '"materials": ["wood", "metal", "glass", ...], '
            '"people_emotions": [{"description": "...", "emotion": "happy|neutral|sad|etc"}], '
            '"weather": "sunny|cloudy|rainy|indoor|etc", '
            '"lighting": {"direction": "front|side|back|top", "quality": "soft|hard|diffuse", "time": "morning|noon|evening|indoor"}, '
            '"attributes": {"key": "value", ...}}'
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
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text.rsplit("\n", 1)[0]

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"raw_text": text, "error": "JSON parse failed"}
