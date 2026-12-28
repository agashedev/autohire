# AutoHire source integration audit — v7.5.49

Audit date: 6 December 2026 (code inspection + limited external endpoint checks).

## Important scope note

This audit distinguishes (1) connector code present, (2) external endpoint checked from this environment, and (3) live runtime verified from the user's Windows machine. These are not interchangeable. I cannot honestly mark all 36 employer-board endpoints as individually live-tested from the user's PC; that requires running the diagnostic from that machine. Portal sign-in is not equivalent to a search connector.

## Search connectors implemented in code

| Source | Type | Current audit result | Authentication |
|---|---|---|---|
| Greenhouse public Job Board API | Employer ATS | Implemented; public API documented | No login for published listings |
| Lever public Postings API | Employer ATS | Implemented; public API documented | No login for published listings |
| Ashby public Job Posting API | Employer ATS | Implemented; public API documented | No login for published listings |

Official API references: Greenhouse Job Board API <https://docs.greenhouse.io/job-board>; Lever Postings API <https://github.com/Lever/postings-api>; Ashby Job Postings API <https://developers.ashbyhq.com/docs/public-job-posting-api>.

### Configured employer boards (36 individual board tokens)

| Platform | Board token | Audit status |
|---|---|---|
| Greenhouse | `acurussolutions` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `americaresfoundationinc` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `cleoindia` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `cloudflare` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `coherehealth` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `ethoslife` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `gitlab` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `medallionakafirstlayerai` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `neweratech` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `pingidentity` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `smartrent` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `starrez` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `zenoti` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `bursonglobalcareers` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `monks` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `chargepoint` | Configured in source; not individually live-probed in this audit |
| Greenhouse | `robinhood` | Configured in source; not individually live-probed in this audit |
| Lever | `dutch` | Configured in source; not individually live-probed in this audit |
| Lever | `economicmodeling` | Configured in source; not individually live-probed in this audit |
| Lever | `jumpcloud` | Configured in source; not individually live-probed in this audit |
| Lever | `kobie` | Configured in source; not individually live-probed in this audit |
| Lever | `omnidian` | Configured in source; not individually live-probed in this audit |
| Lever | `pattern` | Configured in source; not individually live-probed in this audit |
| Lever | `paytm` | Configured in source; not individually live-probed in this audit |
| Lever | `valgenesis` | Configured in source; not individually live-probed in this audit |
| Lever | `jobgether` | Configured in source; not individually live-probed in this audit |
| Ashby | `Rosabella` | Configured in source; not individually live-probed in this audit |
| Ashby | `amperos` | Configured in source; not individually live-probed in this audit |
| Ashby | `coderabbit` | Configured in source; not individually live-probed in this audit |
| Ashby | `gainsight` | Configured in source; not individually live-probed in this audit |
| Ashby | `hackerone` | Configured in source; not individually live-probed in this audit |
| Ashby | `kognitos` | Configured in source; not individually live-probed in this audit |
| Ashby | `riveron` | Configured in source; not individually live-probed in this audit |
| Ashby | `second-nature` | Configured in source; not individually live-probed in this audit |
| Ashby | `sentilink` | Configured in source; not individually live-probed in this audit |
| Ashby | `upguard` | Configured in source; not individually live-probed in this audit |

### Aggregators

| Source | Connector status | Credentials | Notes |
|---|---|---|---|
| RemoteOK | Implemented in code; public feed reachable in external check | No key | Live runtime from user's PC still needs confirmation. |
| Jobicy | Implemented in code; endpoint not independently verified in this audit | No key | Web inspection tool could not retrieve endpoint; not proof of outage. |
| Remotive | Implemented in code; endpoint not independently verified in this audit | No key | Web inspection tool could not retrieve endpoint; not proof of outage. |
| Himalayas | Implemented in code; endpoint not independently verified in this audit | No key | Web inspection tool could not retrieve endpoint; not proof of outage. |
| Arbeitnow Germany | Implemented in code; public feed reachable in external check | No key | Live runtime from user's PC still needs confirmation. |
| Arbeitnow UK | Implemented in code; public feed reachable in external check | No key | Live runtime from user's PC still needs confirmation. |
| Adzuna | Conditional connector | ADZUNA_APP_ID + ADZUNA_APP_KEY | Code supports India, US, UK, UAE and Australia; no credentials provided/tested. |
| Jooble | Conditional connector | JOOBLE_API_KEY | Code supports India queries; no credential provided/tested. |

External checks: RemoteOK and both Arbeitnow public feed URLs returned structured job-feed content when inspected. Jobicy, Remotive and Himalayas endpoints could not be retrieved by the external inspection tool; this is recorded as inconclusive, not a confirmed source outage. The runtime code still contains their connectors.

