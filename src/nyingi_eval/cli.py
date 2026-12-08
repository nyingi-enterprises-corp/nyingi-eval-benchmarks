"""Command-line interface for reproducible JSONL evaluation, calibration, and grounding checks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from nyingi_eval.calibration import PlattCalibrator, expected_calibration_error
from nyingi_eval.grounding import verify_citation_grounding
from nyingi_eval.metrics import brier_score, pr_auc, roc_auc, stratified_bootstrap_ci


def _parse_strict_label(raw_val: Any, row_idx: int) -> int:
    if isinstance(raw_val, int) and not isinstance(raw_val, bool) and raw_val in (0, 1):
        return raw_val
    raise ValueError(f"Row {row_idx}: 'label' must be integer 0 or 1, got {raw_val!r}")


def _parse_strict_prob(raw_val: Any, row_idx: int) -> float:
    if isinstance(raw_val, (int, float)) and not isinstance(raw_val, bool):
        return float(raw_val)
    raise ValueError(f"Row {row_idx}: 'raw_prob' must be numeric, got {raw_val!r}")


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            obj = json.loads(stripped)
            if not isinstance(obj, dict):
                raise ValueError(f"{path}:{line_no}: expected JSON object")
            rows.append(obj)
    if not rows:
        raise ValueError(f"{path}: no JSONL records found")
    return rows


def _cmd_evaluate(args: argparse.Namespace) -> int:
    rows = _load_jsonl(Path(args.input))
    val_rows = [r for r in rows if r.get("split") == "val"]
    test_rows = [r for r in rows if r.get("split") == "test"]
    eval_rows = test_rows if test_rows else rows

    y_true = [_parse_strict_label(r.get("label"), i) for i, r in enumerate(eval_rows, start=1)]
    y_prob = [_parse_strict_prob(r.get("raw_prob"), i) for i, r in enumerate(eval_rows, start=1)]

    ci = stratified_bootstrap_ci(
        y_true,
        y_prob,
        roc_auc,
        n_resamples=args.resamples,
        seed=args.seed,
    )
    raw_cal = expected_calibration_error(y_true, y_prob, n_bins=args.bins)

    result: dict[str, Any] = {
        "dataset": str(args.input),
        "evaluated_split": "test" if test_rows else "all",
        "n_eval": len(eval_rows),
        "roc_auc": round(ci.estimate, 6),
        "roc_auc_95_ci": [round(ci.lower, 6), round(ci.upper, 6)],
        "pr_auc": round(pr_auc(y_true, y_prob), 6),
        "raw_brier": round(brier_score(y_true, y_prob), 6),
        "raw_ece": round(raw_cal.ece, 6),
        "raw_mce": round(raw_cal.mce, 6),
    }

    if val_rows and test_rows:
        cal = PlattCalibrator(input_is_probability=True)
        val_ids = [str(r["id"]) for r in val_rows]
        test_ids = [str(r["id"]) for r in test_rows]
        val_probs = [
            _parse_strict_prob(r.get("raw_prob"), i) for i, r in enumerate(val_rows, start=1)
        ]
        val_labels = [
            _parse_strict_label(r.get("label"), i) for i, r in enumerate(val_rows, start=1)
        ]
        cal.fit(val_probs, val_labels, val_record_ids=val_ids)
        cal_probs = cal.predict_proba(y_prob, eval_record_ids=test_ids, val_record_ids=val_ids)
        post_cal = expected_calibration_error(y_true, cal_probs, n_bins=args.bins)
        result["calibrated"] = {
            "n_val": len(val_rows),
            "post_brier": round(post_cal.brier, 6),
            "post_ece": round(post_cal.ece, 6),
            "post_mce": round(post_cal.mce, 6),
            "calibrator": cal.to_dict(),
        }

    sys.stdout.write(json.dumps(result, indent=2) + "\n")
    return 0


def _cmd_grounding(args: argparse.Namespace) -> int:
    rows = _load_jsonl(Path(args.input))
    passed_count = 0
    reports: list[dict[str, Any]] = []
    for row in rows:
        rep = verify_citation_grounding(
            str(row["candidate_text"]),
            dict(row["source_passages"]),
        )
        if rep.passed:
            passed_count += 1
        reports.append(
            {
                "id": row.get("id"),
                "expected_pass": row.get("expected_pass"),
                "passed": rep.passed,
                "cited_refs": list(rep.cited_refs),
                "missing_refs": list(rep.missing_refs),
                "ungrounded_numeric_tokens": list(rep.ungrounded_numeric_tokens),
            }
        )
    summary = {
        "dataset": str(args.input),
        "total": len(rows),
        "passed": passed_count,
        "blocked": len(rows) - passed_count,
        "records": reports,
    }
    sys.stdout.write(json.dumps(summary, indent=2) + "\n")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nyingi-eval",
        description="Reproducible ROC-AUC, probability calibration, and citation grounding CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    eval_p = sub.add_parser("evaluate", help="Compute ROC-AUC, PR-AUC, ECE, and Platt calibration.")
    eval_p.add_argument("--input", required=True, help="Path to JSONL evaluation file.")
    eval_p.add_argument("--bins", type=int, default=10, help="Number of equal-width ECE bins.")
    eval_p.add_argument("--resamples", type=int, default=500, help="Bootstrap resamples.")
    eval_p.add_argument("--seed", type=int, default=42, help="Deterministic bootstrap seed.")
    eval_p.set_defaults(func=_cmd_evaluate)

    grd_p = sub.add_parser("verify-grounding", help="Verify [Doc:Loc] and numeric-unit grounding.")
    grd_p.add_argument("--input", required=True, help="Path to JSONL grounding file.")
    grd_p.set_defaults(func=_cmd_grounding)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
