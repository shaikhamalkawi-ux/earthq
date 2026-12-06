# earthQ — interactive checkshot decision certificates

**Open the application (no account or installation):** https://shaikhamalkawi-ux.github.io/earthq/publication/R20/

Research companion to *When should a checkshot survey continue? Conditional precision, model compatibility, and sonic-pass discrimination*. The paper is under author review. This application uses the unchanged R19 nominal one-anchor fixed-design computation engine, with a guided one-click example and responsive controls. It is not a field-operating tool.

## One-minute example
Open the application and click **Run example and show result**. It uses a wholly synthetic four-station grid, two monotone time profiles, one anchor at 100 m, 2% declared slowness allowance and 1 ms per-reading allowance. The goal is a full target diameter no greater than 7 ms at 250 m, with at least one guaranteed named-pass exclusion. The app calculates the plan before revealing synthetic readings.

| Design | Worst full target diameter (ms) | Guaranteed exclusions |
|---|---:|---:|
| Anchor only | 12.56 | 0 |
| 150 m | 11.76 | 0 |
| 200 m | 2.8 | 1 |
| 150 and 200 m | 2.8 | 1 |

The least-count plan is one additional station at 200 m. The revealed constructed reading (40 ms) retains pass A, giving a conditional target interval of 58.6–61.4 ms relative to the anchor. The exact Python reference independently gives the same four design scores (shared mathematical model, not independent physical validation). Change the budget to zero to see HOLD; enter an incompatible new reading to see REVIEW, with no assigned width. Export the plan or outcome as JSON. User-defined nominal grids may also be entered after acknowledging the input conventions. No raw logging ingestion, uncertain-depth boxes, calibrated probability, physical accuracy, actual cost or field stopping authority is claimed.

## Research archive
- [Pinned R19 research code, historical scripts, synthetic inputs, tests and extended notes](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19)
- [Data-source links, verification and bounded retrieval](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19/source_links)
- [Extended computational documentation](https://github.com/shaikhamalkawi-ux/earthq/tree/d362530b491b42946c45f7360b499fcb91de95bd/publication/R19/docs)
- [Earlier earthQ tools](https://shaikhamalkawi-ux.github.io/earthq/)

The original observations and held derived station-level files are not republished. Public access does not constitute a new open-source licence. Full independent historical replay is not established. See R19 release boundary and source register. This application adds no new empirical findings.

## Verification
`browser_test.json` records local Chromium interaction tests at desktop and phone viewport sizes, including a zero-budget HOLD, an all-pass REVIEW, synthetic held-out target check, plan export and no external requests during computation. Tests use a local HTML content fixture, not an authenticated deployed-site browser session. `test_app.py` reproduces the tests with Python, Playwright and Chromium. `reference_scores.json` records the exact R19 Python cross-check. The application is a self-contained static HTML file; it makes no requests to a calculation server. Actual public deployment is tracked separately through GitHub Pages.
