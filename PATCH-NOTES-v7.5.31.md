# AutoHire v7.5.31 — Match quality, discovery breadth and workflow integration

## Fixes
1. Expanded each live ATS feed scan from 10 to a maximum of 500 matching postings. The scan still covers only configured employer boards, not the entire internet.
2. Combines all inferred title families into the discovery query and applies a candidate seniority/role-family title gate before JD fetch and AI evaluation to avoid obvious junior/unrelated roles.
3. Corrected displayed fit score to use the evaluator's authoritative `matchScore` first; `adjustedFitScore` is explicitly labelled as potential fit after tailoring and never replaces the raw fit score.
4. Only eligible, evaluated jobs scoring 50 or higher are displayed as recommendations. Lower-scoring/ineligible/failed results are hidden from the recommended list.
5. Accepted live results are saved in browser local storage and added to the CV Help and Interview Prep selectors. Existing preloaded jobs remain available.

## Actual source coverage (not aspirational)
Active automated discovery in this build: public Greenhouse, Lever and Ashby feeds from the 31 configured employer boards in `scripts/candidate_profile.py`.

The earlier portal roadmap was: LinkedIn, Indeed, Google Jobs, Naukri, IIMJobs, Greenhouse, Lever; then We Work Remotely, Himalayas, Remote OK, Remotive, Working Nomads, Wellfound, Remote.co; then Adzuna, Jooble, Foundit, Shine, Glassdoor, Ashby and Workday. India-focused priorities also included Instahyre and TimesJobs.

LinkedIn, Naukri, Indeed, IIMJobs, Foundit, Shine, Instahyre, TimesJobs, Glassdoor, Adzuna, Jooble, Google Jobs and remote boards are NOT active automated connectors in this build. Their URL patterns may be recognized by the JD fetcher, but that is not the same as searching those portals. No login-protected scraping or false source claims are made.

## QA
Automated tests cover ATS normalizers and the aggregated search adapter. Python compilation, inline JavaScript syntax, archive integrity and selector integration checks are included. Real outbound source availability is environment-dependent and is not claimed as tested here.
