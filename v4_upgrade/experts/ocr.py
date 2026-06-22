"""OCR Expert — extracts text from images."""
from __future__ import annotations

import json
from typing import Dict, Any

from experts.registry import register_expert, BaseVisionExpert
from settings import get_config


@register_expert(
    name="v_ocr",
    trigger_keywords=["文字", "写什么", "文本", "招牌", "书", "屏幕", "text", "ocr", "read",
                       "logo", "标志", "sign", "what does it say", "字", "内容"],
    description="Extract all visible text, signs, logos, and screen content",
)
class OCRExpert(BaseVisionExpert):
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
            "You are an OCR and text extraction specialist. Examine the image and identify ALL visible text, "
            "signs, logos, screen content, labels, and written characters. "
            "Return the text content, its approximate location, and the type of text source."
        )

        user_text = (
            f"{prompt}\n\n"
            "Return ONLY valid JSON with this structure:\n"
            '{"text_blocks": ['
            '  {"content": "extracted text", "source": "sign|screen|label|document|other", '
            '   "location": "top-left|center|bottom|etc", "language": "zh|en|mixed"}'
            '], '
            '"has_text": true|false, '
            '"summary": "brief summary of all text found"}'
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
            return {"raw_text": text, "has_text": False, "error": "JSON parse failed"}
