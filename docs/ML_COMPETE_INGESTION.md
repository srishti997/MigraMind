# Synthetic-only COMPETE ingestion foundation

The real downloaded files remain unopened and must not be processed until ethics and applicable permissions are resolved. No model has been trained.

`data_loader.read_workbook` accepts explicitly supplied workbook bytes, a required .xls or .xlsx format, named sheet and required columns. It checks compressed input byte size, reads the first row without pandas header deduplication, rejects duplicate or missing headers and empty sheets, and preserves missing cells. The .xlsx path was exercised using fictional in-memory openpyxl workbooks. The .xls path was checked with a mocked pandas call selecting xlrd; actual legacy parsing has not been tested. Byte limits do not bound workbook decompression, rows, cells, parsing memory, CPU time or malformed native-library behavior: this is not safe for untrusted workbooks or real data yet. Exception messages do not include raw source values.

`data_summary.summarize` and `overlap` return aggregate counts, dtypes, missing percentages, target and unexpected-category counts, candidate availability and identifier overlap; they omit identifier values and raw unexpected cells. Column names and dtypes are metadata; aggregate small-cell disclosure still needs review. Boolean target values are unexpected, not responder codes.

`preprocessing.prepare_partitions` checks nonempty, disjoint, uniquely identified partitions and complete valid targets, applies the provisional allowlist, normalizes categorical values, rejects non-finite numerical values and refuses all-missing training features. It fits the ColumnTransformer on training predictors only and transforms held-out predictors. Unseen categories are ignored and feature names remain tied to fitted training categories. The returned arrays and labels are participant-level artifacts and must not be logged or committed. The seed is validated and recorded for a caller's split; this function does not split or prove randomization.

The in-memory fictional end-to-end test covers ingestion, schema, aggregate report, target encoding, selection, disjoint partitions and held-out transformation. No clinical performance metrics or predictive model fit are involved. Existing callable preprocessing factory remains available; callers bypassing the orchestration must separately enforce its safeguards.

## Protected storage and extraction remain blocked

The archive prototype checks several member paths, limits and CRCs but does not prove safe extraction. A future independently reviewed Windows implementation needs a fresh private directory outside Git and OneDrive, verified effective ACLs and encryption, verified identity of every parent and destination without following reparse points, exclusive creation of each output, bounded actual streamed extraction and workbook expansion, trusted-source hash comparison when available, and refusal/preservation on uncertain partial failure. Pathname checks alone cannot prevent replacement races. No ACL changes, extraction or filesystem security guarantees were performed here.

Before any real-data use: resolve institutional ethics and license/consent scope; authorize the intended purpose and protected storage; verify identities and hashes; independently implement and test secure extraction and bounded workbook parsing; validate actual dictionary, baseline timings and target codes; and assess disclosure risk. The current functions do not meet that complete ingestion security contract.
## Phase 7A local entry point — blocked

The verified interpreter is ml\.venv\Scripts\python.exe, not ml.venv\Scripts\python.exe. From the research worktree, these commands are safe and do not open the downloaded dataset:

    .\ml\.venv\Scripts\python.exe -I ml\src\compete\local_ingestion.py --help
    .\ml\.venv\Scripts\python.exe -I -m pytest -q -p no:cacheprovider ml\tests
    .\ml\.venv\Scripts\python.exe -I -m pip check

The CLI accepts future path arguments but unconditionally refuses to process them. It does not open any supplied path. There is no enable flag. Its in-memory helper is solely for fictional tests and is not an authorized real-data path. The helper validates synthetic inventory, calculates a hash, parses fictional workbooks, checks identifiers and target encoding and suppresses the complete small-cell count table. It does not use the actual dictionary, verify real-source hashes, validate all schema fields, handle all member layouts or run a separate parser process.

No Windows-enforced parser memory limit, timeout, process containment, secure real-data file identity or aggregate disclosure review is implemented. The full requested real-data workflow therefore remains unimplemented and blocked. Do not execute it on participant files. After requirements are resolved, independently implement and test enforceable limits, source and member verification, schema/dictionary and disclosure controls; then obtain explicit user authorization before a real-data command is designed or executed. Do not interpret a local hash as an independently trusted publisher checksum.
