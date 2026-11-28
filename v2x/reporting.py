"""SVG chart and Markdown report generation from actual measured experiment outputs."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any


def _svg_header(width: int, height: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width // 2}" y="28" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" font-weight="bold" fill="#111827">{html.escape(title)}</text>',
    ]


def write_grouped_bar_svg(
    out_path: Path,
    *,
    title: str,
    categories: list[str],
    series: dict[str, list[float]],
    y_label: str = "Value",
    y_max: float = 1.0,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 760, 420
    pad_l, pad_r, pad_t, pad_b = 70, 30, 55, 85
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    colors = ["#2563eb", "#16a34a", "#dc2626", "#d97706", "#7c3aed"]
    lines = _svg_header(w, h, title)

    # Axes & grid
    for i in range(6):
        frac = i / 5.0
        y = pad_t + plot_h * (1.0 - frac)
        val = y_max * frac
        lines.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#e5e7eb" stroke-width="1"/>')
        lines.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="11" fill="#4b5563">{val:.2f}</text>')
    lines.append(f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#374151" stroke-width="1.5"/>')
    lines.append(f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" stroke="#374151" stroke-width="1.5"/>')

    n_cat = max(1, len(categories))
    n_ser = max(1, len(series))
    group_w = plot_w / n_cat
    bar_w = min(34.0, (group_w * 0.72) / n_ser)

    ser_names = list(series.keys())
    for ci, cat in enumerate(categories):
        gx = pad_l + ci * group_w + (group_w - n_ser * bar_w) / 2.0
        for si, sname in enumerate(ser_names):
            val = series[sname][ci] if ci < len(series[sname]) else 0.0
            frac = max(0.0, min(1.0, val / y_max)) if y_max > 0 else 0.0
            bh = frac * plot_h
            bx = gx + si * bar_w
            by = pad_t + plot_h - bh
            col = colors[si % len(colors)]
            lines.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w - 2:.1f}" height="{bh:.1f}" fill="{col}"/>')
            lines.append(f'<text x="{bx + (bar_w - 2)/2:.1f}" y="{by - 4:.1f}" text-anchor="middle" font-family="Arial" font-size="9" fill="#1f2937">{val:.3f}</text>')
        cx = pad_l + (ci + 0.5) * group_w
        lines.append(f'<text x="{cx:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" font-family="Arial" font-size="11" fill="#111827">{html.escape(cat)}</text>')

    # Legend
    lx = pad_l
    ly = h - 24
    for si, sname in enumerate(ser_names):
        col = colors[si % len(colors)]
        lines.append(f'<rect x="{lx}" y="{ly - 10}" width="12" height="12" fill="{col}"/>')
        lines.append(f'<text x="{lx + 16}" y="{ly}" font-family="Arial" font-size="11" fill="#111827">{html.escape(sname)}</text>')
        lx += 16 + len(sname) * 7 + 18

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_line_svg(
    out_path: Path,
    *,
    title: str,
    x_values: list[float],
    series: dict[str, list[float]],
    x_label: str,
    y_label: str,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = 760, 400
    pad_l, pad_r, pad_t, pad_b = 75, 30, 55, 65
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    colors = ["#2563eb", "#16a34a", "#dc2626"]
    all_y = [v for vals in series.values() for v in vals] or [1.0]
    y_max = max(all_y) * 1.1 or 1.0
    x_min, x_max = (min(x_values), max(x_values)) if x_values else (0.0, 1.0)
    if x_max == x_min:
        x_max = x_min + 1.0

    lines = _svg_header(w, h, title)
    for i in range(6):
        frac = i / 5.0
        y = pad_t + plot_h * (1.0 - frac)
        lines.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        lines.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="Arial" font-size="11" fill="#4b5563">{y_max * frac:.0f}</text>')

    lines.append(f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + plot_h}" stroke="#374151" stroke-width="1.5"/>')
    lines.append(f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{w - pad_r}" y2="{pad_t + plot_h}" stroke="#374151" stroke-width="1.5"/>')

    for xv in x_values:
        px = pad_l + ((xv - x_min) / (x_max - x_min)) * plot_w
        lines.append(f'<text x="{px:.1f}" y="{pad_t + plot_h + 18}" text-anchor="middle" font-family="Arial" font-size="10" fill="#374151">{int(xv)}</text>')

    for si, (sname, yvals) in enumerate(series.items()):
        col = colors[si % len(colors)]
        pts = []
        for xv, yv in zip(x_values, yvals):
            px = pad_l + ((xv - x_min) / (x_max - x_min)) * plot_w
            py = pad_t + plot_h - (yv / y_max) * plot_h
            pts.append(f"{px:.1f},{py:.1f}")
            lines.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{col}"/>')
        lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" points="{" ".join(pts)}"/>')

    lines.append(f'<text x="{w // 2}" y="{h - 15}" text-anchor="middle" font-family="Arial" font-size="12" fill="#111827">{html.escape(x_label)} | {html.escape(y_label)}</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def write_histogram_svg(
    out_path: Path,
    *,
    title: str,
    bins: list[str],
    series: dict[str, list[int]],
) -> None:
    max_c = max((c for vals in series.values() for c in vals), default=1) or 1
    norm_series = {k: [float(v) for v in vals] for k, vals in series.items()}
    write_grouped_bar_svg(out_path, title=title, categories=bins, series=norm_series, y_label="Count", y_max=float(max_c))
