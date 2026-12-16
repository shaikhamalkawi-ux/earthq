# Ghassan_Malkawi — Checkshot precision with uncertain station depth

Source companion for the South Australian retrospective placement, loss, matched-count and unobserved-depth experiments (Supplement E21–E22). It contains the original numerical scripts and a portable driver. No private borehole observations, proprietary waveforms, correspondence or manuscript drafts are included. Obtain the data separately:

https://github.com/shaikhamalkawi-ux/earthq/tree/15ead58ff023c9b928fda129705aae91c25bf9a5/publication/Ghassan_Malkawi/south_australia_data

## Run

1. Retrieve the exact data archive using the data directory's `reconstruct_data.py`. SHA-256: `254d711b5bf8521e2a33595e175c0c09ad4a7028fb966b3725f2880d02d03806`.
2. Use Python 3.13.5 and install `python -m pip install -r requirements.txt` in a virtual environment. Run without `-O` because the original scripts contain assertions. Byte-identical checks use the declared numerical environment.
3. Execute `python run_all.py /path/to/South_Australia_Checkshot_Data_and_Derived_Results.zip ../new_output` (the output path must be new and outside the source directory).

The driver verifies the archive, regenerates placement, matched-count and hidden-depth results from the workbook, compares 15 output files byte-for-byte, runs mathematical and optimization controls and generates two plots. See `PUBLIC_REPLAY_QA.json` in the output. No hidden target values enter selection under the frozen admission protocol. The study is retrospective, not prospective validation.

For synthetic mathematical checks without data, run `python oracle.py` and `python selection_checks.py`. The earlier public companion covers other algorithms; this release does not establish a complete raw-to-result reconstruction of the entire article or implement E21–E22 in the older browser app.

## Source attribution and terms

W. Seweryn (2024, revised 17 October 2025), *Checkshot database for onshore petroleum provinces in South Australia*, Government of South Australia, GDP 00091, SARIG MESAC27808, https://pid.sarig.sa.gov.au/dataset/mesac27808. The exact data and attribution are in the pinned data archive under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). No data are embedded in this source directory. Code and data rights are distinct. Source is publicly inspectable; no additional software licence is asserted pending confirmation by the authors/rightsholders. The conditional certificates do not provide physical error calibration, operational stopping authorization or measured cost savings.
