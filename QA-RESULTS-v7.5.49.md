# QA results — AutoHire v7.5.49

## Passed
- 8 legacy regression suites (assessment, source inventory, eligibility, fitment, coverage, portal UI).
- 1 new dashboard/registry suite (5 assertions).
- Python compilation: 74+ Python files; no compile errors.
- Inline dashboard JavaScript: all 3 inline scripts passed Node syntax validation.
- ZIP integrity checked after packaging.

## Verified code corrections
- `esc()` now string-coerces numeric/null/object-like values before calling `.replace()`. This addresses the exact class of `TypeError: s.replace is not a function` seen in the user's screenshot.
- Polling and timestamp rendering also coerce timestamps safely.
- Summary cards now count Jobs, Saved, Applying, Applied and Skipped.
- Search source and portal destinations are shown as distinct categories; portal profile status is not presented as proof of search integration.

## External source checks
- Public API documentation was checked for Greenhouse, Lever and Ashby.
- External inspection returned structured feed content for RemoteOK and both Arbeitnow endpoints.
- Jobicy, Remotive and Himalayas endpoint inspections were inconclusive in this environment.
- All 36 employer ATS board tokens are present in code; they were not individually probed from the user's Windows machine in this QA run.
- No authenticated portal data was imported from LinkedIn, Indeed, Naukri, Foundit, IIMJobs, Shine or TimesJobs. The user's Foundit screenshot shows an EdgeSuite access-denied page.

## Important limitation
This is not proof of market-wide coverage or 90% vacancy capture. A full endpoint-by-endpoint runtime diagnostic must run on the user's PC to establish per-board reachability, HTTP response, parse counts and errors.

- Added `CHECK_SOURCES.bat` + `scripts/source_health_check.py` for a per-endpoint diagnostic on the user's Windows network; this environment did not execute that Windows/network sweep.
