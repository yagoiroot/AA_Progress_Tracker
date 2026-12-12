import argparse
import csv
import gzip
import hashlib
import html
import io
import json
import math
import os
import re
import socket
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin
from urllib.request import Request, urlopen

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SOURCE_URL = "https://artificialanalysis.ai/models/nanbeige4-1-3b"
INDEX_VERSION = "v1"
MIN_SCORED_MODELS = 50
README_START = "<!-- TRACKER:START -->"
README_END = "<!-- TRACKER:END -->"
CSV_FIELDS = [
    "observation_date",
    "observed_at_utc",
    "index_version",
    "model_id",
    "model_slug",
    "model_name",
    "creator_id",
    "creator_slug",
    "creator_name",
    "release_date",
    "size_class",
    "is_open_weights",
    "progress_index_score",
    "deprecated",
    "model_url",
]
LEGACY_CSV_FIELDS = [
    field for field in CSV_FIELDS if field not in ("size_class", "is_open_weights")
]
SIZE_CLASSES = ("tiny", "small", "medium", "large")
CATEGORY_COLORS = {
    "tiny": "#7c3aed",
    "small": "#0f9d8a",
    "medium": "#d97706",
    "large": "#3867d6",
}
WEIGHT_TYPES = ((False, "Proprietary"), (True, "Open weights"))


class TrackerError(Exception):
    pass


def user_agent() -> str:
    return os.environ.get(
        "AA_PROGRESS_TRACKER_USER_AGENT",
        "AA-Progress-Index-Tracker/1.0 (+https://artificialanalysis.ai/)",
    )


def fetch(url: str) -> bytes:
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": user_agent()})
            with urlopen(request, timeout=30) as response:
                return response.read()
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise TrackerError(f"Unable to fetch {url}: HTTP {exc.code}") from exc
        except (URLError, socket.timeout, OSError) as exc:
            if attempt == 2:
                raise TrackerError(f"Unable to fetch {url}: {exc}") from exc
        time.sleep(2 ** attempt)
    raise TrackerError(f"Unable to fetch {url}")


def extract_manifests(page_html: str) -> List[Tuple[str, str]]:
    chunks = []
    pattern = r"self\.__next_f\.push\((.*?)\)</script>"
    for match in re.finditer(pattern, page_html, re.DOTALL):
        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if len(payload) == 2 and isinstance(payload[1], str):
            chunks.append(payload[1])
    flight_data = "".join(chunks)
    manifest_pattern = r'"manifest":\{"path":"([^"]+)","key":"([0-9a-fA-F]{64})"\}'
    manifests = sorted(set(re.findall(manifest_pattern, flight_data)))
    if not manifests:
        raise TrackerError("No public data manifests found in the model page")
    return manifests


def decode_manifest(encrypted: bytes, hex_key: str, url: str) -> object:
    try:
        key = bytes.fromhex(hex_key)
        iv = hashlib.sha256(key).digest()[:12]
        plaintext = AESGCM(key).decrypt(iv, encrypted, None)
        return json.loads(gzip.decompress(plaintext).decode("utf-8"))
    except (InvalidTag, ValueError, OSError, EOFError, UnicodeDecodeError) as exc:
        raise TrackerError(f"Unable to decode data manifest {url}: {exc}") from exc


def required_text(model: Dict[str, object], key: str) -> str:
    value = model.get(key)
    if not isinstance(value, str) or not value.strip():
        raise TrackerError(f"A scored model is missing {key}")
    return value


def optional_text(value: object) -> str:
    return value if isinstance(value, str) else ""


def normalize_models(catalog: Sequence[object]) -> List[Dict[str, object]]:
    normalized = []
    seen_ids = set()
    seen_slugs = set()
    for item in catalog:
        if not isinstance(item, dict):
            raise TrackerError("The model catalog contains a non-object entry")
        score = item.get("progressIndex")
        if score is None:
            continue
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise TrackerError("A scored model has a non-numeric Progress Index")
        if not math.isfinite(score):
            raise TrackerError("A scored model has a non-finite Progress Index")
        model_id = required_text(item, "id")
        slug = required_text(item, "slug")
        name = required_text(item, "name")
        if model_id in seen_ids:
            raise TrackerError(f"Duplicate scored model ID: {model_id}")
        if slug in seen_slugs:
            raise TrackerError(f"Duplicate scored model slug: {slug}")
        seen_ids.add(model_id)
        seen_slugs.add(slug)
        creator = item.get("creator")
        if not isinstance(creator, dict):
            creator = {}
        size_class = optional_text(item.get("sizeClass")).lower()
        is_open_weights = item.get("isOpenWeights")
        if not isinstance(is_open_weights, bool):
            is_open_weights = None
        normalized.append(
            {
                "model_id": model_id,
                "model_slug": slug,
                "model_name": name,
                "creator_id": optional_text(creator.get("id")),
                "creator_slug": optional_text(creator.get("slug")),
                "creator_name": optional_text(creator.get("name")),
                "release_date": optional_text(item.get("releaseDate")),
                "size_class": size_class,
                "is_open_weights": is_open_weights,
                "progress_index_score": score,
                "deprecated": bool(item.get("deprecated", False)),
                "model_url": "https://artificialanalysis.ai/models/" + quote(slug, safe=""),
            }
        )
    normalized.sort(key=lambda model: (-model["progress_index_score"], model["model_slug"].lower()))
    return normalized


