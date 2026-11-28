#!/usr/bin/env python3
"""Independent segment-time LP oracle for the browser's shortest-path engine.

All cases are synthetic, reproducibly generated before comparison. This checks
implementation within a 1D bounded-slowness class; it is not field validation.
Run from any directory: python tests/verify_engine.py
Requires Python, NumPy, SciPy, and Node.js. The browser itself has no dependency.
"""
from __future__ import annotations

import json
import hashlib
import math
import platform
import subprocess
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "verification"
SEED = 1142026
N_RANDOM = 60
TOL_MS = 2e-7


def serial(value):
    if isinstance(value, dict):
        return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(v) for v in value]
    if isinstance(value, np.generic):
        return value.item()
    return value


def segment_problem(case):
    """Use segment travel durations, never shortest-path distances.

    Splitting at all geological interfaces and queried/observed depths makes
    the integral constraints simple prefix sums. Each variable has independent
    duration bounds determined by the layer's speed interval.
    """
    depths = sorted({0.0, float(case["target"]),
                     *[float(x["depth"]) for x in case["measurements"]],
                     *[float(x["depth"]) for x in case.get("candidates", [])],
                     *[float(x["top"]) for x in case["profile"]],
                     *[float(x["bottom"]) for x in case["profile"]]})
    bounds = []
    for a, b in zip(depths, depths[1:]):
        middle = (a + b) / 2
        layer = next(x for x in case["profile"] if x["top"] <= middle < x["bottom"])
        bounds.append(((b - a) * 1000 / layer["vmax"],
                       (b - a) * 1000 / layer["vmin"]))
    n = len(bounds)

    def prefix(depth):
        q = np.zeros(n)
        q[:depths.index(float(depth))] = 1
        return q

    rows, rhs = [], []
    for m in case["measurements"]:
        p = prefix(m["depth"])
        rows.extend((p, -p))
        rhs.extend((m["time"] + m["error"], -m["time"] + m["error"]))
    A = np.array(rows, dtype=float).reshape((-1, n)) if rows else np.zeros((0, n))
    b = np.array(rhs, dtype=float)
    return bounds, A, b, prefix


def solve_lp(c, bounds, A, b):
    result = linprog(c, A_ub=A if len(A) else None,
                     b_ub=b if len(b) else None,
                     bounds=bounds, method="highs",
                     options={"dual_feasibility_tolerance": 1e-9,
                              "primal_feasibility_tolerance": 1e-9})
    if result.status == 2:
        return None
    if not result.success:
        raise RuntimeError(f"Independent LP failed: {result.message}")
    return float(result.fun)


def oracle(case):
    bounds, A, b, prefix = segment_problem(case)
    t = prefix(case["target"])
    low = solve_lp(t, bounds, A, b)
    if low is None:
        return {"feasible": False}
    high = -solve_lp(-t, bounds, A, b)
    n = len(t)
    zero = np.zeros_like(A)
    base_A = np.vstack((np.hstack((A, zero)), np.hstack((zero, A))))
    base_b = np.r_[b, b]
    # Maximize target_A - target_B subject to both models fitting the same old
    # readings and a common possible new reading. This is a different LP from
    # the engine's distance-graph calculation and single-bridge simplification.
    objective = np.r_[-t, t]
    candidate_results = []
    for candidate in case.get("candidates", []):
        p = prefix(candidate["depth"])
        difference = np.r_[p, -p]
        joint_A = np.vstack((base_A, difference, -difference))
        joint_b = np.r_[base_b, 2 * candidate["error"], 2 * candidate["error"]]
        width = -solve_lp(objective, bounds + bounds, joint_A, joint_b)
        candidate_results.append({"id": candidate["id"], "width": max(0.0, width),
                                  "halfwidth": max(0.0, width) / 2})
    return {"feasible": True, "lower": low, "upper": high,
            "width": high - low, "halfwidth": (high - low) / 2,
            "candidates": candidate_results}


