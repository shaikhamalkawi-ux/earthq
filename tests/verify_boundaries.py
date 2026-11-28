#!/usr/bin/env python3
"""Targeted boundary semantics checks; deliberately separate from LP agreement."""
import json
import hashlib
from pathlib import Path

from verify_engine import js_solve, known_cases, oracle

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = known_cases()[0]["input"]
    ref = oracle(base)
    cases = []
    for offset, expected in [(-1e-4, "exceeds"), (0.0, "borderline"), (1e-4, "meets")]:
        case = json.loads(json.dumps(base))
        case["goal"] = ref["halfwidth"] + offset
        cases.append((f"current_threshold_{expected}", case, {"current_status": expected}))
    for offset, expected in [(-1e-4, "exceeds"), (0.0, "borderline"), (1e-4, "meets")]:
        case = json.loads(json.dumps(base))
        case["goal"] = 0.5 + offset
        cases.append((f"candidate_threshold_{expected}", case,
                      {"candidate_id": "at_target", "candidate_status": expected}))
    case = json.loads(json.dumps(base))
    case["budget"] = 100 - 1e-10
    cases.append(("strict_cost_budget", case, {"unaffordable_id": "at_target"}))
    case = json.loads(json.dumps(base))
    case["measurements"] = [{"depth": 200, "time": 100, "error": 0},
                            {"depth": 200, "time": 100 + 1e-10, "error": 0}]
    case["goal"] = 1000
    cases.append(("tiny_contradiction_never_passes", case, {"must_not_pass": True}))
    case = json.loads(json.dumps(base))
    case["measurements"] = [{"depth": 200, "time": 100, "error": 0},
                            {"depth": 200, "time": 100 + 1e-3, "error": 0}]
    cases.append(("strong_contradiction_rejected", case, {"must_reject": True}))
    case = json.loads(json.dumps(base))
    case["profile"][0]["vmin"] = 1e-308
    cases.append(("overflow_rejected_cleanly", case, {"must_reject": True}))
    outputs = js_solve([x[1] for x in cases])
    failures = []
    records = []
    for (name, case, expected), got in zip(cases, outputs):
        record = {"name": name, "input": case, "expected": expected, "engine": got}
        records.append(record)
        if "thrown" in got:
            failures.append({"name": name, "issue": "Unstructured exception", "result": got})
            continue
        if expected.get("must_reject"):
            if got.get("ok"):
                failures.append({"name": name, "issue": "Expected rejection"})
            continue
        if expected.get("must_not_pass"):
            if got.get("ok"):
                if got["current"]["pass"] or any(c["pass"] for c in got["candidates"]) or got["cheapestMeetingGoal"]:
                    failures.append({"name": name, "issue": "Contradictory constraints received a goal pass"})
                if got["meta"].get("feasibilityStatus") != "numerical-boundary":
                    failures.append({"name": name, "issue": "Tiny contradiction not labeled as numerically unresolved"})
            continue
        if not got.get("ok"):
            failures.append({"name": name, "issue": "Ordinary feasible threshold case rejected", "result": got})
            continue
        if "current_status" in expected and got["current"]["status"] != expected["current_status"]:
            failures.append({"name": name, "issue": "Wrong threshold status", "actual": got["current"]["status"]})
        if "candidate_status" in expected:
            candidate = next(c for c in got["candidates"] if c["id"] == expected["candidate_id"])
            if candidate["status"] != expected["candidate_status"]:
                failures.append({"name": name, "issue": "Wrong candidate threshold status", "actual": candidate["status"]})
        if "unaffordable_id" in expected:
            candidate = next(c for c in got["candidates"] if c["id"] == expected["unaffordable_id"])
            if candidate["affordable"]:
                failures.append({"name": name, "issue": "Budget softened with numerical tolerance"})
    report = {"passed": not failures, "cases": len(cases), "failures": failures,
              "engine_sha256": hashlib.sha256((ROOT / "engine.js").read_bytes()).hexdigest(),
              "scope": "Goal threshold, strict cost and numerical infeasibility semantics",
              "records": records}
    (ROOT / "verification" / "boundaries.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "records"}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
