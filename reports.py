import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from plotting import build_line_chart


PALETTE = [
    "#3867d6",
    "#0f9d8a",
    "#d97706",
    "#7c3aed",
    "#dc3c64",
    "#2563eb",
    "#65a30d",
    "#c026d3",
    "#0891b2",
    "#ea580c",
    "#4f46e5",
    "#059669",
    "#ca8a04",
    "#9333ea",
    "#e11d48",
    "#0284c7",
    "#7f1d1d",
    "#166534",
    "#9f1239",
    "#075985",
]
SIZE_ORDER = {"tiny": 0, "small": 1, "medium": 2, "large": 3, "": 4}
MAX_CREATOR_MODELS = 16
MAX_FAMILY_MODELS = 16
MAX_SIZE_MODELS = 20


class ReportError(Exception):
    pass


def load_tracked_models(root: Path) -> List[Dict[str, str]]:
    path = root / "tracked_models.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReportError(f"Unable to read {path}: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise ReportError("tracked_models.json must contain a non-empty array")
    tracked = []
    identifiers = set()
    for item in data:
        if isinstance(item, str):
            model_id, slug = "", item
        elif isinstance(item, dict):
            model_id, slug = item.get("id", ""), item.get("slug", "")
        else:
            raise ReportError("Each tracked model must be a slug string or an object with id/slug fields")
        if not isinstance(model_id, str) or not isinstance(slug, str) or not (model_id or slug):
            raise ReportError("Each tracked model requires a string id or slug")
        identifier = model_id or slug
        if identifier in identifiers:
            raise ReportError(f"Duplicate tracked model identifier: {identifier}")
        identifiers.add(identifier)
        tracked.append({"id": model_id, "slug": slug})
    return tracked


def tracked_history(
    tracked: Sequence[Dict[str, str]], history: Sequence[Dict[str, object]]
) -> List[List[Dict[str, object]]]:
    by_id = {}
    by_slug = {}
    for row in history:
        by_id.setdefault(str(row["model_id"]), []).append(row)
        by_slug.setdefault(str(row["model_slug"]), []).append(row)
    resolved = []
    missing = []
    resolved_ids = set()
    for spec in tracked:
        rows = by_id.get(spec["id"], []) if spec["id"] else []
        if not rows and spec["slug"]:
            rows = by_slug.get(spec["slug"], [])
        if not rows:
            missing.append(spec["id"] or spec["slug"])
            continue
        rows = sorted(rows, key=lambda row: row["observation_date"])
        model_id = str(rows[-1]["model_id"])
        if model_id in resolved_ids:
            raise ReportError(f"Multiple tracked entries resolve to model ID {model_id}")
        resolved_ids.add(model_id)
        resolved.append(rows)
    if missing:
        raise ReportError("No historical observations for tracked models: " + ", ".join(missing))
    return resolved


def row_open_weights(row: Dict[str, object]) -> Optional[bool]:
    value = row.get("is_open_weights")
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() == "true":
            return True
        if value.lower() == "false":
            return False
    return None


def safe_slug(value: object) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value or "unknown")).strip("-").lower()
    return slug or "unknown"


def markdown_text(value: object) -> str:
    return str(value or "—").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")


def history_by_model_id(history: Sequence[Dict[str, object]]) -> Dict[str, List[Dict[str, object]]]:
    grouped = {}
    for row in history:
        grouped.setdefault(str(row["model_id"]), []).append(row)
    for rows in grouped.values():
        rows.sort(key=lambda row: row["observation_date"])
    return grouped


def largest_score_range(history: Sequence[Dict[str, object]]) -> Dict[str, object]:
    grouped = history_by_model_id(history)
    candidates = []
    for rows in grouped.values():
        minimum = min(rows, key=lambda row: float(row["progress_index_score"]))
        maximum = max(rows, key=lambda row: float(row["progress_index_score"]))
        score_range = float(maximum["progress_index_score"]) - float(minimum["progress_index_score"])
        candidates.append(
            {
                "model": rows[-1],
                "minimum": minimum,
                "maximum": maximum,
                "range": score_range,
            }
        )
    if not candidates:
        raise ReportError("Cannot calculate a score range without historical observations")
    candidates.sort(key=lambda item: (-item["range"], item["model"]["model_slug"]))
    result = dict(candidates[0])
    result["model_count"] = len(candidates)
    return result