def make_random_cases():
    rng = np.random.default_rng(SEED)
    cases = []
    for j in range(N_RANDOM):
        # Variable interfaces, geological bounds and depth-dependent reference.
        interfaces = [0.0, float(rng.integers(200, 400)),
                      float(rng.integers(650, 850)), 1200.0]
        profile, true_vel = [], []
        for a, b in zip(interfaces, interfaces[1:]):
            vmin = float(rng.integers(1300, 4200))
            vmax = vmin + float(rng.integers(120, 1500))
            profile.append({"top": a, "bottom": b, "vmin": vmin, "vmax": vmax})
            true_vel.append(float(rng.uniform(vmin, vmax)))

        def truth(depth):
            return sum(max(0.0, min(depth, lay["bottom"]) - lay["top"]) * 1000 / vel
                       for lay, vel in zip(profile, true_vel))

        n = int(rng.integers(2, 9))
        ds = sorted(rng.choice(np.arange(80.0, 1121.0, 20.0), size=n, replace=False))
        measurements = []
        for k, d in enumerate(ds):
            error = 0.0 if (j + k) % 11 == 0 else float(rng.choice([0.05, 0.2, 1.0, 3.0]))
            measurements.append({"depth": float(d),
                                 "time": truth(d) + float(rng.uniform(-0.8, 0.8)) * error,
                                 "error": error})
        if j % 7 == 0:
            d = float(ds[0])
            measurements.append({"depth": d, "time": truth(d) + 0.1, "error": 0.3})
        target = float(rng.integers(1, 60) * 20)
        if j % 17 == 0:
            target = 0.0
        elif j % 9 == 0:
            target = 1200.0
        elif j % 13 == 0:
            target = float(ds[0])
        candidates = []
        for k in range(4):
            depth = target if k == 0 and j % 3 == 0 else float(rng.integers(0, 61) * 20)
            error = 0.0 if k == 0 and j % 5 == 0 else float(rng.choice([0.05, 0.3, 0.7, 2, 5]))
            candidates.append({"id": f"c{k}", "depth": depth, "error": error,
                               "cost": float(rng.integers(0, 15))})
        # Predetermined goals, independent of the engine's outcome.
        case = {"profile": profile, "measurements": measurements,
                "target": target, "goal": float(rng.choice([0.1, 0.5, 1.0, 3.0, 10.0, 30.0])),
                "candidates": candidates, "budget": float(rng.integers(0, 16))}
        if j % 4 == 0:
            case["budget"] = None
        cases.append({"name": f"seeded_{j:02d}", "input": case})
    return cases


def known_cases():
    simple = {"profile": [{"top": 0, "bottom": 1000, "vmin": 1800, "vmax": 2200}],
              "measurements": [{"depth": 200, "time": 100, "error": 1},
                               {"depth": 800, "time": 400, "error": 1}],
              "target": 500, "goal": 1, "budget": 100,
              "candidates": [{"id": "at_target", "depth": 500, "error": 0.5, "cost": 100},
                             {"id": "cheap", "depth": 520, "error": 0.1, "cost": 20},
                             {"id": "precise_expensive", "depth": 500, "error": 0.01, "cost": 101},
                             {"id": "free_noisy", "depth": 500, "error": 50, "cost": 0}]}
    deep = json.loads(json.dumps(simple))
    deep["target"] = 1000
    deep["measurements"] = [{"depth": 200, "time": 100, "error": 1}]
    no_readings = json.loads(json.dumps(simple))
    no_readings["measurements"] = []
    exact = {"profile": [{"top": 0, "bottom": 1000, "vmin": 2000, "vmax": 2000}],
             "measurements": [], "target": 675, "goal": 0,
             "candidates": [{"id": "zero", "depth": 0, "error": 0, "cost": 0}]}
    duplicate = json.loads(json.dumps(simple))
    duplicate["measurements"].append({"depth": 200, "time": 100.8, "error": 1})
    noisy_zero = json.loads(json.dumps(simple))
    noisy_zero["measurements"].append({"depth": 0, "time": 0.4, "error": 0.5})
    full_profile = [{"top": 50*k, "bottom": 50*(k+1), "vmin": 1800+50*k,
                     "vmax": 2200+50*k} for k in range(20)]

    def full_truth(depth):
        return sum(max(0, min(depth, row["bottom"])-row["top"]) * 1000 /
                   ((row["vmin"]+row["vmax"])/2) for row in full_profile)

    capacity = {"profile": full_profile,
                "measurements": [{"depth": 10*k, "time": full_truth(10*k), "error": 0.2}
                                 for k in range(1, 101)],
                "target": 605, "goal": 0.3, "budget": 8,
                "candidates": [{"id": f"limit_{k}", "depth": 120+50*k,
                                "error": 0.05 if k % 2 else 0.5, "cost": k+1}
                               for k in range(16)]}
    return [{"name": name, "input": value} for name, value in
            [("single_candidate_cost_accuracy", simple), ("extrapolation", deep),
             ("no_measurements", no_readings), ("known_exact_speed", exact),
             ("duplicate_depth_feasible", duplicate), ("surface_reading_feasible", noisy_zero),
             ("declared_capacity_limits", capacity)]]