def collect_snapshot(source_url: str) -> Dict[str, object]:
    try:
        page_html = fetch(source_url).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TrackerError("The model page is not valid UTF-8") from exc
    manifests = extract_manifests(page_html)
    candidates = []
    decode_errors = []
    for path, key in manifests:
        manifest_url = urljoin(source_url, path)
        try:
            data = decode_manifest(fetch(manifest_url), key, manifest_url)
        except TrackerError as exc:
            decode_errors.append(str(exc))
            continue
        if not isinstance(data, dict) or not isinstance(data.get("models"), list):
            continue
        models = normalize_models(data["models"])
        if models:
            candidates.append((models, manifest_url, len(data["models"])))
    if not candidates:
        details = "; ".join(decode_errors)
        raise TrackerError("No manifest containing Progress Index scores was found. " + details)
    models, manifest_url, catalog_count = max(candidates, key=lambda candidate: len(candidate[0]))
    if len(models) < MIN_SCORED_MODELS:
        raise TrackerError(
            f"Only {len(models)} scored models found; expected at least {MIN_SCORED_MODELS}"
        )
    observed_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "schema_version": 2,
        "source_page": source_url,
        "source_manifest": manifest_url,
        "observation_date": observed_at[:10],
        "observed_at_utc": observed_at,
        "index_version": INDEX_VERSION,
        "catalog_model_count": catalog_count,
        "model_count": len(models),
        "models": models,
    }


def csv_row(snapshot: Dict[str, object], model: Dict[str, object]) -> Dict[str, object]:
    row = {
        "observation_date": snapshot["observation_date"],
        "observed_at_utc": snapshot["observed_at_utc"],
        "index_version": snapshot["index_version"],
    }
    row.update(model)
    return {field: row[field] for field in CSV_FIELDS}


def build_history(path: Path, snapshot: Dict[str, object]) -> Tuple[List[Dict[str, object]], str]:
    rows = []
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames not in (CSV_FIELDS, LEGACY_CSV_FIELDS):
                raise TrackerError(f"Unexpected CSV schema in {path}")
            for row in reader:
                if row["observation_date"] == snapshot["observation_date"]:
                    continue
                if reader.fieldnames == LEGACY_CSV_FIELDS:
                    row["size_class"] = ""
                    row["is_open_weights"] = ""
                rows.append(dict(row))
    rows.extend(csv_row(snapshot, model) for model in snapshot["models"])
    rows.sort(
        key=lambda row: (
            row["observation_date"],
            -float(row["progress_index_score"]),
            row["model_slug"].lower(),
        )
    )
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return rows, output.getvalue()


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


def category_leaders(rows: Sequence[Dict[str, object]]) -> Dict[Tuple[str, bool], Dict[str, object]]:
    leaders = {}
    for row in rows:
        size_class = str(row.get("size_class") or "").lower()
        is_open_weights = row_open_weights(row)
        if size_class not in SIZE_CLASSES or is_open_weights is None:
            continue
        key = (size_class, is_open_weights)
        score = float(row["progress_index_score"])
        if key not in leaders or score > float(leaders[key]["progress_index_score"]):
            leaders[key] = row
    return leaders


def markdown_text(value: object) -> str:
    return str(value or "—").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")


