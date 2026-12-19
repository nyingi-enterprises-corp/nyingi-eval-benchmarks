# nyingi-eval-benchmarks

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)

**`nyingi-eval-benchmarks`** is a lightweight, zero-dependency Python library and CLI for reproducible evaluation of high-assurance AI systems in regulated clinical, public-records, and engineering workflows.

## What Problem Does It Solve?

Raw language and classification model confidence scores are frequently miscalibrated, and fluent generated summaries can introduce ungrounded dosages, unit conversions (`ft-lb` vs. `in-lb`), or missing source citations. `nyingi-eval-benchmarks` provides deterministic, auditable primitives with zero external network calls:

1. **Exact Discrimination & Proper Scoring (`nyingi_eval.metrics`)**: Mann-Whitney / trapezoidal `roc_auc` with exact `0.5` tie concordance, stepwise `pr_auc`, `brier_score`, and cross-platform reproducible `stratified_bootstrap_ci`.
2. **Split-Locked Probability Calibration (`nyingi_eval.calibration`)**: Equal-width `expected_calibration_error` (`ECE` & `MCE`), Bayesian-smoothed `PlattCalibrator`, and cryptographic SHA-256 `verify_disjoint_splits` guards that fail closed on calibration/test ID overlap.
3. **Deterministic Citation & Numeric-Unit Grounding (`nyingi_eval.grounding`)**: `verify_citation_grounding` checks that every `[Doc:Loc]` reference exists and every numeric-unit span (`mg`, `mmol/L`, `in-lb`, `ft-lb`, `%`, `$`) appears in the cited source passages.

## Installation

Requires Python `3.11+` (zero runtime third-party dependencies):

```bash
git clone https://github.com/nyingi-enterprises-corp/nyingi-eval-benchmarks.git
cd nyingi-eval-benchmarks
pip install -e ".[dev]"
```

## Quick Start (CLI & Python API)

### Command-Line Interface

Evaluate discrimination, stratified 95% bootstrap confidence intervals, and split-disjoint Platt calibration on a JSONL benchmark:

```bash
nyingi-eval evaluate --input data/procurement_threshold_synthetic.jsonl
```

Verify citation tags and numeric-unit grounding across synthetic clinical summary candidates:

```bash
nyingi-eval verify-grounding --input data/clinical_claim_grounding_synthetic.jsonl
```

### External Python Interface Reference

| Function / Class | Inputs | Output |
|---|---|---|
| `roc_auc(y_true, y_score)` | `Sequence[int]` (`0`/`1`), `Sequence[float]` | `float` in `[0.0, 1.0]` |
| `pr_auc(y_true, y_score)` | `Sequence[int]` (`0`/`1`), `Sequence[float]` | `float` in `[0.0, 1.0]` |
| `brier_score(y_true, y_prob)` | `Sequence[int]` (`0`/`1`), `Sequence[float]` in `[0, 1]` | `float` in `[0.0, 1.0]` |
| `stratified_bootstrap_ci(y_true, y_score, metric_fn=roc_auc, *, n_resamples=1000, confidence_level=0.95, seed=42)` | Binary labels, scores, metric callable, options | `BootstrapInterval(estimate, lower, upper, confidence_level, n_resamples)` |
| `expected_calibration_error(y_true, y_prob, *, n_bins=10)` | Binary labels, probabilities in `[0, 1]` | `CalibrationSummary(ece, mce, brier, n_samples, n_bins, bins)` |
| `PlattCalibrator(input_is_probability=True, l2_reg=1e-4)` | `.fit(val_scores, val_labels, val_record_ids=...)` & `.predict_proba(scores, eval_record_ids=..., val_record_ids=...)` | `list[float]` calibrated probabilities (raises `DataLeakageError` on split ID overlap) |
| `verify_citation_grounding(candidate_text, source_passages)` | Candidate string with `[Doc:Loc]` tags, `Mapping[str, str]` | `GroundingReport(passed, cited_refs, missing_refs, checked_numeric_tokens, ungrounded_numeric_tokens)` |

## Synthetic Benchmark Datasets Included

The three JSONL datasets below in [`data/`](./data) contain 100% fictional synthetic records (`SYN-...` identifiers; zero real patient, agency, or vendor data):

- [`data/clinical_claim_grounding_synthetic.jsonl`](./data/clinical_claim_grounding_synthetic.jsonl): 6 synthetic clinical note statements testing dosage and unit grounding.
- [`data/public_records_pii_synthetic.jsonl`](./data/public_records_pii_synthetic.jsonl): 60 synthetic validation/test candidate PII spans for calibration testing.
- [`data/procurement_threshold_synthetic.jsonl`](./data/procurement_threshold_synthetic.jsonl): 80 synthetic validation/test compliance risk scores demonstrating `ECE` reduction under split-locked Platt scaling.

## Measured Engine & Model Benchmark Reports

- [`docs/MULTISTEP_VERIFIED_PIPELINE_BENCHMARK.md`](./docs/MULTISTEP_VERIFIED_PIPELINE_BENCHMARK.md) & [`data/multistep_verified_pipeline_benchmark_summary.json`](./data/multistep_verified_pipeline_benchmark_summary.json): Measured multi-step verified tool-pipeline synthesis outcomes on an exact-duplicate-free, in-distribution split for compact open-weight models (3.8B and 14B, matched `n = 200` including 40 negative/invalid traps; zero-shot 31.0%–70.0% verifier pass / 25.5%–49.0% exact normalized arguments rising to 97.5%–98.0% on both metrics post-adaptation across 45 exercised tools from a 48-tool catalog; Apache-2.0 outcomes summary only).
- [`docs/STOCKFISH_REALTIME_CONTROL_BENCHMARK.md`](./docs/STOCKFISH_REALTIME_CONTROL_BENCHMARK.md) & [`data/stockfish_root_tm_benchmark_summary.json`](./data/stockfish_root_tm_benchmark_summary.json): Measured `fastchess` match outcomes evaluating a root time-allocation controller against unmodified GPLv3 Stockfish `master` (`56,000` short-TC games + `123,000` standalone Fishtest STC/LTC resolution games, Apache-2.0 summary only; zero GPLv3 code included).

## Running Tests, Formatting, Linting & Static Security Analysis

```bash
ruff format --check src tests
ruff check src tests
bandit -r src
pytest --cov=nyingi_eval --cov-branch --cov-fail-under=90
```

## Feedback, Bug Reports, Contributions & Security

- **Bug Reports & Feature Requests:** Open a searchable issue on the [GitHub Issue Tracker](https://github.com/nyingi-enterprises-corp/nyingi-eval-benchmarks/issues).
- **Contributing:** See [`CONTRIBUTING.md`](./CONTRIBUTING.md) for pull-request workflow, PEP 8 / Ruff coding standards, DCO sign-off, and automated test requirements.
- **Vulnerability Reporting:** Do **not** file public issues for security vulnerabilities. Submit confidential HTTPS reports via [GitHub Private Vulnerability Reporting](https://github.com/nyingi-enterprises-corp/nyingi-eval-benchmarks/security/advisories/new) or [`SECURITY.md`](./SECURITY.md) (`security@nyingienterprises.com` / [`security.txt`](https://nyingienterprises.com/.well-known/security.txt)).
- **Architecture, Governance & Roadmap:** See [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md), [`GOVERNANCE.md`](./GOVERNANCE.md), [`ROADMAP.md`](./ROADMAP.md), and [`CHANGELOG.md`](./CHANGELOG.md).

## License

Released under the [Apache License 2.0](./LICENSE) (see [`NOTICE`](./NOTICE)). Copyright 2026 Nyingi Enterprises Corp.
