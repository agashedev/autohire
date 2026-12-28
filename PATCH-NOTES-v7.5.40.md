# AutoHire v7.5.40 — Search coverage expansion

## User issue
The dashboard showed 45 postings found, 30 descriptions retrieved, 30 evaluated and zero suitable jobs. The source audit showed the search adapter only queried 31 hardcoded employer ATS board slugs (13 Greenhouse, 8 Lever, 10 Ashby), with a hard 30-job evaluation shortlist. The 40 Portal Hub entries were navigation destinations, not 40 automated search connectors.

## Changes
- Added keyless RemoteOK and Jobicy remote-job feed connectors, with source attribution retained.
- Added optional Adzuna and Jooble API connectors, enabled only when user supplies API credentials in `.env`. Jooble domain is configurable because regional keys are country-specific.
- Merged/deduplicated aggregator results with direct employer ATS feed results before role relevance ranking.
- Removed the hidden 30-job evaluation ceiling; default evaluation shortlist is 100, configurable from 30 to 250 using AUTOHIRE_EVALUATION_SHORTLIST. The 60-point eligibility/fitment threshold is unchanged.
- Expanded seniority title recognition for AVP/SVP, regional/country/global leadership and lead-level titles.
- Dashboard search status now distinguishes employer ATS board success from aggregator sources and unique source job count.
- Added five mocked regression tests for feed normalization, source requests and direct-posting recognition.
- Updated stale v7.5.35/v7.5.38 test version assertions and corrected launcher test target.
- Server version bumped to 7.5.40.

## Not integrated as automated ingestion
LinkedIn, Indeed, Naukri, IIMJobs, Foundit and similar portals remain portal destinations, not automatic data feeds. This build does not scrape authenticated pages or bypass CAPTCHA/robots/access controls. Adzuna and Jooble require user-provided API keys. More employer ATS boards require validated employer board identifiers; a portal URL alone is not a searchable API.

## Validation boundary
Python compilation and mocked provider tests can validate normalization and error handling. Actual live feed availability, aggregator terms/limits and API credentials must be validated from the user's network before claiming live coverage. RemoteOK/Jobicy should be credited and linked in result cards. No 85–90% scores are fabricated; the existing 60-point threshold and evidence-based evaluation remain.
