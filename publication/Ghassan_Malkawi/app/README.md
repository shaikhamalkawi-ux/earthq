# earthQ R28 — Checkshot decision studio

**[Open the English application](https://shaikhamalkawi-ux.github.io/earthq/publication/Ghassan_Malkawi/app/)** · [Research companion](../README.md) · [Example workbook](earthQ_Example.xlsx)

Open `index.html` in a modern browser, including after downloading it for offline use. It is a self-contained HTML/JavaScript file; no installation, Python server, account, external script, or data upload is required. The synthetic planning example is calculated at startup. The file contains the example workbook itself, so its download button also works offline. The separate workbook is supplied for convenience. XLSX import uses the browser's native ZIP/deflate and XML facilities; use CSV if an older browser does not support them. The app reads numeric/text input values rather than evaluating formulas. It does not ingest raw sonic logs. All examples are synthetic and not field measurements.

## Quick start

1. Open the app and inspect the already-calculated example. For your own data select **Use my data** and download the Excel example. Edit the `Planning` sheet without changing the `depth_m` header; use one strictly increasing one-way time column for each named pass. Import the workbook, choose the observed anchor and withheld target, declare the allowance and slowness fraction, acknowledge the conventions, and calculate.
2. In **Compare two-site strategies**, compare the joint fixed pair, the pair committed to the best one-site decision, the manuscript's near-tie range, and the exact finite-event adaptive exclusion guarantee. The first observation for the optional conditional second-site selection is entered relative to the recorded anchor. The adaptive calculation optimizes named-pass exclusions, not adaptive target diameter. It needs two eligible sites and a planning budget of two.
3. In **Review repeated readings**, use the `RepeatReview` worksheet or its CSV template. Give one row per recorded pick, with columns `depth_m,profile_ms,reading_ms,protected`. Repeat rows for repeated picks at a depth. Use one named pass at a time. Protected `1` retains the whole station; all rows at that depth must agree on the flag and profile value. The review compares means and all readings, reports local contradictions, exact required allowance, maximum compatible cohorts, protected cohorts and certificate witnesses. No reading is deleted or corrected automatically.
4. Export exact JSON/CSV records. The **Research methods & code** tab distinguishes implemented browser diagnostics from the source-linked Python scripts.

## Scope and checks

- Existing R27 exact planning/evaluation engine is byte-identical (SHA-256 of its embedded computation script: `75646e974e26383e49bc92c4667a3fb528e2d1fff55e5ad44e0b2abadb5e8920`). Record-box decision stability and protected-anchor review are retained; prior public applications remain at their original URLs.
- Newly implemented finite-event strategy comparison and repeated-reading review use exact represented-input arithmetic. In 81 constructed two-query instances, 1,132 ordered fixed pair scores and 324 adaptive first-site scores matched the published subset oracle. In 200 constructed repeated-reading cases, thresholds and unrestricted review matched the published exact rational code, and 200 protected cases matched brute-force enumeration. No new empirical outcome or physical calibration is asserted.
- The standalone HTML content was exercised at 1440, 768 and 390 px in Chromium: automatic example, stability, adaptive review, repeat mean vs all, protected conflict, actual XLSX download and both imports, no external requests, page errors or horizontal overflow. The runner used `set_content` with the complete HTML because its managed Chromium policy blocks `file://` navigation. This is a standalone-content test, not a claim of testing double-click navigation under that policy. Hosted deployment is verified separately.
- The historical South Australian workbook replay, heterogeneous interval-cover design, raw-source E18 reproduction, benchmark runtime study and archived tie audit remain in the linked research code rather than being claimed as browser functions. The declared-model certificates do not establish calibrated measurement error, geological admission, independent field validation or operational stopping authority. No new data rights, code licence or publication acceptance is granted.

## Reproduce the browser check

Install Playwright and Chromium, then run from this directory:

```sh
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python tests/test_r28.py --out qa_run
```

For system Chromium set `CHROMIUM_EXECUTABLE` to its path. The archived reference files in `tests/reference/` are exact copies of the earlier published companion code. Tests use only constructed inputs. `R28_QA.json` is the deposited test result. To rebuild the HTML from the preserved R27 HTML plus the additive code and the shipped XLSX, run `python source/build_app.py` (standard library). The optional workbook generator uses `artifact_tool`; no dependency is needed to open the already-built HTML or workbook. `SHA256SUMS.txt` lists the application package files.