def invalid_cases(base):
    def clone():
        return json.loads(json.dumps(base))
    items = []

    def add(name, modify, inconsistent=False):
        c = clone()
        modify(c)
        items.append({"name": name, "input": c, "inconsistent": inconsistent})

    add("negative_velocity", lambda c: c["profile"][0].update(vmin=-1))
    add("zero_velocity", lambda c: c["profile"][0].update(vmin=0))
    add("reversed_velocity_bounds", lambda c: c["profile"][0].update(vmin=3000))
    add("missing_surface_coverage", lambda c: c["profile"][0].update(top=1))
    add("zero_thickness_layer", lambda c: c["profile"][0].update(bottom=0))
    add("layer_gap", lambda c: c.update(profile=[
        {"top": 0, "bottom": 400, "vmin": 1800, "vmax": 2200},
        {"top": 401, "bottom": 1000, "vmin": 1800, "vmax": 2200}]))
    add("layer_overlap", lambda c: c.update(profile=[
        {"top": 0, "bottom": 500, "vmin": 1800, "vmax": 2200},
        {"top": 400, "bottom": 1000, "vmin": 1800, "vmax": 2200}]))
    add("negative_measurement_error", lambda c: c["measurements"][0].update(error=-1))
    add("negative_time", lambda c: c["measurements"][0].update(time=-1))
    add("missing_time", lambda c: c["measurements"][0].pop("time"))
    add("numeric_string_rejected", lambda c: c.update(target="500"))
    add("target_beyond_profile", lambda c: c.update(target=1001))
    add("negative_target", lambda c: c.update(target=-1))
    add("negative_goal", lambda c: c.update(goal=-1))
    add("candidate_outside_profile", lambda c: c["candidates"][0].update(depth=1001))
    add("negative_candidate_cost", lambda c: c["candidates"][0].update(cost=-1))
    add("negative_budget", lambda c: c.update(budget=-1))
    add("duplicate_candidate_id", lambda c: c["candidates"][1].update(id=c["candidates"][0]["id"]))
    add("measurement_cap", lambda c: c.update(measurements=[c["measurements"][0]] * 101))
    add("candidate_cap", lambda c: c.update(candidates=[
        {"id": str(k), "depth": 500, "error": 1, "cost": 1} for k in range(17)]))
    add("infeasible_time", lambda c: c["measurements"][0].update(time=1, error=0), True)
    add("infeasible_duplicate", lambda c: c["measurements"].append(
        {"depth": 200, "time": 150, "error": 0}), True)
    add("infeasible_surface", lambda c: c["measurements"].append(
        {"depth": 0, "time": 1, "error": 0}), True)
    return items


