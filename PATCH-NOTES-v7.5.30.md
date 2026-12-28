# AutoHire v7.5.30 — Job-first UI redesign

## Based on the 4 Dec screen recording and v7.5.29 source
- Kept the dashboard summary and job filters above the new-job results.
- Moved the Deep Match results below the dashboard/filter area and before the existing Quick Match job list.
- Kept existing jobs in their original list; fresh Deep Match results remain a separate, clearly labelled section.
- Made the filter controls collapsible to save vertical space.
- Reduced the size/spacing of the dashboard stat tiles and Deep Match control panel.
- Replaced expanded analysis cards with compact, collapsed job cards. Clicking a job expands its AI summary, mandatory requirements/evidence, strengths, gaps, tailoring suggestions and score breakdown.
- Added source hostname and location (when supplied by the feed) to the collapsed job row, plus a link to the original posting inside details.
- Kept the existing Deep Match scoring/evaluation engine and ATS feed implementation unchanged.

## QA
- All active Python files compile.
- Existing ATS adapter/integration tests re-run.
- All inline JavaScript blocks pass Node syntax checks.
- Duplicate HTML IDs and key section ordering checked.
- No live API or browser end-to-end test is claimed in this environment.
