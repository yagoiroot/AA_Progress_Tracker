import io
from datetime import date
from typing import Dict, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt


Point = Tuple[date, float]
Series = Dict[str, object]

matplotlib.rcParams["svg.hashsalt"] = "aa-progress-tracker"
matplotlib.rcParams["svg.fonttype"] = "none"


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
    left = 72 / width
    right = (width - legend_width) / width if show_legend else (width - 28) / width
    bottom = 0.22 if height <= 340 else 0.15
    top = 0.76 if height <= 340 else 0.82
    fig, ax = plt.subplots(figsize=(width / 100, height / 100), dpi=100)
    try:
        fig.subplots_adjust(left=left, right=right, top=top, bottom=bottom)
        title_size = 12 if width < 1000 else 16
        subtitle_size = 8 if width < 1000 else 10
        fig.suptitle(
            shorten(title, 60 if not show_legend else 72),
            x=left,
            y=0.97,
            ha="left",
            fontsize=title_size,
            fontweight="bold",
        )
        ax.set_title(
            shorten(subtitle, 105 if not show_legend else 125),
            loc="left",
            fontsize=subtitle_size,
            color="#5c6670",
            pad=8,
        )
        ax.set_xlabel("Snapshot date", fontsize=9)
        ax.set_ylabel("Progress Index score", fontsize=9)
        ax.grid(True, which="major", linestyle="--", linewidth=0.65, alpha=0.45)
        locator = mdates.AutoDateLocator(minticks=4, maxticks=8)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        for item in series:
            points = item["points"]
            days = [point[0] for point in points]
            scores = [point[1] for point in points]
            is_open = item.get("is_open_weights")
            if not isinstance(is_open, bool):
                is_open = None
            marker = "s" if is_open is True else "o"
            linestyle = "--" if is_open is True else "-"
            label = f"{shorten(item['label'], 45 if legend_width >= 480 else 36)} · {points[-1][1]:.2f}"
            if item.get("note"):
                label += f" ({item['note']})"
            ax.plot(
                days,
                scores,
                label=label,
                color=str(item["color"]),
                linewidth=1.4 if len(series) > 10 else 1.8,
                linestyle=linestyle,
                marker=marker,
                markersize=3.5 if len(series) > 10 else 4.5,
            )
        if show_legend:
            ax.legend(
                title="Latest scores",
                loc="upper left",
                bbox_to_anchor=(1.02, 1),
                frameon=False,
                fontsize=8 if len(series) > 12 else 9,
                title_fontsize=10,
                handlelength=2.2,
                handletextpad=0.6,
                labelspacing=0.5,
                borderaxespad=0,
            )
        fig.autofmt_xdate()
        fig.text(
            0.995,
            0.005,
            "Data: Artificial Analysis Progress Index v1",
            ha="right",
            fontsize=7,
            color="#7a848c",
        )
        output = io.StringIO()
        fig.savefig(output, format="svg", bbox_inches="tight", metadata={"Date": None})
        return "\n".join(line.rstrip() for line in output.getvalue().splitlines()) + "\n"
    finally:
        plt.close(fig)
