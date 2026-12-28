# AUTOHIRE — PRODUCT PURPOSE, OBJECTIVES & FUNCTIONAL REQUIREMENTS

**Document type:** Product requirements / functional north star  
**Applies to:** All AutoHire versions, developers, AI agents and contractors  
**Status:** Living requirements baseline; verify implementation against the current repository.

## 1. Product vision

AutoHire is intended to be a unified, AI-assisted job-search and application management platform. It should perform most of the repetitive work a senior job seeker normally does manually: discover vacancies, retrieve descriptions, assess fit and eligibility, prepare truthful application material, research employers, prepare for interviews, and track applications. It is not merely a job-board scraper, resume generator or static dashboard.

The intended end-to-end journey is:

**Candidate profile/master resume → multi-source job discovery → normalization and deduplication → full job-description retrieval → fitment assessment + separate eligibility assessment → shortlist/exclusion → tailored resume and cover letter → company research and interview preparation → human approval → application submission through permitted means → application tracking and analytics.**

## 2. Product goals

- Broad, practical coverage of Indian and international vacancies from job portals, company career pages, supported ATS boards and aggregators.
- Current, real vacancies with source URLs, dates and provenance.
- High-quality semantic assessment based on the complete job description and candidate evidence, not simplistic keyword overlap.
- Explicit distinction between capability fit and legal/geographic/operational eligibility.
- One consistent vacancy and assessment record shared across all modules.
- Accurate, ATS-friendly and professionally formatted application documents.
- Useful employer intelligence and interview preparation grounded in real company/job information.
- Transparent portal integration status and search-source health.
- Reliable Windows startup, shutdown, configuration persistence and data preservation.
- Human control over final application submission.

## 3. Candidate profile and search defaults

The application should support a configurable candidate profile containing resume(s), work history, responsibilities, achievements, education, certifications, skills, tools, industries, leadership/team scale, salary expectations, location preferences, work-authorisation information when voluntarily supplied, and other job constraints. Do not hard-code personal details into application logic.

### Target roles (initial profile)

- Director – Operations; VP – Operations; Head of Operations; COO.
- Director – Customer Experience; Head of Customer Success.
- Director – Sales Operations; Head – Business Transformation.
- Equivalent senior leadership roles aligned to operations, CX, BPM/BPO, customer success, sales operations and transformation.

### Industry coverage

BPO/BPM, CX, Customer Success, SaaS, Fintech, BFSI, Insurance, Travel, Retail, Telecom, Healthcare and Automotive.

### Location preferences (configurable; historical priority order)

Remote, Hybrid, Noida, Delhi, Nagpur, Raipur, Visakhapatnam, Ahmedabad, Baroda, Surat and Hyderabad. Also consider international opportunities. A remote designation must not be treated as globally available unless the employer confirms country eligibility.

### Search exclusions / filters

Exclude pure software engineering and junior individual-contributor roles unless the user changes these preferences. Support salary filtering; historical target was generally ₹50 LPA+ with resume CTC represented as ₹57 LPA. These are preferences, not universal hard-coded rules.

## 4. Job source discovery and coverage

### Source categories

1. Indian job portals: Naukri, Foundit, IIMJobs, Shine, TimesJobs and other relevant sources.
2. Global portals: LinkedIn, Indeed, Glassdoor, ZipRecruiter, Monster and other relevant sources.
3. Employer career sites and ATS platforms: Greenhouse, Lever, Ashby, Workday, SmartRecruiters, iCIMS, SuccessFactors and others where permitted.
4. Aggregators: Adzuna, Jooble, Remote OK, Himalayas, Jobicy, Arbeitnow and regional equivalents.

This is an extensible list, not a claim that every source is currently integrated. Access must use permitted APIs, public feeds, authorised connectors or user-authorised workflows. Respect each site's terms, access controls, rate limits and privacy rules. Do not bypass CAPTCHA, MFA or authentication barriers.

### Required search behavior

- Search multiple sources in one run and continue when an individual source fails.
- Support India and international searches, role/title/keyword/industry filters and remote/hybrid/on-site distinctions.
- Retrieve full job descriptions wherever possible.
- Record source, original URL, source job ID, employer, title, location, work mode, posting date (if known), retrieval timestamp and retrieval status.
- Distinguish newly discovered, previously known, updated, expired and stale vacancies.
- Show last search time, duration, source coverage, jobs retrieved, unique jobs after deduplication and descriptions retrieved.
- Support quick live search and deeper/longer search runs. Do not silently cap results or report incomplete work as complete.
- Use source-specific timeouts, bounded retries, concurrency limits, response-size controls and clear error reporting.

## 5. Canonical job identity and deduplication

