# AutoHire v7.5.47 — Search source coverage registry

## Discovery additions
- Added Remotive's public remote-jobs API as an independent source.
- Added Remotive to provider reporting so it is visible in run diagnostics.
- Existing direct employer ATS feeds remain Greenhouse, Lever and Ashby across the configured employer board corpus.
- Existing public aggregators remain RemoteOK, Jobicy, Himalayas, Arbeitnow Germany and UK.
- Adzuna and Jooble are conditional and are only queried when their respective API keys are present.

## Search Coverage checklist
- Added GET /api/search-sources with a source registry derived from the actual configured ATS board slugs and implemented provider connectors.
- Portal Hub now shows three checklists: sources currently searched, portals not currently searched, and portals requiring user login / authorised integration.
- The inventory explicitly states that saved portal browser profiles are not yet ingested by live search.
- Distinguishes active public connectors from optional key-based integrations and login-only destinations.

## Important scope statement
This release adds one public aggregator adapter and source transparency. It does not claim that AutoHire now searches all job portals. LinkedIn, Indeed, Naukri, IIMJobs, foundit, Shine, TimesJobs and other portal listings are not yet imported via authenticated sessions. Some ATS APIs require employer-specific board identifiers; a public endpoint is not a global directory of every employer using that ATS.