def build_readme(path: Path, snapshot: Dict[str, object]) -> str:
    text = path.read_text(encoding="utf-8")
    if text.count(README_START) != 1 or text.count(README_END) != 1:
        raise TrackerError("README tracker markers are missing or duplicated")
    leaders = category_leaders(snapshot["models"])
    lines = [
        README_START,
        (
            f"Collected **{snapshot['observed_at_utc']}** · "
            f"**{snapshot['model_count']}** scored model variants · "
            f"Index **{snapshot['index_version']}**"
        ),
        "",
        "#### Current category leaders",
        "",
        "| Size class | Proprietary leader | Score | Open-weights leader | Score |",
        "| --- | --- | ---: | --- | ---: |",
    ]
    for size_class in SIZE_CLASSES:
        cells = [size_class.title()]
        for is_open_weights, _ in WEIGHT_TYPES:
            leader = leaders.get((size_class, is_open_weights))
            if leader is None:
                cells.extend(["No classified model", "—"])
            else:
                model_name = markdown_text(leader["model_name"])
                cells.extend(
                    [
                        f"[{model_name}]({leader['model_url']})",
                        f"{float(leader['progress_index_score']):.2f}",
                    ]
                )
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(
        [
            "",
            "#### Overall top 20",
            "",
            "| Rank | Model | Creator | Released | Score |",
            "| ---: | --- | --- | --- | ---: |",
        ]
    )
    for rank, model in enumerate(snapshot["models"][:20], 1):
        model_name = markdown_text(model["model_name"])
        lines.append(
            f"| {rank} | [{model_name}]({model['model_url']}) | "
            f"{markdown_text(model['creator_name'])} | {markdown_text(model['release_date'])} | "
            f"{model['progress_index_score']:.2f} |"
        )
    lines.extend(["", README_END])
    block = "\n".join(lines)
    start = text.index(README_START)
    end = text.index(README_END) + len(README_END)
    return text[:start] + block + text[end:]


