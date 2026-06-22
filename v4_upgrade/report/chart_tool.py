"""Chart tool — generates matplotlib charts from extracted data."""
from __future__ import annotations

import base64
import io
from typing import Dict, Any, Optional

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt


# Chinese font setup
plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def generate_chart(chart_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Generate a matplotlib chart from structured chart data.

    Args:
        chart_data: Dict with chart_type, data_series, x_axis, y_axis, title.

    Returns:
        Dict with "image_b64" (base64-encoded chart) or None if not a chart.
    """
    if not chart_data.get("has_chart", False):
        return None

    chart_type = chart_data.get("chart_type", "bar")
    title = chart_data.get("title", "Chart")
    data_series = chart_data.get("data_series", [])
    x_axis = chart_data.get("x_axis", {})
    y_axis = chart_data.get("y_axis", {})

    if not data_series:
        return None

    fig, ax = plt.subplots(figsize=(8, 5))

    x_values = x_axis.get("values", [])
    x_label = x_axis.get("label", "")
    y_label = y_axis.get("label", "")

    # Generate x positions if no explicit x values
    if not x_values:
        x_values = list(range(len(data_series[0].get("values", []))))

    for series in data_series:
        name = series.get("name", "")
        values = series.get("values", [])

        if not values:
            continue

        if chart_type == "line":
            ax.plot(x_values[:len(values)], values, marker="o", label=name, linewidth=2)
        elif chart_type == "pie":
            if len(data_series) == 1 and len(values) > 1:
                ax.pie(values, labels=x_values, autopct="%1.1f%%")
                ax.set_title(title)
                break
        elif chart_type == "scatter":
            ax.scatter(x_values[:len(values)], values, label=name)
        else:  # bar (default)
            width = 0.8 / len(data_series)
            offset = (list(range(len(data_series))).index(
                [i for i, s in enumerate(data_series) if s["name"] == name][0]
            ) if len(data_series) > 1 else 0) * width
            positions = [i + offset for i in range(len(x_values[:len(values)]))]
            ax.bar(positions, values, width=width, label=name, alpha=0.85)

    if chart_type != "pie":
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        ax.set_title(title)
        if any(s.get("name", "") for s in data_series):
            ax.legend()

    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    # Encode as base64
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    buf.seek(0)

    img_b64 = base64.b64encode(buf.read()).decode("utf-8")

    return {
        "image_b64": img_b64,
        "mime_type": "image/png",
        "width": 800,
        "height": 500,
    }
