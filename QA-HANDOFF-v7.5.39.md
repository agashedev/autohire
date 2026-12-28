# AutoHire v7.5.39 — Independent End-to-End QA Handoff

## Source of truth
This is the complete current source snapshot (v7.5.39). Inspect actual code before trusting historical patch notes. `VERSION` is in `scripts/server.py`.

## Start on Windows
1. Extract the entire ZIP to a writable folder.
2. Double-click `start.bat`.
3. First run creates `.venv`, installs `requirements.txt`, installs Playwright Chromium, and starts `scripts/server.py`.
4. Keep the console open. Open `http://localhost:8000/AutoHire.html`.
5. First run requires internet access. Chromium download is expected because persistent portal browser windows use Playwright. The launcher does not update or replace installed Google Chrome.

## Critical files
- `download/AutoHire.html` — shipped dashboard UI.
- `scripts/server.py` — HTTP server, APIs, evaluation worker and portal routes.
- `scripts/candidate_profile.py`, `scripts/evaluate_candidate.py`, `scripts/job_search.py`, `scripts/jd_fetch.py`, `scripts/candidate_profile_manager.py` — profile, search, evaluation and persistence logic.
- `requirements.txt` — Python dependencies.
- `start.bat`, `scripts/launch-windows.cmd`, `scripts/start-windows.bat`, `scripts/run-server.bat`, `download/start-AutoHire.bat` — Windows launchers.
- `scripts/test_*.py`, `scripts/audit_*.js` — existing test/audit assets.
- `PATCH-NOTES-v7.5.*.md` — historical change notes; claims must be checked against code.

## Must-test scenarios
1. Clean Windows install; first-run package/browser download; successful server startup; second run without reinstall.
2. Existing server on port 8000; port conflict; path with spaces; non-ASCII Windows username; offline/partial dependency install.
3. Portal Hub at 1366x768 and smaller viewports; compact side-by-side cards/table, aligned controls, no long single-column scroll.
4. Each portal open, actual browser process remains alive, profile persistence after close/reopen, sign-in/OTP/CAPTCHA flow; do not claim private job import.
5. Live search: zero, one, 30 results; partial results; malformed/missing score fields; object and string bullet values; polling until terminal state.
6. CV Help: select each eligible job; generate preview; download DOCX/PDF; verify formatting and content. Interview Prep: select each job and confirm actual content appears.
7. Old-job migration: clean install, upgrade over old localStorage/database, zero-result search; no old demo/TaskUs cards reappear. Preserve user-tracked records.
8. Eligibility: US-only vs India, Remote US ambiguous, worldwide/India remote, relocation, sponsorship, personal licence vs managing licensed agents.
9. Security/privacy: loopback binding, Host/Origin checks, upload validation, secret redaction, local profile/SQLite data, XSS/path traversal and external AI data flow.

## Current known limitations
- v7.5.39 requires internet on first run to install Python dependencies and Playwright Chromium.
- Actual third-party portal login, OTP/CAPTCHA and persistent authenticated sessions have not been independently validated in this environment.
- Automated job discovery is not universal portal scraping. Verify actual configured Greenhouse/Lever/Ashby boards and any other connector directly in code.
- Prior documented 27/27 E2E pass was for v7.5.23 against a mock Z.ai server, not v7.5.39.
- Do not include `.env`, API keys, browser profiles, SQLite candidate data or logs in any external handoff.

## Suggested initial checks
Run from the extracted project root (some tests may require optional runtimes or mocks):
```bash
python -m compileall -q scripts
python scripts/test_v7535_portal_cv_prep.py
python scripts/test_v7536_eligibility.py
python scripts/test_v7538_reported_issues.py
python scripts/test_v7532_performance.py
python scripts/test_v7529_ats.py
python scripts/test_v7527_search.py
python scripts/test_search_concurrency.py
python scripts/test_force_restart.py
python scripts/test_validate_key.py
python scripts/test_selfheal.py
```
Record exact output, environment and skipped tests. Never report a test as passed unless it was executed.