def js_solve(cases):
    program = """const fs=require('fs');const e=require(process.argv[1]);
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
const r=cases.map(c=>{try{return e.solve(c);}catch(x){return {thrown:String(x)}}});
process.stdout.write(JSON.stringify(r));"""
    proc = subprocess.run(["node", "-e", program, str(ROOT / "engine.js")],
                          input=json.dumps(cases), capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def main():
    OUT.mkdir(exist_ok=True)
    cases = make_random_cases() + known_cases()
    invalid = invalid_cases(known_cases()[0]["input"])
    (OUT / "test_inputs.json").write_text(json.dumps(serial({
        "seed": SEED, "scope": "Synthetic implementation checks; not field validation",
        "valid": cases, "invalid": invalid}), indent=2), encoding="utf-8")
    start = time.perf_counter()
    outputs = js_solve([x["input"] for x in cases + invalid])
    errors, records = [], []
    largest_error, current_checks, candidate_checks, ranking_checks, curve_checks = 0.0, 0, 0, 0, 0
    for item, got in zip(cases, outputs):
        case, name = item["input"], item["name"]
        ref = oracle(case)
        record = {"name": name, "oracle": ref, "engine": got}
        records.append(record)
        if not got.get("ok"):
            errors.append({"case": name, "issue": "Valid synthetic input rejected", "result": got})
            continue
        if not ref["feasible"]:
            errors.append({"case": name, "issue": "Independent LP rejected constructed feasible input"})
            continue
        for key in ("lower", "upper", "width", "halfwidth"):
            error = abs(got["current"][key] - ref[key])
            current_checks += 1
            largest_error = max(largest_error, error)
            if error > TOL_MS:
                errors.append({"case": name, "field": key, "error_ms": error})
        by_id = {x["id"]: x for x in got["candidates"]}
        ref_by_id = {x["id"]: x for x in ref["candidates"]}
        for candidate in case["candidates"]:
            answer = by_id.get(candidate["id"])
            if answer is None:
                errors.append({"case": name, "issue": "Missing candidate", "id": candidate["id"]})
                continue
            error = abs(answer["width"] - ref_by_id[candidate["id"]]["width"])
            candidate_checks += 1
            largest_error = max(largest_error, error)
            if error > TOL_MS:
                errors.append({"case": name, "candidate": candidate["id"], "error_ms": error})
            affordable = case.get("budget") is None or candidate["cost"] <= case["budget"]
            if answer["affordable"] != affordable:
                errors.append({"case": name, "candidate": candidate["id"], "issue": "Incorrect budget filter"})
            if answer["pass"] and ref_by_id[candidate["id"]]["halfwidth"] > case["goal"] + TOL_MS:
                errors.append({"case": name, "candidate": candidate["id"], "issue": "False precision pass"})
            if answer["width"] > got["current"]["width"] + TOL_MS:
                errors.append({"case": name, "candidate": candidate["id"], "issue": "Extra observation increased width"})
            if candidate["depth"] == case["target"] and answer["width"] > 2 * candidate["error"] + TOL_MS:
                errors.append({"case": name, "candidate": candidate["id"], "issue": "Direct-target width exceeds 2×error"})
        feasible = [x for x in case["candidates"]
                    if case.get("budget") is None or x["cost"] <= case["budget"]]
        ranking_checks += 1
        if feasible:
            expected_width = min(ref_by_id[x["id"]]["width"] for x in feasible)
            if got["best"] is None or ref_by_id[got["best"]["id"]]["width"] > expected_width + TOL_MS:
                errors.append({"case": name, "issue": "Best affordable candidate is not minimax"})
        elif got["best"] is not None:
            errors.append({"case": name, "issue": "Returned unaffordable best candidate"})
        # Use a margin around the declared threshold: exact boundary semantics
        # are checked separately, without demanding an unsafe float PASS.
        clear_meeting = [x for x in feasible if ref_by_id[x["id"]]["halfwidth"] < case["goal"] - TOL_MS]
        cheapest = got["cheapestMeetingGoal"]
        if clear_meeting:
            min_cost = min(x["cost"] for x in clear_meeting)
            if cheapest is None or cheapest["cost"] > min_cost:
                errors.append({"case": name, "issue": "Missed cheaper clear goal-meeting candidate"})
        if cheapest is not None:
            if cheapest["id"] not in [x["id"] for x in feasible]:
                errors.append({"case": name, "issue": "Cheapest goal-meeting candidate unaffordable"})
            elif ref_by_id[cheapest["id"]]["halfwidth"] > case["goal"] + TOL_MS:
                errors.append({"case": name, "issue": "Cheapest recommendation misses required precision"})
        # Independent prefix-variable LP also checks each displayed envelope
        # at selected curve points, so a correct target cannot hide bad plots.
        curve = got.get("curve", [])
        for point in curve[::max(1, len(curve) // 7)]:
            other = {**case, "target": point["depth"], "candidates": []}
            point_ref = oracle(other)
            for key in ("lower", "upper"):
                curve_checks += 1
                error = abs(point[key] - point_ref[key])
                largest_error = max(largest_error, error)
                if error > TOL_MS:
                    errors.append({"case": name, "issue": "Plot envelope mismatch", "depth": point["depth"], "field": key, "error_ms": error})
    invalid_records = []
    for item, got in zip(invalid, outputs[len(cases):]):
        invalid_records.append({"name": item["name"], "engine": got})
        if got.get("ok") or "thrown" in got:
            errors.append({"case": item["name"], "issue": "Invalid input not cleanly rejected", "result": got})
        if item["inconsistent"] and oracle(item["input"])["feasible"]:
            errors.append({"case": item["name"], "issue": "Oracle did not confirm intended infeasibility"})
    summary = {"passed": not errors, "seed": SEED, "random_scenarios": N_RANDOM,
               "engine_sha256": hashlib.sha256((ROOT / "engine.js").read_bytes()).hexdigest(),
               "structured_scenarios": len(known_cases()), "valid_scenarios": len(cases),
               "invalid_scenarios": len(invalid), "current_scalar_comparisons": current_checks,
               "prospective_two_copy_lp_comparisons": candidate_checks,
               "ranking_checks": ranking_checks, "curve_endpoint_comparisons": curve_checks,
               "comparison_tolerance_ms": TOL_MS, "max_absolute_error_ms": largest_error,
               "duration_seconds": time.perf_counter() - start,
               "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
               "scope": "Implementation agreement in a 1D bounded-slowness model; synthetic tests only; not field validation or interval-arithmetic certification.",
               "errors": errors}
    (OUT / "results.json").write_text(json.dumps(serial({"summary": summary, "valid": records,
                                                        "invalid": invalid_records}), indent=2), encoding="utf-8")
    (OUT / "summary.json").write_text(json.dumps(serial(summary), indent=2), encoding="utf-8")
    print(json.dumps(serial(summary), indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
