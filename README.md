# LLM-Wiki for Clinical Guidelines: An Observational Study

Does compiling a navigable wiki from raw clinical guidelines help an LLM agent answer medical questions more completely?

This repo contains the code, data, and scored runs behind the Medium post
*[LLM-Wiki: How Helpful Is It in Healthcare?](https://medium.com/@zulfiia.ditto)*

---

## What this study does

We take six publicly available clinical guidelines on **hypertension** and **type 2 diabetes**, compile them into a Markdown wiki following the [LLM-Wiki](https://arxiv.org/abs/2605.25480v2) approach, and measure whether an agentic retrieval loop that navigates the wiki covers more reference-answer facts than one that searches the same pages by keyword.

### Design

| | **grep agent** (baseline) | **wiki agent** |
|---|---|---|
| **gpt-4.1-mini** | 96 runs | 96 runs |
| **Qwen3-8B (FP8)** | 96 runs | 96 runs |

- **32 gold questions** drawn from overlapping guideline content, each run **3 times** (384 total runs).
- Each reference answer is split into **2 to 10 claim units** by `gpt-4.1`.
- A **GPT-4o-mini judge** scores every claim 0 to 3. The headline metric is **covered**: the share of claims scoring 2 or 3.
- Both agents share the same retrieval tools (`list_pages`, `grep`, `read_page`) and the same 15-call budget with patience-3 early stopping.

### Results

| Model | grep → wiki | Δ covered | 95 % bootstrap CI |
|---|---|---|---|
| gpt-4.1-mini | 0.54 → 0.78 | **+0.24** | [+0.16, +0.33] |
| Qwen3-8B (FP8) | 0.61 → 0.61 | +0.00 | [−0.05, +0.07] |

The compiled wiki doubled the coverage gap for the proprietary model but made no measurable difference for the open-source model at this scale.

---

## Repository structure

```
.
├── wiki_build.ipynb          # Notebook 1: build the wiki from source guidelines
├── guideline_study.ipynb     # Notebook 2: run the study and analyse results
├── gold_set.yml              # 32 gold questions with reference answers
├── corpus_catalog.csv        # Catalog of the 69 source guideline pages
├── claims.json               # Claim units extracted from reference answers
├── runs.jsonl                # All 384 scored runs (judge verdicts included)
├── error_book.yml            # Error log (failed calls, hallucinations, edge cases)
├── scripts/
│   └── check_snippets.py     # Verifies wiki excerpts appear verbatim in sources (≤ 25 words)
├── corpus/                   # Source guideline pages (Markdown, one file per section)
└── wiki/                     # Compiled wiki (index.md, per-page digests, topic pages)
```

### Key files

| File | What it is |
|---|---|
| `gold_set.yml` | Questions, reference answers, and evidence pointers into the corpus catalog |
| `claims.json` | Each reference answer decomposed into independently checkable claim units |
| `runs.jsonl` | One JSON object per run: model, arm, question id, agent trace, judge scores |
| `error_book.yml` | Structured log of agent failures, judge edge cases, and build-time issues |
| `corpus_catalog.csv` | Maps each of the 69 source pages to its guideline, section, and local path |

---

## Guideline corpus

| Guideline | Year | Pages | Focus |
|---|---|---|---|
| ADA Standards of Care — Section 9 | 2026 | varies | Cardiovascular disease and risk management |
| ADA Standards of Care — Section 10 | 2026 | varies | Chronic kidney disease and risk management |
| ADA Standards of Care — Section 11 | 2026 | varies | Retinopathy, neuropathy, and foot care |
| AHA/ACC Hypertension Guideline | 2025 | varies | Blood pressure thresholds, treatment targets, pharmacotherapy |
| NICE NG136 | current | varies | Hypertension in adults: diagnosis and management |
| NICE NG28 | current | varies | Type 2 diabetes in adults: management |

The corpus has **69 pages** in total. Only sections with overlapping content across guidelines were kept, so every gold question can be answered from at least two sources.

---

## How to reproduce

### Prerequisites

- A Google account (the notebooks run in [Google Colab](https://colab.research.google.com))
- An **OpenAI API key** stored in Colab's Secrets manager under the name `OPENAI_API_KEY`
- For the Qwen runs: a **GPU runtime** in Colab (vLLM serves the model locally)

### Step 1 — Build the wiki

Open `wiki_build.ipynb` in Colab and **Run All**.

This notebook:
1. Copies the 69 source pages into the wiki skeleton
2. Generates per-page digests with `gpt-4.1-mini`
3. Builds the first-pass index
4. Proposes and builds 18 extractive topic pages (verified by `check_snippets.py`)
5. Rebuilds the final index (~43,400 characters)
6. Extracts claim units from each reference answer with `gpt-4.1`

Outputs land in `wiki/` and `claims.json`. Both are included in this repo, so you can skip to Step 2 if you just want to run the study.

### Step 2 — Run the study

Open `guideline_study.ipynb` in Colab and **Run All**.

This notebook:
1. Loads the wiki and claim units
2. Defines the grep and wiki agent arms
3. Runs the GPT-4o-mini judge with control checks
4. Executes all 192 gpt-4.1-mini runs (grep + wiki × 32 questions × 3 repeats)
5. Starts a vLLM server for Qwen3-8B (FP8) and runs all 192 Qwen runs
6. Computes bootstrap confidence intervals and prints the full results table

Both notebooks are **idempotent**: on re-run they load existing outputs instead of regenerating them, so partial runs resume cleanly and completed runs verify without re-calling the APIs.

---

## Provenance

Topic pages use verbatim excerpts from the source guidelines, not free-written summaries. The script `scripts/check_snippets.py` enforces two rules:

1. Every excerpt appears **verbatim** (whitespace-normalised) in its source page.
2. No excerpt exceeds **25 words**.

Each excerpt links back to its source page. Run the check yourself:

```bash
python scripts/check_snippets.py
```

---

## Evaluation details

### Agent loop

Both arms use the same agent loop:
- **Budget**: 15 tool calls maximum
- **Patience**: 3 (the agent stops after 3 consecutive calls that add no new information)
- **Tools**: `list_pages` (returns the wiki index), `grep` (keyword search across all pages), `read_page` (returns a full page)

The **grep agent** sees only the raw corpus pages. The **wiki agent** sees the compiled wiki: digests, topic pages, and the structured index.

### Judge

GPT-4o-mini scores each claim unit on a 0–3 scale:

| Score | Meaning |
|---|---|
| 0 | Not mentioned |
| 1 | Mentioned but inaccurate or incomplete |
| 2 | Covered with minor omission |
| 3 | Fully and accurately covered |

**Covered** = score 2 or 3. We report the share of covered claims rather than the mean score, because the mean is inflated by partial credit on missed claims.

### Picks-winner detection

A regex-based check (`PATTERNS` in cell B.7) flags agent answers that rank one guideline over another. The patterns were validated against control sentences that should and should not match.

---

## Models used

| Role | Model | Provider |
|---|---|---|
| Agent (proprietary) | `gpt-4.1-mini` | OpenAI |
| Agent (open-source) | `Qwen3-8B` (FP8, vLLM) | Alibaba / local |
| Claim extraction | `gpt-4.1` | OpenAI |
| Judge | `gpt-4o-mini` | OpenAI |

---

## Citation

If you use this work, please cite:

```
Ditto, Z. (2026). LLM-Wiki: How Helpful Is It in Healthcare?
An observational study on agentic retrieval for clinical guidelines.
Medium. https://medium.com/@zulfiia.ditto
```

The LLM-Wiki method is from:

```
@article{llm-wiki,
  title   = {LLM-Wiki: Transforming LLM Evaluation from Static to Collaborative and Dynamic},
  author  = {Tencent},
  year    = {2025},
  journal = {arXiv preprint arXiv:2605.25480v2}
}
```

---

## License

The notebooks and scripts in this repository are released under the MIT License.

The clinical guideline content in `corpus/` is reproduced under fair use for research purposes. The original guidelines are copyrighted by their respective publishers (ADA, AHA/ACC, NICE). Please refer to the original sources for clinical use.
