# AutoHire v7.5.57 — multi-provider Indian job-portal integration

New: `scripts/portal_apis.py`, `config/portal_apis.json`, `scripts/check_portal_apis.py`, `scripts/test_v7557_portal_apis.py`.

* **SearchApi** `naukri_jobs` (Naukri directly) + `google_jobs` (full text) — schemas taken from SearchApi's documentation; `linkedin_jobs` / `indeed_jobs` optional and unverified.
* **RapidAPI**: one `RAPIDAPI_KEY` serves JSearch and the LinkedIn Job Search API; any other RapidAPI product (Naukri Jobs Scraper & API, Daily International, ...) is declared in `config/portal_apis.json`.
* **Apify**: runs a configurable actor (default a Naukri actor) via the sync-run endpoint.
* Shared hard budget `AUTOHIRE_PORTAL_API_MAX_REQUESTS` (default 16); keys never appear in errors/logs; auth in headers.
* When two providers return the same job, the row with the full description is kept and other portal links are retained as apply options.
* Source registry (`/api/search-sources`) lists the new providers and whether each is configured.
* Version 7.5.57; 24/24 test files pass (offline, mocked).

**Not verified live** (no network/keys in the build sandbox): every request against the real services. Run `python scripts/check_portal_apis.py --raw`.
