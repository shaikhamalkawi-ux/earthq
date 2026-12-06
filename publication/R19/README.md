# Checkshot decision certificates — publication companion R19

**When should a checkshot survey continue? Conditional precision, model compatibility, and sonic-pass discrimination.** Scientific baseline A4R38. The public companion contains selected research code, source retrieval and integrity tools, synthetic examples and extended computational notes. The manuscript is under author review; no publication acceptance or full independent empirical reproduction is claimed.

## Start here

- `src/`: exact rational teaching/reference algorithms for nominal-depth precision, discrimination, shared-record target diameter and small review frontiers.
- `tests/`: synthetic and exact small-case reference tests. Python 3.11+ recommended; install `requests` for retrieval tests.
- `examples/`: a synthetic CSV, the example driver and browser target-utility demonstration.
- `historical_code/`: screened original R37/R38 empirical scripts (external historical inputs required), their provenance and limitations.
- `source_links/`: 347 distinct exact matched deposited members (346 distinct content hashes), eleven deposit metadata receipts, an offline verifier and bounded retrieval tool. The matched count is 349 of 462 historical member occurrences; 58 lack an exact match and 55 lack a verified mapping or are derived/unassigned.
- `docs/`: algorithm notes, extended computational assurance, related literature, and scope/rights information. Earlier root-level `earthq` applications and verification files remain intact.

```sh
python -m pip install -r requirements.txt
python examples/run_example.py
python -m unittest discover -s tests -v
python source_links/verify_source_members.py --help
python source_links/retrieve_members.py --help
```

The reference code is not the optimized empirical implementation. The synthetic tests do not reproduce the field results. The mathematical certificates are conditional on the stated catalogue, slowness and reading bounds; they are not physical-error estimates, operational stopping rules, or field safety authorization.

## Data and rights

The official South Australian Checkshot product is [MESAC27808](https://pid.sarig.sa.gov.au/dataset/mesac27808). The [IODP Site U1421 chapter](https://doi.org/10.2204/iodp.proc.341.107.2014) supports the table transcription, not permission to redistribute the historical measurement archives. The eleven matched Zenodo records are labelled CC0 at record level; refer to the source records for provenance and terms. The retrieval tool reads exact named members from original deposits into the reader's local directory and checks size and SHA-256. It does not publish original data, infer permissions, or recreate the 39 historical replay inputs.

Raw third-party data and held derived tables, source PDFs, historical archive wrappers, unapproved figures, private scripts with embedded data, and the complete unabridged technical report are excluded. No new licence grant is made for the author code pending formal ownership/licence confirmation; the public repository permits inspection and GitHub's applicable platform use, not a blanket grant for reuse. A DOI and final reviewer-access route have not yet been established.
