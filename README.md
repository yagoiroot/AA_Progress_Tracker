# Artificial Analysis Progress Index Tracker

A daily, independently maintained log of [Artificial Analysis Progress Index v1](https://artificialanalysis.ai/evaluations/artificial-analysis-progress-index) scores. Data is collected from the public model-page data catalog, with attribution to [Artificial Analysis](https://artificialanalysis.ai/).

![Daily Progress Index leaders by model size class and open-weights status](assets/progress_index.svg)

The headline plot tracks the highest-scoring proprietary and open-weights model variant in each Artificial Analysis size class. Proprietary series use solid lines and circles; open-weights series use dashed lines and squares. A category with no classified model is marked `none`. Models without size or weights metadata remain in the full dataset but are excluded from this plot.

## Latest snapshot

<!-- TRACKER:START -->
Collected **2026-12-12T02:45:07Z** · **757** scored model variants · Index **v1**

#### Current category leaders

| Size class | Proprietary leader | Score | Open-weights leader | Score |
| --- | --- | ---: | --- | ---: |
| Tiny | No classified model | — | [Nanbeige4.3-3B](https://artificialanalysis.ai/models/nanbeige4-3-3b) | 281.41 |
| Small | [Muse Ember 1.1 (Max)](https://artificialanalysis.ai/models/muse-ember-1-1) | 332.90 | [Qwen4 35B A3B (Xhigh)](https://artificialanalysis.ai/models/qwen4-35b-a3b) | 305.06 |
| Medium | [Claude Haiku 5.5 (Max)](https://artificialanalysis.ai/models/claude-haiku-5-5) | 326.31 | [Ling-3.2-air](https://artificialanalysis.ai/models/ling-3-2-air) | 307.67 |
| Large | [Claude Fable 5.2 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2) | 367.47 | [Kimi K3.1 Pro](https://artificialanalysis.ai/models/kimi-k3-1-pro) | 337.43 |

#### Overall top 20

| Rank | Model | Creator | Released | Score |
| ---: | --- | --- | --- | ---: |
| 1 | [Claude Fable 5.2 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2) | Anthropic | 2026-11-09 | 367.47 |
| 2 | [GPT-6.3 Astra (Max)](https://artificialanalysis.ai/models/gpt-6-3-astra) | OpenAI | 2026-12-11 | 366.47 |
| 3 | [GPT-6.2 Astra (Xhigh)](https://artificialanalysis.ai/models/gpt-6-2-astra-xhigh) | OpenAI | 2026-11-17 | 363.09 |
| 4 | [GPT-6.2 Astra (Max)](https://artificialanalysis.ai/models/gpt-6-2-astra) | OpenAI | 2026-11-17 | 362.77 |
| 5 | [GPT-6.2 Astra (High)](https://artificialanalysis.ai/models/gpt-6-2-astra-high) | OpenAI | 2026-11-17 | 360.99 |
| 6 | [Claude Fable 5.2 (Xhigh, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2-xhigh) | Anthropic | 2026-11-09 | 360.90 |
| 7 | [Gemini 4 Neon (Xhigh)](https://artificialanalysis.ai/models/gemini-4-neon) | Google | 2026-11-18 | 360.39 |
| 8 | [Claude Fable 5.2 (High, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2-high) | Anthropic | 2026-11-09 | 359.76 |
| 9 | [Gemini 4 Neon (High)](https://artificialanalysis.ai/models/gemini-4-neon-high) | Google | 2026-11-18 | 357.97 |
| 10 | [GPT-6.2 Astra (Medium)](https://artificialanalysis.ai/models/gpt-6-2-astra-medium) | OpenAI | 2026-11-17 | 355.47 |
| 11 | [GPT-6.2 Sol (Max)](https://artificialanalysis.ai/models/gpt-6-2-sol) | OpenAI | 2026-11-17 | 355.22 |
| 12 | [Gemini 4 Carbon (High)](https://artificialanalysis.ai/models/gemini-4-carbon) | Google | 2026-10-28 | 354.72 |
| 13 | [Claude Opus 5.5 (Xhigh, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-5-xhigh) | Anthropic | 2026-09-22 | 354.08 |
| 14 | [Claude Opus 5.5 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-opus-5-5) | Anthropic | 2026-09-22 | 354.06 |
| 15 | [Gemini 4 Carbon (Medium)](https://artificialanalysis.ai/models/gemini-4-carbon-medium) | Google | 2026-10-28 | 353.99 |
| 16 | [GPT-6.2 Sol (Xhigh)](https://artificialanalysis.ai/models/gpt-6-2-sol-xhigh) | OpenAI | 2026-11-17 | 353.20 |
| 17 | [GPT-6.2 Sol (High)](https://artificialanalysis.ai/models/gpt-6-2-sol-high) | OpenAI | 2026-11-17 | 352.46 |
| 18 | [GPT-6 Astra (Max)](https://artificialanalysis.ai/models/gpt-6-astra) | OpenAI | 2026-09-03 | 351.78 |
| 19 | [Claude Fable 5.2 (Medium, Default Fallback)](https://artificialanalysis.ai/models/claude-fable-5-2-medium) | Anthropic | 2026-11-09 | 351.38 |
| 20 | [Claude Sonnet 5.5 (Max, Default Fallback)](https://artificialanalysis.ai/models/claude-sonnet-5-5) | Anthropic | 2026-09-28 | 351.08 |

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

## Size classes used by the headline plot

The tracker uses Artificial Analysis's own `sizeClass` and `isOpenWeights` metadata directly. It does not infer classifications from model names or recalculate them from prices. Artificial Analysis's size-class definitions are:

| Size class | Definition |
| --- | --- |
| Tiny | Up to and including 4B parameters |
| Small | Above 4B and up to 40B parameters, or less than $0.15 per 1M tokens when parameter size is unavailable |
| Medium | Above 40B and up to 150B parameters, or $0.15–$1 per 1M tokens when parameter size is unavailable |
| Large | Above 150B parameters, or more than $1 per 1M tokens when parameter size is unavailable |

Price thresholds use a blended 3:1 input/output ratio. Models whose source metadata lacks a recognized size class or open-weights flag are omitted from the category leaders but retained in the complete CSV and JSON data.

## Daily automation

The workflow in [`.github/workflows/update.yml`](.github/workflows/update.yml) runs every day at **14:17 UTC** and can also be run manually with **Run workflow**. It installs Python, collects and validates the scores, updates the CSV, JSON, chart, and summary above, and commits any changes with `github-actions[bot]`.

Scheduled workflows run on the repository's default branch. GitHub can delay scheduled jobs during busy periods and may disable schedules in public repositories after 60 days without repository activity. See [GitHub's schedule documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Publish on GitHub

1. Create an empty GitHub repository. A public repository can use GitHub-hosted Actions without consuming private-repository minutes.
2. From this directory, replace `OWNER/REPOSITORY` with your repository and run:

   ```bash
   git init
   git add .
   git commit -m "Start Progress Index tracker"
   git branch -M main
   git remote add origin https://github.com/OWNER/REPOSITORY.git
   git push -u origin main
   ```

3. In **Settings → Actions → General → Workflow permissions**, select **Read and write permissions** if it is not already selected. The workflow requests only `contents: write`.
4. Open **Actions → Update Progress Index → Run workflow** to verify the first hosted run.

No Artificial Analysis API key or GitHub personal access token is needed. The workflow uses its built-in `GITHUB_TOKEN`.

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

Artificial Analysis does not expose Progress Index v1 in its free API. This collector reads the public Next.js page data for [this model page](https://artificialanalysis.ai/models/nanbeige4-1-3b), locates its public compressed data manifests, and decodes the manifest containing the model catalog. It uses the same AES-GCM key and initialization-vector derivation supplied to the page's own browser client.

A long, fully selected chart URL is not required. If Artificial Analysis changes the page or manifest format, the collector exits with an error before modifying the history. It also rejects empty or implausibly small result sets, duplicate model IDs or slugs, missing model metadata, and non-numeric or non-finite scores.

Progress Index is an Artificial Analysis product; see its [methodology](https://artificialanalysis.ai/methodology/progress-index) for how scores are calculated. Use of the source data remains subject to Artificial Analysis's terms and attribution requirements.
