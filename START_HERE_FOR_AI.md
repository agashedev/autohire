# START HERE — AUTOHIRE AI / DEVELOPER HANDOFF

**Mandatory reading before making any change to AutoHire.**

AutoHire is a long-running product project, not a disposable demo. Any AI assistant, developer, coding agent, reviewer or vendor receiving this repository must read this file and `docs/AUTOHIRE_PRODUCT_REQUIREMENTS.md` before inspecting, editing, refactoring or generating code. Then read `docs/AUTOHIRE_KNOWN_ISSUES_AND_ACCEPTANCE.md` and the current version's patch notes / QA reports.

## 1. Mission

Build a dependable, AI-assisted, end-to-end job-search and application workspace. It should discover relevant vacancies from a broad range of permitted sources, assess each vacancy accurately against the candidate profile, distinguish job fit from eligibility, prepare truthful application documents, research employers, prepare interviews, and track applications. It must be usable by a non-technical Windows user. It must not merely display mock results or claim integrations that do not work.

## 2. Non-negotiable working rules

1. **Understand before editing.** Read the product requirements, known-issues register, repository structure, current README, patch notes, and QA reports first. Trace the real execution/data flow before changing code.
2. **Inspect the actual source.** Never assume an earlier version, memory, screenshot, patch note, or another AI's claim describes the current implementation. The code and reproducible tests are the source of truth.
3. **Do not regress working features.** Preserve existing capabilities and user data. Make focused, reversible changes. Explain migrations and provide backup/rollback steps.
4. **No fake functionality.** Never label a portal connected, logged in, searchable, or integrated unless that exact capability is implemented and tested. Never invent jobs, scores, company research, citations, application statuses or successful actions.
5. **No silent failure.** Surface errors with source, stage, reason, timestamp and safe fallback. If assessment fails, mark it as failed/unassessed—not as a fabricated score.
6. **One vacancy = one canonical record.** Deduplicate across feeds and formats before categorisation. A vacancy must never appear simultaneously in suitable results and eligibility-excluded results.
7. **One shared data truth.** Dashboard, Jobs, CV Help, Interview Prep, saved jobs and application tracking must use the same canonical job IDs and consistent assessment records. Do not create disconnected copies.
8. **Separate fitment and eligibility.** A high capability match can still be ineligible due to country, work authorisation, location, licensing or other mandatory conditions. Never collapse these into one score.
9. **Truthful evidence.** Scores and explanations must point to job-description/profile evidence. Do not invent qualifications, experience, metrics or achievements in tailored documents.
10. **Human approval before submission.** Prepare applications and autofill only where permitted, but never submit an application without explicit user approval. Do not bypass CAPTCHA, MFA, access controls or site restrictions.
11. **Windows simplicity is a product requirement.** The user expects one-click startup and complete shutdown. Avoid requiring command-line expertise, manual source edits, Z.ai CLI or repeated API-key entry. Persist configuration securely and explain any unavoidable key requirement in the UI.
12. **Complete process cleanup.** On shutdown, stop the web server, Python workers, Playwright processes, Node drivers and child processes started by AutoHire. Do not kill unrelated user processes. Provide a single stop action and verify no AutoHire-owned process remains.
13. **No secrets in packages.** Never include `.env`, API keys, passwords, cookies, browser profiles, tokens, personal data or local databases in a distributable ZIP. Provide `.env.example` with placeholders only.
14. **Test the actual workflow.** Unit tests alone are insufficient. Test endpoints, search-to-assessment flow, deduplication, cross-module visibility, document generation, startup, shutdown and upgrade/data preservation.
15. **Be candid about verification.** Report exactly what was tested, on which environment, and what remains unverified. Never describe a syntax check as end-to-end QA.
16. **Keep documentation current.** Update patch notes, architecture/data-flow notes, known issues, setup instructions and QA evidence with every release.

## 3. Required workflow for every change

1. Read this handoff and all product/known-issue documents.
2. Inventory the repository and identify the current version, entry points, services, data stores, background workers and UI modules.
3. Map the affected user journey and trace data from source ingestion through display and downstream modules.
4. Reproduce the reported defect using existing data or a minimal fixture. Record the actual root cause.
5. Propose the smallest safe implementation change; do not rewrite unrelated modules.
6. Implement the fix and add a regression test that would fail before the fix.
7. Run relevant unit, integration, UI/API and lifecycle tests. Include negative/error-path tests.
8. Run the full QA suite and inspect generated reports for internal consistency.
9. Check package contents for secrets, stale files, dependencies on previous folders/versions, and missing runtime assets.
10. Produce a versioned ZIP, release notes, test evidence, upgrade/rollback notes and one-click Windows launch/stop instructions.

## 4. Definition of done

A change is not complete just because the app launches or a screenshot looks correct. It is complete only when: (a) the intended behavior is implemented in the real code path; (b) regression tests cover it; (c) connected modules use the same data; (d) failure states are explicit; (e) existing data/configuration is preserved; (f) startup and shutdown remain reliable; (g) documentation and QA evidence are updated; and (h) no unsupported capability is advertised.

## 5. User experience constraints

The primary user is a non-technical Windows user. Prefer clear screens, meaningful progress, practical error messages, one-click actions, persistent settings, and downloadable outputs. Do not ask the user to run a sequence of diagnostic commands if a packaged diagnostic script can do it. If user-side verification is unavoidable, include one clearly named BAT file that performs the checks and generates a readable HTML report.

## 6. Source and evidence hierarchy

Use this order when information conflicts: (1) current source code and runtime behavior; (2) current tests and generated QA reports; (3) current product requirements and issue register; (4) versioned patch notes; (5) historical conversation or older release notes. Historical notes explain intent but do not prove current implementation.

## 7. Release response format

For every handoff, state: version; files changed; defects fixed; tests actually run and outcomes; tests not run; known limitations; exact ZIP filename; exact startup/stop procedure; data migration/backup implications. Do not claim a fix for a feature that was not inspected and tested.

**If you are an AI coding agent:** acknowledge that you have read these instructions, summarize the current architecture and data flow from the actual repository, list the top verified defects, and only then begin implementation. Do not start by rewriting code.
