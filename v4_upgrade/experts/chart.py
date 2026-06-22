"""Chart Expert — analyzes charts, graphs, and data visualizations."""
from __future__ import annotations

import json
from typing import Dict, Any

from experts.registry import register_expert, BaseVisionExpert
from settings import get_config


@register_expert(
    name="v_chart",
    trigger_keywords=["图表", "统计", "曲线", "柱状", "饼图", "数据", "chart", "graph",
                       "plot", "trend", "销量", "增长", "数据可视化", "statistics",
                       "percentage", "bar", "line", "pie", "分布"],
    description="Analyze charts, graphs, plots, and data visualizations — extract data points and trends",
)
class ChartExpert(BaseVisionExpert):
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
            "You are a data visualization analyst. Examine the chart/graph image and extract its structure: "
            "chart type (line/bar/pie/scatter/etc), axis labels, data series, key data points, "
            "title, legend entries, and visible trends or patterns. "
            "If the image is NOT a chart or data visualization, return has_chart: false."
        )

        user_text = (
            f"{prompt}\n\n"
            "Return ONLY valid JSON with this structure:\n"
            '{"has_chart": true|false, '
            '"chart_type": "line|bar|pie|scatter|other|null", '
            '"title": "chart title if any", '
            '"x_axis": {"label": "...", "values": [...]}, '
            '"y_axis": {"label": "...", "range": [min, max]}, '
            '"data_series": [{"name": "series name", "values": [...]}], '
            '"trend": "upward|downward|stable|fluctuating", '
            '"key_insights": ["insight1", "insight2"], '
            '"description": "concise description in Chinese"}'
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
            return {"has_chart": False, "raw_text": text, "error": "JSON parse failed"}
