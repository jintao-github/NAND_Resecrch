"""Dependency-free SVG chart rendering.

The project intentionally avoids matplotlib so ``python -m nand_endurance``
runs on a bare interpreter.  Charts are hand-written SVG.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

__all__ = ["PALETTE", "bar_chart", "line_chart"]

PALETTE = ("#c0392b", "#2c3e50", "#16a085", "#8e44ad", "#d35400", "#2980b9")


def _escape(text: str) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _fmt(value: float) -> str:
    if value == 0:
        return "0"
    magnitude = abs(value)
    if magnitude >= 1e4 or magnitude < 1e-3:
        return f"{value:.2e}"
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.4g}"


def _ticks(low: float, high: float, count: int = 5) -> List[float]:
    if high <= low:
        return [low]
    return [low + (high - low) * i / (count - 1) for i in range(count)]


def line_chart(
    series: Sequence[Dict[str, object]],
    path: str | Path,
    title: str,
    xlabel: str,
    ylabel: str,
    width: int = 760,
    height: int = 440,
    logy: bool = False,
) -> Path:
    """Render a multi-series line chart.

    ``series`` items look like ``{"label": "RBER", "points": [(x, y), ...]}``.
    """
    left, right, top, bottom = 78, 24, 52, 62
    plot_w = width - left - right
    plot_h = height - top - bottom

    cleaned: List[Dict[str, object]] = []
    usable: List[Tuple[float, float]] = []
    for item in series:
        points = [(float(x), float(y)) for x, y in item["points"]]  # type: ignore[index]
        if logy:
            points = [(x, y) for x, y in points if y > 0]
        if points:
            cleaned.append({"label": str(item.get("label", "")), "points": points})
            usable.extend(points)
    if not usable:
        raise ValueError("no usable points to plot")

    xs = [p[0] for p in usable]
    raw_ys = [p[1] for p in usable]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(raw_ys), max(raw_ys)
    if logy:
        ymin, ymax = math.log10(ymin), math.log10(ymax)
    if xmax == xmin:
        xmax += 1.0
    if ymax == ymin:
        ymax += 0.1 * (abs(ymax) or 1.0)

    pad = (ymax - ymin) * 0.08
    ymin -= pad
    ymax += pad

    def px(x: float) -> float:
        return left + (x - xmin) / (xmax - xmin) * plot_w

    def py(value: float) -> float:
        scaled = math.log10(value) if logy else value
        return top + plot_h - (scaled - ymin) / (ymax - ymin) * plot_h

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{left}" y="30" font-size="17" font-weight="600" fill="#1f2937">{_escape(title)}</text>',
    ]

    for tick in _ticks(ymin, ymax, 5):
        y = py(math.pow(10, tick)) if logy else py(tick)
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" '
            'stroke="#e5e7eb" stroke-width="1"/>'
        )
        label = f"{math.pow(10, tick):.2e}" if logy else _fmt(tick)
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" font-size="11" fill="#6b7280" '
            f'text-anchor="end">{_escape(label)}</text>'
        )

    for tick in _ticks(xmin, xmax, 6):
        x = px(tick)
        parts.append(
            f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top + plot_h}" '
            'stroke="#f3f4f6" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{top + plot_h + 18}" font-size="11" fill="#6b7280" '
            f'text-anchor="middle">{_escape(_fmt(tick))}</text>'
        )

    parts.append(
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" '
        'stroke="#9ca3af" stroke-width="1.2"/>'
    )
    parts.append(
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" '
        'stroke="#9ca3af" stroke-width="1.2"/>'
    )

    for index, item in enumerate(cleaned):
        color = PALETTE[index % len(PALETTE)]
        points = item["points"]  # type: ignore[assignment]
        coords = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in points)
        parts.append(
            f'<polyline points="{coords}" fill="none" stroke="{color}" '
            'stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        for x, y in points:
            parts.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="3" fill="{color}"/>')
        legend_x = left + 12
        legend_y = top + 18 + index * 18
        parts.append(
            f'<rect x="{legend_x}" y="{legend_y - 8}" width="10" height="10" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{legend_x + 16}" y="{legend_y + 1}" font-size="12" '
            f'fill="#374151">{_escape(str(item["label"]))}</text>'
        )

    parts.append(
        f'<text x="{left + plot_w / 2:.0f}" y="{height - 18}" font-size="12" '
        f'fill="#4b5563" text-anchor="middle">{_escape(xlabel)}</text>'
    )
    parts.append(
        f'<text transform="translate(20,{top + plot_h / 2:.0f}) rotate(-90)" font-size="12" '
        f'fill="#4b5563" text-anchor="middle">{_escape(ylabel)}</text>'
    )
    parts.append("</svg>")

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(parts), encoding="utf-8")
    return target


def bar_chart(
    values: Sequence[float],
    labels: Sequence[str],
    path: str | Path,
    title: str,
    xlabel: str,
    ylabel: str,
    width: int = 760,
    height: int = 400,
) -> Path:
    """Render a vertical bar chart."""
    left, right, top, bottom = 78, 24, 52, 62
    plot_w = width - left - right
    plot_h = height - top - bottom

    if not values:
        raise ValueError("no values to plot")
    vmax = max(values) or 1.0
    step = plot_w / len(values)
    bar_w = max(1.0, step * 0.72)

    parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{left}" y="30" font-size="17" font-weight="600" fill="#1f2937">{_escape(title)}</text>',
    ]
    for tick in _ticks(0, vmax, 5):
        y = top + plot_h - tick / vmax * plot_h
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" '
            'stroke="#e5e7eb" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" font-size="11" fill="#6b7280" '
            f'text-anchor="end">{_escape(_fmt(tick))}</text>'
        )

    stride = max(1, len(values) // 16)
    for index, value in enumerate(values):
        x = left + index * step + (step - bar_w) / 2
        h = value / vmax * plot_h
        y = top + plot_h - h
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" '
            'fill="#2c3e50" opacity="0.85"/>'
        )
        if index % stride == 0 and labels:
            parts.append(
                f'<text x="{x + bar_w / 2:.1f}" y="{top + plot_h + 16}" font-size="10" '
                f'fill="#6b7280" text-anchor="middle">{_escape(labels[index])}</text>'
            )

    parts.append(
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" '
        'stroke="#9ca3af" stroke-width="1.2"/>'
    )
    parts.append(
        f'<text x="{left + plot_w / 2:.0f}" y="{height - 16}" font-size="12" fill="#4b5563" '
        f'text-anchor="middle">{_escape(xlabel)}</text>'
    )
    parts.append(
        f'<text transform="translate(20,{top + plot_h / 2:.0f}) rotate(-90)" font-size="12" '
        f'fill="#4b5563" text-anchor="middle">{_escape(ylabel)}</text>'
    )
    parts.append("</svg>")

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(parts), encoding="utf-8")
    return target

