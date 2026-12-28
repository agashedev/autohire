# v7.5.41 targeted QA

- 67 Python files compile; no compile errors. One pre-existing SyntaxWarning in legacy `scripts/04_build_tool.py:408`.
- 8 regression scripts passed: Portal Hub layout/session-state checks, v7.5.40 search coverage, portal/CV-prep flow, reported issue checks, eligibility, shortlist/performance, ATS feed normalization, and search concurrency.
- 3 embedded dashboard JavaScript blocks pass `node --check`.
- ZIP integrity checked after packaging.
- Not verified: launch of Indeed on the user's Windows PC, successful Indeed authentication, authenticated portal state detection for every site's UI, live job scraping from signed-in portals, live APIs with the user's keys. This cannot be tested from the source build environment.
- Portal state is conservative: "signed in" only when a sign-out/logout indicator is detected; otherwise it reports login required, browser open but not verified, saved profile, or not connected.
