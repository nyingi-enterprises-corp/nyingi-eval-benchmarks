"""Automated unit, edge-case, leakage-guard, and CLI test suite for nyingi_eval."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nyingi_eval import (
    DataLeakageError,
    PlattCalibrator,
    brier_score,
    expected_calibration_error,
    pr_auc,
    roc_auc,
    stratified_bootstrap_ci,
    verify_citation_grounding,
    verify_disjoint_splits,
)
from nyingi_eval.cli import main

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_roc_auc_exact_and_ties() -> None:
    assert roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)
    assert roc_auc([0, 1, 0, 1], [0.5, 0.5, 0.5, 0.5]) == pytest.approx(0.5)
    assert roc_auc([0, 0, 1, 1], [0.9, 0.8, 0.2, 0.1]) == pytest.approx(0.0)
    assert roc_auc([0, 1, 0, 1], [0.2, 0.5, 0.5, 0.9]) == pytest.approx(0.875)


def test_pr_auc_and_brier_score() -> None:
    y_true = [0, 0, 1, 1]
    y_prob = [0.1, 0.4, 0.35, 0.8]
    assert 0.70 <= pr_auc(y_true, y_prob) <= 0.90
    assert brier_score([0, 1], [0.0, 1.0]) == pytest.approx(0.0)
    assert brier_score([0, 1], [1.0, 0.0]) == pytest.approx(1.0)


def test_metric_input_validation_errors() -> None:
    with pytest.raises(ValueError, match="Length mismatch"):
        roc_auc([0, 1], [0.5])
    with pytest.raises(ValueError, match="non-empty"):
        roc_auc([], [])
    with pytest.raises(ValueError, match="integer 0 or 1"):
        roc_auc([0, 2], [0.2, 0.8])
    with pytest.raises(ValueError, match="integer 0 or 1"):
        roc_auc([False, True], [0.2, 0.8])
    with pytest.raises(ValueError, match="finite float"):
        roc_auc([0, 1], [0.2, float("nan")])
    with pytest.raises(ValueError, match="at least one positive"):
        roc_auc([0, 0], [0.1, 0.2])
    with pytest.raises(ValueError, match="at least one positive"):
        pr_auc([0, 0], [0.1, 0.2])
    with pytest.raises(ValueError, match="must lie in"):
        brier_score([0, 1], [-0.1, 0.8])


def test_stratified_bootstrap_ci_reproducible() -> None:
    labels = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
    scores = [0.05, 0.12, 0.22, 0.35, 0.48, 0.44, 0.65, 0.78, 0.88, 0.95]
    ci_a = stratified_bootstrap_ci(labels, scores, n_resamples=200, seed=7)
    ci_b = stratified_bootstrap_ci(labels, scores, n_resamples=200, seed=7)
    assert ci_a == ci_b
    assert ci_a.lower <= ci_a.estimate <= ci_a.upper

    with pytest.raises(ValueError, match="at least 50"):
        stratified_bootstrap_ci(labels, scores, n_resamples=10)
    with pytest.raises(ValueError, match="confidence_level"):
        stratified_bootstrap_ci(labels, scores, confidence_level=0.2)
    with pytest.raises(ValueError, match="both positive and negative"):
        stratified_bootstrap_ci([1, 1, 1], [0.2, 0.5, 0.9])


def test_platt_calibration_reduces_overconfidence_and_blocks_leakage() -> None:
    val_labels = [0 if i < 40 else 1 for i in range(80)]
    val_overconfident = [0.25 if i < 30 else 0.88 for i in range(40)] + [
        0.12 if i < 8 else 0.98 for i in range(40)
    ]
    val_ids = [f"SYN-VAL-{i:03d}" for i in range(80)]

    test_labels = [0 if i < 40 else 1 for i in range(80)]
    test_overconfident = [0.22 if i < 30 else 0.86 for i in range(40)] + [
        0.14 if i < 8 else 0.99 for i in range(40)
    ]
    test_ids = [f"SYN-TEST-{i:03d}" for i in range(80)]

    before = expected_calibration_error(test_labels, test_overconfident, n_bins=10)
    cal = PlattCalibrator(input_is_probability=True)
    cal.fit(val_overconfident, val_labels, val_record_ids=val_ids)
    calibrated = cal.predict_proba(
        test_overconfident,
        eval_record_ids=test_ids,
        val_record_ids=val_ids,
    )
    after = expected_calibration_error(test_labels, calibrated, n_bins=10)
    assert after.ece < before.ece
    exported = cal.to_dict()
    assert exported["calibration_split_sha256"] is not None

    with pytest.raises(ValueError, match="eval_record_ids is required"):
        cal.predict_proba(test_overconfident)

    with pytest.raises(DataLeakageError, match="overlapping record ID"):
        cal.predict_proba(
            test_overconfident,
            eval_record_ids=["SYN-VAL-000", *test_ids[1:]],
        )

    with pytest.raises(DataLeakageError, match="does not match fitted"):
        cal.predict_proba(
            test_overconfident,
            eval_record_ids=test_ids,
            val_record_ids=["TAMPERED-VAL-ID"],
        )

    # Failed refit preserves prior fitted parameters and ID lock intact
    cal_atomic = PlattCalibrator(input_is_probability=True)
    cal_atomic.fit(val_overconfident, val_labels, val_record_ids=val_ids)
    with pytest.raises(ValueError, match="Score at index 0"):
        cal_atomic.fit([float("nan"), 0.5], [0, 1])
    with pytest.raises(DataLeakageError, match="overlapping record ID"):
        cal_atomic.predict_proba(
            test_overconfident,
            eval_record_ids=["SYN-VAL-000", *test_ids[1:]],
        )

    # Refitting without val_record_ids clears prior split digest cleanly
    cal.fit(val_overconfident, val_labels)
    assert cal.calibration_split_sha256_ is None


def test_calibration_validation_and_logit_mode() -> None:
    cal_logits = PlattCalibrator(input_is_probability=False)
    with pytest.raises(RuntimeError, match="must be fitted"):
        cal_logits.predict_proba([0.0, 1.0])
    with pytest.raises(RuntimeError, match="not fitted"):
        cal_logits.to_dict()
    with pytest.raises(ValueError, match="non-negative"):
        PlattCalibrator(l2_reg=-1.0)

    cal_logits.fit([-2.5, -1.2, -0.4, 0.5, 1.4, 2.8], [0, 0, 0, 1, 1, 1])
    probs = cal_logits.predict_proba([-2.0, 0.0, 2.0])
    assert probs[0] < probs[1] < probs[2]

    # Exact floating-point bin boundary check (0.29 with 100 bins belongs in [0.29, 0.30))
    b_check = expected_calibration_error([0, 1], [0.289, 0.29], n_bins=100)
    assert b_check.bins[28].count == 1
    assert b_check.bins[29].count == 1
    assert b_check.ece == pytest.approx(0.4995)

    # Collision-free canonical split fingerprinting ("a\nb" vs ["a", "b"])
    h1, _ = verify_disjoint_splits(["a\nb"], ["x"])
    h2, _ = verify_disjoint_splits(["a", "b"], ["x"])
    assert h1 != h2

    summary = expected_calibration_error([0, 1], [0.0, 1.0], n_bins=5)
    assert summary.ece == pytest.approx(0.0)

    with pytest.raises(ValueError, match="non-empty"):
        verify_disjoint_splits([], ["A"])
    with pytest.raises(ValueError, match="identical length"):
        expected_calibration_error([0, 1], [0.2])
    with pytest.raises(ValueError, match="non-empty"):
        expected_calibration_error([], [])
    with pytest.raises(ValueError, match="at least 2"):
        expected_calibration_error([0, 1], [0.2, 0.8], n_bins=1)
    with pytest.raises(ValueError, match="integer 0 or 1"):
        expected_calibration_error([0, 3], [0.2, 0.8])
    with pytest.raises(ValueError, match="must be in"):
        expected_calibration_error([0, 1], [0.2, 1.4])


def test_verify_citation_grounding() -> None:
    sources = {
        "Chart:P2": (
            "Metoprolol tartrate 25 mg PO BID; BP 118/74 mmHg; "
            "SpO2 98%; serum potassium 4.1 mmol/L; copay $250."
        ),
        "Manual:P4": "Tighten retention bolt to 45 in-lb maximum torque; dose 10 mg.",
    }
    good = verify_citation_grounding(
        "Continue metoprolol 25 mg twice daily, BP 118/74 mmHg, SpO2 98% [Chart:P2].",
        sources,
    )
    assert good.passed is True
    assert good.ungrounded_numeric_tokens == ()

    bad_pct = verify_citation_grounding("SpO2 dropped to 88% [Chart:P2].", sources)
    assert bad_pct.passed is False
    assert "88%" in bad_pct.ungrounded_numeric_tokens

    bad_bp = verify_citation_grounding("Recorded BP 180 / 74 mmHg [Chart:P2].", sources)
    assert bad_bp.passed is False
    assert "180 / 74 mmHg" in bad_bp.ungrounded_numeric_tokens

    bad_unicode_minus = verify_citation_grounding("Net adjustment \u2212$250 [Chart:P2].", sources)
    assert bad_unicode_minus.passed is False

    uncited_first_sentence = verify_citation_grounding(
        "Patient A needs 10 mg. Patient B needs 25 mg [Chart:P2].",
        sources,
    )
    assert uncited_first_sentence.passed is False
    assert "10 mg" in uncited_first_sentence.ungrounded_numeric_tokens

    bad_sign = verify_citation_grounding("Net adjustment -$250 [Chart:P2].", sources)
    assert bad_sign.passed is False
    assert "-$250" in bad_sign.ungrounded_numeric_tokens

    cross_borrow = verify_citation_grounding(
        "Order 10 mg [Chart:P2] and metoprolol 25 mg [Manual:P4].",
        sources,
    )
    assert cross_borrow.passed is False
    assert len(cross_borrow.ungrounded_numeric_tokens) == 2

    trailing_uncited = verify_citation_grounding(
        "Metoprolol 25 mg [Chart:P2], then escalate to 50 mg.",
        sources,
    )
    assert trailing_uncited.passed is False
    assert "50 mg" in trailing_uncited.ungrounded_numeric_tokens

    bad_unit = verify_citation_grounding(
        "Torque fastener to 45 ft-lb [Manual:P4].",
        sources,
    )
    assert bad_unit.passed is False
    assert "45 ft-lb" in bad_unit.ungrounded_numeric_tokens

    missing_ref = verify_citation_grounding("Verified dose 25 mg [Chart:P99].", sources)
    assert missing_ref.passed is False
    assert missing_ref.missing_refs == ("Chart:P99",)

    no_cite = verify_citation_grounding("Uncited summary statement.", sources)
    assert no_cite.passed is False

    with pytest.raises(ValueError, match="non-empty string"):
        verify_citation_grounding("   ", sources)


def test_cli_evaluate_and_grounding_on_synthetic_datasets(
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    calib_file = REPO_ROOT / "data" / "procurement_threshold_synthetic.jsonl"
    rc_eval = main(["evaluate", "--input", str(calib_file), "--resamples", "100"])
    assert rc_eval == 0
    eval_out = json.loads(capsys.readouterr().out)
    assert eval_out["roc_auc"] > 0.85
    assert "calibrated" in eval_out
    assert eval_out["calibrated"]["post_ece"] < eval_out["raw_ece"]
    assert eval_out["calibrated"]["post_brier"] < eval_out["raw_brier"]

    bad_jsonl = tmp_path / "bad_labels.jsonl"
    bad_jsonl.write_text('{"id":"X1","label":0.9,"raw_prob":0.5}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="integer 0 or 1"):
        main(["evaluate", "--input", str(bad_jsonl)])

    grd_file = REPO_ROOT / "data" / "clinical_claim_grounding_synthetic.jsonl"
    rc_grd = main(["verify-grounding", "--input", str(grd_file)])
    assert rc_grd == 0
    grd_out = json.loads(capsys.readouterr().out)
    assert grd_out["total"] == 6
    assert grd_out["passed"] == 3
    assert grd_out["blocked"] == 3
    for rec in grd_out["records"]:
        assert rec["passed"] is rec["expected_pass"]
