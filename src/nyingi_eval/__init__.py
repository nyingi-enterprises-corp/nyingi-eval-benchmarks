"""nyingi_eval: Reproducible ROC-AUC, probability calibration, and citation grounding."""

from nyingi_eval.calibration import (
    CalibrationBin,
    CalibrationSummary,
    DataLeakageError,
    PlattCalibrator,
    expected_calibration_error,
    verify_disjoint_splits,
)
from nyingi_eval.grounding import GroundingReport, verify_citation_grounding
from nyingi_eval.metrics import (
    BootstrapInterval,
    brier_score,
    pr_auc,
    roc_auc,
    stratified_bootstrap_ci,
)

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "BootstrapInterval",
    "CalibrationBin",
    "CalibrationSummary",
    "DataLeakageError",
    "GroundingReport",
    "PlattCalibrator",
    "brier_score",
    "expected_calibration_error",
    "pr_auc",
    "roc_auc",
    "stratified_bootstrap_ci",
    "verify_citation_grounding",
    "verify_disjoint_splits",
]
