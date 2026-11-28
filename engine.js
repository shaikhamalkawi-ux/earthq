/* earthQ Checkshot — dependency-free, deterministic 1D bounded-error calculator.
 * The mathematics is exact in real arithmetic; this implementation uses IEEE-754
 * numbers. See METHOD.md for assumptions, derivation, and numerical limitations.
 */
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.EarthQEngine = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = '1.0.0';
  const LIMITS = Object.freeze({ measurements: 100, layers: 20, candidates: 16 });
  class InputError extends Error {
    constructor(code, message, field, details) {
      super(message); this.code = code; this.field = field || null;
      this.details = details || null;
    }
  }
  function fail(code, message, field, details) { throw new InputError(code, message, field, details); }
  function finite(value, field, minimum, strict) {
    if (typeof value !== 'number' || !Number.isFinite(value))
      fail('INVALID_NUMBER', 'Enter a finite number.', field);
    if (minimum !== undefined && (strict ? value <= minimum : value < minimum))
      fail('OUT_OF_RANGE', strict ? 'The value must be greater than ' + minimum + '.' : 'The value must be at least ' + minimum + '.', field);
    return value;
  }
  function array(value, field, maximum, minimum) {
    if (!Array.isArray(value)) fail('INVALID_ARRAY', 'Expected a list of rows.', field);
    if (value.length < minimum) fail('MISSING_ROWS', 'Add at least ' + minimum + ' row(s).', field);
    if (value.length > maximum) fail('TOO_MANY_ROWS', 'At most ' + maximum + ' rows are supported; no rows were discarded.', field, { maximum });
  }
  function normalize(input) {
    if (!input || typeof input !== 'object' || Array.isArray(input)) fail('INVALID_INPUT', 'Expected a project object.', null);
    array(input.profile, 'profile', LIMITS.layers, 1);
    array(input.measurements, 'measurements', LIMITS.measurements, 0);
    array(input.candidates === undefined ? [] : input.candidates, 'candidates', LIMITS.candidates, 0);
    const profile = input.profile.map((row, i) => {
      if (!row || typeof row !== 'object') fail('INVALID_ROW', 'Expected a layer row.', 'profile.' + i);
      const p = { top: finite(row.top, 'profile.' + i + '.top', 0), bottom: finite(row.bottom, 'profile.' + i + '.bottom', 0),
        vmin: finite(row.vmin, 'profile.' + i + '.vmin', 0, true), vmax: finite(row.vmax, 'profile.' + i + '.vmax', 0, true), originalIndex: i };
      if (p.bottom <= p.top) fail('INVALID_LAYER', 'Layer bottom must be deeper than its top.', 'profile.' + i + '.bottom');
      if (p.vmin > p.vmax) fail('INVALID_SPEED_BOUNDS', 'Minimum speed must not exceed maximum speed.', 'profile.' + i);
      return p;
    }).sort((a, b) => a.top - b.top);
    if (profile[0].top !== 0) fail('PROFILE_START', 'The speed profile must start at depth 0 m.', 'profile');
    for (let i = 1; i < profile.length; i++) {
      if (profile[i].top !== profile[i - 1].bottom)
        fail('PROFILE_GAP_OR_OVERLAP', 'Layers must join exactly, without gaps or overlaps.', 'profile', { previousBottom: profile[i - 1].bottom, nextTop: profile[i].top });
    }
    const maxDepth = profile[profile.length - 1].bottom;
    const target = finite(input.target, 'target', 0);
    if (target > maxDepth) fail('DEPTH_OUTSIDE_PROFILE', 'The target is deeper than the speed profile.', 'target', { maxDepth });
    const goal = finite(input.goal, 'goal', 0);
    const budget = input.budget === undefined || input.budget === null ? null : finite(input.budget, 'budget', 0);
    const measurements = input.measurements.map((row, i) => {
      if (!row || typeof row !== 'object') fail('INVALID_ROW', 'Expected a measurement row.', 'measurements.' + i);
      const p = { depth: finite(row.depth, 'measurements.' + i + '.depth', 0), time: finite(row.time, 'measurements.' + i + '.time', 0),
        error: finite(row.error, 'measurements.' + i + '.error', 0), index: i };
      if (p.depth > maxDepth) fail('DEPTH_OUTSIDE_PROFILE', 'A measurement is deeper than the speed profile.', 'measurements.' + i + '.depth', { maxDepth });
      return p;
    });
    const ids = new Set();
    const candidates = (input.candidates || []).map((row, i) => {
      if (!row || typeof row !== 'object') fail('INVALID_ROW', 'Expected a candidate row.', 'candidates.' + i);
      const id = row.id === undefined ? 'C' + (i + 1) : String(row.id).trim();
      if (!id || ids.has(id)) fail('INVALID_CANDIDATE_ID', 'Candidate identifiers must be nonempty and unique.', 'candidates.' + i + '.id');
      ids.add(id);
      const p = { id, depth: finite(row.depth, 'candidates.' + i + '.depth', 0), error: finite(row.error, 'candidates.' + i + '.error', 0),
        cost: finite(row.cost, 'candidates.' + i + '.cost', 0), index: i };
      if (p.depth > maxDepth) fail('DEPTH_OUTSIDE_PROFILE', 'A proposed measurement is deeper than the speed profile.', 'candidates.' + i + '.depth', { maxDepth });
      return p;
    });
    return { profile, measurements, candidates, target, goal, budget, maxDepth };
  }
  function integration(profile, a, b) {
    let lower = 0, upper = 0;
    for (const layer of profile) {
      const length = Math.max(0, Math.min(b, layer.bottom) - Math.max(a, layer.top));
      if (length > 0) {
        lower += length * (1000 / layer.vmax);
        upper += length * (1000 / layer.vmin);
      }
    }
    if (!Number.isFinite(lower) || !Number.isFinite(upper))
      fail('NUMERICAL_RANGE', 'These depths or speeds exceed the numerical range. Check units and values.', 'profile');
    return { lower, upper };
  }
  function goalStatus(halfwidth, goal, tolerance) {
    if (halfwidth < goal - tolerance) return { pass: true, status: 'meets' };
    if (halfwidth > goal + tolerance) return { pass: false, status: 'exceeds' };
    return { pass: false, status: 'borderline' };
  }
  function conflictDetail(model, tolerance) {
    const observations = [{ depth: 0, time: 0, error: 0, index: -1 }].concat(model.measurements).sort((a, b) => a.depth - b.depth);
    for (let i = 0; i < observations.length; i++) {
      for (let j = i + 1; j < observations.length; j++) {
        const a = observations[i], b = observations[j];
        const bounds = integration(model.profile, a.depth, b.depth);
        const observedLower = (b.time - b.error) - (a.time + a.error);
        const observedUpper = (b.time + b.error) - (a.time - a.error);
        if (observedLower > bounds.upper + tolerance || observedUpper < bounds.lower - tolerance)
          return { firstMeasurementIndex: a.index, secondMeasurementIndex: b.index,
            firstDepth: a.depth, secondDepth: b.depth,
            allowedDifference: [bounds.lower, bounds.upper], observedDifference: [observedLower, observedUpper], datumIndex: -1 };
      }
    }
    return null;
  }
  function compute(model) {
    const depths = Array.from(new Set([0, model.target].concat(model.measurements.map(x => x.depth), model.candidates.map(x => x.depth)))).sort((a, b) => a - b);
    const n = depths.length, index = new Map(depths.map((z, i) => [z, i]));
    const dist = Array.from({ length: n }, (_, i) => Array.from({ length: n }, (_, j) => i === j ? 0 : Infinity));
    let timeScale = Math.max(1, integration(model.profile, 0, model.maxDepth).upper);
    for (const m of model.measurements) timeScale = Math.max(timeScale, m.time + m.error);
    if (!Number.isFinite(timeScale)) fail('NUMERICAL_RANGE', 'A time or error exceeds the numerical range.', 'measurements');
    const tolerance = Math.max(1e-9, 64 * Number.EPSILON * (n + 1) * timeScale);
    for (let i = 0; i < n - 1; i++) {
      const bound = integration(model.profile, depths[i], depths[i + 1]);
      dist[i][i + 1] = bound.upper;
      dist[i + 1][i] = -bound.lower;
    }
    for (const m of model.measurements) {
      const i = index.get(m.depth);
      dist[0][i] = Math.min(dist[0][i], m.time + m.error);
      dist[i][0] = Math.min(dist[i][0], -m.time + m.error);
    }
    for (let k = 0; k < n; k++) {
      for (let i = 0; i < n; i++) {
        if (!Number.isFinite(dist[i][k])) continue;
        const dik = dist[i][k];
        for (let j = 0; j < n; j++) {
          const alt = dik + dist[k][j];
          if (alt < dist[i][j]) dist[i][j] = alt;
        }
      }
      if (dist.some((row, i) => row[i] < -tolerance))
        fail('INCONSISTENT_MODEL', 'No vertical speed profile satisfies all readings, error bounds, and geological bounds together.', 'measurements', conflictDetail(model, tolerance));
    }
    const negativeDiagonalWithinTolerance = dist.some((row, i) => row[i] < 0);
    let roundoffAdjusted = false;
    function boundsAtNode(i) {
      let lower = -dist[i][0], upper = dist[0][i];
      if (!Number.isFinite(lower) || !Number.isFinite(upper)) fail('NUMERICAL_RANGE', 'The computed bounds exceed the numerical range.', null);
      if (lower > upper) {
        if (lower - upper > tolerance) fail('INCONSISTENT_MODEL', 'No speed profile satisfies all constraints.', 'measurements', conflictDetail(model, tolerance));
        const midpoint = (lower + upper) / 2; lower = midpoint; upper = midpoint; roundoffAdjusted = true;
      }
      if (Object.is(lower, -0)) lower = 0;
      if (Object.is(upper, -0)) upper = 0;
      return { lower, upper };
    }
    const targetIndex = index.get(model.target);
    const current = boundsAtNode(targetIndex);
    current.width = current.upper - current.lower;
    current.halfwidth = current.width / 2;
    current.midpoint = (current.lower + current.upper) / 2;
    Object.assign(current, goalStatus(current.halfwidth, model.goal, tolerance));
    const evaluated = model.candidates.map(c => {
      const i = index.get(c.depth);
      // The helpful cross-copy path goes target_B -> c_B -> c_A -> target_A.
      // The other possible shortest path passes through the common fixed datum.
      const rawWidth = Math.min(current.width, dist[targetIndex][i] + 2 * c.error + dist[i][targetIndex]);
      if (!Number.isFinite(rawWidth) || rawWidth < -tolerance)
        fail('NUMERICAL_RANGE', 'Could not resolve the candidate bound reliably.', 'candidates.' + c.index);
      const width = Math.max(0, rawWidth), halfwidth = width / 2;
      return Object.assign({}, c, { width, halfwidth, reduction: current.width - width,
        reductionPct: current.width > tolerance ? 100 * (current.width - width) / current.width : 0,
        affordable: model.budget === null || c.cost <= model.budget }, goalStatus(halfwidth, model.goal, tolerance));
    });
    function compareIds(a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; }
    function widthOrder(a, b) {
      return Math.abs(a.width - b.width) > tolerance ? a.width - b.width : a.cost - b.cost || compareIds(a, b);
    }
    const sorted = evaluated.slice().sort(widthOrder);
    sorted.forEach((c, i) => { c.rank = i + 1; });
    const affordable = sorted.filter(c => c.affordable);
    const goalMeeting = affordable.filter(c => c.pass).sort((a, b) => a.cost - b.cost || widthOrder(a, b));
    const nodeBounds = depths.map((z, i) => boundsAtNode(i));
    const curveDepths = Array.from(new Set(depths.concat(model.profile.flatMap(p => [p.top, p.bottom]), Array.from({ length: 61 }, (_, i) => model.maxDepth * i / 60)))).sort((a, b) => a - b);
    const curve = curveDepths.map(z => {
      if (index.has(z)) return Object.assign({ depth: z }, nodeBounds[index.get(z)]);
      let lower = -Infinity, upper = Infinity;
      for (let i = 0; i < n; i++) {
        if (z >= depths[i]) {
          const b = integration(model.profile, depths[i], z);
          lower = Math.max(lower, nodeBounds[i].lower + b.lower);
          upper = Math.min(upper, nodeBounds[i].upper + b.upper);
        } else {
          const b = integration(model.profile, z, depths[i]);
          lower = Math.max(lower, nodeBounds[i].lower - b.upper);
          upper = Math.min(upper, nodeBounds[i].upper - b.lower);
        }
      }
      if (lower > upper && lower - upper <= tolerance) { lower = upper = (lower + upper) / 2; roundoffAdjusted = true; }
      return { depth: z, lower, upper };
    });
    const feasibilityStatus = negativeDiagonalWithinTolerance || roundoffAdjusted ? 'numerical-boundary' : 'feasible';
    // A tiny inconsistency may be a genuine contradiction or floating-point
    // cancellation. Do not promote either interpretation into a PASS.
    if (feasibilityStatus === 'numerical-boundary') {
      current.pass = false; current.status = 'borderline';
      for (const c of sorted) { c.pass = false; c.status = 'borderline'; }
    }
    return { ok: true, current, candidates: sorted, best: affordable[0] || null,
      cheapestMeetingGoal: feasibilityStatus === 'feasible' ? (goalMeeting[0] || null) : null,
      noAdditionalMeasurementNeeded: current.pass, curve,
      meta: { version: VERSION, model: 'vertical-1d-bounded-slowness', timeUnit: 'ms', depthUnit: 'm', speedUnit: 'm/s',
        timeConvention: 'one-way', target: model.target, goal: model.goal, budget: model.budget,
        numericalTolerance_ms: tolerance, roundoffAdjusted, feasibilityStatus,
        negativeDiagonalWithinTolerance, measurementCount: model.measurements.length,
        layerCount: model.profile.length, candidateCount: model.candidates.length,
        prospectiveScope: 'one-new-measurement', guarantee: 'conditional-model-bound-numerically-evaluated',
        maxDepth: model.maxDepth, nodeCount: n } };
  }
  function solve(input) {
    try { return compute(normalize(input)); }
    catch (error) {
      if (error instanceof InputError) return { ok: false, error: { code: error.code, message: error.message, field: error.field, details: error.details } };
      throw error;
    }
  }
  return Object.freeze({ version: VERSION, limits: LIMITS, solve });
});
