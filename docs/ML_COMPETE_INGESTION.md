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

## Phase 8A.4: blocked real-data preparation

The fictional-only primitives now include an explicit SHA-256 comparison with a separately supplied expected digest and a provisional in-memory dictionary-column check. A computed digest establishes a local fingerprint; it establishes source authenticity only if the expected digest comes from an independently trusted source. The dictionary layout, archive inventory, schema and baseline timings have not been confirmed against COMPETE. Existing synthetic XLS and archive tests do not establish safety for real workbooks.

Real-data CLI execution remains unconditionally blocked. Windows-enforced parser memory limits, a separately contained worker and a hard timeout are not implemented; input-byte bounds alone are insufficient. Full dictionary compatibility, controlled aggregate disclosure across reports, private source handling and retention enforcement also remain incomplete. An expected procedure, after separate review and explicit authorization, is to verify governance and backup arrangements; select only approved sources under the designated protected local location; compare available authenticated checksums and archive inventory; parse only required workbooks in an independently resource-bounded worker; verify dictionary, identifiers, missing values, rrydl and baseline timing; and release only disclosure-reviewed aggregates. No command currently performs this procedure. Never execute downloaded SAS code, upload records, train a model or delete files without the relevant authorization.

The ICMR FAQ recommends ethics committee review for retrospective biomedical research even with anonymized records. Whether this is legally required for the user's independent secondary analysis remains unresolved; no approval, exemption or clearance is asserted. Do not interpret the CC0 designation as resolving privacy or ethics requirements.


## Phase 8A.6: standalone fictional Windows worker

`windows_worker.py` launches only fixed fictional workers via a suspended process and assigns them to a checked Job Object before resuming. It configures process and job memory limits, a one-process active limit and kill-on-job-close, denies breakaway flags, uses a handle allowlist and bounded output, and terminates the job on timeout or error. This worker does not open or parse workbooks and is not wired to the blocked ingestion CLI. Job Objects provide resource and process containment; they are not filesystem, network or security sandboxes. Nested-job and process-launch policies vary by host; failure refuses execution. Real-data parsing, comprehensive resource and privacy validation, and separate authorization remain outstanding.


## Phase 8A.7.3: contained fictional parser

The fixed `compete` worker receives two length-framed inputs, each with a supplied SHA-256 digest: a ZIP archive and a fictional dictionary workbook. It validates bounded framing, digest matches and the two-member archive inventory, decompresses inside the assigned job, parses fictional `.xls` sheets and `.xls` or `.xlsx` dictionaries, checks fixed fictional schema and identifiers, validates target codes and reports only allowlisted suppressed aggregates. Digests provide a fingerprint unless independently authenticated. The parent CLI remains unconditionally blocked; the worker is synthetic-only and not authorized for real data.

Fictional benchmark: 1,000 records, 0.053 seconds in the parsing section after module imports, 51,372,032 bytes peak commit and 72,601,600 bytes peak working set; results vary and do not establish real-workbook requirements. Tests use a 256 MiB process/job limit, 20-second deadline, 1 MiB input ceiling, 700,000-byte archive limit, 200,000-byte dictionary limit, 300,000 bytes per expanded archive member and 500,000 bytes total. These are test bounds, not approved production or real-data limits. Output consists only of status, jointly suppressed row/target/baseline counts, elapsed time and peak memory. Small-cell suppression does not prevent linkage or differencing across multiple reports.

The sheet names, dictionary structure, names, baseline timing and archive layout are fictional assumptions; actual COMPETE compatibility remains unverified. Job Objects do not restrict filesystem or network access. No independent artifact authenticity guarantee, validated reporting policy or approved real-data command is provided. ICMR recommends committee review; applicability for this independent use remains unresolved, and no ethics approval or exemption is claimed. A separate governance decision and explicit authorization remain required before any participant-data ingestion.
