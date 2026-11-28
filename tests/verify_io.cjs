'use strict';
// Focused dependency-free input/session checks. No browser automation here.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const ROOT = path.resolve(__dirname, '..');
const IO = require(path.join(ROOT, 'io.js'));
const ENGINE = require(path.join(ROOT, 'engine.js'));
const checks = [];
function check(name, body) {
  try { body(); checks.push({ name, passed: true }); }
  catch (e) { checks.push({ name, passed: false, issue: String(e.message) }); }
}
function rejects(name, body) { check(name, () => assert.throws(body)); }
const clone = x => JSON.parse(JSON.stringify(x));
const HEADER = 'depth_m,time_ms,error_ms\n';
const ROW = { depth: 200, time: 100, error: 0.5 };

for (const [text, expected] of [
  ['0', 0], [' 12.5 ', 12.5], ['+12.5', 12.5], ['.5', 0.5], ['12.', 12],
  ['1e3', 1000], ['1E-3', 0.001], ['١٢٣٫٥', 123.5], ['۱۲۳٫۵', 123.5],
  ['-1', -1],
]) check('numeric accepts explicit ' + JSON.stringify(text), () => assert.equal(IO.numeric(text, 'test'), expected));
for (const value of ['', ' ', '1,000', '1٬000', '12,5', '4 ms', '0x10',
  'Infinity', 'NaN', '1e309', '1 2', '--1', null, undefined]) {
  rejects('numeric rejects ambiguous ' + String(value), () => IO.numeric(value, 'test'));
}

for (const [name, csv] of [
  ['plain CSV', HEADER + '200,100,.5\n'],
  ['BOM and CRLF', '\uFEFFdepth_m,time_ms,error_ms\r\n200,100,.5\r\n'],
  ['semicolon', 'depth_m;time_ms;error_ms\n200;100;.5'],
  ['tab', 'depth_m\ttime_ms\terror_ms\n200\t100\t.5'],
  ['reordered headers', 'error_ms,time_ms,depth_m\n.5,100,200'],
  ['quoted fields', '"depth_m","time_ms","error_ms"\n"200","100",".5"'],
  ['case and spaces', ' TIME_MS, DEPTH_M, ERROR_MS \n100,200,.5'],
  ['Arabic digits', HEADER + '٢٠٠,١٠٠,٠٫٥'],
  ['blank lines ignored', HEADER + '\n200,100,.5\n\n'],
]) check('CSV ' + name, () => assert.deepEqual(IO.parseCSV(csv), [ROW]));

for (const [name, csv] of [
  ['missing error column', 'depth_m,time_ms\n200,100'],
  ['wrong time unit', 'depth_m,time_s,error_s\n200,.1,.0005'],
  ['wrong depth unit', 'depth_ft,time_ms,error_ms\n200,100,.5'],
  ['multiple-well schema', 'well,depth_m,time_ms,error_ms\nA,200,100,.5'],
  ['duplicate header', 'depth_m,time_ms,time_ms\n200,100,.5'],
  ['header only', HEADER],
  ['empty file', '  \n'],
  ['empty numerical cell', HEADER + '200,,.5'],
  ['extra cell', HEADER + '200,100,.5,9'],
  ['too few cells', HEADER + '200,100'],
  ['negative depth', HEADER + '-200,100,.5'],
  ['negative time', HEADER + '200,-100,.5'],
  ['negative error', HEADER + '200,100,-.5'],
  ['unclosed quote', HEADER + '"200,100,.5'],
  ['characters after quote', HEADER + '"200"x,100,.5'],
  ['decimal comma not guessed', 'depth_m;time_ms;error_ms\n200;100,5;.5'],
  ['formula text not executed', HEADER + '200,=1+1,.5'],
]) rejects('CSV rejects ' + name, () => IO.parseCSV(csv));

check('CSV accepts exactly 100 rows', () => assert.equal(IO.parseCSV(HEADER + Array(100).fill('200,100,.5').join('\n')).length, 100));
rejects('CSV rejects 101 rows without truncation', () => IO.parseCSV(HEADER + Array(101).fill('200,100,.5').join('\n')));
rejects('CSV rejects oversized text', () => IO.parseCSV('x'.repeat(1048577)));

const SESSION = {
  schema: 'earthq.session.v1',
  app: 'earthQ Checkshot',
  version: ENGINE.version,
  input: {
    target: 500, goal: 1.2, budget: 100,
    profile: [{ top: 0, bottom: 1000, vmin: 1800, vmax: 2200 }],
    measurements: [{ depth: 200, time: 100, error: 1 }, { depth: 800, time: 400, error: 1 }],
    candidates: [
      { id: 'C1', depth: 500, error: 0.5, cost: 100, available: true },
      { id: 'C2', depth: 520, error: 0.1, cost: 20, available: false },
    ],
  },
  result: { ok: true, current: { pass: true, lower: 1, upper: 1 } },
  assumptions: {
    model: '1D vertical fixed path', depthUnit: 'm', timeUnit: 'ms',
    timeConvention: 'one-way', speedUnit: 'm/s', datum: 'T(0)=0',
    errorMeaning: 'deterministic absolute bounds; not standard deviations',
  },
};