## Portals in Portal Hub — one-by-one disposition

| Portal | Region | Search integration status | Reason / next requirement |
|---|---|---|---|
| Naukri | India | Not integrated | Portal shortcut/session profile only; no authorised listing connector. |
| LinkedIn | Global | Not integrated | No public general job-search API in this product; partner/authorised integration required. |
| Indeed | Global | Not integrated | Login does not feed jobs into AutoHire; authorised publisher/partner route required. |
| IIMJobs | India | Not integrated | Portal shortcut/session profile only. |
| foundit | India | Blocked in observed browser test | User screenshot shows EdgeSuite access-denied response; no listing connector. |
| Shine | India | Not integrated | Portal shortcut/session profile only. |
| TimesJobs | India | Not integrated | Portal shortcut/session profile only. |
| Instahyre | India | Not integrated | Portal shortcut/session profile only. |
| Cutshort | India | Not integrated | Portal shortcut/session profile only. |
| Hirist | India | Not integrated | Portal shortcut/session profile only. |
| Wellfound | Global | Not integrated | Portal shortcut/session profile only. |
| Glassdoor | Global | Not integrated | Portal shortcut/session profile only. |
| ZipRecruiter | US | Not integrated | No connector implemented. |
| Monster | Global | Not integrated | No connector implemented. |
| CareerBuilder | US | Not integrated | No connector implemented. |
| Dice | US | Not integrated | No connector implemented. |
| Built In | US | Not integrated | No connector implemented. |
| Welcome to the Jungle / Otta | UK + Global | Not integrated | No connector implemented. |
| Jora | Global | Not integrated | No connector implemented. |
| JobStreet | APAC | Not integrated | No connector implemented. |
| SEEK | Australia / NZ | Not integrated | No connector implemented. |
| GulfTalent | Middle East | Not integrated | No connector implemented. |
| Bayt | Middle East | Not integrated | No connector implemented. |
| NaukriGulf | Middle East | Not integrated | No connector implemented. |
| eFinancialCareers | Global | Not integrated | No connector implemented. |
| JobsDB | APAC | Not integrated | No connector implemented. |
| Careers24 | Africa | Not integrated | No connector implemented. |
| Workable hosted career sites | Global | Not integrated | Not a single portal; requires company-specific board URL/API access. |

**Key finding:** None of the 28 portal destinations listed above is currently connected to AutoHire's live search pipeline. Naukri/Foundit/LinkedIn/Indeed/IIMJobs/Shine/TimesJobs cards or saved browser profiles do not currently make their authenticated listings searchable. The Portal Hub currently manages browser destinations/profiles only; it is not an authenticated job-data connector.

## Foundit access denied screenshot

The browser screenshot shows an EdgeSuite denial page stating permission to access `www.foundit.in` was denied, with a reference token. This is a site/CDN access denial, not a bad password or a proof of a successful login. Repeated login attempts will not fix an upstream access policy block. The integration must not try to bypass the site's access controls.

## Required next technical work

1. Run an on-device diagnostic for all 36 employer board tokens and each public aggregator URL. Save HTTP status, response type, jobs returned, parse count, errors, and timestamp per source.
2. Add per-source health status in AutoHire: implemented, reachable, returned jobs, zero jobs, blocked, rate-limited, API key missing, parser failure, not integrated.
3. Add supported authorised connectors for portals only where an official API, partner agreement, permitted feed or documented export is available. Browser profile persistence alone is insufficient.
4. Keep search and evaluation separate: show discovered unique jobs, fetched full JDs, evaluated jobs, failed evaluations, and shortlisted results independently.
5. Preserve search results when polling fails; a UI polling exception must not make a completed run appear failed.

## What this audit does not claim

- It does not claim 90% market coverage. The current system cannot measure total vacancies across all portals, private listings, duplicate syndication, and region-specific sources.
- It does not claim every configured ATS board is live/reachable. The 36 tokens are configured in source; a full on-device health sweep is still needed.
- It does not claim user portal sessions are being read by search. They are not currently imported into the discovery engine.
- It does not claim API-key integrations for Adzuna or Jooble are active unless the user configures valid credentials.

## One-click on-device source diagnostic
The package includes `CHECK_SOURCES.bat`. Run it from the extracted AutoHire folder on the Windows PC where AutoHire is installed. It probes each of the 36 configured public ATS board endpoints and each public aggregator endpoint separately, records HTTP/parse status and returned job counts, and writes timestamped JSON + CSV reports under `reports/`. It labels the 28 portal destinations as not integrated rather than attempting login or scraping. Optional Adzuna/Jooble checks run only when their API credentials are configured in the environment. Share the generated CSV/JSON if a per-source runtime report is needed.
