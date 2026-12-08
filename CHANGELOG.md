# Changelog

All notable human-readable changes and security fixes for `nyingi-eval-benchmarks` are documented in this file. This project adheres to [Semantic Versioning (SemVer 2.0.0)](https://semver.org/).

## [1.0.0] - 2026-12-07

### Added
- Exact Mann-Whitney / trapezoidal `roc_auc` (with `0.5` tie handling), stepwise `pr_auc`, `brier_score`, and deterministic counter-mode SHA-256 `stratified_bootstrap_ci`.
- Equal-width `expected_calibration_error` (`ECE` & `MCE`), Bayesian-smoothed `PlattCalibrator` (Lin, Lin & Weng 2007), and non-bypassable SHA-256 `verify_disjoint_splits` data-leakage guard.
- Clause-scoped `verify_citation_grounding` verifier checking `[Doc:Loc]` references and signed/ratio/percentage numeric-unit claims against cited source passages.
- `nyingi-eval` CLI (`evaluate` and `verify-grounding` subcommands) plus three 100% synthetic JSONL benchmark fixtures.
- GitHub Actions CI enforcing `ruff format --check`, `ruff check`, `bandit` static security scanning, and `pytest` `>=90%` branch coverage across Python 3.11, 3.12, and 3.13, plus Dependabot monitoring.

### Security & Fixed Vulnerabilities
- **Fixed CVEs:** None (`0` publicly known vulnerabilities or CVEs exist in `nyingi-eval-benchmarks` to date).
