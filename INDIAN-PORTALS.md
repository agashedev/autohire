# Searching Indian job portals with AutoHire (v7.5.57)

## What AutoHire does — and does not do
AutoHire **does not scrape or log in to** Naukri, LinkedIn, Indeed, Foundit, Shine, TimesJobs, IIMJobs, etc.
Those sites forbid automated scraping in their terms, actively block it, and can suspend the account of
anyone who tries. A scraper would also break every few weeks. Instead AutoHire reads their listings through
**licensed search APIs that already index them**:

| Source | What you get | Key needed |
|---|---|---|
| **Google Jobs via SerpApi** | Listings from Naukri, LinkedIn, Indeed, Foundit, Shine, TimesJobs, company sites… with the full job text and every apply link | `SERPAPI_API_KEY` |
| **JSearch (RapidAPI)** | Aggregates Google for Jobs, LinkedIn, Indeed, Naukri… (country = India) | `JSEARCH_API_KEY` |
| **Adzuna India** | Indian listings, many from the big portals | `ADZUNA_APP_ID`, `ADZUNA_APP_KEY` |
| **Jooble India** | Indian listings (in.jooble.org) | `JOOBLE_API_KEY` |
| Employer boards (Greenhouse/Lever/Ashby) + remote feeds | Already included, no key | — |

Each result is tagged with its portal (e.g. "Google Jobs via Naukri"). The same vacancy appearing on several
portals is collapsed into one. The job text comes from the API, so evaluation works even though Naukri/LinkedIn
pages themselves are login-walled.

## Set-up (5 minutes)
1. Create a free account with SerpApi and/or RapidAPI (JSearch) — start with one. Copy the API key.
2. Copy `.env.example` to `.env` (if you have not) and paste the key(s) after `SERPAPI_API_KEY=` / `JSEARCH_API_KEY=`.
3. Restart AutoHire (close the console, run `start.bat`), run a search. Open `http://localhost:8000/api/search-sources`
   in your browser: the API should show status *implemented* and Naukri/LinkedIn/Indeed/… should show
   `coveredViaAggregator: true`. (The current screen may not display that new flag yet.)

## Controlling cost
Both APIs have limited free plans and then charge per request. AutoHire caps requests per search with
`AUTOHIRE_PORTAL_API_MAX_REQUESTS` (default **8**) and caches identical requests for 6 hours
(`AUTOHIRE_FEED_CACHE_TTL`). Lower the cap or set fewer locations (`AUTOHIRE_PORTAL_LOCATIONS`) to spend less.
Check each provider's current limits and prices yourself — they change.

## Honest limitations
* Coverage is **whatever Google Jobs / the aggregator indexes**, not the portal's full inventory. Jobs posted only
  inside Naukri's or Foundit's recruiter system, or behind a login, will not appear.
* Listings can be a few hours to days behind the portal itself.
* Foundit, Shine, TimesJobs, IIMJobs, Instahyre, Cutshort and Hirist have **no public search API**; they only show up
  when Google Jobs happens to index them.
* This was tested offline with mocked API responses. Run one real search with your key and look at the
  "Sources" counts to confirm what your account actually returns.

## Portals with no API — legitimate ways to use them
* Turn on each portal's **email job alerts** for your saved searches (Naukri, LinkedIn, Foundit, Shine all offer them).
  **Built in v7.5.58:** see "Alert import" below.
* Open a job in your own browser (Portal Hub) and paste the job text into AutoHire for an evaluation.


## v7.5.57 — all your providers, and how to verify them
| Provider | Env key | What it gives | Status |
|---|---|---|---|
| **SearchApi `naukri_jobs`** | `SEARCHAPI_API_KEY` | Naukri.com listings directly: title, company, location, experience, salary, skills, link. **No job description text.** | Built from the provider's documented response; offline-tested |
| **SearchApi `google_jobs`** | same key | Full job text + every apply link (Naukri/LinkedIn/Indeed/company site) | Documented; offline-tested |
| SearchApi `linkedin_jobs`, `indeed_jobs` | same key | Off by default (`AUTOHIRE_SEARCHAPI_ENGINES`) | Request/response **not verified** — tolerant mapping |
| **RapidAPI – JSearch** | `RAPIDAPI_KEY` | Google-for-Jobs aggregate, full text | Offline-tested |
| **RapidAPI – LinkedIn Job Search API** (Fantastic.Jobs) | same key | LinkedIn jobs, full text | Host/path from memory of the provider's docs — **verify with `check_portal_apis.py`** |
| **RapidAPI – Naukri Jobs Scraper & API**, **Daily International** | same key | — | **Not pre-wired**: RapidAPI pages need a login, so copy host/path/params from the endpoint's code snippet into `config/portal_apis.json` and set `enabled: true` |
| **Apify** actor | `APIFY_API_TOKEN` | Naukri actor by default (`scrapesage/naukri-scraper`); change in `config/portal_apis.json` | Input fields taken from the actor's public README; output mapped tolerantly |
| SerpApi, Adzuna, Jooble | their keys | as before | as before |

**Naukri jobs have no description text** from SearchApi/Apify (only experience, salary and skills). AutoHire evaluates them as
*partial* (lower confidence). When the same vacancy also comes back from Google Jobs with full text, the full-text row is kept
and the Naukri link is retained as an apply option.