def model_points(rows: Sequence[Dict[str, object]], changes_only: bool) -> List[Tuple[object, float]]:
    points = []
    previous_score = None
    for row in rows:
        score = float(row["progress_index_score"])
        if changes_only and points and score == previous_score:
            continue
        day = datetime.strptime(str(row["observation_date"]), "%Y-%m-%d").date()
        points.append((day, score))
        previous_score = score
    return points


def make_series(
    latest: Dict[str, object],
    rows: Sequence[Dict[str, object]],
    color: str,
    changes_only: bool,
) -> Dict[str, object]:
    return {
        "label": str(latest["model_name"]),
        "color": color,
        "is_open_weights": row_open_weights(latest),
        "points": model_points(rows, changes_only),
    }


def build_headline_chart(
    history: Sequence[Dict[str, object]], tracked: Sequence[Dict[str, str]]
) -> str:
    resolved = tracked_history(tracked, history)
    latest_observation = max(str(row["observation_date"]) for row in history)
    series = []
    for index, rows in enumerate(resolved):
        item = make_series(rows[-1], rows, PALETTE[index % len(PALETTE)], changes_only=False)
        if rows[-1]["observation_date"] != latest_observation:
            item["note"] = f"last observed {rows[-1]['observation_date']}"
        series.append(item)
    series.sort(key=lambda item: -item["points"][-1][1])
    observation_count = len({row["observation_date"] for row in history})
    return build_line_chart(
        "Selected models — Progress Index history",
        f"{len(tracked)} fixed model variants · {observation_count} daily observation{'s' if observation_count != 1 else ''} · full daily history",
        series,
        width=1500,
        height=680,
        legend_width=510,
    )


