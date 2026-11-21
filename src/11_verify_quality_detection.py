"""Compare the independent injection manifest to the gatekeeper's issue log.

A detected issue is matched using (dataset, 1-based row_number, rule_id).
This measures *known-injection detection*, not production accuracy or the
false-positive rate of arbitrary real-world data.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def verify(manifest: Path, issue_log: Path, output: Path | None = None) -> dict:
    expected = pd.read_csv(manifest, dtype={"dataset": str, "row_number": int, "rule_id": str})
    issues = pd.read_csv(issue_log, dtype={"dataset": str, "row_number": int, "rule_id": str})
    fields = ["dataset", "row_number", "rule_id"]
    known = set(expected[fields].itertuples(index=False, name=None))
    observed = set(issues[fields].itertuples(index=False, name=None))
    missed = sorted(known - observed)
    outcome = {
        "injected_issues": len(known),
        "detected_injected_issues": len(known & observed),
        "injection_detection_rate_pct": round(100 * len(known & observed) / len(known), 1) if known else None,
        "missed": [{"dataset": d, "row_number": n, "rule_id": r} for d, n, r in missed],
        "note": "Additional detected issues may be valid cascading violations, not necessarily false positives."
    }
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(outcome, indent=2) + "\n")
    print(json.dumps(outcome, indent=2))
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/quality_demo/expected_issues.csv")
    parser.add_argument("--issues", type=Path, default=ROOT / "data/quality_demo/results/quality_issues.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "data/quality_demo/results/injection_detection_summary.json")
    args = parser.parse_args()
    result = verify(args.manifest, args.issues, args.output)
    raise SystemExit(0 if not result["missed"] else 1)


if __name__ == "__main__":
    main()
