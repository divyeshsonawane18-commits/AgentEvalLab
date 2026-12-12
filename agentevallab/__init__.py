"""AgentEvalLab: evaluate AI agents with golden sets, confidence calibration and human review."""

from .core import (Case, FieldPrediction, Prediction, Report, default_matcher, evaluate, evaluate_predictions,
                   load_cases, load_predictions)
from .report import compare, to_markdown
from .review import Label, agreement, apply_labels

__all__ = ["Case", "FieldPrediction", "Prediction", "Report", "default_matcher", "evaluate",
           "evaluate_predictions", "load_cases", "load_predictions", "compare", "to_markdown",
           "Label", "agreement", "apply_labels"]
__version__ = "0.1.0"