def build_chart(rows: Sequence[Dict[str, object]]) -> str:
    by_date = {}
    for row in rows:
        size_class = str(row.get("size_class") or "").lower()
        if size_class in SIZE_CLASSES and row_open_weights(row) is not None:
            by_date.setdefault(row["observation_date"], []).append(row)
    if not by_date:
        raise TrackerError("No classified model scores are available for the category chart")
    observation_dates = sorted(by_date)
    days = [datetime.strptime(value, "%Y-%m-%d").date() for value in observation_dates]
    series = {(size_class, is_open): [] for size_class in SIZE_CLASSES for is_open, _ in WEIGHT_TYPES}
    for observation_date, day in zip(observation_dates, days):
        leaders = category_leaders(by_date[observation_date])
        for key in series:
            leader = leaders.get(key)
            if leader is not None:
                series[key].append(
                    (
                        day,
                        float(leader["progress_index_score"]),
                        str(leader["model_name"]),
                    )
                )
    scores = [point[1] for points in series.values() for point in points]
    low, high = min(scores), max(scores)
    padding = max((high - low) * 0.12, 5)
    y_min = math.floor((low - padding) / 5) * 5
    y_max = math.ceil((high + padding) / 5) * 5
    if y_min == y_max:
        y_max = y_min + 10
    width, height = 1100, 520
    left, right, top_margin, bottom = 80, 295, 80, 60
    plot_width = width - left - right
    plot_height = height - top_margin - bottom
    plot_right = width - right
    first_ordinal = days[0].toordinal()
    last_ordinal = days[-1].toordinal()

    def x_position(day) -> float:
        if first_ordinal == last_ordinal:
            return left + plot_width / 2
        return left + (day.toordinal() - first_ordinal) / (last_ordinal - first_ordinal) * plot_width

    def y_position(score: float) -> float:
        return top_margin + (y_max - score) / (y_max - y_min) * plot_height

    def marker(x: float, y: float, color: str, is_open: bool, label: str = "") -> str:
        title = f"<title>{html.escape(label, quote=True)}</title>" if label else ""
        if is_open:
            return f'<rect x="{x - 3.5:.2f}" y="{y - 3.5:.2f}" width="7" height="7" fill="{color}">{title}</rect>'
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.8" fill="{color}">{title}</circle>'

    font = "-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        '<title id="title">Artificial Analysis Progress Index leaders by model size and weights</title>',
        '<desc id="description">Daily highest-scoring proprietary and open-weights model variants in the tiny, small, medium, and large size classes. Proprietary models use circles and solid lines; open-weights models use squares and dashed lines.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="80" y="31" font-family="{font}" font-size="21" font-weight="600" fill="#17202a">Progress Index leaders by size and weights</text>',
        f'<text x="80" y="55" font-family="{font}" font-size="13" fill="#5c6670">Highest score in each daily snapshot · {len(days)} observation{"s" if len(days) != 1 else ""}</text>',
        f'<text x="830" y="31" font-family="{font}" font-size="16" font-weight="600" fill="#17202a">Latest category leaders</text>',
        f'<text x="830" y="52" font-family="{font}" font-size="11" fill="#6b757e">Model names are in the README table</text>',
    ]
    for tick in range(6):
        value = y_min + (y_max - y_min) * tick / 5
        y = y_position(value)
        svg.append(f'<line x1="{left}" y1="{y:.2f}" x2="{plot_right}" y2="{y:.2f}" stroke="#e5e9ed"/>')
        svg.append(f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" font-family="{font}" font-size="12" fill="#66717b">{value:.0f}</text>')
    svg.append(f'<line x1="{left}" y1="{top_margin}" x2="{left}" y2="{height - bottom}" stroke="#9ba5ad"/>')
    svg.append(f'<line x1="{left}" y1="{height - bottom}" x2="{plot_right}" y2="{height - bottom}" stroke="#9ba5ad"/>')
    svg.append(f'<line x1="{plot_right}" y1="{top_margin}" x2="{plot_right}" y2="{height - bottom}" stroke="#e5e9ed"/>')
    svg.append(f'<text x="22" y="{top_margin + plot_height / 2}" transform="rotate(-90 22 {top_margin + plot_height / 2})" text-anchor="middle" font-family="{font}" font-size="12" fill="#66717b">Progress Index score</text>')
    if len(days) == 1:
        tick_indices = [0]
    else:
        tick_indices = sorted(set(round(i * (len(days) - 1) / 5) for i in range(6)))
    for index in tick_indices:
        day = days[index]
        svg.append(f'<text x="{x_position(day):.2f}" y="{height - 30}" text-anchor="middle" font-family="{font}" font-size="12" fill="#66717b">{day.isoformat()}</text>')
    for (size_class, is_open), points in series.items():
        color = CATEGORY_COLORS[size_class]
        dash = ' stroke-dasharray="7 5"' if is_open else ""
        if len(points) > 1:
            coordinates = " ".join(f"{x_position(day):.2f},{y_position(score):.2f}" for day, score, _ in points)
            svg.append(f'<polyline points="{coordinates}" fill="none" stroke="{color}" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
        type_label = dict(WEIGHT_TYPES)[is_open]
        for day, score, model_name in points:
            label = f"{day.isoformat()} — {size_class.title()} {type_label} — {model_name}: {score:.6f}"
            svg.append(marker(x_position(day), y_position(score), color, is_open, label))
    for index, size_class in enumerate(SIZE_CLASSES):
        group_y = 95 + index * 92
        svg.append(f'<text x="830" y="{group_y}" font-family="{font}" font-size="14" font-weight="600" fill="{CATEGORY_COLORS[size_class]}">{size_class.title()}</text>')
        for type_index, (is_open, type_label) in enumerate(WEIGHT_TYPES):
            points = series[(size_class, is_open)]
            entry_y = group_y + 25 + type_index * 31
            color = CATEGORY_COLORS[size_class] if points else "#b5bec7"
            dash = ' stroke-dasharray="7 5"' if is_open else ""
            svg.append(f'<line x1="830" y1="{entry_y - 4}" x2="860" y2="{entry_y - 4}" stroke="{color}" stroke-width="2.3"{dash}/>')
            svg.append(marker(845, entry_y - 4, color, is_open))
            value = f"{points[-1][1]:.2f}" if points else "none"
            svg.append(f'<text x="870" y="{entry_y}" font-family="{font}" font-size="12" fill="#4c5761">{type_label}: {value}</text>')
    svg.append(f'<text x="{width - 30}" y="{height - 8}" text-anchor="end" font-family="{font}" font-size="11" fill="#7a848c">Data: Artificial Analysis Progress Index v1 and model metadata</text>')
    svg.append('</svg>')
    return "\n".join(svg) + "\n"


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def write_outputs(root: Path, snapshot: Dict[str, object]) -> int:
    history_path = root / "data" / "progress_index.csv"
    history, history_text = build_history(history_path, snapshot)
    latest_text = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    chart_text = build_chart(history)
    readme_text = build_readme(root / "README.md", snapshot)
    atomic_write(history_path, history_text)
    atomic_write(root / "data" / "latest.json", latest_text)
    atomic_write(root / "assets" / "progress_index.svg", chart_text)
    atomic_write(root / "README.md", readme_text)
    return len(history)


def print_summary(snapshot: Dict[str, object], history_count: Optional[int] = None) -> None:
    top = snapshot["models"][0]
    print(
        f"Validated {snapshot['model_count']} scored variants "
        f"from {snapshot['catalog_model_count']} catalog models."
    )
    print(f"Source manifest: {snapshot['source_manifest']}")
    print(
        f"Highest score: {top['model_name']} ({top['creator_name']}) - "
        f"{top['progress_index_score']:.6f}"
    )
    if history_count is not None:
        print(f"Saved {history_count} total history rows for {snapshot['observation_date']} and earlier.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect a daily Artificial Analysis Progress Index snapshot")
    parser.add_argument("--source-url", default=SOURCE_URL, help=argparse.SUPPRESS)
    parser.add_argument("--dry-run", action="store_true", help="fetch and validate without writing files")
    args = parser.parse_args()
    try:
        snapshot = collect_snapshot(args.source_url)
        if args.dry_run:
            print_summary(snapshot)
        else:
            history_count = write_outputs(Path(__file__).resolve().parent, snapshot)
            print_summary(snapshot, history_count)
    except TrackerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