def release_family(model: Dict[str, object]) -> str:
    name = str(model["model_name"])
    if re.match(r"^GPT-4o\b", name, re.IGNORECASE):
        return "GPT-4o"
    match = re.match(r"^GPT-(\d+)(?:\.(\d+))?\b", name, re.IGNORECASE)
    if match:
        return f"GPT-{match.group(1)}" + (f".{match.group(2)}" if match.group(2) else "")
    match = re.match(r"^Qwen\s*(\d+)(?:\.(\d+))?\b", name, re.IGNORECASE)
    if match:
        return f"Qwen{match.group(1)}" + (f".{match.group(2)}" if match.group(2) else "")
    if re.match(r"^QwQ\b", name, re.IGNORECASE):
        return "QwQ"
    match = re.match(r"^Claude\s+(\d+(?:\.\d+)?)\s+(Sonnet|Opus|Haiku)\b", name, re.IGNORECASE)
    if match:
        return f"Claude {match.group(1)} {match.group(2).title()}"
    match = re.match(r"^Claude\s+(Sonnet|Opus|Haiku|Fable)\s+(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Claude {match.group(1).title()} {match.group(2)}"
    match = re.match(r"^Claude\s+(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Claude {match.group(1)}"
    match = re.match(r"^Gemini\s+(\d+(?:\.\d+)?)(?:\s+(Pro|Flash|Neon|Carbon|Hydrogen|Argon|Ultra))?\b", name, re.IGNORECASE)
    if match:
        return f"Gemini {match.group(1)}" + (f" {match.group(2).title()}" if match.group(2) else "")
    match = re.match(r"^Gemma\s+(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Gemma {match.group(1)}"
    match = re.match(r"^Llama\s+(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Llama {match.group(1)}"
    match = re.match(r"^Granite\s+(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Granite {match.group(1)}"
    match = re.match(r"^DeepSeek\s+(R\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"DeepSeek {match.group(1).upper()}"
    match = re.match(r"^DeepSeek\s+(V\d+(?:\.\d+)?)(?:\s+(Flash))?\b", name, re.IGNORECASE)
    if match:
        return f"DeepSeek {match.group(1).upper()}" + (" Flash" if match.group(2) else "")
    match = re.match(r"^Mistral\s+(Large|Small|Medium)\s*(\d+(?:\.\d+)?)?", name, re.IGNORECASE)
    if match:
        return f"Mistral {match.group(1).title()}" + (f" {match.group(2)}" if match.group(2) else "")
    match = re.match(r"^Kimi\s+(K\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Kimi {match.group(1).upper()}"
    match = re.match(r"^Grok\s*(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"Grok {match.group(1)}"
    match = re.match(r"^GLM[- ]?(\d+(?:\.\d+)?)\b", name, re.IGNORECASE)
    if match:
        return f"GLM {match.group(1)}"
    base = re.sub(r"\s*\([^)]*\)\s*$", "", name)
    return " ".join(base.split()[:2]) or "Other"


def model_sort_key(model: Dict[str, object]) -> Tuple[object, ...]:
    return (
        release_family(model).lower(),
        SIZE_ORDER.get(str(model.get("size_class") or "").lower(), 5),
        str(model.get("release_date") or ""),
        str(model["model_name"]).lower(),
        str(model["model_slug"]),
    )


def creator_groups(models: Sequence[Dict[str, object]]) -> List[Tuple[str, str, List[Dict[str, object]]]]:
    ordered = sorted(models, key=model_sort_key)
    if len(ordered) <= MAX_CREATOR_MODELS:
        return [("All models", "all", ordered)]
    families = {}
    for model in ordered:
        families.setdefault(release_family(model), []).append(model)
    groups = []
    for family in sorted(families, key=str.lower):
        members = families[family]
        if len(members) <= MAX_FAMILY_MODELS:
            groups.append((family, safe_slug(family), members))
            continue
        by_size = {}
        for model in members:
            size_class = str(model.get("size_class") or "").lower()
            by_size.setdefault(size_class, []).append(model)
        for size_class in sorted(by_size, key=lambda value: SIZE_ORDER.get(value, 5)):
            size_members = by_size[size_class]
            size_label = size_class.title() if size_class else "Unclassified"
            for part, start in enumerate(range(0, len(size_members), MAX_SIZE_MODELS), 1):
                chunk = size_members[start : start + MAX_SIZE_MODELS]
                suffix = f" part {part}" if len(size_members) > MAX_SIZE_MODELS else ""
                groups.append(
                    (
                        f"{family} · {size_label}{suffix}",
                        f"{safe_slug(family)}-{safe_slug(size_class or 'unclassified')}" + (f"-{part}" if len(size_members) > MAX_SIZE_MODELS else ""),
                        chunk,
                    )
                )
    return groups


def weights_label(model: Dict[str, object]) -> str:
    value = row_open_weights(model)
    if value is True:
        return "Open weights"
    if value is False:
        return "Proprietary"
    return "Unknown weights"


def individual_plot_paths(
    grouped: Dict[str, List[Dict[str, object]]]
) -> Dict[str, str]:
    ordered_ids = sorted(
        grouped,
        key=lambda model_id: (grouped[model_id][0]["observation_date"], model_id),
    )
    paths = {}
    owners = {}
    for model_id in ordered_ids:
        base = safe_slug(grouped[model_id][0]["model_slug"])
        candidate = base
        if candidate in owners:
            candidate = f"{base}-{model_id[:8]}"
        if candidate in owners:
            candidate = f"{base}-{model_id}"
        owners[candidate] = model_id
        paths[model_id] = f"plots/models/{candidate}.svg"
    return paths


def build_catalog_reports(history: Sequence[Dict[str, object]]) -> Dict[str, str]:
    grouped = history_by_model_id(history)
    latest_by_id = {model_id: rows[-1] for model_id, rows in grouped.items()}
    plot_paths = individual_plot_paths(grouped)
    outputs = {}
    for model_id in sorted(latest_by_id, key=lambda value: latest_by_id[value]["model_slug"]):
        latest = latest_by_id[model_id]
        points = model_points(grouped[model_id], changes_only=False)
        size_class = str(latest.get("size_class") or "").title() or "Unclassified"
        subtitle = (
            f"{latest.get('creator_name') or 'Unknown creator'} · Released {latest.get('release_date') or 'unknown'} · "
            f"{size_class} · {weights_label(latest)} · Latest {points[-1][1]:.2f} · "
            "all recorded snapshots"
        )
        series = [make_series(latest, grouped[model_id], PALETTE[0], changes_only=False)]
        outputs[plot_paths[model_id]] = build_line_chart(
            str(latest["model_name"]),
            subtitle,
            series,
            width=760,
            height=320,
            show_legend=False,
        )
    creators = {}
    for model in latest_by_id.values():
        creator_slug = safe_slug(model.get("creator_slug") or model.get("creator_name"))
        creators.setdefault(creator_slug, []).append(model)
    creator_sections = []
    creator_index = []
    for creator_slug in sorted(creators, key=lambda slug: str(creators[slug][-1].get("creator_name") or slug).lower()):
        models = sorted(creators[creator_slug], key=model_sort_key)
        creator_name = str(models[-1].get("creator_name") or "Unknown creator")
        groups = creator_groups(models)
        grouped_slugs = [model["model_slug"] for _, _, members in groups for model in members]
        if len(grouped_slugs) != len(models) or set(grouped_slugs) != {model["model_slug"] for model in models}:
            raise ReportError(f"Invalid report grouping for creator {creator_name}")
        creator_index.append((creator_name, creator_slug, len(models), len(groups)))
        section = [
            f'<a id="creator-{creator_slug}"></a>',
            "<details>",
            f"<summary><strong>{html.escape(creator_name)}</strong> — {len(models)} models · {len(groups)} group plot{'s' if len(groups) != 1 else ''}</summary>",
            "",
            f"### {markdown_text(creator_name)}",
            "",
        ]
        for group_title, group_path, members in groups:
            members = sorted(members, key=lambda model: (-float(model["progress_index_score"]), str(model["model_slug"])))
            series = [
                make_series(model, grouped[str(model["model_id"])], PALETTE[index % len(PALETTE)], changes_only=True)
                for index, model in enumerate(members)
            ]
            relative_plot = f"plots/creators/{creator_slug}/{group_path}.svg"
            outputs[relative_plot] = build_line_chart(
                f"{creator_name} — {group_title}",
                f"{len(members)} model variants · first observations and subsequent score changes",
                series,
                width=1250,
                height=max(460, 150 + len(members) * 29),
                legend_width=420,
            )
            section.extend(
                [
                    f"#### {markdown_text(group_title)}",
                    "",
                    f"![{markdown_text(creator_name)} {markdown_text(group_title)}]({relative_plot})",
                    "",
                    "| Model | Released | Size | Weights | Latest score | Individual plot |",
                    "| --- | --- | --- | --- | ---: | --- |",
                ]
            )
            for model in members:
                model_name = markdown_text(model["model_name"])
                section.append(
                    f"| [{model_name}]({model['model_url']}) | {markdown_text(model.get('release_date'))} | "
                    f"{markdown_text(str(model.get('size_class') or '').title() or 'Unclassified')} | "
                    f"{weights_label(model)} | {float(model['progress_index_score']):.2f} | "
                    f"[SVG]({plot_paths[str(model['model_id'])]}) |"
                )
            section.extend(["", f"##### Individual plots — {markdown_text(group_title)}", ""])
            for model in sorted(members, key=lambda item: str(item["model_name"]).lower()):
                model_name = markdown_text(model["model_name"])
                section.extend(
                    [
                        f"###### {model_name}",
                        "",
                        f"![{model_name} Progress Index history]({plot_paths[str(model['model_id'])]})",
                        "",
                    ]
                )
        section.extend(["</details>", ""])
        creator_sections.extend(section)
    latest_observation = max(str(row["observation_date"]) for row in history)
    lines = [
        "# Artificial Analysis Progress Index Model Catalog",
        "",
        f"Generated from the repository history through **{latest_observation}**. The catalog contains **{len(latest_by_id)} model variants** across **{len(creators)} creators**.",
        "",
        "[Back to the main tracker](README.md)",
        "",
        "Each model has an individual SVG plot. Individual plots include every recorded snapshot. Grouped catalog plots show the first observation and subsequent score changes, omitting repeated unchanged daily values. Open-weights series use squares and dashed lines, while proprietary series use circles and solid lines.",
        "",
        f"Creators with more than {MAX_CREATOR_MODELS} models are divided by release family. Families with more than {MAX_FAMILY_MODELS} models are divided by size class, with groups larger than {MAX_SIZE_MODELS} split into parts. GPT-5 and GPT-5.x are separate families, as are Qwen3 and Qwen3.x.",
        "",
        "Expand a creator below to see its grouped and individual plots. The tables also link to the original Artificial Analysis model pages and direct SVG files.",
        "",
        "## Creator index",
        "",
        "| Creator | Models | Group plots |",
        "| --- | ---: | ---: |",
    ]
    for creator_name, creator_slug, model_count, group_count in creator_index:
        lines.append(f"| [{markdown_text(creator_name)}](#creator-{creator_slug}) | {model_count} | {group_count} |")
    lines.extend(["", "## Model plots by creator", ""])
    lines.extend(creator_sections)
    outputs["MODELS.md"] = "\n".join(lines)
    return outputs
