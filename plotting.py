import html
import math
from datetime import date
from typing import Dict, List, Optional, Sequence, Tuple


Point = Tuple[date, float]
Series = Dict[str, object]


def shorten(value: object, limit: int) -> str:
    text = str(value or "")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def build_line_chart(
    title: str,
    subtitle: str,
    series: Sequence[Series],
    width: int = 1200,
    height: int = 520,
    legend_width: int = 390,
    show_legend: bool = True,
) -> str:
    series = [item for item in series if item["points"]]
    if not series:
        raise ValueError("Cannot render a chart without data points")
    all_dates = sorted({point[0] for item in series for point in item["points"]})
    all_scores = [point[1] for item in series for point in item["points"]]
    low, high = min(all_scores), max(all_scores)
    padding = max((high - low) * 0.12, 4)
    step = 5 if high - low >= 40 else 1
    y_min = math.floor((low - padding) / step) * step
    y_max = math.ceil((high + padding) / step) * step
    if y_min == y_max:
        y_max = y_min + step * 2
    left, top_margin, bottom = 72, 80, 56
    right = legend_width if show_legend else 28
    plot_right = width - right
    plot_width = plot_right - left
    plot_height = height - top_margin - bottom
    first_ordinal = all_dates[0].toordinal()
    last_ordinal = all_dates[-1].toordinal()
    font = "-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif"

    def x_position(day: date) -> float:
        if first_ordinal == last_ordinal:
            return left + plot_width / 2
        return left + (day.toordinal() - first_ordinal) / (last_ordinal - first_ordinal) * plot_width

    def y_position(score: float) -> float:
        return top_margin + (y_max - score) / (y_max - y_min) * plot_height

    def marker(x: float, y: float, color: str, is_open: Optional[bool], label: str = "") -> str:
        title_element = f"<title>{html.escape(label, quote=True)}</title>" if label else ""
        if is_open is True:
            return f'<rect x="{x - 3.2:.2f}" y="{y - 3.2:.2f}" width="6.4" height="6.4" fill="{color}">{title_element}</rect>'
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.4" fill="{color}">{title_element}</circle>'

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{html.escape(title, quote=True)}</title>',
        f'<desc id="description">{html.escape(subtitle, quote=True)}</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="72" y="31" font-family="{font}" font-size="20" font-weight="600" fill="#17202a">{html.escape(shorten(title, 72 if show_legend else 60), quote=True)}</text>',
        f'<text x="72" y="55" font-family="{font}" font-size="12" fill="#5c6670">{html.escape(shorten(subtitle, 125 if show_legend else 105), quote=True)}</text>',
    ]
    tick_format = ".0f" if y_max - y_min >= 30 else ".1f"
    for tick in range(6):
        value = y_min + (y_max - y_min) * tick / 5
        y = y_position(value)
        svg.append(f'<line x1="{left}" y1="{y:.2f}" x2="{plot_right}" y2="{y:.2f}" stroke="#e5e9ed"/>')
        svg.append(f'<text x="{left - 10}" y="{y + 4:.2f}" text-anchor="end" font-family="{font}" font-size="11" fill="#66717b">{format(value, tick_format)}</text>')
    svg.append(f'<line x1="{left}" y1="{top_margin}" x2="{left}" y2="{height - bottom}" stroke="#9ba5ad"/>')
    svg.append(f'<line x1="{left}" y1="{height - bottom}" x2="{plot_right}" y2="{height - bottom}" stroke="#9ba5ad"/>')
    if len(all_dates) == 1:
        tick_indices = [0]
    else:
        tick_indices = sorted(set(round(i * (len(all_dates) - 1) / 5) for i in range(6)))
    for index in tick_indices:
        day = all_dates[index]
        svg.append(f'<text x="{x_position(day):.2f}" y="{height - 29}" text-anchor="middle" font-family="{font}" font-size="11" fill="#66717b">{day.isoformat()}</text>')
    for item in series:
        points = item["points"]
        color = str(item["color"])
        is_open = item.get("is_open_weights")
        if not isinstance(is_open, bool):
            is_open = None
        dash = ' stroke-dasharray="6 4"' if is_open is True else ""
        if len(points) > 1:
            coordinates = " ".join(f"{x_position(day):.2f},{y_position(score):.2f}" for day, score in points)
            svg.append(f'<polyline points="{coordinates}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
        for day, score in points:
            label = f"{day.isoformat()} — {item['label']}: {score:.6f}"
            svg.append(marker(x_position(day), y_position(score), color, is_open, label))
    if show_legend:
        legend_x = plot_right + 22
        svg.append(f'<line x1="{plot_right}" y1="{top_margin}" x2="{plot_right}" y2="{height - bottom}" stroke="#e5e9ed"/>')
        svg.append(f'<text x="{legend_x}" y="31" font-family="{font}" font-size="15" font-weight="600" fill="#17202a">Latest scores</text>')
        spacing = min(31, (height - 125) / max(len(series), 1))
        for index, item in enumerate(series):
            points = item["points"]
            entry_y = 84 + index * spacing
            color = str(item["color"])
            is_open = item.get("is_open_weights")
            if not isinstance(is_open, bool):
                is_open = None
            dash = ' stroke-dasharray="6 4"' if is_open is True else ""
            svg.append(f'<line x1="{legend_x}" y1="{entry_y - 4}" x2="{legend_x + 25}" y2="{entry_y - 4}" stroke="{color}" stroke-width="2"{dash}/>')
            svg.append(marker(legend_x + 12.5, entry_y - 4, color, is_open))
            label_limit = 45 if legend_width >= 480 else 36
            label = f"{shorten(item['label'], label_limit)} · {points[-1][1]:.2f}"
            if item.get("note"):
                label += f" ({item['note']})"
            svg.append(f'<text x="{legend_x + 34}" y="{entry_y}" font-family="{font}" font-size="11" fill="#4c5761">{html.escape(label, quote=True)}</text>')
    svg.append(f'<text x="{width - 22}" y="{height - 7}" text-anchor="end" font-family="{font}" font-size="10" fill="#7a848c">Data: Artificial Analysis Progress Index v1</text>')
    svg.append('</svg>')
    return "\n".join(svg) + "\n"
