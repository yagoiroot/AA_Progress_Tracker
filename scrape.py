import argparse
import csv
import gzip
import hashlib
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
from reports import (
    ReportError,
    build_catalog_reports,
    build_headline_chart,
    largest_score_range,
    load_tracked_models,
    tracked_history,
)


SOURCE_URLS = (
    "https://artificialanalysis.ai/models/nanbeige4-1-3b",
    "https://artificialanalysis.ai/models/gpt-4",
    "https://artificialanalysis.ai/models/llama-3-1-instruct-405b",
    "https://artificialanalysis.ai/models/gemini-2-5-pro",
)
SOURCE_URL = SOURCE_URLS[0]
INDEX_VERSION = "v1"
MIN_SCORED_MODELS = 50
MIN_CATALOG_RETENTION = 0.75
README_START = "<!-- TRACKER:START -->"
README_END = "<!-- TRACKER:END -->"
RANGE_START = "<!-- SCORE_RANGE:START -->"
RANGE_END = "<!-- SCORE_RANGE:END -->"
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


def collect_snapshot_from_source(
    source_url: str, minimum_scored_models: int
) -> Dict[str, object]:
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
    if len(models) < minimum_scored_models:
        raise TrackerError(
            f"Catalog looks incomplete: {len(models)} scored models found; "
            f"expected at least {minimum_scored_models}"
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


def collect_snapshot(
    source_urls: Sequence[str] = SOURCE_URLS,
    minimum_scored_models: int = MIN_SCORED_MODELS,
) -> Dict[str, object]:
    if isinstance(source_urls, str):
        source_urls = (source_urls,)
    if not source_urls:
        raise TrackerError("No source pages configured")
    failures = []
    for index, source_url in enumerate(source_urls):
        try:
            snapshot = collect_snapshot_from_source(source_url, minimum_scored_models)
            snapshot["source_failures"] = failures
            return snapshot
        except TrackerError as exc:
            failures.append({"source_page": source_url, "error": str(exc)})
            if index + 1 < len(source_urls):
                print(f"Source failed, trying fallback: {source_url}: {exc}", file=sys.stderr)
    details = "\n".join(f"- {failure['source_page']}: {failure['error']}" for failure in failures)
    raise TrackerError("All source pages failed:\n" + details)


def previous_model_count(root: Path) -> int:
    path = root / "data" / "latest.json"
    if not path.exists():
        return 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return int(data.get("model_count", 0))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise TrackerError(f"Unable to read the previous model count from {path}: {exc}") from exc


def csv_row(snapshot: Dict[str, object], model: Dict[str, object]) -> Dict[str, object]:
    row = {
        "observation_date": snapshot["observation_date"],
        "observed_at_utc": snapshot["observed_at_utc"],
        "index_version": snapshot["index_version"],
    }
    row.update(model)
    return {field: row[field] for field in CSV_FIELDS}


def build_history(
    path: Path, snapshot: Dict[str, object], allow_catalog_shrink: bool = False
) -> Tuple[List[Dict[str, object]], str]:
    existing_rows = []
    rows = []
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames not in (CSV_FIELDS, LEGACY_CSV_FIELDS):
                raise TrackerError(f"Unexpected CSV schema in {path}")
            for row in reader:
                existing_rows.append(dict(row))
                if row["observation_date"] == snapshot["observation_date"]:
                    continue
                if reader.fieldnames == LEGACY_CSV_FIELDS:
                    row["size_class"] = ""
                    row["is_open_weights"] = ""
                rows.append(dict(row))
    if existing_rows and not allow_catalog_shrink:
        latest_date = max(row["observation_date"] for row in existing_rows)
        previous_count = sum(row["observation_date"] == latest_date for row in existing_rows)
        minimum_count = math.floor(previous_count * MIN_CATALOG_RETENTION)
        if snapshot["model_count"] < minimum_count:
            raise TrackerError(
                f"Refusing to shrink the daily catalog from {previous_count} to "
                f"{snapshot['model_count']} models. Use --allow-catalog-shrink after "
                "confirming that this is a legitimate source change."
            )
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


def markdown_text(value: object) -> str:
    return str(value or "—").replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")


def tracked_status(
    snapshot: Dict[str, object],
    history: Sequence[Dict[str, object]],
    tracked: Sequence[Dict[str, str]],
) -> List[Tuple[Dict[str, object], str]]:
    current_by_id = {model["model_id"]: model for model in snapshot["models"]}
    entries = []
    for rows in tracked_history(tracked, history):
        latest_history = rows[-1]
        current = current_by_id.get(latest_history["model_id"])
        model = current or latest_history
        status = "Current" if current else f"Last observed {latest_history['observation_date']}"
        entries.append((model, status))
    return entries


def build_readme(
    path: Path,
    snapshot: Dict[str, object],
    history: Sequence[Dict[str, object]],
    tracked: Sequence[Dict[str, str]],
) -> str:
    text = path.read_text(encoding="utf-8")
    if text.count(README_START) != 1 or text.count(README_END) != 1:
        raise TrackerError("README tracker markers are missing or duplicated")
    if text.count(RANGE_START) != 1 or text.count(RANGE_END) != 1:
        raise TrackerError("README score-range markers are missing or duplicated")
    score_range = largest_score_range(history)
    model = score_range["model"]
    minimum = score_range["minimum"]
    maximum = score_range["maximum"]
    model_name = markdown_text(model["model_name"])
    range_block = (
        f"{RANGE_START}\n"
        f"**Largest recorded score range:** [{model_name}]({model['model_url']}) — "
        f"**{score_range['range']:.2f} points** across {score_range['model_count']} logged model variants. "
        f"Minimum **{float(minimum['progress_index_score']):.2f}** on {minimum['observation_date']}; "
        f"maximum **{float(maximum['progress_index_score']):.2f}** on {maximum['observation_date']}.\n"
        f"{RANGE_END}"
    )
    range_start = text.index(RANGE_START)
    range_end = text.index(RANGE_END) + len(RANGE_END)
    text = text[:range_start] + range_block + text[range_end:]
    entries = tracked_status(snapshot, history, tracked)
    entries.sort(key=lambda entry: (-float(entry[0]["progress_index_score"]), entry[0]["model_slug"]))
    lines = [
        README_START,
        (
            f"Collected **{snapshot['observed_at_utc']}** · "
            f"**{snapshot['model_count']}** scored model variants · "
            f"**{len(entries)}** headline models · Index **{snapshot['index_version']}**"
        ),
        "",
        "#### Tracked headline models",
        "",
        "| Model | Creator | Size | Weights | Released | Score | Status |",
        "| --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for model, status in entries:
        model_name = markdown_text(model["model_name"])
        is_open = model["is_open_weights"]
        weights = "Open weights" if is_open is True else "Proprietary" if is_open is False else "Unknown"
        lines.append(
            f"| [{model_name}]({model['model_url']}) | {markdown_text(model['creator_name'])} | "
            f"{markdown_text(str(model['size_class'] or '').title() or 'Unclassified')} | {weights} | "
            f"{markdown_text(model['release_date'])} | {float(model['progress_index_score']):.2f} | {status} |"
        )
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


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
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


def prune_stale_plots(root: Path, expected_paths: Sequence[str]) -> None:
    expected = set(expected_paths)
    for directory in (root / "plots" / "models", root / "plots" / "creators"):
        if not directory.exists():
            continue
        for path in directory.rglob("*.svg"):
            relative_path = path.relative_to(root).as_posix()
            if relative_path in expected:
                continue
            try:
                path.unlink()
                print(f"Removed stale generated plot: {relative_path}")
            except OSError as exc:
                print(f"Warning: unable to remove stale plot {relative_path}: {exc}", file=sys.stderr)


def write_outputs(
    root: Path, snapshot: Dict[str, object], allow_catalog_shrink: bool = False
) -> Tuple[int, int]:
    tracked = load_tracked_models(root)
    history_path = root / "data" / "progress_index.csv"
    history, history_text = build_history(history_path, snapshot, allow_catalog_shrink)
    latest_text = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    chart_text = build_headline_chart(history, tracked)
    report_outputs = build_catalog_reports(history)
    readme_text = build_readme(root / "README.md", snapshot, history, tracked)
    prune_stale_plots(root, list(report_outputs))
    for model, status in tracked_status(snapshot, history, tracked):
        if status != "Current":
            print(f"Warning: {model['model_name']} has no score in the latest snapshot; using {status}.", file=sys.stderr)
    atomic_write(history_path, history_text)
    atomic_write(root / "data" / "latest.json", latest_text)
    atomic_write(root / "assets" / "progress_index.svg", chart_text)
    atomic_write(root / "README.md", readme_text)
    for relative_path, content in report_outputs.items():
        atomic_write(root / relative_path, content)
    return len(history), len(report_outputs)


def print_summary(
    snapshot: Dict[str, object],
    history_count: Optional[int] = None,
    report_count: Optional[int] = None,
) -> None:
    top = snapshot["models"][0]
    print(
        f"Validated {snapshot['model_count']} scored variants "
        f"from {snapshot['catalog_model_count']} catalog models."
    )
    print(f"Source page: {snapshot['source_page']}")
    print(f"Source manifest: {snapshot['source_manifest']}")
    if snapshot.get("source_failures"):
        print(f"Fallback sources attempted before success: {len(snapshot['source_failures'])}")
    print(
        f"Highest score: {top['model_name']} ({top['creator_name']}) - "
        f"{top['progress_index_score']:.6f}"
    )
    if history_count is not None:
        print(f"Saved {history_count} total history rows for {snapshot['observation_date']} and earlier.")
    if report_count is not None:
        print(f"Validated {report_count} catalog Markdown and SVG files.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect a daily Artificial Analysis Progress Index snapshot")
    parser.add_argument("--source-url", help="Use only this source page instead of the fallback list")
    parser.add_argument(
        "--allow-catalog-shrink",
        action="store_true",
        help="Allow the scored catalog to shrink by more than 25 percent",
    )
    parser.add_argument("--dry-run", action="store_true", help="fetch and validate without writing files")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    try:
        previous_count = previous_model_count(root)
        minimum_count = (
            MIN_SCORED_MODELS
            if args.allow_catalog_shrink
            else max(MIN_SCORED_MODELS, math.floor(previous_count * MIN_CATALOG_RETENTION))
        )
        source_urls = (args.source_url,) if args.source_url else SOURCE_URLS
        snapshot = collect_snapshot(source_urls, minimum_count)
        if args.dry_run:
            print_summary(snapshot)
        else:
            history_count, report_count = write_outputs(root, snapshot, args.allow_catalog_shrink)
            print_summary(snapshot, history_count, report_count)
    except (TrackerError, ReportError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