A vacancy must have one canonical internal ID even if it arrives from multiple feeds or URL formats. Normalize URLs (remove tracking parameters where safe), compare source IDs, employer/title/location and other stable attributes, and retain all source provenance as aliases.

Deduplicate before categorization and before computing dashboard counts. One canonical job must appear in exactly one primary disposition at a time. It must not appear in both the suitable results and eligibility-excluded list. Similar-looking but genuinely different requisitions must not be merged incorrectly. Keep an auditable record of merge decisions and allow correction.

## 6. Candidate profile and master resume

Maintain a central, editable candidate profile and master resume. Support multiple resume versions if needed. Preserve original files. Store facts and evidence separately from generated wording. Never invent job history, employer names, dates, qualifications, certifications, skills, metrics, achievements or licences. Ask for clarification or mark unknown when evidence is missing.

## 7. Fitment assessment engine

Evaluate each job against the candidate's actual evidence and the full job description. Consider: relevant experience; functional and industry experience; leadership and team scale; operational complexity; strategic/business ownership; CRM/tools/technology; automation and transformation; education/certifications; seniority; and salary alignment where known.

Every assessment must provide:

- A calibrated overall fitment score (0–100) or an explicit unassessed/error state.
- A recommendation such as Strong Match / Apply / Consider / Skip.
- Confidence level and evidence quality.
- Matched requirements with supporting candidate evidence.
- Missing or weak requirements and material risks.
- A concise explanation understandable to the user.
- Assessment engine/model/version and timestamp for reproducibility.

Do not award near-perfect scores based on title or keyword matches alone. Do not return 0% merely because equivalent experience uses different wording. Calibrate scores against representative test cases and compare score explanations to the underlying evidence.

## 8. Separate eligibility assessment

Eligibility is independent from fitment. Check mandatory requirements such as country of residence, work authorisation, location restrictions, relocation, language, mandatory licences/certifications and other explicit legal or employer constraints.

Use these states:

- **Confirmed eligible:** evidence supports meeting stated mandatory requirements.
- **Likely eligible:** no evident blocker, but one or more details need confirmation.
- **Unclear:** insufficient information to determine.
- **Not eligible:** a clear mandatory requirement is not met.

Explain the exact condition and evidence. Do not infer work authorisation or licence status. Do not confuse managing licensed employees with personally holding a licence. A previous/surrendered licence must never be represented as current. If a role is remote but restricted to a particular country, explain that restriction.

A high fitment score can coexist with ineligibility. Eligibility-excluded vacancies should be retained with reasons but shown separately and not duplicated in suitable results.

## 9. Results classification and job details

Primary dispositions should include Strong Match, Apply, Consider, Skip and Excluded by Eligibility. Keep classification mutually exclusive and auditable. Users can change their personal action (save/apply/skip) without corrupting the system's fitment or eligibility assessment.

Each job detail view should show title, company, location, work mode, source and source link, posting/retrieval dates, full description, fitment score, eligibility status, recommendation, confidence, matched evidence, gaps, salary information if available, assessment explanation and assessment timestamp.

## 10. Shared data across modules

Jobs, Dashboard, CV Help, Interview Prep, Company Research, Saved Jobs and Application Tracking must reference the same canonical job ID. A job discovered or assessed in Live Search must become available in the relevant downstream modules without manual re-entry.

Counts and status must reconcile across modules. Do not allow stale sample jobs, prior search runs or disconnected caches to appear as current results. Sample/demo data must be clearly labelled and isolated from production data, saved jobs and application history.

## 11. CV Help / resume tailoring

For each selected suitable vacancy, generate a tailored resume from the master resume and job description. Improve relevance, order, summary, skills and experience bullets while preserving factual accuracy. Use natural keywords; avoid keyword stuffing. Maintain ATS-readable structure and professional formatting. Correctly render contact details, summary, competencies, experience, education, certifications, projects, achievements and technical skills.

Provide PDF and DOCX downloads. Preserve the master resume and record the target job, generation date and version of each tailored document. Validate document structure and rendering before marking a document ready.

## 12. Cover letters

Generate a role- and company-specific cover letter using verified employer/job details and candidate evidence. Avoid generic filler and invented claims. Provide PDF and DOCX downloads and associate the letter with the canonical job record.

## 13. Interview preparation

For each selected job, generate role-specific, functional, leadership, behavioural, situational, scenario-based and strategic questions. Provide suggested answers grounded in the candidate's actual experience, identify likely concerns/gaps, and suggest thoughtful questions for the interviewer. Include relevant company and industry context with sources.

## 14. Company research

Research each employer using reliable public sources. Where available, capture company overview, business model, products/services, industry, locations, scale, leadership, recent developments, public financial/business performance, culture/work environment, competitors, challenges and reasons relevant to the vacancy. Provide source links and dates. Clearly mark unavailable or unverified information. Do not generate the same generic research text for every company.

