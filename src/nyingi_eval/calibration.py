"""Expected Calibration Error (ECE), split-disjointness guards, and Platt scaling."""

from __future__ import annotations

import bisect
import hashlib
import json
import math
from collections.abc import Sequence
from dataclasses import dataclass


class DataLeakageError(ValueError):
    """Raised when calibration fit and evaluation splits share record identifiers."""


@dataclass(frozen=True)
class CalibrationBin:
    """Reliability diagram summary for a single probability interval."""

    bin_index: int
    lower: float
    upper: float
    count: int
    mean_confidence: float
    empirical_accuracy: float
    abs_gap: float


@dataclass(frozen=True)
class CalibrationSummary:
    """Aggregate calibration metrics across equal-width probability bins."""

    ece: float
    mce: float
    brier: float
    n_samples: int
    n_bins: int
    bins: tuple[CalibrationBin, ...]


def _canonical_id_set_sha256(items: set[str]) -> str:
    payload = json.dumps(sorted(items), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _single_id_sha256(item: str) -> str:
    return hashlib.sha256(item.encode("utf-8")).hexdigest()


def verify_disjoint_splits(
    calibration_ids: Sequence[str],
    evaluation_ids: Sequence[str],
) -> tuple[str, str]:
    """Verify calibration and evaluation record IDs have zero overlap and return SHA-256 digests."""
    if not calibration_ids or not evaluation_ids:
        raise ValueError("Both calibration_ids and evaluation_ids must be non-empty.")

    cal_set = {str(x) for x in calibration_ids}
    eval_set = {str(x) for x in evaluation_ids}
    overlap = sorted(cal_set.intersection(eval_set))
    if overlap:
        preview = ", ".join(overlap[:5])
        raise DataLeakageError(
            f"Detected {len(overlap)} overlapping record ID(s) across splits: {preview}"
        )

    return _canonical_id_set_sha256(cal_set), _canonical_id_set_sha256(eval_set)


def expected_calibration_error(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    *,
    n_bins: int = 10,
) -> CalibrationSummary:
    """Compute equal-width Expected Calibration Error (ECE) and Maximum Calibration Error (MCE)."""
    if len(y_true) != len(y_prob):
        raise ValueError("y_true and y_prob must have identical length.")
    if len(y_true) == 0:
        raise ValueError("Inputs must be non-empty.")
    if n_bins < 2:
        raise ValueError("n_bins must be at least 2.")

    for idx, (label, prob) in enumerate(zip(y_true, y_prob, strict=True)):
        if not (isinstance(label, int) and not isinstance(label, bool) and label in (0, 1)):
            raise ValueError(f"y_true[{idx}] must be integer 0 or 1, got {label!r}")
        if isinstance(prob, bool) or not math.isfinite(prob) or prob < 0.0 or prob > 1.0:
            raise ValueError(f"y_prob[{idx}] must be in [0.0, 1.0], got {prob!r}")

    boundaries = [k / n_bins for k in range(1, n_bins)]
    bin_probs: list[list[float]] = [[] for _ in range(n_bins)]
    bin_labels: list[list[int]] = [[] for _ in range(n_bins)]

    for label, prob in zip(y_true, y_prob, strict=True):
        if prob == 1.0:
            b_idx = n_bins - 1
        else:
            b_idx = bisect.bisect_right(boundaries, prob)
        bin_probs[b_idx].append(prob)
        bin_labels[b_idx].append(label)

    n_total = len(y_true)
    ece = 0.0
    mce = 0.0
    bins_out: list[CalibrationBin] = []

    for b_idx in range(n_bins):
        lo = b_idx / n_bins
        hi = (b_idx + 1) / n_bins
        cnt = len(bin_probs[b_idx])
        if cnt == 0:
            bins_out.append(
                CalibrationBin(
                    bin_index=b_idx,
                    lower=lo,
                    upper=hi,
                    count=0,
                    mean_confidence=0.0,
                    empirical_accuracy=0.0,
                    abs_gap=0.0,
                )
            )
            continue
        mean_conf = sum(bin_probs[b_idx]) / cnt
        emp_acc = sum(bin_labels[b_idx]) / cnt
        gap = abs(emp_acc - mean_conf)
        ece += (cnt / n_total) * gap
        mce = max(mce, gap)
        bins_out.append(
            CalibrationBin(
                bin_index=b_idx,
                lower=lo,
                upper=hi,
                count=cnt,
                mean_confidence=mean_conf,
                empirical_accuracy=emp_acc,
                abs_gap=gap,
            )
        )

    brier = sum((p - float(y)) ** 2 for y, p in zip(y_true, y_prob, strict=True)) / n_total
    return CalibrationSummary(
        ece=ece,
        mce=mce,
        brier=brier,
        n_samples=n_total,
        n_bins=n_bins,
        bins=tuple(bins_out),
    )


def _clip_prob_to_logit(prob: float, eps: float = 1e-6) -> float:
    clipped = min(1.0 - eps, max(eps, prob))
    return math.log(clipped / (1.0 - clipped))


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        exp_neg = math.exp(-z)
        return 1.0 / (1.0 + exp_neg)
    exp_pos = math.exp(z)
    return exp_pos / (1.0 + exp_pos)


def _bernoulli_nll(z: float, target: float) -> float:
    """Overflow-free cross-entropy: max(z, 0) - z * target + log(1 + exp(-|z|))."""
    return max(z, 0.0) - z * target + math.log1p(math.exp(-abs(z)))


class PlattCalibrator:
    """Validation-locked logistic (Platt) probability calibrator (Lin, Lin & Weng, 2007)."""

    def __init__(self, *, input_is_probability: bool = True, l2_reg: float = 1e-4) -> None:
        if l2_reg < 0.0:
            raise ValueError("l2_reg must be non-negative.")
        self.input_is_probability = input_is_probability
        self.l2_reg = l2_reg
        self.slope_: float | None = None
        self.intercept_: float | None = None
        self.calibration_split_sha256_: str | None = None
        self._fitted_id_hashes: frozenset[str] | None = None

    def _to_features(self, scores: Sequence[float]) -> list[float]:
        out: list[float] = []
        for idx, s in enumerate(scores):
            if isinstance(s, bool) or not math.isfinite(s):
                raise ValueError(f"Score at index {idx} must be finite, got {s!r}")
            if self.input_is_probability:
                if s < 0.0 or s > 1.0:
                    raise ValueError(f"Probability at index {idx} must be in [0, 1], got {s!r}")
                out.append(_clip_prob_to_logit(s))
            else:
                out.append(float(s))
        return out

    def _objective(
        self,
        features: Sequence[float],
        targets: Sequence[float],
        slope: float,
        intercept: float,
    ) -> float:
        reg = 0.5 * self.l2_reg * (slope * slope)
        loss = sum(
            _bernoulli_nll(slope * x + intercept, t) for x, t in zip(features, targets, strict=True)
        )
        return reg + loss

    def fit(
        self,
        val_scores: Sequence[float],
        val_labels: Sequence[int],
        *,
        val_record_ids: Sequence[str] | None = None,
        max_iter: int = 100,
        tol: float = 1e-7,
    ) -> PlattCalibrator:
        """Fit slope and intercept via Armijo-backtracked Newton-Raphson (strictly convex)."""
        if len(val_scores) != len(val_labels) or len(val_scores) == 0:
            raise ValueError("val_scores and val_labels must have equal non-zero length.")
        for idx, y in enumerate(val_labels):
            if not (isinstance(y, int) and not isinstance(y, bool) and y in (0, 1)):
                raise ValueError(f"val_labels[{idx}] must be integer 0 or 1, got {y!r}")

        n_pos = sum(val_labels)
        n_neg = len(val_labels) - n_pos
        if n_pos == 0 or n_neg == 0:
            raise ValueError("PlattCalibrator.fit requires both positive and negative examples.")

        new_split_sha: str | None = None
        new_id_hashes: frozenset[str] | None = None
        if val_record_ids is not None:
            if len(val_record_ids) != len(val_scores):
                raise ValueError("val_record_ids length must match val_scores.")
            id_set = {str(x) for x in val_record_ids}
            new_split_sha = _canonical_id_set_sha256(id_set)
            new_id_hashes = frozenset(_single_id_sha256(x) for x in id_set)

        features = self._to_features(val_scores)
        t_pos = (n_pos + 1.0) / (n_pos + 2.0)
        t_neg = 1.0 / (n_neg + 2.0)
        targets = [t_pos if y == 1 else t_neg for y in val_labels]

        slope = 0.0
        intercept = math.log((n_pos + 1.0) / (n_neg + 1.0))
        cur_obj = self._objective(features, targets, slope, intercept)

        for _ in range(max_iter):
            g_s = self.l2_reg * slope
            g_b = 0.0
            h_ss = self.l2_reg + 1e-12
            h_sb = 0.0
            h_bb = 1e-12

            for x, t in zip(features, targets, strict=True):
                p = _sigmoid(slope * x + intercept)
                diff = p - t
                w = p * (1.0 - p)
                g_s += diff * x
                g_b += diff
                h_ss += w * x * x
                h_sb += w * x
                h_bb += w

            if max(abs(g_s), abs(g_b)) < tol:
                break

            det = h_ss * h_bb - h_sb * h_sb
            if det > 1e-18:
                d_s = -(h_bb * g_s - h_sb * g_b) / det
                d_b = -(-h_sb * g_s + h_ss * g_b) / det
            else:  # pragma: no cover
                d_s, d_b = -g_s, -g_b

            grad_dot_dir = g_s * d_s + g_b * d_b
            if grad_dot_dir >= 0.0:  # pragma: no cover
                d_s, d_b = -g_s, -g_b
                grad_dot_dir = -(g_s * g_s + g_b * g_b)

            step = 1.0
            while step >= 1e-12:
                cand_s = slope + step * d_s
                cand_b = intercept + step * d_b
                cand_obj = self._objective(features, targets, cand_s, cand_b)
                if cand_obj <= cur_obj + 1e-4 * step * grad_dot_dir:
                    slope, intercept, cur_obj = cand_s, cand_b, cand_obj
                    break
                step *= 0.5
            else:  # pragma: no cover
                break

        self.slope_ = slope
        self.intercept_ = intercept
        self.calibration_split_sha256_ = new_split_sha
        self._fitted_id_hashes = new_id_hashes
        return self

    def predict_proba(
        self,
        scores: Sequence[float],
        *,
        eval_record_ids: Sequence[str] | None = None,
        val_record_ids: Sequence[str] | None = None,
    ) -> list[float]:
        """Map raw probabilities or logits to calibrated probabilities in [0, 1]."""
        if self.slope_ is None or self.intercept_ is None:
            raise RuntimeError("PlattCalibrator must be fitted before calling predict_proba.")

        if self._fitted_id_hashes is not None:
            if eval_record_ids is None:
                raise ValueError(
                    "eval_record_ids is required because PlattCalibrator was fitted with "
                    "val_record_ids split-locking enabled."
                )
            if len(eval_record_ids) != len(scores):
                raise ValueError("eval_record_ids length must match scores.")
            if val_record_ids is not None:
                passed_sha = _canonical_id_set_sha256({str(x) for x in val_record_ids})
                if passed_sha != self.calibration_split_sha256_:
                    raise DataLeakageError(
                        "Provided val_record_ids does not match fitted calibration_split_sha256_."
                    )
            leaked = [
                str(eid)
                for eid in eval_record_ids
                if _single_id_sha256(str(eid)) in self._fitted_id_hashes
            ]
            if leaked:
                preview = ", ".join(sorted(set(leaked))[:5])
                raise DataLeakageError(
                    f"Detected {len(set(leaked))} overlapping record ID(s) across splits: {preview}"
                )
        elif val_record_ids is not None and eval_record_ids is not None:
            verify_disjoint_splits(val_record_ids, eval_record_ids)

        features = self._to_features(scores)
        return [_sigmoid(self.slope_ * x + self.intercept_) for x in features]

    def to_dict(self) -> dict[str, object]:
        """Export full-precision fitted calibration parameters for audit logging."""
        if self.slope_ is None or self.intercept_ is None:
            raise RuntimeError("PlattCalibrator is not fitted.")
        return {
            "method": "platt_logistic_bayesian_smoothed",
            "input_is_probability": self.input_is_probability,
            "l2_reg": self.l2_reg,
            "slope": self.slope_,
            "intercept": self.intercept_,
            "calibration_split_sha256": self.calibration_split_sha256_,
        }
