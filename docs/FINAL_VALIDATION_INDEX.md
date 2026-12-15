# Final validation index

- [Application functional and integration validation](FINAL_APPLICATION_VALIDATION.md): **360 backend passed, 27 skipped**; **199 frontend component tests passed** across four modes; TypeScript and four builds passed; a synthetic SQLite record survived process restart.
- [UI and accessibility validation](FINAL_UI_ACCESSIBILITY_VALIDATION.md): four component suites repeated with **199 passed**; CSS/source review and selected nominal contrast calculations. No formal WCAG conformance claim.
- [Security and acceptance](FINAL_SECURITY_AND_ACCEPTANCE.md): **89 focused security tests passed**, overlapping the earlier backend suite; privacy, recovery and release limitations documented.

These are overlapping executions, not additive unique-test counts. Browser-based full-stack execution, rendered responsive viewports, screen-reader testing and POSIX-specific cross-language checks were not completed in the reviewed Windows environment. PostgreSQL execution remains blocked. Production ingress, distributed throttling, independent security/privacy review and reliable backup/recovery remain unverified. No production or clinical certification is claimed.

The security report records the historical machine-path finding at the time of its review; Phase 11A subsequently sanitized the current-tree occurrences without rewriting Git history.

The project owner reports ten desktop checks of the existing hosted fictional demonstration; details and remaining limitations are recorded in the [acceptance update](FINAL_SECURITY_AND_ACCEPTANCE.md#final-portfolio-acceptance-update). These were not independently reproduced, and the hosted revision was not compared with this branch. The owner elected to omit screenshots; they are not required for this portfolio release.
