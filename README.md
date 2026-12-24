# Artificial Analysis Progress Index Tracker

A daily, independently maintained log of [Artificial Analysis Progress Index v1](https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index) scores. Data is collected from the public model-page data catalog, with attribution to [Artificial Analysis](https://artificialanalysis.ai/).

![Selected model Progress Index histories](assets/progress_index.svg)

<!-- SCORE_RANGE:START -->
**Largest recorded score range:** [GPT-6.3 Astra (Max)](https://artificialanalysis.ai/models/gpt-6-3-astra) — **3.65 points** across 788 logged model variants. Minimum **366.47** on 2026-12-12; maximum **370.12** on 2026-12-20.
<!-- SCORE_RANGE:END -->

The headline plot tracks the fixed set of 15 model variants listed by stable Artificial Analysis model ID in [`tracked_models.json`](tracked_models.json). Colors distinguish models; proprietary series use solid lines and circles, while open-weights series use dashed lines and squares. Every daily observation is retained in this chart. If a tracked model temporarily has no current score, its historical series remains and its last observation is labeled.

The **[full model catalog](MODELS.md)** contains individual plots for every scored model variant, plus grouped plots by creator, release family, and size class. Individual and grouped plots include every recorded snapshot. All plots use Matplotlib with automatic vertical scaling and adaptive date ticks that reduce clutter as the archive grows.

## Latest snapshot

<!-- TRACKER:START -->
Collected **2026-12-24T20:00:31Z** · **788** scored model variants · **15** headline models · Index **v1**

#### Tracked headline models

| Model | Creator | Size | Weights | Released | Score | Status |
| --- | --- | --- | --- | --- | ---: | --- |
| [Claude Fable 5.2 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2) | Anthropic | Large | Proprietary | 2026-11-09 | 366.40 | Current |
| [Kimi K3.1 Pro (Max)](https://artificialanalysis.ai/models/kimi-k3-1-pro) | Kimi | Large | Open weights | 2026-10-23 | 336.82 | Current |
| [Muse Ember 1.1 (Max)](https://artificialanalysis.ai/models/muse-ember-1-1) | Meta | Small | Proprietary | 2026-12-08 | 332.23 | Current |
| [Claude Haiku 5.5 (Max)](https://artificialanalysis.ai/models/claude-haiku-5-5) | Anthropic | Medium | Proprietary | 2026-10-07 | 326.50 | Current |
| [DeepSeek V4.1 Flash (Max)](https://artificialanalysis.ai/models/deepseek-v4-1-flash-0910) | DeepSeek | Large | Open weights | 2026-09-10 | 318.08 | Current |
| [Ling-3.2-air](https://artificialanalysis.ai/models/ling-3-2-air) | InclusionAI | Medium | Open weights | 2026-11-23 | 307.42 | Current |
| [Qwen4 35B A3B (Xhigh)](https://artificialanalysis.ai/models/qwen4-35b-a3b) | Alibaba | Small | Open weights | 2026-12-04 | 304.68 | Current |
| [Nanbeige4.3-3B](https://artificialanalysis.ai/models/nanbeige4-3-3b) | Nanbeige | Tiny | Open weights | 2026-12-10 | 280.94 | Current |
| [Gemini 2.5 Pro](https://artificialanalysis.ai/models/gemini-2-5-pro) | Google | Large | Proprietary | 2025-06-05 | 244.96 | Current |
| [o1](https://artificialanalysis.ai/models/o1) | OpenAI | Large | Proprietary | 2024-12-05 | 227.88 | Current |
| [GPT-5 nano (Medium)](https://artificialanalysis.ai/models/gpt-5-nano-medium) | OpenAI | Small | Proprietary | 2025-08-07 | 221.56 | Current |
| [DeepSeek R1 (Jan '25)](https://artificialanalysis.ai/models/deepseek-r1-0120) | DeepSeek | Large | Open weights | 2025-01-20 | 209.03 | Current |
| [Claude 3.5 Sonnet (Oct '24)](https://artificialanalysis.ai/models/claude-35-sonnet) | Anthropic | Large | Proprietary | 2024-10-22 | 170.33 | Current |
| [GPT-4](https://artificialanalysis.ai/models/gpt-4) | OpenAI | Unclassified | Proprietary | 2023-03-14 | 141.88 | Current |
| [Gemma 3 4B Instruct](https://artificialanalysis.ai/models/gemma-3-4b) | Google | Tiny | Open weights | 2025-03-12 | 133.52 | Current |

#### Overall top 20

| Rank | Model | Creator | Released | Score |
| ---: | --- | --- | --- | ---: |
| 1 | [GPT-6.3 Astra (Max)](https://artificialanalysis.ai/models/gpt-6-3-astra) | OpenAI | 2026-12-11 | 368.91 |
| 2 | [Claude Opus 5.6 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-6) | Anthropic | 2026-12-21 | 366.77 |
| 3 | [Claude Fable 5.2 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2) | Anthropic | 2026-11-09 | 366.40 |
| 4 | [GPT-6.3 Astra (Persistent)](https://artificialanalysis.ai/models/gpt-6-3-astra-persistent) | OpenAI | 2026-12-11 | 366.37 |
| 5 | [GPT-6.3 Astra (Xhigh)](https://artificialanalysis.ai/models/gpt-6-3-astra-xhigh) | OpenAI | 2026-12-11 | 365.16 |
| 6 | [Claude Opus 5.6 (Xhigh, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-6-xhigh) | Anthropic | 2026-12-21 | 363.72 |
| 7 | [GPT-6.3 Astra (High)](https://artificialanalysis.ai/models/gpt-6-3-astra-high) | OpenAI | 2026-12-11 | 363.25 |
| 8 | [GPT-6.2 Astra (Max)](https://artificialanalysis.ai/models/gpt-6-2-astra) | OpenAI | 2026-11-17 | 362.52 |
| 9 | [Claude Fable 5.2 (Xhigh, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2-xhigh) | Anthropic | 2026-11-09 | 362.21 |
| 10 | [Claude Opus 5.6 (High, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-6-high) | Anthropic | 2026-12-21 | 361.90 |
| 11 | [GPT-6.2 Astra (Xhigh)](https://artificialanalysis.ai/models/gpt-6-2-astra-xhigh) | OpenAI | 2026-11-17 | 361.82 |
| 12 | [Claude Fable 5.2 (High, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2-high) | Anthropic | 2026-11-09 | 360.57 |
| 13 | [GPT-6.2 Astra (High)](https://artificialanalysis.ai/models/gpt-6-2-astra-high) | OpenAI | 2026-11-17 | 359.92 |
| 14 | [Claude Opus 5.6 (Medium, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-6-medium) | Anthropic | 2026-12-21 | 359.44 |
| 15 | [Claude Opus 5.6 (Low, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-6-low) | Anthropic | 2026-12-21 | 359.14 |
| 16 | [Gemini 4 Neon (Xhigh)](https://artificialanalysis.ai/models/gemini-4-neon) | Google | 2026-11-18 | 358.92 |
| 17 | [Claude Sonnet 5.6 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-sonnet-5-6) | Anthropic | 2026-12-21 | 358.47 |
| 18 | [GPT-6.3 Astra (Medium)](https://artificialanalysis.ai/models/gpt-6-3-astra-medium) | OpenAI | 2026-12-11 | 356.84 |
| 19 | [Gemini 4 Neon (High)](https://artificialanalysis.ai/models/gemini-4-neon-high) | Google | 2026-11-18 | 356.59 |
| 20 | [Claude Sonnet 5.6 (Xhigh, Default Fallback)](https://artificialanalysis.ai/models/claude-sonnet-5-6-xhigh) | Anthropic | 2026-12-21 | 355.86 |

<!-- TRACKER:END -->

The full history is in [`data/progress_index.csv`](data/progress_index.csv). The most recent machine-readable snapshot is in [`data/latest.json`](data/latest.json).

## What is logged

Each daily snapshot contains every model variant in the public catalog with a non-null Progress Index value, including variants that are not selected in the page's default chart. Models without a published score are omitted. The collector records stable model and creator IDs, model slugs and names, release dates, Artificial Analysis size classes, open-weights status, deprecation status, and full-precision scores.

There is one snapshot per UTC date. Rerunning the collector on the same date replaces that date's rows, leaving earlier dates untouched. This prevents duplicate rows when scheduled retries or manual runs occur on the same date. The source page and manifest URL are recorded in `data/latest.json`.

The CSV columns are:

| Column | Meaning |
| --- | --- |
| `observation_date` | UTC date of the snapshot |
| `observed_at_utc` | Exact UTC collection time |
| `index_version` | Progress Index version (`v1`) |
| `model_id`, `model_slug`, `model_name` | Stable ID and display metadata for the model variant |
| `creator_id`, `creator_slug`, `creator_name` | Model creator metadata |
| `release_date` | Release date supplied by Artificial Analysis |
| `size_class` | Artificial Analysis size class: `tiny`, `small`, `medium`, or `large`; blank when unclassified |
| `is_open_weights` | Artificial Analysis open-weights flag; `False` denotes proprietary |
| `progress_index_score` | Full-precision Progress Index v1 score |
| `deprecated` | Whether Artificial Analysis marks the model as deprecated |
| `model_url` | Public model page |

## Size classes and weights metadata

The tracker uses Artificial Analysis's own `sizeClass` and `isOpenWeights` metadata directly. It does not infer classifications from model names or recalculate them from prices. Artificial Analysis's size-class definitions are:

| Size class | Definition |
| --- | --- |
| Tiny | Up to and including 4B parameters |
| Small | Above 4B and up to 40B parameters, or less than $0.15 per 1M tokens when parameter size is unavailable |
| Medium | Above 40B and up to 150B parameters, or $0.15–$1 per 1M tokens when parameter size is unavailable |
| Large | Above 150B parameters, or more than $1 per 1M tokens when parameter size is unavailable |

Price thresholds use a blended 3:1 input/output ratio. Models with missing size metadata are placed in `Unclassified` groups when release families are split by size for the catalog.

## Daily automation

The workflow in [`.github/workflows/update.yml`](.github/workflows/update.yml) runs every day at **14:17 UTC** and can also be run manually with **Run workflow**. It installs Python, collects and validates the scores, updates the CSV, JSON, headline chart, README, and full model catalog, and commits any changes with `github-actions[bot]`.

Scheduled workflows run on the repository's default branch. GitHub can delay scheduled jobs during busy periods and may disable schedules in public repositories after 60 days without repository activity. See [GitHub's schedule documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# Windows (Git Bash):
source .venv/Scripts/activate
# macOS/Linux:
# source .venv/bin/activate
python -m pip install -r requirements.txt
python scrape.py
```

To fetch and validate the current data without changing files:

```bash
python scrape.py --dry-run
```

## Data source and failure behavior

Artificial Analysis does not expose Progress Index v1 in its free API. The collector reads public Next.js page data and decodes the compressed model-catalog manifest using the AES-GCM key and initialization-vector derivation supplied to the browser client. A long, fully selected chart URL is not required.

The collector tries these source pages in order and uses the first complete, valid catalog:

1. [Nanbeige4.1-3B](https://artificialanalysis.ai/models/nanbeige4-1-3b)
2. [GPT-4](https://artificialanalysis.ai/models/gpt-4)
3. [Llama 3.1 Instruct 405B](https://artificialanalysis.ai/models/llama-3-1-instruct-405b)
4. [Gemini 2.5 Pro](https://artificialanalysis.ai/models/gemini-2-5-pro)

The selected source page and manifest are recorded in `data/latest.json`. Any failed sources attempted before a fallback succeeds are recorded under `source_failures` in that file and printed in the workflow log.

Headline and catalog histories resolve models by stable Artificial Analysis model ID. Slug renames therefore preserve one continuous history. If two different IDs reuse a plot slug, the newer plot receives a unique ID suffix. If a tracked model has no score in the latest snapshot but exists in history, the update continues and labels its last observation instead of discarding the whole daily run. Obsolete SVGs left by renamed creator or family groups are pruned after report validation.

The collector rejects empty or implausibly small result sets, duplicate model IDs or slugs, missing model metadata, and non-numeric or non-finite scores. It also refuses a catalog shrink of more than 25% from the latest snapshot. After confirming that a large reduction is a legitimate upstream change, the explicit override is:

```bash
python scrape.py --allow-catalog-shrink
```

Validation and report generation finish before any output files are written. Source failures, incomplete catalogs, or invalid configuration therefore leave the previous history untouched.

Progress Index is an Artificial Analysis product; see its [methodology](https://artificialanalysis.ai/methodology/progress-index) for how scores are calculated. Use of the source data remains subject to Artificial Analysis's terms and attribution requirements.

## License

The tracker’s code and original compilation and visualization assets are available under the [MIT License](LICENSE).

Artificial Analysis scores and metadata are subject to Artificial Analysis’s terms and attribution requirements.

