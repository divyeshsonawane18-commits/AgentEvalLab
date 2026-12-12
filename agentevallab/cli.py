"""AgentEvalLab command line.

  agenteval run datasets/briefing_golden_v1.jsonl --agent briefagent --out reports/run1
  agenteval run datasets/briefing_golden_v1.jsonl --predictions examples/predictions.jsonl
  agenteval compare reports/run1 reports/run2
  agenteval review reports/run1 --reviewer divyesh
  agenteval apply-labels datasets/briefing_golden_v1.jsonl reports/run1/labels.jsonl --out datasets/briefing_golden_v2.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .core import Case, FieldResult, default_matcher, evaluate, evaluate_predictions, load_cases, \
    load_predictions, save_cases, save_predictions
from .report import compare, to_markdown
from .review import apply_labels, load_labels, review, save_labels

FREE_TEXT = {"key_message", "target_audience", "call_to_action", "project_name"}


def _run(args) -> None:
    cases = load_cases(args.dataset)
    if args.judge:
        from .judge import claude_judge
        match = claude_judge(FREE_TEXT)
    else:
        match = default_matcher(FREE_TEXT)
    if args.predictions:
        name = Path(args.predictions).stem
        report = evaluate_predictions(name, cases, load_predictions(args.predictions), match)
        preds = None
    else:
        from .adapters import BriefAgentAdapter
        report, preds = evaluate(BriefAgentAdapter(), cases, match)
    md = to_markdown(report, title=Path(args.dataset).stem)
    print(md)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "report.md").write_text(md, encoding="utf-8")
        (out / "results.json").write_text(json.dumps(
            {"agent": report.agent, "task_accuracy": report.task_accuracy, "n_cases": report.n_cases,
             "results": [r.__dict__ for r in report.results]}, indent=2), encoding="utf-8")
        if preds:
            save_predictions(preds, out / "predictions.jsonl")
        print(f"\nSaved to {out}/")


def _load_run(path: str):
    from .core import Report
    data = json.loads((Path(path) / "results.json").read_text(encoding="utf-8"))
    return Report(Path(path).name, [FieldResult(**r) for r in data["results"]], data["task_accuracy"], data["n_cases"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agenteval", description="Evaluate AI agents against a golden set")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="Evaluate an agent or saved predictions")
    r.add_argument("dataset")
    r.add_argument("--agent", default="briefagent", choices=["briefagent"])
    r.add_argument("--predictions", help="Score a saved predictions JSONL instead of running the agent")
    r.add_argument("--judge", action="store_true", help="Use Claude as judge for free text fields")
    r.add_argument("--out", help="Folder to save report.md, results.json and predictions.jsonl")

    c = sub.add_parser("compare", help="Compare two saved runs")
    c.add_argument("base")
    c.add_argument("new")

    v = sub.add_parser("review", help="Human review of a saved run's queue")
    v.add_argument("run")
    v.add_argument("--reviewer", required=True)

    a = sub.add_parser("apply-labels", help="Fold reviewer corrections into a new golden set")
    a.add_argument("dataset")
    a.add_argument("labels")
    a.add_argument("--out", required=True)

    args = p.parse_args(argv)
    if args.cmd == "run":
        _run(args)
    elif args.cmd == "compare":
        print(compare(_load_run(args.base), _load_run(args.new)))
    elif args.cmd == "review":
        queue = _load_run(args.run).review_queue()
        labels = review(queue, args.reviewer)
        save_labels(labels, Path(args.run) / "labels.jsonl")
        print(f"Saved {len(labels)} labels.")
    elif args.cmd == "apply-labels":
        cases, changed = apply_labels(load_cases(args.dataset), load_labels(args.labels))
        save_cases(cases, args.out)
        print(f"Updated {changed} golden values. Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
