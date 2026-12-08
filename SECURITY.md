# Security Policy & Coordinated Vulnerability Disclosure

Nyingi Enterprises Corp. treats software security and mathematical verification integrity as foundational requirements.

## Supported Versions & Maintenance Policy

| Version | Security Patch Support |
|---|---|
| `1.0.x` | Supported (active security and bug-fix maintenance) |
| `< 1.0.0` | Unsupported |

## Reporting a Vulnerability Confidentially (HTTPS)

Please **do not** report suspected security vulnerabilities through public GitHub issues.

Submit confidential vulnerability reports over TLS 1.3 via **GitHub Private Vulnerability Reporting**:

- **Confidential HTTPS Advisory Form (Preferred):** [`https://github.com/nyingi-enterprises-corp/nyingi-eval-benchmarks/security/advisories/new`](https://github.com/nyingi-enterprises-corp/nyingi-eval-benchmarks/security/advisories/new)
- **Alternate Security Desk Email:** [security@nyingienterprises.com](mailto:security@nyingienterprises.com)
- **RFC 9116 Discovery File:** [`https://nyingienterprises.com/.well-known/security.txt`](https://nyingienterprises.com/.well-known/security.txt)
- **Corporate CVD Policy:** [`https://nyingienterprises.com/trust/#vulnerability-disclosure`](https://nyingienterprises.com/trust/#vulnerability-disclosure)

Include affected version/commit SHA, minimal reproduction steps, and impact assessment.

## Response SLA, Safe Harbor & CVE Policy

- **Initial Acknowledgment:** Within **5 business days** (strictly `<= 14 calendar days`).
- **Triage & Remediation Target:** Critical/High vulnerabilities patched within **30 days** (immediately upon active exploitation); Medium within **60 days**.
- **Good-Faith Safe Harbor:** Nyingi Enterprises Corp. authorizes good-faith security research against this open-source package and commits not to recommend or pursue legal action against researchers acting in good faith who avoid privacy violations, service disruption, or unauthorized third-party data access.
- **Complete CVE / CWE / CPE Transparency:** Every CVE record issued for Nyingi software includes accurate `CWE` weakness classes and `CPE` product identifiers, with timely CVE issuance for all critical or high-impact vulnerabilities requiring user patching or exhibiting active exploitation.
