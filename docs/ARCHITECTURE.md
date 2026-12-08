# High-Level Architecture, Threat Model & Security Expectations

## Module Overview

`nyingi-eval-benchmarks` is structured into four isolated, pure-Python modules under `src/nyingi_eval/` with **zero runtime third-party dependencies** and **zero network I/O**:

```text
src/nyingi_eval/
  __init__.py      Public typed API surface & SemVer string
  metrics.py       Exact ROC-AUC, PR-AUC, Brier score & SHA-256 stratified bootstrap CI
  calibration.py   Exact-boundary ECE/MCE, split-disjointness SHA-256 guard & PlattCalibrator
  grounding.py     Clause-scoped [Doc:Loc] & numeric-unit span grounding verifier
  cli.py           JSONL command-line runner (evaluate, verify-grounding)
```

## Secure Design Principles & Threat Mitigations (Assurance Case)

1. **Least Privilege & Zero Network Attack Surface:** No module imports `urllib`, `http`, `socket`, or `subprocess`. All computations run strictly in memory on caller-supplied sequences or local UTF-8 JSONL files.
2. **Safe Input Deserialization (`CWE-502` / `CWE-94`):** Input files are parsed exclusively via `json.loads` with strict integer/float/boolean type validation (never `eval`, `exec`, `pickle`, or `yaml.load`).
3. **Fail-Closed Split Integrity (`DataLeakageError`):** When `PlattCalibrator.fit()` receives `val_record_ids`, per-record SHA-256 digests are bound to the fitted model instance and enforced on `predict_proba()`.
4. **Approved Cryptographic Hashing (`CWE-327`):** Dataset split fingerprints (canonical JSON arrays) and deterministic bootstrap index draws use NIST-approved `SHA-256` (`hashlib.sha256`).

## Security Expectations & Explicit Boundaries (What Users Can and Cannot Expect)

- **Deterministic Token Check vs. Semantic Entailment Verifier:** `verify_citation_grounding` deterministically checks `[Doc:Loc]` presence and exact normalized numeric-unit span appearance per cited clause; it is **not** a clinical diagnostic device, semantic entailment prover, or replacement for qualified human review.
- **Local Resource Bounds:** The CLI reads caller-specified local files into memory; callers invoking the library inside multi-tenant services must enforce upstream file-size limits and filesystem path sandboxing.