check('JSON roundtrip preserves inputs and unavailable options', () => assert.deepEqual(IO.validateSession(clone(SESSION)), SESSION.input));
check('JSON parser does not mutate source object', () => {
  const data = clone(SESSION), saved = JSON.stringify(data);
  IO.validateSession(data);
  assert.equal(JSON.stringify(data), saved);
});
check('JSON stored results are ignored and must be recomputed', () => {
  const clean = IO.validateSession(clone(SESSION));
  assert.equal(clean.result, undefined);
  const got = ENGINE.solve({ ...clean, candidates: clean.candidates.filter(c => c.available) });
  assert.equal(got.ok, true);
  assert.equal(got.current.pass, false);
  assert.ok(got.current.width > 20);
});
check('JSON omitted budget maps to unlimited', () => {
  const data = clone(SESSION); delete data.input.budget;
  assert.equal(IO.validateSession(data).budget, null);
});
check('JSON absent availability defaults true', () => {
  const data = clone(SESSION); delete data.input.candidates[0].available;
  assert.equal(IO.validateSession(data).candidates[0].available, true);
});
for (const value of ['false', 'true', 0, 1, null, {}, []]) {
  rejects('JSON rejects nonboolean availability ' + JSON.stringify(value), () => {
    const data = clone(SESSION); data.input.candidates[0].available = value;
    IO.validateSession(data);
  });
}
for (const [key, wrong] of [
  ['depthUnit', 'ft'], ['timeUnit', 's'], ['speedUnit', 'ft/s'],
  ['timeConvention', 'two-way'], ['datum', 'T(0)=10'],
  ['model', '3D ray propagation'], ['errorMeaning', 'standard deviations'],
]) {
  rejects('JSON rejects contradictory ' + key, () => {
    const data = clone(SESSION); data.assumptions[key] = wrong; IO.validateSession(data);
  });
  rejects('JSON requires declared ' + key, () => {
    const data = clone(SESSION); delete data.assumptions[key]; IO.validateSession(data);
  });
}
rejects('JSON requires assumptions metadata', () => { const data = clone(SESSION); delete data.assumptions; IO.validateSession(data); });
rejects('JSON rejects unknown schema version', () => { const data = clone(SESSION); data.schema = 'earthq.session.v2'; IO.validateSession(data); });
rejects('JSON rejects missing input', () => { const data = clone(SESSION); delete data.input; IO.validateSession(data); });
rejects('JSON rejects number strings', () => { const data = clone(SESSION); data.input.target = '500'; IO.validateSession(data); });
rejects('JSON rejects missing measurement value', () => { const data = clone(SESSION); delete data.input.measurements[0].time; IO.validateSession(data); });
rejects('JSON rejects null profile row', () => { const data = clone(SESSION); data.input.profile[0] = null; IO.validateSession(data); });
rejects('JSON rejects over 100 readings', () => { const data = clone(SESSION); data.input.measurements = Array(101).fill(data.input.measurements[0]); IO.validateSession(data); });
rejects('JSON rejects over 16 candidates', () => { const data = clone(SESSION); data.input.candidates = Array(17).fill(data.input.candidates[0]); IO.validateSession(data); });
rejects('JSON rejects over 20 layers', () => { const data = clone(SESSION); data.input.profile = Array(21).fill(data.input.profile[0]); IO.validateSession(data); });
check('JSON structural parsing does not bypass engine physics validation', () => {
  const data = clone(SESSION); data.input.profile[0].vmin = -1;
  let rejected = false;
  try {
    const clean = IO.validateSession(data);
    rejected = !ENGINE.solve({ ...clean, candidates: clean.candidates.filter(c => c.available) }).ok;
  } catch (_) { rejected = true; }
  assert.equal(rejected, true);
});

const hash = name => crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, name))).digest('hex');
const report = {
  passed: checks.every(x => x.passed),
  cases: checks.length,
  failures: checks.filter(x => !x.passed),
  scope: 'Numeric parsing, CSV units/headers/row limits, JSON schema/units/roundtrip; browser UI is checked separately.',
  io_sha256: hash('io.js'),
  engine_sha256: hash('engine.js'),
  checks,
};
fs.mkdirSync(path.join(ROOT, 'verification'), { recursive: true });
fs.writeFileSync(path.join(ROOT, 'verification', 'io.json'), JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify(Object.fromEntries(Object.entries(report).filter(([key]) => key !== 'checks')), null, 2));
process.exitCode = report.passed ? 0 : 1;
