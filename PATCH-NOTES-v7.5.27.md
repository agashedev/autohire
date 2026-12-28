# AutoHire v7.5.27 — Free Search + Fast-Fail Fix

## Why this release exists
In v7.5.26 the search worker submitted all 8 planned requests to a thread pool at once. Even when two early requests failed with Gemini HTTP 429, the executor context waited for queued/running work to finish. This made a quota failure look like a very long search. Routine job discovery also consumed Gemini Google Search grounding quota.

## Changes
- Job discovery now tries DuckDuckGo HTML search first. It requires no API key and does not consume Gemini model or grounding quota.
- Gemini remains the AI engine for candidate profile/evaluation. Live job discovery does not call Gemini at all, so it cannot consume Gemini model or grounding quota.
- Search is capped at 6 queries per run, with only a rolling 3-request window submitted at once.
- Quota/rate-limit errors trigger an early stop; unstarted work is cancelled rather than queued up.
- Search diagnostics include queries attempted/completed/succeeded/failed, raw results, accepted direct postings, filtered links, unrun queries, and whether quota stopped the run.
- Gemini HTTP timeout reduced from 180 seconds to 25 seconds; key validation uses a 15-second timeout. Free web search requests time out after 12 seconds.
- Existing dashboard and Test Pool evaluation behavior are retained. Test Pool remains explicitly separate from new live job discovery.

## Validation performed
- Python syntax compilation for candidate_profile.py, job_search.py, and server.py.
- Mocked DuckDuckGo HTML parsing and redirect unwrapping.
- Mocked live-search aggregation, direct-posting filtering, deduplication, and diagnostics.
- Simulated provider failures confirm the search worker does not queue the entire query plan at once.
- JavaScript syntax check for the bundled AutoHire page.

## Limitations
DuckDuckGo is a public search page, not a guaranteed job-search API. It may rate-limit or block automated requests, and results vary by region/query. The release does not claim live search success until the user's machine returns actual postings. If public search blocks requests, AutoHire will report that failure rather than pretend that zero results means no jobs exist.

## Setup
Keep your current `.env` file private and copy it into the new v7.5.27 folder. Do not upload or share it. No new Gemini key is required if the existing key remains valid.
