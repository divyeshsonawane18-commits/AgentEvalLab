"""Derive safe issue/retest commands from versioned reports.

Execution is delegated to an authenticated GitHub integration, not an embedded
PAT. Reports contain release-specific checks; issue closure requires a newer
release with the same fingerprint, plus independent fix verification.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def triage(current, previous=None):
    if previous and previous["product"] != current["product"]:
        raise ValueError("Cannot compare different products")
    prior = {c["fingerprint"]: c for c in previous["checks"]} if previous else {}
    proposals = []
    for c in current["checks"]:
        old = prior.get(c["fingerprint"])
        action = None
        if c["status"] == "FAIL":
            action = "REPRODUCE_AND_FILE_OR_UPDATE"
        elif old and old["status"] == "FAIL":
            action = "VERIFY_FIX_BEFORE_CLOSE" if c["status"] == "PASS" and previous["release"] != current["release"] else "KEEP_OPEN"
        if action:
            proposals.append({
                "action": action, "fingerprint": c["fingerprint"],
                "check_id": c["id"], "severity": c["severity"],
                "product": current["product"], "release": current["release"],
                "profile": c["profile"], "expected": c["title"],
                "observed_status": c["status"],
                "evidence": c["evidence"],
                "previous_release": previous["release"] if old else None,
            })
    return proposals


def main(argv=None):
    p = argparse.ArgumentParser(prog="agenteval-triage")
    p.add_argument("current")
    p.add_argument("--previous")
    args = p.parse_args(argv)
    current = json.loads(Path(args.current).read_text())
    previous = json.loads(Path(args.previous).read_text()) if args.previous else None
    print(json.dumps(triage(current, previous), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
