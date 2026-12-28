# AutoHire v7.5.50 — Search status resilience and source-hub truthfulness

- Fixed a remaining non-string `.replace()` crash in mandatory-gate rendering.
- Deep Match now retries transient status-poll errors instead of immediately resetting the run UI; the server-side run is not cancelled by a temporary poll failure.
- Portal Hub is now a source-coverage checklist, not a misleading login/session manager. It distinguishes actual search connectors from portal destinations that are not connected to live discovery.
- Company research now explicitly distinguishes cached/prebuilt briefs from a fresh research run. Missing research is labelled as not researched yet, not as a failed live search.
- Reworked CHECK_SOURCES.bat diagnostic to probe public endpoints concurrently (12 workers, 8-second timeout) with per-source progress, then write JSON/CSV results.
- No portal login scraping or access-control bypass was added. Portal sessions alone cannot lawfully or technically be treated as listing connectors; each portal requires an authorised feed/API/partner route.

## Verification boundary

Local syntax, regression and packaging checks are run in the build environment. Live Gemini calls, authenticated portal access, and the user's Windows network endpoint checks cannot be claimed as verified here.
