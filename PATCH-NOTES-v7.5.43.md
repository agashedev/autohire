# AutoHire v7.5.43 — Portal selection and evaluation throughput

## Portal Hub
- Portal Hub now lists only seven user-login portals explicitly named by the user: Naukri, Foundit, IIMJobs, Shine, TimesJobs, LinkedIn and Indeed.
- Indian group: Naukri, Foundit, IIMJobs, Shine, TimesJobs.
- Global group: LinkedIn, Indeed.
- Removed direct/public sources and unrelated portal destinations from the login UI: RemoteOK, Jobicy, Adzuna, Jooble, Greenhouse, Lever, Ashby and other aggregators/direct ATS destinations remain search sources where supported, not login cards.
- No need to create accounts on portals the user does not use. No need to log out of a working portal.
- The dedicated persistent AutoHire profile is separate from the user's regular Chrome profile. A sign-in in the regular Chrome profile does not automatically transfer to the AutoHire profile unless the same persistent profile was already used.
- Explicitly clarified in UI that saved browser profiles are not yet imported into the live job index. No claim that authenticated portal data is currently searched.

## Search throughput and relevance
- Evaluation concurrency changed from 3 to 8 workers by default; configurable via AUTOHIRE_EVALUATION_WORKERS (1–8).
- Evaluation progress now updates in completion order with `as_completed`; a slow first job no longer blocks visible progress for other completed jobs.
- Expanded title-family vocabulary with adjacent leadership equivalents: client services, customer support/care, commercial/revenue operations, workforce, fulfilment, business enablement and transformation.
- The 60-point fitment threshold and eligibility hard gates are unchanged.

## Honest coverage statement
- Authenticated Naukri/Foundit/IIMJobs/Shine/TimesJobs/LinkedIn/Indeed session pages are not yet ingested into job search. Browser profiles are persistent login containers only.
- Live search continues to use configured public Greenhouse/Lever/Ashby boards plus RemoteOK/Jobicy and optional Adzuna/Jooble keys.
- No live external API or Windows portal authentication test was performed during packaging.
