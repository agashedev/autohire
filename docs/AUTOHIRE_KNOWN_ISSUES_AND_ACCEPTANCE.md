# AUTOHIRE — KNOWN ISSUE AREAS, REGRESSION RISKS & ACCEPTANCE CHECKLIST

This register captures recurring defects reported during development and the behavior future changes must protect. It is not proof that every defect still exists; reproduce each against the current version before changing code.

## A. Recurring issue areas to inspect first

### 1. Search and source coverage
- Some sources require API credentials; missing credentials must be explicit and must not block other sources or basic startup.
- Some public feeds time out, return malformed/oversized payloads or are intermittently unavailable. Use per-source limits, retries and error states.
- A source displayed in Portal Hub is not necessarily integrated. Verify actual connector implementation and retrieval.
- Do not silently cap search to a small number of jobs or report raw source totals as unique vacancies.
- Record the exact source and reason when a source is not searched or fails.

### 2. Duplicate jobs and classification
- Same vacancy has previously appeared in more than one format or in both suitable and eligibility-excluded sections.
- Normalize source IDs and URLs, deduplicate before classification, and maintain one canonical record.
- A job must have one primary classification; eligibility exclusion must not also appear in the suitable list.
- Preserve multiple source references as provenance, not multiple job cards.

### 3. Fitment and eligibility
- Prior versions have shown suspiciously high scores for poor matches and zero scores for relevant jobs.
- Scores must be evidence-based, explainable and calibrated; no keyword-only scoring.
- Fitment and eligibility must remain separate. Country-specific remote roles, work authorisation and mandatory licensing need explicit treatment.
- Missing/failed assessments must be marked unassessed with an error, never blank or fabricated.

### 4. Data consistency and downstream modules
- Dashboard, Jobs, CV Help and Interview Prep have previously shown different job sets/counts.
- A newly discovered job must be available in downstream modules through the same canonical job ID.
- Sample jobs must not leak into real saved jobs or application tracking.
- Refresh, search completion and caching must not restore stale jobs or overwrite newer assessments.

### 5. Search lifecycle and result rendering
- Previous runs have taken a long time, displayed no results while processing, or reported completion while UI rendering failed.
- Progress must distinguish searching, fetching descriptions, deduplicating, evaluating and rendering.
- Cancellation must stop work safely. Failed UI rendering must not destroy persisted results.
- Do not mark the entire run complete until the relevant stages have actually completed.

### 6. Portal Hub
- Portal Hub has previously shown portal names without meaningful login/search distinction.
- Keep Login Saved, Search Connected, API Required, Not Integrated and Error as separate truthful statuses.
- A saved browser profile does not imply the portal can be searched.
- User-requested portal categories: Indian, Global and Direct/company sources. Keep layout clear and usable.

### 7. CV Help, cover letters and Interview Prep
- Resume sections such as education, certifications and projects have previously been formatted incorrectly.
- PDF and DOCX outputs must both be valid, readable and professionally formatted.
- Tailoring must preserve facts and not invent experience.
- Interview Prep must use the same actual selected job and candidate profile.

### 8. Company research
- Do not return a generic unavailable message for every company. Research each employer using available sources and provide citations/links, or explicitly state what could not be verified.

### 9. API keys and configuration
- User has had to paste a Gemini key repeatedly and has encountered missing-key startup messages.
- Basic app startup should not be blocked by an optional AI key. Persist credentials securely on the user's machine. Never package secrets. Provide clear provider status and local/no-key fallback for supported features.

### 10. Windows process lifecycle
- Multiple `portal_browser.py` and Playwright Node driver processes have previously remained alive and locked the project folder.
- New releases must track AutoHire-owned child processes and terminate the full process tree on shutdown. Do not indiscriminately kill all Python/Node processes.
- Test close-browser + close-console, explicit Stop, cancellation, crash and failed startup. Confirm no AutoHire-owned processes remain and folder can be renamed/deleted.

## B. Mandatory regression checklist for every release

- [ ] Fresh install starts from its own ZIP without relying on previous-version folders.
- [ ] Missing optional Gemini/API key does not prevent basic startup.
- [ ] Saved configuration persists across Windows restart.
- [ ] Search runs across configured sources; failures are isolated and explained.
- [ ] Search timestamps and per-source outcomes are correct.
- [ ] Raw, unique, deduplicated, described and evaluated counts reconcile.
- [ ] Same vacancy from multiple sources produces one canonical job.
- [ ] A vacancy appears in exactly one primary results category.
- [ ] Fitment score has evidence, explanation and confidence, or explicit unassessed state.
- [ ] Eligibility is independently evaluated and explained.
- [ ] Remote country restrictions and mandatory licence requirements are tested.
- [ ] New live-search jobs appear in Dashboard, CV Help and Interview Prep.
- [ ] Sample/test jobs remain isolated from production data.
- [ ] CV Help generates valid PDF and DOCX with all resume sections correctly formatted.
- [ ] Cover letter is job/company-specific and factually grounded.
- [ ] Interview Prep uses the correct job record.
- [ ] Company research returns sourced employer-specific information or explicit gaps.
- [ ] Portal Hub distinguishes login state from search integration state.
- [ ] Application submission requires explicit human approval.
- [ ] Dashboard counts reconcile with canonical stored records.
- [ ] Cancellation and source failures do not corrupt or erase partial results.
- [ ] Browser/console shutdown terminates AutoHire-owned server, workers and Playwright children.
- [ ] Project folder is not locked after shutdown.
- [ ] Upgrade preserves user data and configuration; backup/rollback works.
- [ ] ZIP contains no `.env`, keys, passwords, cookies, browser profiles or personal data.
- [ ] Release notes and QA report accurately describe tests and limitations.

## C. Historical QA caution

A previous QA snapshot for v7.5.50 (bundled in the v7.5.51 diagnostic package) reported 81 source rows: 48 reachable with jobs, 3 connection/parse errors, 28 not integrated and 2 requiring API keys. It summed 2,782 raw source jobs; that was not a unique/relevant vacancy count. The assessment CSV showed 77 rows with blank fitment/eligibility/reason/source fields. A server check returned HTTP 404 for `/`, which did not establish that the actual app route was unavailable. These were diagnostic findings, not proof of current v7.5.55 behavior. Re-run the relevant checks against the current source and runtime.

## D. Recent v7.5.55 context

The v7.5.55 package is labelled as a deduplication/lifecycle fix. Do not assume its claims are fully validated on the user's Windows machine. Independently inspect the implementation and run the checklist above. In particular, confirm that shutdown kills only AutoHire-owned processes and that no stale browser worker survives.

## E. User communication expectations

The user wants working improvements, not repeated summaries or plans. Keep explanations concise. Inspect and fix the actual source when available. If a Windows-only or credential-dependent check cannot run in the development environment, package one clear diagnostic BAT file that generates an understandable report and identifies exact next actions. Offer practical fallbacks rather than excuses. Do not ask the user to manually edit code or run a long sequence of commands.
