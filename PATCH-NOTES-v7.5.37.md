# AutoHire v7.5.37 — Portal Hub + workflow reliability repair

## Changes
- Redesigned Portal Hub into three compact groups: India-focused, Global & remote, and Direct employer ATS.
- Added portal search/filter, responsive 4-column desktop cards, aligned action buttons, session indicator dots, and condensed session text. The 36-portal catalogue is visible in grouped grids instead of one long single-column list.
- Reworked persistent portal browser startup so a failed first page navigation does not close the browser context. Browser startup output is written to `portal_logs/<portal>.log`.
- Portal launch now checks whether the browser process exits immediately and returns a visible error instead of falsely reporting “Browser opened”.
- Removed the hard-coded demo/old job snapshot from the shipped dashboard and moved discovered-job persistence to a new storage key. Old TaskUs/demo cards and stale v1 cache are not loaded on a fresh v7.5.37 start.
- Normalized score dimensions on live Deep Match jobs and made dashboard rendering tolerate missing score fields. This fixes the `roleFit` undefined poll crash.
- CV Help and Interview Prep selectors are rebuilt after live results merge; their selection handlers now surface errors in the UI instead of silently leaving blank panels.

## Verification
- 64 Python files compile.
- Embedded JavaScript syntax: 3 executable script blocks pass Node `--check`.
- Regression tests: portal/CV/Prep 14 passed; eligibility 6 passed; performance 5 passed; ATS feeds 8 passed.
- ZIP integrity checked.
- Live third-party portal login was not tested from this build environment; the portal launcher now reports startup failures instead of claiming success.
