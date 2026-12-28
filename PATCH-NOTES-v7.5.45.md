# AutoHire v7.5.45 — Search coverage and fitment consistency

## Discovery coverage
- Added public job feeds: Himalayas (10-page recent feed), Arbeitnow Germany and Arbeitnow UK, alongside RemoteOK and Jobicy.
- Optional Adzuna searches are now issued separately across India, US, UK, UAE and Australia for up to three role query variants per country.
- Optional Jooble API searches use separate role variants.
- Preserved source attribution and per-provider request/success/raw/normalized counts.
- Removed the brittle hard title-family exclusion from the discovery candidate pool. Discovered jobs are ranked by title-family relevance and evaluated; final eligibility/fitment gates still decide the result.
- Increased default evaluation shortlist to 150 and parallel JD retrieval to 16 workers. This broadens assessed coverage while reducing serial wait time.

## Fitment consistency fix
- Bumped evaluator cache version to eval-v5 to invalidate old results.
- Added explicit candidate target role families: Operations, CX/Customer Operations, Customer Success, Sales/Revenue Operations, Transformation/Process Excellence and BPO/BPM leadership.
- Customer Success/CX roles are no longer automatically rejected solely because they are not labelled BPO/contact-centre; actual responsibilities and documented evidence determine the result.
- Added normalization for legacy score field names into the seven current dimensions.
- If the model omits score dimensions, AutoHire now marks the evaluation as failed / not evaluated and retries; it no longer silently displays a fabricated 0%.
- No match score is hardcoded or raised to meet a target. Scores remain evidence-based and eligibility gates still apply.

## Limitations
- Public feed coverage is broader but cannot establish a guaranteed 90% of all vacancies across all portals.
- Authenticated portal pages are not yet ingested into the search index; the Hub's saved profiles do not automatically import private portal listings.
- Adzuna/Jooble require valid API credentials; no live credentials/API calls were tested during this build.
