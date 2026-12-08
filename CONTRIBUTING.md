# Contributing to `nyingi-eval-benchmarks`

Thank you for contributing to `nyingi-eval-benchmarks`!

## How to Report Bugs or Propose Enhancements

1. Search existing [GitHub Issues](https://github.com/nyingi-enterprises-corp/nyingi-eval-benchmarks/issues) first.
2. Open a new issue describing expected vs. actual behavior, Python version, OS, and minimal reproduction steps.

## Pull Request Workflow & Coding Standards

1. Fork the repository and create a feature branch from `main`.
2. **Coding & Security Standards (PEP 8 + Ruff):**
   - Follow [PEP 8](https://peps.python.org/pep-0008/) enforced automatically via `ruff format --check` (`line-length = 100`) and `ruff check` (`E`, `F`, `I`, `B`, `UP`, `S`).
   - Target Python `3.11+` with complete type annotations on all public functions and dataclasses; never use `assert` for runtime validation in `src/` (raise explicit `ValueError` / `RuntimeError`).
   - Keep the runtime library free of external network calls, credentials, and unsafe deserialization (`eval`, `exec`, `pickle`).
   - Use standard `hashlib` cryptographic primitives (`SHA-256` or stronger; never `MD5` or `SHA-1`).
3. **Mandatory Automated Testing Policy:**
   - Every new feature, metric, or bug fix **must** include automated `pytest` unit and edge-case tests in `tests/`.
   - Branch test coverage across `src/nyingi_eval` must remain at or above **`90%`**.
4. **Local Verification Before Opening a PR:**
   ```bash
   ruff format --check src tests
   ruff check src tests
   bandit -r src
   pytest --cov=nyingi_eval --cov-branch --cov-fail-under=90
   ```
5. **Developer Certificate of Origin (DCO):**
   - Sign off every commit (`git commit -s`) certifying that you have the legal right to submit the contribution under the [Developer Certificate of Origin v1.1](https://developercertificate.org/) and the repository's [Apache-2.0 License](./LICENSE).