**Terms of service:** SearchApi, RapidAPI "scraper" products and Apify actors collect portal data on your behalf. Their legality and
reliability are the provider's responsibility and can change; portals' own terms restrict scraping. You are choosing to use them — keep volumes modest.

**Verify before trusting:** `python scripts/check_portal_apis.py --raw` makes one small request per provider and prints PASS/WARN/FAIL
and the raw field names (never your keys). Send that output back if anything shows WARN/FAIL.


## Alert import (v7.5.58) — for Naukri, Foundit, Shine, TimesJobs, LinkedIn, Indeed, IIMJobs...
Portal Hub now has a box **"Bring in jobs from Naukri, LinkedIn, Foundit, Shine, TimesJobs, Indeed…"**. No portal login, no scraping:
1. On each portal, turn on **job alerts** for your saved searches. They e-mail you the matching jobs.
2. Paste an alert e-mail (or a list of job links) into the box, or upload the saved e-mail (.eml / .html). Optionally set `IMAP_*`
   in `.env` to let AutoHire read the alert e-mails from your own mailbox (app password, read-only).
3. The jobs are stored in `data/imported_jobs.json` and join your **next live search**: they get the same description fetch and AI
   evaluation, and are de-duplicated against jobs found through the APIs. Links the portal hides behind a login are evaluated from the
   alert text only and marked as partial.


## Does AutoHire see every job on LinkedIn / Naukri / Foundit...? No — and here is how to get close to complete
No tool outside the portals can list *all* their jobs. What AutoHire reaches, from widest to narrowest trust:
| Route | Coverage | Risk to your accounts |
|---|---|---|
| **Portal job alerts → Alert import** (Portal Hub) | Every new job matching the saved search *you* define on the portal (e.g. "operations director" + Remote / Noida / Delhi / Hyderabad / Visakhapatnam / Nagpur / Ahmedabad). The portal itself does the searching and e-mails you the results. **This is the closest to complete coverage.** | None — the portal sends you the e-mail |
| Licensed APIs (SearchApi, JSearch, Google Jobs, Adzuna, Jooble…) | A large share, not all; some portals only partly | None |
| Employer boards (Greenhouse/Lever/Ashby, 36 boards) | Those employers only | None |
| **Capture this page** (opt-in) | Only the page you are looking at in your own signed-in portal window | Low–moderate (see below) |

**Recommended set-up:** on each portal create 3–6 saved searches (your target titles × your cities/remote), switch alerts to *daily*, and import
the e-mails (paste, upload `.eml`, or the optional IMAP read). Run Find & assess afterwards: alert jobs, API jobs and board jobs are merged and de-duplicated.

## Why AutoHire does not search *through* your logged-in account automatically
You asked for AutoHire to keep your LinkedIn/Naukri login and search for you. I deliberately did **not** build that:
* LinkedIn, Naukri, Indeed and others forbid automated searching/scraping in their terms, and detect it. The usual result is a **restricted or
  suspended account** — a real cost for a job seeker whose profile and recruiter messages live there.
* Automated sessions trigger CAPTCHAs/OTP loops, so it would break repeatedly.
* Your saved browser logins stay on your PC (`portal_profiles/`); AutoHire never reads or stores your password.

**What is provided instead:** *Capture this page* (opt-in via `AUTOHIRE_ENABLE_PAGE_CAPTURE=1`). You search in the portal window like normal;
one click reads the single page you are looking at (job links, titles, company, location; plus the full description if a single job is open — this
fixes the "partial description" problem for LinkedIn/Naukri jobs). AutoHire does no clicking, scrolling or paging, enforces 15 s between captures and a daily cap.
It still reads a portal page programmatically, which those portals' terms do not allow — **your risk, keep it occasional.**


## v7.5.64 — getting LinkedIn and Naukri jobs: what works, ranked
No method can *guarantee* every LinkedIn/Naukri job: neither has a public search API (LinkedIn's is partner-only, Naukri's is recruiter-only). In order of reliability:
| # | Route | How it works | Coverage | Account risk |
|---|---|---|---|---|
| 1 | **Paid data APIs** (SearchApi `naukri_jobs` + `linkedin_jobs`, RapidAPI LinkedIn Job Search, Apify Naukri actor) | The provider fetches the portal results for you | Best automatic coverage | None to your account (provider's terms/legality apply) |
| 2 | **Portal job alerts → e-mail → AutoHire** | The portal e-mails every new match for your saved search; paste, upload or connect your mailbox (`IMAP_*`) | Everything the portal's own search matches | None |
| 3 | **Paste a job link** (Portal Hub or Jobs tab → "Assess a job link") | AutoHire reads that one page like a browser and assesses your fit; if the portal shows a login wall you paste the description | One job at a time | None |
| 4 | **Capture this page** (opt-in) | Reads the results page in your own signed-in portal window | Pages you open | Low–moderate |
| 5 | Searching *through your login automatically* | not built | — | High (account restrictions) |

If a paid API returns nothing, the Jobs tab now says why ("Some sources returned problems: …", e.g. out of credits). In v7.5.64 AutoHire also **reserves 35 % of the evaluation slots for jobs from Naukri, LinkedIn, Indeed, Foundit, Shine…** (previously employer boards with long descriptions crowded them out of the AI shortlist).
