# QA Results — AutoHire v7.5.50

## Changes checked
- Non-string mandatory-gate status is coerced to text before `.replace()`.
- Temporary polling errors retry up to 12 times without cancelling the server-side evaluation.
- Portal Hub is now a coverage checklist, not a login/session manager. Login-only destinations are clearly marked as not connected to live search.
- Company research distinguishes cached briefs from fresh research; absence of a brief is labelled accurately.
- `CHECK_SOURCES.bat` diagnostic now probes configured public endpoints concurrently (12 workers, 8-second timeout) and prints per-source progress before saving JSON/CSV.

## Executed verification
- Python compileall: PASS (one pre-existing SyntaxWarning in `scripts/04_build_tool.py:408`).
- v7.5.50 targeted tests: 6/6 PASS.
- Existing regression suites v7.5.40–v7.5.49: 54 tests PASS (including eligibility, assessment, search normalization, coverage registry, portal hub, dashboard).
- Inline dashboard JavaScript syntax: PASS (3 inline script blocks checked with Node.js).
- Local server smoke: PASS (`/ping` returned version 7.5.50; `/api/search-sources` returned 11 providers and 28 portal destinations).
- ZIP integrity: checked during packaging.

## Not verified / known limits
- No live Gemini API call was made in this build environment.
- No authenticated portal listings were imported. The 28 portal destinations remain **not integrated**; browser login/session state does not provide a permitted job-listing connector.
- Public feed reachability from the user's Windows PC is not proven by this sandbox smoke test. Run `CHECK_SOURCES.bat` there; the timestamped CSV/JSON are the per-endpoint evidence.
- This release does not claim 90% or 100% of all market vacancies. There is no complete public inventory against which to calculate that percentage.
- Company research remains a limited cached library; this release corrects the wording but does not add a new live research provider.
- Search quality and fitment semantic accuracy still require live runs against real postings and a valid AI API key; deterministic regression tests do not prove model accuracy.
