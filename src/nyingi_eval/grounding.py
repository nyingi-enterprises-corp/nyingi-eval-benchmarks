"""Deterministic citation-reference and numeric-unit span grounding checks."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

_CITATION_GROUP_RE = re.compile(r"(?:\[[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+\])+")
_SINGLE_CITE_RE = re.compile(r"\[([A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+)\]")
_SENTENCE_SPLIT_RE = re.compile(r"(?:[.!?]+\s+|\n+)")
_NUM_CORE = r"\d+(?:,\d{3})*(?:\.\d+)?(?:\s*/\s*\d+(?:,\d{3})*(?:\.\d+)?)?"
_SIGN = r"[+-\u2212\u2013]?"
_NUMERIC_TOKEN_RE = re.compile(
    r"(?:(?<![A-Za-z0-9_])" + _SIGN + r"\$\s*" + _NUM_CORE + r")"
    r"|(?:\$\s*" + _SIGN + _NUM_CORE + r")"
    r"|(?:(?<![A-Za-z0-9_./])" + _SIGN + _NUM_CORE + r"\s*(?:%(?![A-Za-z0-9_])|"
    r"(?:mg/dL|mg|mcg|mL/hr|mL|g/dL|mmol/L|bpm|mmHg|in-lb|ft-lb|N-m|kHz|MHz|GHz|kt|km|USD)\b))",
    re.IGNORECASE,
)


def _normalize_token(raw: str) -> str:
    minus_norm = raw.strip().replace("\u2212", "-").replace("\u2013", "-")
    compact = re.sub(r"\s+", "", minus_norm).lower().replace(",", "")
    if compact.startswith("$-"):
        compact = "-$" + compact[2:]
    elif compact.startswith("$+"):
        compact = "$" + compact[2:]
    elif compact.startswith("+"):
        compact = compact[1:]
    return compact


@dataclass(frozen=True)
class GroundingReport:
    """Result of verifying candidate text citations and numeric-unit claims against sources."""

    passed: bool
    cited_refs: tuple[str, ...]
    missing_refs: tuple[str, ...]
    checked_numeric_tokens: tuple[str, ...]
    ungrounded_numeric_tokens: tuple[str, ...]


def verify_citation_grounding(
    candidate_text: str,
    source_passages: Mapping[str, str],
    *,
    require_at_least_one_citation: bool = True,
) -> GroundingReport:
    """Verify every [Doc:Loc] citation exists and each clause's claims match its cited source."""
    if not isinstance(candidate_text, str) or not candidate_text.strip():
        raise ValueError("candidate_text must be a non-empty string.")

    cited_list = list(dict.fromkeys(_SINGLE_CITE_RE.findall(candidate_text)))
    missing_refs = [ref for ref in cited_list if ref not in source_passages]

    checked_tokens: list[str] = []
    ungrounded_tokens: list[str] = []

    cursor = 0
    for grp_match in _CITATION_GROUP_RE.finditer(candidate_text):
        segment_text = candidate_text[cursor : grp_match.start()]
        seg_refs = _SINGLE_CITE_RE.findall(grp_match.group(0))
        seg_corpus = " \n ".join(source_passages[ref] for ref in seg_refs if ref in source_passages)
        seg_allowed = {_normalize_token(m.group(0)) for m in _NUMERIC_TOKEN_RE.finditer(seg_corpus)}
        sub_clauses = _SENTENCE_SPLIT_RE.split(segment_text)
        uncited_prior_clauses = sub_clauses[:-1]
        cited_clause = sub_clauses[-1] if sub_clauses else ""

        for prior in uncited_prior_clauses:
            for tok_match in _NUMERIC_TOKEN_RE.finditer(prior):
                raw_tok = tok_match.group(0).strip()
                checked_tokens.append(raw_tok)
                ungrounded_tokens.append(raw_tok)

        for tok_match in _NUMERIC_TOKEN_RE.finditer(cited_clause):
            raw_tok = tok_match.group(0).strip()
            checked_tokens.append(raw_tok)
            if _normalize_token(raw_tok) not in seg_allowed:
                ungrounded_tokens.append(raw_tok)
        cursor = grp_match.end()

    trailing_text = candidate_text[cursor:]
    for tok_match in _NUMERIC_TOKEN_RE.finditer(trailing_text):
        raw_tok = tok_match.group(0).strip()
        checked_tokens.append(raw_tok)
        ungrounded_tokens.append(raw_tok)

    has_required_cite = bool(cited_list) if require_at_least_one_citation else True
    passed = has_required_cite and not missing_refs and not ungrounded_tokens

    return GroundingReport(
        passed=passed,
        cited_refs=tuple(cited_list),
        missing_refs=tuple(missing_refs),
        checked_numeric_tokens=tuple(checked_tokens),
        ungrounded_numeric_tokens=tuple(ungrounded_tokens),
    )
