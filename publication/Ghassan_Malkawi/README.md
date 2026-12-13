# Ghassan Malkawi — earthQ research companion

**Exact bounded-error certificates for checkshot precision, sonic-pass discrimination and station review**

Code and documentation companion to the R34 manuscript (editorial checkpoint EP16, December 2026). The manuscript is under author review. The named folder provides a stable author-facing URL within the existing earthQ repository; it is not a different GitHub account or an author list.

## Latest contributions and code

| Contribution | Location | Evidence boundary |
|---|---|---|
| Prospective precision, interval-cover design, finite-event discrimination and paired-profile target diameter | [R19](../R19/README.md), [R28 app](app/README.md), [synthetic benchmark](algorithm_benchmark/README.md) | Exact under stipulated bounds; not a field-error estimate |
| Repeated readings versus station means; source-linked replay | [E18](e18_replay/README.md) | Requires exact lawfully obtained inputs; no original data included |
| Exact rational repeated-reading compatibility and protected review, with matching/chain certificates | [Six-input reference](exact_review/README.md) | Conditional free-origin review; no assertion of actual measurement faults |
| Joint versus committed two-site design and tie sensitivity; synthetic scaling | [Benchmark and tie audit](algorithm_benchmark/README.md) | Synthetic timing is hardware dependent; U1467E input ledger not distributed |
| South Australian catalogue precision and historical split/calibration reconstruction | [Source-only replay](south_australia/README.md) | Requires exact public-source workbook; no workbook or per-well tables included |
| Record-box decision stability | [R26](../R26/README.md), [R27](../R27/README.md) | Finite represented-input perturbation diagnostic, not continuum error bound |

**Application — R28:** [Open the English checkshot decision studio](https://shaikhamalkawi-ux.github.io/earthq/publication/Ghassan_Malkawi/app/) · [Offline HTML](app/index.html) · [Excel example](app/earthQ_Example.xlsx) · [Documentation and tests](app/README.md). The standalone app retains the exact R27 planner and record-box diagnostic, adds joint/committed and adaptive two-query discrimination, near-tie analysis, individual-reading compatibility and protected-cohort certificates, and imports Excel or CSV locally. The historical source-linked Python replays remain separate. The [R27 app](https://shaikhamalkawi-ux.github.io/earthq/publication/R27/) is unchanged.

## Access and provenance

Original third-party archives, publisher supplements, measured and derived station tables, private correspondence, unpublished manuscript PDFs, and full internal archives are not included. Official data locators and byte fingerprints are given where known. Source identity does not imply physical independence, time/depth registration or permission to redistribute. Five standard Sonic members are reported matched to CC0 deposits (DOIs 10.5281/zenodo.3939459 and 10.5281/zenodo.3939486); independent retrieval of the Swift S2 input and complete historical replay remain unresolved. The South Australian official dataset is cited in its own manifest. No new licence is granted here; formal code licensing and coauthor rights remain subject to confirmation. This is public inspection of the selected research code, not a grant of third-party data rights.

The previous public releases remain available at their original paths. `SHA256SUMS.txt` records the delivered source files. See each component for execution and input requirements.
