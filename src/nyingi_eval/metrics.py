"""Exact discrimination, proper scoring rules, and deterministic stratified bootstrap CIs."""

from __future__ import annotations

import hashlib
import math
import struct
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class BootstrapInterval:
    """Point estimate and non-parametric percentile confidence interval."""

    estimate: float
    lower: float
    upper: float
    confidence_level: float
    n_resamples: int


def _is_strict_binary(val: object) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val in (0, 1)


def _validate_binary_inputs(y_true: Sequence[int], y_score: Sequence[float]) -> None:
    if len(y_true) != len(y_score):
        msg = f"Length mismatch: len(y_true)={len(y_true)} != len(y_score)={len(y_score)}"
        raise ValueError(msg)
    if len(y_true) == 0:
        raise ValueError("Inputs must be non-empty.")
    for idx, label in enumerate(y_true):
        if not _is_strict_binary(label):
            raise ValueError(f"y_true[{idx}] must be integer 0 or 1, got {label!r}")
    for idx, score in enumerate(y_score):
        if isinstance(score, bool) or not math.isfinite(score):
            raise ValueError(f"y_score[{idx}] must be finite float, got {score!r}")


def roc_auc(y_true: Sequence[int], y_score: Sequence[float]) -> float:
    """Compute exact Mann-Whitney U / trapezoidal ROC-AUC with 0.5 tie concordance."""
    _validate_binary_inputs(y_true, y_score)
    n_pos = sum(y_true)
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("roc_auc requires at least one positive (1) and one negative (0) sample.")

    paired = sorted(zip(y_score, y_true, strict=True), key=lambda item: item[0])
    rank_sum_pos = 0.0
    n_total = len(paired)
    i = 0
    while i < n_total:
        j = i + 1
        while j < n_total and paired[j][0] == paired[i][0]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        pos_in_tie = sum(paired[k][1] for k in range(i, j))
        rank_sum_pos += pos_in_tie * avg_rank
        i = j

    u_stat = rank_sum_pos - (n_pos * (n_pos + 1)) / 2.0
    return u_stat / (n_pos * n_neg)


def pr_auc(y_true: Sequence[int], y_score: Sequence[float]) -> float:
    """Compute average precision (area under the precision-recall step curve)."""
    _validate_binary_inputs(y_true, y_score)
    n_pos = sum(y_true)
    if n_pos == 0:
        raise ValueError("pr_auc requires at least one positive (1) sample.")

    paired = sorted(zip(y_score, y_true, strict=True), key=lambda item: item[0], reverse=True)
    tp = 0.0
    fp = 0.0
    prev_recall = 0.0
    area = 0.0
    i = 0
    n_total = len(paired)
    while i < n_total:
        j = i + 1
        while j < n_total and paired[j][0] == paired[i][0]:
            j += 1
        pos_group = sum(paired[k][1] for k in range(i, j))
        neg_group = (j - i) - pos_group
        tp += pos_group
        fp += neg_group
        recall = tp / n_pos
        precision = tp / (tp + fp)
        area += (recall - prev_recall) * precision
        prev_recall = recall
        i = j

    return area


def brier_score(y_true: Sequence[int], y_prob: Sequence[float]) -> float:
    """Compute mean squared probability error (Brier score) on [0, 1] probabilities."""
    _validate_binary_inputs(y_true, y_prob)
    for idx, prob in enumerate(y_prob):
        if prob < 0.0 or prob > 1.0:
            raise ValueError(f"y_prob[{idx}] must lie in [0.0, 1.0], got {prob!r}")
    total = sum((prob - float(label)) ** 2 for label, prob in zip(y_true, y_prob, strict=True))
    return total / len(y_true)


def _deterministic_index(seed: int, resample_idx: int, draw_idx: int, modulus: int) -> int:
    """Counter-mode SHA-256 index sampler for bit-exact cross-platform reproducibility."""
    payload = struct.pack(">QQQ", seed & 0xFFFFFFFFFFFFFFFF, resample_idx, draw_idx)
    digest = hashlib.sha256(payload).digest()
    val = int.from_bytes(digest[:8], "big")
    return val % modulus


def stratified_bootstrap_ci(
    y_true: Sequence[int],
    y_score: Sequence[float],
    metric_fn: Callable[[Sequence[int], Sequence[float]], float] = roc_auc,
    *,
    n_resamples: int = 1000,
    confidence_level: float = 0.95,
    seed: int = 42,
) -> BootstrapInterval:
    """Compute stratified bootstrap percentile confidence intervals preserving class balance."""
    _validate_binary_inputs(y_true, y_score)
    if n_resamples < 50:
        raise ValueError("n_resamples must be at least 50.")
    if not (0.50 <= confidence_level < 1.0):
        raise ValueError("confidence_level must be in [0.50, 1.0).")

    pos_indices = [idx for idx, label in enumerate(y_true) if label == 1]
    neg_indices = [idx for idx, label in enumerate(y_true) if label == 0]
    if not pos_indices or not neg_indices:
        raise ValueError("stratified_bootstrap_ci requires both positive and negative examples.")

    point_est = metric_fn(y_true, y_score)
    n_pos = len(pos_indices)
    n_neg = len(neg_indices)
    estimates: list[float] = []

    for r_idx in range(n_resamples):
        sampled_labels: list[int] = []
        sampled_scores: list[float] = []
        for d_idx in range(n_pos):
            pick = pos_indices[_deterministic_index(seed, r_idx, d_idx, n_pos)]
            sampled_labels.append(1)
            sampled_scores.append(y_score[pick])
        for d_idx in range(n_neg):
            pick = neg_indices[_deterministic_index(seed, r_idx, n_pos + d_idx, n_neg)]
            sampled_labels.append(0)
            sampled_scores.append(y_score[pick])
        estimates.append(metric_fn(sampled_labels, sampled_scores))

    estimates.sort()
    alpha = (1.0 - confidence_level) / 2.0
    low_pos = alpha * (n_resamples - 1)
    high_pos = (1.0 - alpha) * (n_resamples - 1)

    def _interp(pos: float) -> float:
        lo = int(math.floor(pos))
        hi = int(math.ceil(pos))
        if lo == hi:
            return estimates[lo]
        frac = pos - lo
        return estimates[lo] * (1.0 - frac) + estimates[hi] * frac

    return BootstrapInterval(
        estimate=point_est,
        lower=_interp(low_pos),
        upper=_interp(high_pos),
        confidence_level=confidence_level,
        n_resamples=n_resamples,
    )