## 15. Portal Hub

Provide a clean hub for Indian, global and direct/company/ATS sources. Distinguish these statuses explicitly:

- **Login saved:** user-authorised browser session/profile is stored.
- **Search connected:** a working, permitted connector retrieves vacancies from this source.
- **API required:** connector exists or is planned but needs the user's API credentials.
- **Not integrated:** no working search connector currently exists.
- **Error / temporarily unavailable:** connector exists but the latest check failed.

A saved login does not mean search is connected. Opening a portal does not import its vacancies. Show the last successful check and the source's actual capabilities. Never claim integration based on a portal name appearing in the UI.

## 16. Application preparation, submission and tracking

Support saved jobs, Apply/Consider/Skip user decisions, tailored document selection, application question preparation, application date/status, follow-up reminders, interview stages, notes, rejection and offer outcomes. Prevent duplicate applications to the same requisition.

The agreed MVP requires explicit human approval before final submission. Use automated form assistance only where permitted. Never submit without approval or bypass access controls.

## 17. Dashboard and analytics

Show reconciled counts for total unique jobs, new jobs, evaluated jobs, Strong Matches, Apply, Consider, Skip, eligibility exclusions, saved jobs, applying, applied, interviews, rejections and offers. Search diagnostics should include run timestamp/duration, sources attempted/succeeded/failed, raw results, unique results, descriptions retrieved, evaluated records and errors. Define each metric clearly and calculate it from canonical records, not unrelated files or stale counters.

## 18. Performance, resilience and user feedback

Show clear progress for profile, search, fetch, deduplication and evaluation stages. Provide cancellation. Prevent overlapping duplicate runs unless explicitly supported. Retain partial results when one source or stage fails. Use bounded retries and timeouts. Avoid blocking the UI. Show actionable errors and safe fallbacks. Search should not appear complete while evaluation is still running.

## 19. AI providers and configuration

Basic application startup and non-AI functions should work without a paid AI key where technically possible. AI-dependent functions must clearly indicate when a provider/key is required. Support local AI where practical and optional external providers. Do not require Z.ai CLI or complicated manual setup. Persist configuration securely so the user does not need to paste a key every restart. Never bundle credentials. Provide `.env.example` only.

## 20. Windows installation and lifecycle

Provide a simple one-click Windows launcher and a reliable stop mechanism. Startup should validate prerequisites and report clear errors. Shutdown must stop only AutoHire-owned processes and all child processes: web server, Python workers, Playwright workers and Node drivers. Avoid orphaned processes and locked project folders. Test shutdown after normal close, cancellation, failed startup and interrupted search.

The app should be self-contained per release and must not depend on hidden files from a previous version. Preserve user configuration and data during upgrades with backup and migration checks.

## 21. Security, privacy and compliance

Use permitted APIs, feeds and authorised user sessions. Respect source terms, rate limits, robots/access restrictions and privacy obligations. Protect credentials, cookies, resumes and personal data. Never place secrets in logs or distributable ZIPs. Provide user control over stored data. Do not bypass CAPTCHA/MFA or security controls.

## 22. Testing and quality requirements

Minimum test layers:

1. Unit tests for normalization, canonical IDs, deduplication, fitment, eligibility, scoring, classification and document generation.
2. Integration tests for source adapters, persistence, search orchestration, assessment pipeline and shared module queries.
3. API/UI tests for actual routes and user-visible workflows. Do not assume `/` is the app route; test the configured routes.
4. End-to-end tests from search through results, CV Help, Interview Prep and application tracking.
5. Failure tests for missing API key, source timeout, malformed/oversized response, empty job description, AI provider failure, partial search, cancellation and duplicate runs.
6. Lifecycle tests for one-click startup, browser close, console close, stop action, child-process cleanup and folder unlock.
7. Upgrade tests for existing data/configuration preservation and rollback.
8. Package audit for missing assets, stale files, secrets, hard-coded paths and hidden dependencies on prior versions.

A syntax scan or a few unit tests must never be reported as full end-to-end verification. QA reports must identify environment, version, test count, passed/failed/skipped tests, evidence and limitations.

## 23. Release acceptance criteria

A release is acceptable only when the changed behavior works in the actual application; tests cover success and failure paths; data is consistent across modules; duplicate jobs are absent; fitment and eligibility are separately explained; portal statuses are truthful; documents are valid and formatted; dashboard numbers reconcile; startup/shutdown are tested; user data is preserved; secrets are excluded; and release documentation accurately describes what is and is not implemented.

## 24. Product principle

**Accuracy and trust are more important than impressive-looking counts.** It is better to report 40 real, unique, correctly assessed vacancies than 400 duplicated, stale, fabricated or unassessed records. Coverage should expand without sacrificing evidence, reliability, transparency or user control.
