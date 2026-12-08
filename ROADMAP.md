# 12-Month Project Roadmap (2026 - 2027)

## Planned Milestones (What We Intend to Do)

- **v1.0 (December 2026, Current):** Exact binary `roc_auc`, `pr_auc`, `brier_score`, deterministic SHA-256 `stratified_bootstrap_ci`, equal-width `expected_calibration_error`, split-disjoint `PlattCalibrator`, and clause-scoped `[Doc:Loc]` + numeric-unit grounding verification.
- **v1.1 (Q1 2027):** Multi-class temperature scaling, isotonic calibration comparison baseline, and SVG reliability-diagram export.
- **v1.2 (Q2 2027):** Subgroup slice calibration parity reporting (e.g., scan quality or difficulty strata), Sigstore cryptographic release signing, and CycloneDX SBOM generation in release workflows.
- **v1.3 (Q3-Q4 2027):** Optional NumPy vectorized fast-path for `>100,000`-sample evaluation cohorts while preserving the zero-dependency pure-Python reference core.

## Explicit Non-Goals (What We Intend Not to Do)

- Will **not** embed outbound cloud LLM API clients, telemetry beacons, or network data egress.
- Will **not** accept or distribute real patient health information (PHI), personally identifiable information (PII), or controlled unclassified information (CUI) in repository fixtures.
