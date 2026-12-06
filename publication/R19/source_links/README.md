# Retrieving original deposited data without redistribution

The 347 registered member objects (346 distinct content hashes) were matched in the historical range-based audit. Eleven deposit receipts preserve record-level CC0 labels, archive sizes and reported MD5 checksums. The original member bytes are **not** bundled. Review the original DOI and terms.

Install `requests` in your Python 3.11+ environment. Choose one well and, optionally, a filename substring:

```sh
python source_links/retrieve_members.py --well U1467E --member-contains dsi --out local_sources --budget-mib 48
```

The retrieval helper rechecks record identity, licence label and archive metadata, refuses a full-archive response to range requests, uses bounded transfers, and only writes exact size/SHA-256 matched members. A separately downloaded official archive can instead be supplied using `--local-archive` (whole archive size and recorded MD5 are checked in that route). `verify_source_members.py --root /path/to/official/zips` checks the complete matched member register offline. A successful check is evidence of byte identity, not a complete reconstruction of the historical input archive or evidence of model admission. The retrieval helper's new code is tested locally with synthetic ZIPs and mocked HTTP ranges; a new live remote retrieval was not performed for this release.

Do not commit downloaded data to this repository. SARIG workbook and unresolved U1421A source access/redistribution remain subject to the original source-specific terms and author arrangements. No access guarantee is implied.
