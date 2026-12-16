# South Australian Checkshot data and derived results — earthQ

This data-only mirror contains the exact public-source workbook used in the study, all case-level derived data for the placement/loss, matched-budget and unobserved-depth experiments (Supplement E21–E22), aggregate tables, QA and attribution. No confidential survey records, protected ocean-drilling records, private correspondence or manuscript drafts are included.

## Retrieve the complete archive

Download or clone this repository at the cited commit. In this directory run:

```sh
python3 reconstruct_data.py
```

The standard-library script verifies each of the 16 binary parts, reconstructs the ZIP, checks its SHA-256, ZIP CRC and original workbook identity. Extract the ZIP and use its internal SHA256SUMS.txt to verify all derived outputs. The resulting archive is 5,902,824 bytes. To download directly without cloning, run the script with `--ref <full commit SHA>`; it retrieves this pinned manifest and all parts via GitHub raw links. Python 3.9+ is sufficient. The original source is also independently obtainable from SARIG.

## Original data and rights

Seweryn, W. (2024; revised 17 October 2025), *Checkshot database for onshore petroleum provinces in South Australia*, Government of South Australia, Department for Energy and Mining, Geological Survey of South Australia, GDP 00091, SARIG MESAC27808, resource 002c7a16-7cc5-4b80-ad93-9031f0f2d926. Official dataset: https://pid.sarig.sa.gov.au/dataset/mesac27808 ; catalogue: https://catalog.sarig.sa.gov.au/dataset/mesac27808 ; recorded resource URL: https://demstedpprodaue12.blob.core.windows.net/mesac-public/resources/files/5940497/Checkshot%20database.XLSX

Original dataset licence: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The exact previously verified official snapshot (3,288,520 bytes; SHA-256 932be378481ecf1dabb157b1c18577d0caa192d26a6f761e855daa11b4ce4ce7) is unchanged except for its filename. The archived 7 December 2026 source receipt records byte equality and the dataset-specific licence. A fresh provider download on 16 December failed from the execution environment; this mirror preserves the exact study input rather than claiming to represent the latest provider version. Preserve source credits and disclaimers. No endorsement is implied.

Derived files are identified transformations of that dataset under the paper's stipulated retrospective scenarios, not independent new field measurements. The source licence continues to apply to covered material; no separate software or third-party data licence is granted here. The data mirror does not establish public access to every historical IODP or private survey input or to unpublished scientific replay code. The existing research companion documents other public code and source locators. The current browser application does not implement E21–E22.
