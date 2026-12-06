# earthQ — checkshot decision studio (R23)

**[Open the public HTML/JavaScript application](https://shaikhamalkawi-ux.github.io/earthq/publication/R23/)**. No account, installation, Python runtime or calculation server is required. `index.html` also runs locally in a modern browser. The manuscript is under author review: *When should a checkshot survey continue? Conditional precision, model compatibility, and sonic-pass discrimination*. Scientific baseline A4R38.

## Quick start

Click **Run worked example**. This wholly synthetic four-station grid has two monotone integrated time profiles, an observed anchor at 100 m, a withheld target at 250 m, a declared slowness fraction 0.02 and a 1-ms allowance on each recorded reading. The goals are at least one guaranteed named-pass exclusion and a worst full target diameter no greater than 7 ms. At most two additional sites are available. The app chooses a plan before revealing synthetic readings.

| Design | Worst full target diameter (ms) | Guaranteed exclusions |
|---|---:|---:|
| Anchor only | 12.56 | 0 |
| 150 m | 11.76 | 0 |
| 200 m | 2.8 | 1 |
| 150 and 200 m | 2.8 | 1 |

The selected least-count plan is 200 m. Revealing the synthetic 40-ms reading retains pass A, rejects B with a 5.04-ms pair deficit, and gives a conditional latent target interval [58.6, 61.4] ms relative to the recorded anchor. The displayed full diameter is 2.8 ms (radius 1.4 ms). These are not field measurements or performance estimates.

## Application functions

- Compare the anchor-only and selected plan, all evaluated designs, Pareto objective triples, budget and optional reading-allowance sensitivity. The table initially shows at most 20 rows, with full export and a show-all control.
- Inspect depth versus integrated-time profiles, selected sites, target-diameter comparison, projected recorded-time bands, surviving latent target intervals and the realized hull.
- Use an editable CSV nominal grid (2–32 stations, 1–6 named passes, at most two additional stations, subject to the unchanged deterministic work guard). Validate the grid and acknowledge source conventions before planning. Enter the anchor and selected readings in one-way milliseconds; depths are in metres. Delta is a fraction. The target is excluded from candidate measurements.
- Change the budget to zero to obtain HOLD. For REVIEW, run the example, replace the selected reading with 1000 ms and evaluate. The app shows one largest positive pair deficit per rejected pass and a small-set hypothetical protected-anchor review count/cap frontier. This is not an automatic adjustment or an identification of which reading is wrong. No realized width is assigned when all passes reject.
- Export exact represented plan/outcome JSON and design CSV, or print the report. Displayed values and charts are rounded; decisions use exact represented decimal integers.

## Validation and implementation

The original R20 BigInt planning/evaluation engine is byte-identical within the HTML. The added review wrapper enumerates only the at-most-two selected editable readings, protecting the observed anchor for hypothetical review. This implements the manuscript's nominal pair-deficit and fixed-set cap expressions, not the full historical arbitrary-budget algorithm. The application does not support adaptive acquisition, raw-log ingestion, uncertain-depth boxes, actual site access/costs, calibrated physical accuracy or field stopping authorization.

`browser_test.json` records local Chromium workflow checks at 1440x1000, 768x1000 and 390x844. `test_app.py` compares 100 constructed catalogues to the R19 exact Python reference (680 design comparisons, 277 protected-anchor review cap comparisons and 241 pass-witness consistency checks). No page errors or external HTTP requests during the three local workflow tests. These are numerical/software tests, not independent empirical validation. To reproduce, install Playwright (`python -m pip install playwright`, `python -m playwright install chromium`) and run `python test_app.py --reference ../R19 --out qa`. Set `CHROMIUM_EXECUTABLE` if needed. `SHA256SUMS.txt` covers the released files. No Python service is used by the app. Public site deployment is verified separately through GitHub Pages.

## Research archive and data rights

- [Pinned R19 research code, synthetic data and source-member register](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19)
- [Pinned R22 extended controls, five relocated aggregate tables and software notes](https://github.com/shaikhamalkawi-ux/earthq/tree/ca30bf2da30f356fbd8cfaa5ec093f4cc795d047/publication/R22)
- [Preserved R20 application](https://shaikhamalkawi-ux.github.io/earthq/publication/R20/)

The original measurements and held derived station-level data are not republished. The 347 distinct matched source-member objects are linked in R19 for local verification/retrieval. Public access does not establish full independent historical replay, a new reuse licence, physical admission or operational authority. No new empirical results, source permission, DOI or publication acceptance are asserted.
