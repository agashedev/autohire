# AutoHire v7.5.42 — Portal Hub simplification and search retrieval fix

## Portal Hub
- Replaced the long portal descriptions with exactly three groups: Indian, Direct, Global.
- Each portal card now shows only the portal name, concise status, and one action.
- Removed the separate `Open job search` action. It only navigated the browser to a portal search URL; it did not feed jobs into AutoHire.
- Status is now `Login` until AutoHire detects a signed-in account indicator once; after that it records a local `.autohire-profile-saved` marker and displays `Profile saved`.
- `Profile saved` means the persistent browser profile was authenticated at least once and retained locally. It does not guarantee the session has not expired.
- Removed the large explanatory blocks and target-search preview from the Portal Hub.

## Important portal integration boundary
- The current portal browser profiles preserve user login state.
- AutoHire's live search engine does NOT yet read/extract jobs from those authenticated portal sessions. The old `Open job search` button was only a navigation shortcut and did not make the portal part of the search engine.
- The UI now avoids implying otherwise. Authenticated portal ingestion needs separate, portal-specific permitted integrations and is not claimed as completed.

## Search discovery
- The screenshot showed 1,436 unique source jobs but only 38 role-matched postings, with 462 rejected by title-family filtering.
- The search adapter and job_search caller capped the returned list at 500. Therefore only the first 500 of 1,436 unique source listings reached the title-family gate; 936 were not processed in that run.
- Increased provider return ceiling to 2,000 and made job_search request the full 2,000. The existing fitment threshold (60) and eligibility rules are unchanged.
- Evaluation shortlist remains 100 (configurable up to 250). The larger retrieval pool allows more candidate-relevant jobs to reach the title-family gate before evaluation.
- No artificial 85–90% scores are generated. Scores remain evidence-based.

## QA boundary
- Static compile, portal UI/session state tests and existing search/eligibility regressions are run for this package.
- Live job-source freshness and authenticated portal extraction remain unverified.
