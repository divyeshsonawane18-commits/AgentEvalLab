"""Human in the loop review.

The review queue holds every field a person should look at. For each item the
reviewer picks one verdict:

  agent    the agent was right and the golden label was wrong -> fix the label
  golden   the golden label is right and the agent was wrong -> keep, log the error
  value    neither is right -> the reviewer types the correct value

Labels are stored as JSONL so they can be audited, and `apply_labels` folds the
corrections back into the golden set. That closes the loop: every review makes
the next evaluation more trustworthy.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .core import Case, FieldResult


@dataclass
class Label:
    case_id: str
    field: str
    verdict: str            # agent | golden | value
    correct_value: str | None
    reviewer: str
    reviewed_at: str


def review(queue: list[FieldResult], reviewer: str, ask: Callable[[str], str] = input) -> list[Label]:
    labels = []
    for i, r in enumerate(queue, 1):
        prompt = (f"\n[{i}/{len(queue)}] case {r.case_id}, field '{r.field}' ({r.outcome})\n"
                  f"  golden:    {r.expected!r}\n  predicted: {r.predicted!r} (confidence {r.confidence})\n"
                  "  Who is right? [a]gent, [g]olden, or type the correct value, [s]kip: ")
        reply = ask(prompt).strip()
        if reply.lower() in {"s", "skip", ""}:
            continue
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if reply.lower() in {"a", "agent"}:
            labels.append(Label(r.case_id, r.field, "agent", r.predicted, reviewer, now))
        elif reply.lower() in {"g", "golden"}:
            labels.append(Label(r.case_id, r.field, "golden", r.expected, reviewer, now))
        else:
            labels.append(Label(r.case_id, r.field, "value", reply, reviewer, now))
    return labels


def save_labels(labels: list[Label], path: str | Path) -> None:
    with Path(path).open("a", encoding="utf-8") as f:
        for lab in labels:
            f.write(json.dumps(asdict(lab)) + "\n")


def load_labels(path: str | Path) -> list[Label]:
    return [Label(**json.loads(line)) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def apply_labels(cases: list[Case], labels: list[Label]) -> tuple[list[Case], int]:
    """Return cases with golden values corrected by reviewers, and the number changed."""
    by_id = {c.id: c for c in cases}
    changed = 0
    for lab in labels:
        case = by_id.get(lab.case_id)
        if case is None or lab.verdict == "golden":
            continue
        if case.expected.get(lab.field) != lab.correct_value:
            case.expected[lab.field] = lab.correct_value
            changed += 1
    return list(by_id.values()), changed


def agreement(labels_a: list[Label], labels_b: list[Label]) -> float:
    """Share of items two reviewers labelled the same way (a quick quality check on human data)."""
    a = {(l.case_id, l.field): (l.verdict, l.correct_value) for l in labels_a}
    b = {(l.case_id, l.field): (l.verdict, l.correct_value) for l in labels_b}
    shared = a.keys() & b.keys()
    return round(sum(a[k] == b[k] for k in shared) / len(shared), 3) if shared else 0.0
