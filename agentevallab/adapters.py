"""Adapters connect real agents to the harness.

* BriefAgentAdapter   runs BriefAgent (https://github.com/divyeshsonawane18-commits/BriefAgent)
* RecordedAdapter     replays predictions saved from an earlier run
* FunctionAdapter     wraps any Python function
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from .core import Case, FieldPrediction, Prediction, load_predictions


class BriefAgentAdapter:
    def __init__(self, extractor=None, name: str = "briefagent"):
        try:
            from briefagent import BriefingAgent
        except ImportError as e:  # pragma: no cover
            raise RuntimeError('Install BriefAgent: pip install -e ".[briefagent]"') from e
        self.agent = BriefingAgent(extractor)
        self.name = name

    def predict(self, case: Case) -> Prediction:
        session = self.agent.start(case.input)
        fields = {n: FieldPrediction(v, session.confidence.get(n, 1.0)) for n, v in session.values.items()}
        for name, ex in session.to_confirm.items():
            fields[name] = FieldPrediction(ex.value, ex.confidence)
        return Prediction(case.id, fields, session.form.asset_type)


class RecordedAdapter:
    def __init__(self, path: str | Path, name: str | None = None):
        self.preds = load_predictions(path)
        self.name = name or Path(path).stem

    def predict(self, case: Case) -> Prediction:
        return self.preds.get(case.id, Prediction(case.id, {}))


class FunctionAdapter:
    def __init__(self, fn: Callable[[Case], Prediction], name: str = "function"):
        self.fn, self.name = fn, name

    def predict(self, case: Case) -> Prediction:
        return self.fn(case)
