"""Core evaluation logic: cases, predictions, matching, metrics and routing.

An agent under test is anything with `predict(case) -> Prediction`.
A prediction is a set of field values, each with a confidence score.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Protocol

BANDS = (("high", 0.80, 1.01), ("medium", 0.50, 0.80), ("low", 0.0, 0.50))


@dataclass
class Case:
    id: str
    input: str
    expected: dict[str, str | None]
    task: str | None = None          # e.g. the expected asset type
    tags: list[str] = field(default_factory=list)


@dataclass
class FieldPrediction:
    value: str
    confidence: float = 1.0


@dataclass
class Prediction:
    case_id: str
    fields: dict[str, FieldPrediction]
    task: str | None = None


class Agent(Protocol):
    name: str

    def predict(self, case: Case) -> Prediction: ...


# ---------------------------------------------------------------- loading
def load_cases(path: str | Path) -> list[Case]:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    return [Case(**r) for r in rows]


def save_cases(cases: Iterable[Case], path: str | Path) -> None:
    Path(path).write_text("\n".join(json.dumps(asdict(c)) for c in cases) + "\n", encoding="utf-8")


def load_predictions(path: str | Path) -> dict[str, Prediction]:
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        fields = {k: FieldPrediction(**v) for k, v in r["fields"].items()}
        out[r["case_id"]] = Prediction(r["case_id"], fields, r.get("task"))
    return out


def save_predictions(preds: Iterable[Prediction], path: str | Path) -> None:
    Path(path).write_text("\n".join(json.dumps(asdict(p)) for p in preds) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- matching
def normalise(v: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", v.lower()).strip()


def token_overlap(a: str, b: str) -> float:
    ta, tb = set(normalise(a).split()), set(normalise(b).split())
    return len(ta & tb) / len(ta | tb) if ta | tb else 1.0


Matcher = Callable[[str, str, str], bool]  # (field, expected, predicted) -> match


def default_matcher(fuzzy_fields: set[str] | None = None, threshold: float = 0.6) -> Matcher:
    """Exact match after normalising; token overlap for free text fields."""
    fuzzy_fields = fuzzy_fields or set()

    def match(field_name: str, expected: str, predicted: str) -> bool:
        if field_name in fuzzy_fields:
            return token_overlap(expected, predicted) >= threshold
        return normalise(expected) == normalise(predicted)

    return match


# ---------------------------------------------------------------- scoring
@dataclass
class FieldResult:
    case_id: str
    field: str
    expected: str | None
    predicted: str | None
    confidence: float | None
    outcome: str  # correct | wrong | missed | hallucinated | correct_absent


def score_case(case: Case, pred: Prediction, match: Matcher) -> list[FieldResult]:
    results = []
    for name, expected in case.expected.items():
        p = pred.fields.get(name)
        if expected is None:
            outcome = "hallucinated" if p else "correct_absent"
        elif p is None:
            outcome = "missed"
        else:
            outcome = "correct" if match(name, expected, p.value) else "wrong"
        results.append(FieldResult(case.id, name, expected, p.value if p else None,
                                   p.confidence if p else None, outcome))
    return results


def band(conf: float) -> str:
    for name, lo, hi in BANDS:
        if lo <= conf < hi:
            return name
    return "low"


@dataclass
class Report:
    agent: str
    results: list[FieldResult]
    task_accuracy: float | None
    n_cases: int

    def per_field(self) -> dict[str, dict[str, float]]:
        groups: dict[str, list[FieldResult]] = defaultdict(list)
        for r in self.results:
            groups[r.field].append(r)
        return {f: prf(rs) for f, rs in sorted(groups.items())}

    def overall(self) -> dict[str, float]:
        return prf(self.results)

    def calibration(self) -> dict[str, dict[str, float]]:
        """Accuracy of predictions in each confidence band. A well calibrated
        agent is right far more often in the high band than the low band."""
        groups: dict[str, list[FieldResult]] = defaultdict(list)
        for r in self.results:
            if r.predicted is not None and r.confidence is not None:
                groups[band(r.confidence)].append(r)
        out = {}
        for name, _, _ in BANDS:
            rs = groups.get(name, [])
            correct = sum(r.outcome == "correct" for r in rs)
            out[name] = {"n": len(rs), "accuracy": round(correct / len(rs), 3) if rs else 0.0}
        return out

    def review_queue(self) -> list[FieldResult]:
        """What a human should look at: anything wrong, missed or invented,
        plus correct answers the agent was not confident about."""
        return [r for r in self.results
                if r.outcome in {"wrong", "missed", "hallucinated"}
                or (r.outcome == "correct" and r.confidence is not None and r.confidence < 0.8)]


def prf(rs: list[FieldResult]) -> dict[str, float]:
    tp = sum(r.outcome == "correct" for r in rs)
    fp = sum(r.outcome in {"wrong", "hallucinated"} for r in rs)
    fn = sum(r.outcome in {"wrong", "missed"} for r in rs)
    halluc = sum(r.outcome == "hallucinated" for r in rs)
    absent = sum(r.outcome in {"hallucinated", "correct_absent"} for r in rs)
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
    return {"precision": round(p, 3), "recall": round(rc, 3), "f1": round(f1, 3),
            "hallucination_rate": round(halluc / absent, 3) if absent else 0.0, "n": len(rs)}


def evaluate(agent: Agent, cases: list[Case], match: Matcher | None = None) -> tuple[Report, list[Prediction]]:
    match = match or default_matcher()
    preds = [agent.predict(c) for c in cases]
    return evaluate_predictions(agent.name, cases, {p.case_id: p for p in preds}, match), preds


def evaluate_predictions(agent_name: str, cases: list[Case], preds: dict[str, Prediction],
                         match: Matcher | None = None) -> Report:
    match = match or default_matcher()
    results, task_hits, task_total = [], 0, 0
    for c in cases:
        p = preds.get(c.id, Prediction(c.id, {}))
        results += score_case(c, p, match)
        if c.task is not None:
            task_total += 1
            task_hits += int(p.task == c.task)
    return Report(agent_name, results, round(task_hits / task_total, 3) if task_total else None, len(cases))
