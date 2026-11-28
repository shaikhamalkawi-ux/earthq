# Independent implementation verification

These checks compare the browser's shortest-path engine against an independently
formulated linear program. They test the specified **one-dimensional vertical
bounded-slowness model**, using synthetic data. They do not validate geological
assumptions against field data or establish mathematical novelty.

## What was compared

The LP uses **travel durations for depth segments** as its variables. Depths are
split at every geological interface, observation, target, and candidate. The
duration of each segment is bounded by its thickness divided by its speed
bounds. An observed travel time is a prefix sum of those positive durations.
This formulation does not use the engine's shortest-path implementation.

For each proposed additional measurement, the LP uses **two independent copies**
of the segment variables. Both copies must fit the old readings. Their predicted
times at the proposed new measurement may differ by at most twice that
measurement's error bound. The LP maximizes their target-time difference.
This verifies the engine's single-candidate shortcut against the full joint
optimization, including differing device errors.

## Recorded result

- **67 feasible scenarios:** 60 seeded cases and 7 structured cases.
- **23 invalid or inconsistent inputs** correctly rejected.
- **268** current-bound, width, and half-width comparisons.
- **277** prospective diameters compared with the full two-copy LP.
- **67** cost, affordability, and recommendation checks.
- **960** endpoints from displayed curve envelopes checked by LP.
- **10 further boundary checks** for goal equality, near-threshold decisions,
  strict budget limits, tiny contradictory constraints, substantial
  inconsistency, and numerical overflow.
- **89 input/session checks** cover numeric parsing (including Arabic digits),
  CSV headers and units, row limits, malformed quoting, JSON roundtrips,
  unavailable measurement options, and explicit session units, time datum,
  physical model, and deterministic error interpretation.
  Stored result objects are ignored; imported sessions are recalculated.
- Largest observed numerical difference: **2.2737367544323206e-13 ms**.
- The predetermined comparison tolerance was **2e-7 ms**.

All checks passed. See `summary.json`, `boundaries.json`, `io.json`, and `results.json` for
the exact engine hash, runtime environment, and detailed outputs. The test-input
archive is `test_inputs.json`. Runtime measurements are local diagnostics and
are not performance claims for other machines.

The structured cases cover extrapolation, no existing readings, exact speed,
repeated observation depths, a noisy surface reading, and the declared capacity
of 100 readings, 20 layers, and 16 proposed measurements. Seeded cases include
targets at zero depth, targets beyond the observed depth range, zero error
bounds, and measurements at the target itself.

## Threshold and feasibility interpretation

A value within the engine's numerical comparison tolerance of the required
half-width is labeled `borderline`, rather than a precision pass. An apparent
roundoff-sized contradiction in the constraints suppresses all passes and all
goal-meeting recommendations. A substantial contradiction rejects the model.
Budget comparisons are strict; numerical tolerance does not permit overspending.

Both independent formulations use floating-point arithmetic. Agreement with LP
is **not** a directed-rounding or interval-arithmetic certificate. Bounds and
recommendations remain conditional on the supplied speed limits, independent
bounded timing errors, an exact zero-time surface datum, and a fixed vertical
path. Correlated biases, nonvertical propagation, and acquisition geometry in
two or three dimensions are outside this app's model.

## Reproduce

From the repository root, with Python and Node.js installed:

```sh
python -m pip install -r tests/requirements.txt
python tests/verify_engine.py
python tests/verify_boundaries.py
node tests/verify_io.cjs
```

The app itself runs in a browser without Python, SciPy, Node.js, a build step, or
a server-side calculation service.
