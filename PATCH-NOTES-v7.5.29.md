# AutoHire v7.5.29 — Direct ATS Feed Search

## Main change
Replaced DuckDuckGo HTML scraping with direct public employer ATS job-board APIs.
Live discovery no longer depends on Gemini Search grounding or search-engine HTML.

## Sources
- Greenhouse public Job Board API: boards-api.greenhouse.io
- Lever public Postings API: api.lever.co
- Ashby public Job Posting API: api.ashbyhq.com

The board registry is derived from actual Greenhouse, Lever and Ashby employers
already present in this package's fetched-job corpus:
- Greenhouse: 13 boards
- Lever: 8 boards
- Ashby: 10 boards

The APIs are queried server-side, with bounded concurrency and request timeouts.
Results are normalized to AutoHire's existing job schema, filtered against the
candidate's role query, deduplicated, and passed into the existing JD fetcher and
Gemini evaluation pipeline.

## Behavior changes
- One aggregated ATS-feed pass per live Deep Match run (not six repeated full scans).
- No DuckDuckGo HTML scraping.
- No Gemini credits consumed for discovery.
- Search diagnostics include boards attempted/succeeded/failed and feed jobs received.
- Test Pool remains unchanged and is still explicitly separate from fresh live jobs.
- Dashboard refresh stability changes from v7.5.28 are retained.

## Validation performed
- All active Python files compile.
- Unit tests cover Greenhouse, Lever and Ashby normalization.
- Tests cover unlisted Ashby roles, dedup-compatible direct URLs and aggregated
  search_jobs integration with mocked feed responses.
- JavaScript inline syntax checks run on the dashboard HTML.
- Archive structure and version markers checked.

## Limitation
This environment cannot perform live outbound HTTP requests, so real employer
feed reachability from the user's Windows network is not certified here.
The integration uses documented public endpoints and does not fabricate job
rows. Any unavailable employer board is reported in source diagnostics.

Reference documentation: Greenhouse/Lever/Ashby public board endpoints are described in the ATS endpoint reference (https://github.com/Mersetti/ats-job-board-apis); Greenhouse and Lever endpoint patterns are independently corroborated by current API guides. This build uses the known board slugs already represented in AutoHire's own fetched-job corpus rather than guessing a universal search endpoint.
