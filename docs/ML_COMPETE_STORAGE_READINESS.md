# COMPETE independent research ingestion readiness

Context: an independent personal exploratory project, not university-sponsored. The user reports CC0 and informed consent for research and public sharing of de-identified data; no institutional approval or formal exemption is claimed. No new participants will be recruited, no reidentification attempted, and no model will support treatment decisions. The actual downloaded files were not opened.

## Ethics and privacy review

CC0 is a copyright dedication, not by itself a determination that information is anonymous or that all privacy or cross-border rules are inapplicable. The researcher's jurisdiction, any applicable local privacy rules, dataset terms and the actual reidentification risk remain to be assessed. The U.S. Common Rule applies only within its regulatory scope, so do not assume it applies to this independent project or that an IRB exemption exists. Where applicable, [HHS guidance on coded private information](https://www.hhs.gov/ohrp/coded-private-information-or-biospecimens-used-research.html) distinguishes identifiable private information from information not readily identifiable to the investigator. Seek relevant jurisdiction-specific privacy or research-ethics advice when needed; do not assert a legal conclusion without the necessary facts. Continue treating the dataset as sensitive.

## Storage and extraction

No private dataset directory was established. Read-only inspection of the Projects parent showed an explicit sandbox-users read/execute entry plus inherited owner, SYSTEM and administrators access. The inheritance and effective access of a newly created child, reparse-point traversal, encryption and replacement resistance were not independently verified. This finding does not by itself prove any particular child would be accessible. The prohibition on changing Windows security settings means a private ACL cannot simply be configured in this phase. Do not place participant files there on this evidence.

The fictional extraction prototype uses in-memory data only, checks path and member constraints and enforces actual streamed byte limits; no files are written, and a partial result is never returned on failure. It does not provide filesystem extraction, controlled ACLs, safe directory handles or race protection. The workbook preflight bounds compressed input and streamed XLSX expansion, but it does not sandbox parser memory, CPU, XML expansion, row counts or time. It is not wired as an authorization gate. Legacy XLS lacks a corresponding verified process resource sandbox. No downloaded workbook or archive was inspected.

## Disclosure

The disclosure module suppresses a whole count table when any nonzero cell is below a configurable threshold; a stricter helper refuses that table. Existing raw aggregate functions remain internal and do not automatically invoke the guard. The guard does not prevent differencing across separate reports, overlapping tables, linkage, model leakage or sensitive metadata disclosure. Independent disclosure review is required before release.

## Remaining gates

1. Determine applicable jurisdiction-specific ethics/privacy requirements and document the decision without claiming an institutional exemption.
2. Identify or authorize a genuinely private non-OneDrive location; independently verify effective Windows access, encryption and all parent/destination reparse and identity properties.
3. Implement and independently review exclusive handle-based on-disk extraction, actual resource limits and failure handling. Verify archive and trusted-source hashes.
4. Obtain a non-sensitive legacy XLS test fixture and verify xlrd parsing. No xls writer or test fixture was found in the isolated environment, and no dependency was installed.
5. Integrate and independently review parser isolation and disclosure controls; verify actual dictionary, timing and target definitions only after permission to open the data.

No raw or participant-level data may enter Git, public artifacts, external services or logs. Ingestion of the downloaded files is not ready.
## Phase 7A final readiness — 12 December 2026

The owner reports an independent personal research project in India, local processing, no reidentification, raw redistribution or clinical recommendations. They report creating a research directory with a protected ACL and active BitLocker XTS-AES 128; these are user-supplied observations, not independently inspected here. Backup coverage remains unknown. The protected directory and downloaded files were not accessed.

India's [DPDP Act commencement notification](https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf) and [2025 Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) have phased commencement. As of 12 December 2026, the notification's immediately effective and one-year provisions have commenced; the listed 18-month provisions, including Act sections 3–5 and 7–10 and Rules 3 and 5–16, are scheduled for 13 May 2027. This does not decide whether these data or this personal project fall within the law's scope, or whether another law applies. Confirm current commencement and applicability with a qualified Indian adviser when needed. CC0 alone is not a privacy determination.

The [ICMR national ethics guidelines](https://ethics.ncdirindia.org/asset/pdf/ICMR_National_Ethical_Guidelines.pdf) describe ethics-committee review and consent considerations for secondary research, and ICMR's [FAQ](https://ethics.ncdirindia.org/Fre_AQ.aspx) says the committee decides exemption in its described review context. Whether and how that guidance applies to this independent project, whether original consent covers the specific use, and the identifiability of the released data require clarification; no approval or exemption is claimed.

Backup checklist, to be performed by the owner without disclosing file lists:
- Windows Settings: Accounts > Windows backup; inspect enabled folder and preference backups.
- Control Panel: File History; inspect whether enabled and which folders are included.
- OneDrive settings: Sync and backup > Manage backup; inspect folder coverage and any third-party client settings.
- Review configured third-party backup/sync tools and schedules, destinations and exclusions. A missing running process is not proof that no service, scheduled task or backup exists.
- Verify whether the research directory and Downloads are covered, and decide on retention and access before moving or processing files.

The owner has not authorized real data processing. Do not access, change ACLs or store files in the protected directory as part of this phase.
