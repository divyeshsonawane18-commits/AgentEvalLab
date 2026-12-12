"""Render a Report as Markdown, and compare two runs."""

from __future__ import annotations

from .core import Report


def to_markdown(report: Report, title: str | None = None) -> str:
    o = report.overall()
    lines = [f"# {title or 'Evaluation report'}: {report.agent}", "",
             f"Cases: **{report.n_cases}** | Field checks: **{o['n']}**", ""]
    lines += ["| Metric | Value |", "| --- | --- |",
              f"| Precision | {o['precision']:.1%} |", f"| Recall | {o['recall']:.1%} |",
              f"| F1 | {o['f1']:.1%} |", f"| Hallucination rate | {o['hallucination_rate']:.1%} |"]
    if report.task_accuracy is not None:
        lines.append(f"| Task routing accuracy | {report.task_accuracy:.1%} |")

    lines += ["", "## By field", "", "| Field | Precision | Recall | F1 | Checks |", "| --- | --- | --- | --- | --- |"]
    for f, m in sorted(report.per_field().items(), key=lambda kv: kv[1]["f1"]):
        lines.append(f"| {f} | {m['precision']:.0%} | {m['recall']:.0%} | {m['f1']:.0%} | {m['n']} |")

    lines += ["", "## Confidence calibration", "",
              "Accuracy should rise with confidence. If the low band is as accurate as the high band, "
              "the thresholds are routing work to humans for no reason.", "",
              "| Band | Predictions | Accuracy |", "| --- | --- | --- |"]
    for b, m in report.calibration().items():
        lines.append(f"| {b} | {m['n']} | {m['accuracy']:.0%} |")

    queue = report.review_queue()
    lines += ["", f"## Human review queue ({len(queue)} items)", "",
              "| Case | Field | Expected | Predicted | Confidence | Outcome |",
              "| --- | --- | --- | --- | --- | --- |"]
    for r in queue:
        conf = f"{r.confidence:.2f}" if r.confidence is not None else ""
        lines.append(f"| {r.case_id} | {r.field} | {r.expected or ''} | {r.predicted or ''} | {conf} | {r.outcome} |")
    return "\n".join(lines)


def compare(base: Report, new: Report) -> str:
    """Side by side regression check between two agent versions."""
    b, n = base.overall(), new.overall()
    lines = [f"# {base.agent} vs {new.agent}", "", "| Metric | Base | New | Change |", "| --- | --- | --- | --- |"]
    for k in ("precision", "recall", "f1", "hallucination_rate"):
        delta = n[k] - b[k]
        lines.append(f"| {k} | {b[k]:.1%} | {n[k]:.1%} | {delta:+.1%} |")
    bf, nf = base.per_field(), new.per_field()
    regressions = [f for f in nf if f in bf and nf[f]["f1"] < bf[f]["f1"]]
    lines += ["", "Regressed fields: " + (", ".join(regressions) if regressions else "none")]
    return "\n".join(lines)
