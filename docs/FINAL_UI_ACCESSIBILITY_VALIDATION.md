# Phase 10B: UI, accessibility and user experience validation

## Scope and evidence

2026-12-15, branch `feature/final-application-validation`, starting HEAD `4a2c901`. The pre-existing untracked Phase 10A report was preserved. This is a source and automated component-test review, not a formal accessibility audit or WCAG conformance claim. No personal database, health record, participant data, real communication, browser harness, deployment or backend/ML suite was used. Existing visual identity and application code were unchanged.

Evidence labels below: **Executed** means an automated component assertion or calculation; **Source** means implementation inspection without rendering; **Unverified** means no direct test was performed; **N/A** means not applicable to this review. React Testing Library/jsdom tests are not rendered-browser, assistive-technology or real-device tests.

## Visual design and responsive layout

**Source:** `frontend/src/style.css` centralizes light/dark color tokens, typography, cards, buttons, forms, labels, icons, panels, notices and errors. Grid tracks use `minmax(0,1fr)` in many places; text wraps; tables have horizontal scrolling; modals have a viewport-relative maximum height and scrolling. Charts provide labels and table/text alternatives in relevant views. The visual effect, chart legibility, color composition and consistency have not been independently assessed by rendering.

**Source:** breakpoints at 1200, 980, 760 and 360 CSS pixels change dashboard columns, sidebar/navigation, form grids and padding. At **320 px**, the 760 and 360 rules apply; at **375 and 390 px**, the 760 rule applies; at **768 px**, the 980 rule applies but mobile navigation at 760 does not; at **1024 px**, the 1200 rule applies; at **1440 px**, the base layout applies. These are CSS rule observations, not evidence of actual layout. The 768 px boundary, long text, chart/calendar cells, dialogs, sticky elements, horizontal overflow and touch-target spacing remain important manual checks.

**Unverified:** none of the six requested widths was rendered in a browser in this phase. No claim is made that any viewport is visually verified or overflow-free. The previously blocked Windows browser harness was not executed or bypassed.

## Accessibility and migraine-sensitive UX

The review used [WCAG 2.2](https://www.w3.org/TR/WCAG22/) as a reference, including contrast minimum, target size minimum and focus visibility/not-obscured criteria, without asserting conformance. Its AA text-contrast minimum is generally 4.5:1 for normal text; AA target-size minimum is 24 × 24 CSS pixels subject to the standard's exceptions.

**Source:** inputs are commonly wrapped in labels and include instructions such as `aria-describedby`; errors and status messages use alert or live-region semantics where implemented. Navigation exposes accessible names and current/expanded state. Modal code uses `role=dialog`, `aria-modal`, an accessible title, Escape handling when not saving, tab boundary handling and focus restoration. Focus-visible outlines, chart labels/tables and textual calendar descriptions supplement color. These are implementation observations, not proof that every screen, focus path or announced message is accessible.

**Executed:** calculated contrast ratios for opaque token pairs from the CSS using WCAG relative luminance: light text `#34473D` on surface `#FBF8F2` **9.37:1**; light muted-readable `#5B6C61` on surface **5.27:1**; light on-primary `#FBF8F2` on `#315B4D` **7.25:1**; dark text `#DCE8DD` on surface `#2B3A35` **9.45:1**; dark muted `#B4C3B8` on surface **6.50:1**; dark on-primary `#202B29` on `#B4CDB9` **8.60:1**. These nominal pairs exceed 4.5:1, but do not establish rendered contrast for overlays, opacity, disabled states, inherited combinations or every component.

**Source:** common controls specify 44–48 px minimum height; attack actions specify larger dimensions, and calendar buttons specify 52 px minimum height. Actual target width, spacing and overlap at narrow widths were not measured. CSS includes `prefers-reduced-motion` and an explicit reduced-motion preference that disable animation and transitions. Attack Mode has a simplified dedicated presentation. This does not establish that the interface prevents or treats migraine.

**Unverified:** actual keyboard focus visibility/obscuration at every viewport, full heading order, all error associations, all target dimensions, zoom/reflow, composited contrast, flashing assessment under rendered conditions, screen-reader announcements and assistive-technology compatibility. Manual keyboard, browser zoom, reduced-motion and screen-reader testing remain required.

## User journeys and Attack Mode

**Executed:** the existing personal-mode component suite covers synthetic/mocked authentication, navigation, dashboard, episode forms and history, calendar, wellness and early symptoms, daily check-ins, insights, contacts, account settings, Attack Mode and forecast-unavailable messaging. Tests assert a variety of loading, empty, error and keyboard/focus states. Coverage is not proof of every end-to-end journey; backend functionality was not rerun in this phase.

**Source and executed component assertions:** Attack Mode provides user-initiated entry/exit, support information and contact selection. Existing tests cover focus restoration, session handling, duplicate-action safeguards, cancellation and mocked consent/location handling. Links prepare user-initiated actions; no real call, message, geolocation or emergency contact occurred. Attack Mode is not a verified emergency-response service. The practical cognitive load and visual comfort of the actual screen remain **unverified** with users and rendered devices.

## Static portfolio demonstration

**Source and executed:** the portfolio fixtures and landing page label records as fictional, describe forecasting as unvalidated and avoid medical advice. The portfolio component tests assert no fetch or browser-storage calls during the covered navigation, reject mutations, reject contradictory configuration and verify no telephone/SMS links or location/share actions in the tested Attack Mode flow. This evidence applies to the tested static mode, not to a deployed instance or all future code paths. No hosted service was accessed or changed.

## Tests and findings

Dependencies were restored only from the local npm cache using `npm ci --offline --no-audit --no-fund --ignore-scripts`; no lockfile or dependency declarations changed. Commands were run in `frontend`, using the supported config runner because the default esbuild config loader encountered an ancestor-directory access denial in Phase 10A:

| Command | Result |
| --- | --- |
| `node node_modules/vitest/vitest.mjs run --config vitest.isolated.config.ts --configLoader runner --maxWorkers=1` | 155 tests passed, 26 files. |
| Same command with `vitest.demo.config.ts` | 25 tests passed, 3 files. |
| Same command with `vitest.portfolio.config.ts` | 8 tests passed, 1 file. |
| Same command with `vitest.readonly.config.ts` | 11 tests passed, 3 files. |
| `git diff --check` | Passed. |

No concrete reproducible UI defect was established through this review; no application fix or regression test was added. No frontend source was modified, so TypeScript and production builds were not repeated; their Phase 10A results are documented separately and are not new Phase 10B executions. No browser-based viewport, screen-reader or manual accessibility result is claimed.

## Remaining acceptance work and changed files

Before final acceptance, use an approved disposable browser environment to inspect 320, 375, 390, 768, 1024 and 1440 px, including 768/760 breakpoint behavior, overflow, charts, modals, sticky content and long labels; test keyboard journeys, focus visibility and restoration, zoom/reflow, reduced motion and actual composited contrast. Conduct appropriate screen-reader and device testing, including the static portfolio and Attack Mode with synthetic fixtures. Preserve the existing restrictions on the blocked Windows harness, PostgreSQL, external communication and personal data. The POSIX-only cross-language and browser checks noted in Phase 10A remain unverified.

Exact new file from Phase 10B: `docs/FINAL_UI_ACCESSIBILITY_VALIDATION.md`. The existing untracked `docs/FINAL_APPLICATION_VALIDATION.md` is preserved. Temporary frontend dependencies were removed after testing. No research, application or lockfile changes were made.
