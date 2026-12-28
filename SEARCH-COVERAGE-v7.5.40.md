# AutoHire v7.5.40 — Actual Search Source Coverage

## Automatically queried by live search
| Source | Mode | Credentials | Coverage notes |
|---|---|---|---|
| Greenhouse | Public employer board API | None | Only employer board slugs in `_ATS_BOARDS`; not all Greenhouse employers worldwide. |
| Lever | Public employer postings API | None | Only employer board slugs in `_ATS_BOARDS`; not all Lever employers worldwide. |
| Ashby | Public employer job-board API | None | Only employer board slugs in `_ATS_BOARDS`; not all Ashby employers worldwide. |
| RemoteOK | Public remote-jobs API | None | Remote-only; result source attribution is preserved. |
| Jobicy | Public remote-jobs API | None | Remote-only; result source attribution is preserved. |
| Adzuna | Developer API | `ADZUNA_APP_ID` + `ADZUNA_APP_KEY` | Optional; country queries for India, US, UK, UAE and Australia. |
| Jooble | Regional REST API | `JOOBLE_API_KEY` + `JOOBLE_API_DOMAIN` | Optional; key is country/domain-specific; default domain is India. |

## Portal Hub destinations — not automatic search ingestion
LinkedIn, Indeed, Naukri, IIMJobs, Foundit, Shine, TimesJobs, Instahyre, Cutshort, Hirist, Wellfound, Glassdoor, Monster, and other Portal Hub links are navigation destinations. Their presence in Portal Hub must never be counted as automated search coverage. This build does not scrape authenticated/private pages or bypass CAPTCHA, robots, access controls or portal terms.

## Search/evaluation controls
- Direct employer ATS registry currently contains 31 board slugs (13 Greenhouse, 8 Lever, 10 Ashby).
- The aggregator providers expand beyond those 31 boards.
- The default evaluation shortlist is 100 jobs; set `AUTOHIRE_EVALUATION_SHORTLIST` to a value from 30 to 250.
- The existing 60-point fitment threshold and eligibility hard gates are unchanged.
- No scores are inflated to manufacture 85–90% matches. The score must be supported by the job description and candidate evidence.
- Dashboard progress exposes ATS board success, aggregator names and combined unique source jobs.

## Provider terms and limits
- Jooble's documentation states free API access is limited to 100 requests/day per country key and that each country/domain requires its own key. Use the correct regional key/domain.
- RemoteOK and Jobicy result cards must retain source credit and original source links.
- Remotive is intentionally not included in this aggregator output because its API terms prohibit submitting its listings to third-party job sites/aggregators and require source-link attribution.
- Adzuna credentials are optional; review its current developer agreement and permitted-use terms before any commercial redistribution.

## Remaining coverage gap
No connector can guarantee “every job worldwide.” Public APIs expose only their own indexed inventories, and many employers require an employer-specific ATS board identifier. Additional employer ATS boards should be added only after validating the actual board slug and feed response. Portal destination links are not substitutes for those feeds.
