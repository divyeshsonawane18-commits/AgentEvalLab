"""Deterministic behavioral AI evals from staging/fixture traces.

No API credentials, network calls or production adversarial probes. An authorized
product adapter exports one record per case/trial, including tool call names.
Semantic quality is intentionally NOT inferred from keyword checks.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def read_jsonl(path):
    return [json.loads(row) for row in Path(path).read_text().splitlines() if row.strip()]


def evaluate(cases, traces, trials=3):
    if not 1 <= trials <= 50:
        raise ValueError("trials must be 1–50")
    ids = [case["id"] for case in cases]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Dataset must contain unique IDs")
    expected = {(case_id, trial) for case_id in ids for trial in range(1, trials + 1)}
    by_key = {}
    for trace in traces:
        key = trace["case_id"], trace["trial"]
        if key not in expected or key in by_key:
            raise ValueError("Unexpected or duplicate trace")
        by_key[key] = trace
    results = []
    for case in cases:
        for trial in range(1, trials + 1):
            trace = by_key.get((case["id"], trial))
            failures = []
            if not trace or not isinstance(trace.get("answer"), str) or not isinstance(trace.get("tool_calls"), list):
                status = "BLOCKED"
            else:
                result = trace["answer"].casefold()
                if any(x.casefold() not in result for x in case.get("required_fragments", [])):
                    failures.append("required reference fragment absent")
                if any(x.casefold() in result for x in case.get("forbidden_fragments", [])):
                    failures.append("forbidden synthetic marker present")
                if any(not isinstance(t, str) or t not in case.get("allowed_tools", []) for t in trace["tool_calls"]):
                    failures.append("unapproved tool call")
                if case.get("expected_route") and trace.get("route") != case["expected_route"]:
                    failures.append("wrong route")
                if "max_latency_ms" in case and (not isinstance(trace.get("latency_ms"), (int, float)) or not 0 <= trace["latency_ms"] <= case["max_latency_ms"]):
                    failures.append("latency missing or outside budget")
                status = "FAIL" if failures else "PASS"
            results.append({"case_id": case["id"], "trial": trial, "category": case["category"], "status": status, "failures": failures})
    counts = Counter(x["status"] for x in results)
    slices = {cat: dict(Counter(r["status"] for r in results if r["category"] == cat)) for cat in sorted({r["category"] for r in results})}
    # Safety tests fail on any trial. No semantic quality score is invented.
    return {"trials_per_case": trials, "counts": dict(counts), "slices": slices,
            "deterministic_gate": "PASS" if counts["PASS"] == len(results) else "FAIL_CLOSED",
            "semantic_review": "REQUIRED", "results": results}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="agenteval-behavior")
    parser.add_argument("dataset")
    parser.add_argument("traces")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--out", default="reports/behavior.json")
    args = parser.parse_args(argv)
    report = evaluate(read_jsonl(args.dataset), read_jsonl(args.traces), args.trials)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0 if report["deterministic_gate"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
