# AutoHire v7.5.35 — Connected Portal Sessions + CV/Interview Integration Fix

## Fixes
- v7.5.34 created new Deep Match job objects without `discoveredAt`, then filtered all new jobs out because the cleanup required that timestamp. New records now get a timestamp immediately and survive cleanup.
- Full JD text, source, location, posting date and discovery date are now copied from the search/fetch worker into the evaluated result and shared job record.
- CV Help and Interview Prep selectors rebuild when their tabs are opened. Both features use the same `JOBS` record and its full JD evidence.
- The live result merge updates selectors and the main job dashboard.

## Connected Portal Workspace
- Added 36 portal destinations across India, international, remote and specialist categories.
- Added a dedicated persistent browser profile per portal. Sign in directly in the opened browser; OTP/CAPTCHA remain user-controlled.
- Added server routes: `POST /api/portals/open`, `POST /api/portals/navigate`, and `GET /api/portals/status`.
- Search links open inside the same persistent portal profile, retaining its login state.
- Uses installed Microsoft Edge or Chrome; falls back to Playwright Chromium if available. Playwright Python driver is installed automatically on first launch if missing.
- No portal passwords are collected. Browser profiles are local and excluded from the ZIP.

## Important access boundary
Persistent login enables convenient portal access, but does not grant permission to scrape private/restricted pages. Automatic job ingestion remains through public ATS feeds or authorised integrations. Portal-specific automation must follow each site's terms and access controls.

## QA completed
- 10 focused v7.5.35 tests passed.
- 8 ATS integration tests passed.
- 5 performance/matching regression tests passed.
- Runtime JavaScript harness passed: new live job retained, old snapshot removed, CV Help and Interview Prep selectors populated, full JD retained.
- All 7 inline JavaScript blocks passed `node --check`.
- Python compilation passed.
- ZIP integrity checked after packaging.

External portal logins, OTP flows, and authenticated pages were not live-tested because they require the user's accounts and browser session.
