# AutoHire v7.5.63 — one list, one mode selector, ATS search

1. **Mode dropdown instead of tabs/buttons.** Jobs tab → "Search mode": **Deep AI search · ATS search · Role & industry search**. The page keeps one job list in the same card
   format as before; it shows the selected mode's results. Deep AI keeps its current controls; the other two show a compact settings panel instead.
2. **"Keyword search" is now "ATS search", and works the way an ATS does.** For every discovered job it extracts the keywords the job asks for (skills, tools, KPIs, systems,
   with synonyms) and compares them with your resume. Score = keyword coverage 55 % · title match 20 % · seniority 10 % · years of experience 10 % · education/certification 5 %.
   Each job shows the keywords you already have, the keywords you are missing, and the years/education check. For the top 60 matches it also reads the **full job description**
   (plain HTTP, no AI) so scores are not based on a short snippet; Naukri/LinkedIn pages that block it fall back to the snippet and are marked lower-confidence.
3. **Cleaner, professional settings panel** — chip inputs with × removal, dashed suggestion pills, segmented controls, summary tiles (jobs matched / scanned / descriptions read /
   never seen by Deep / share of Deep's suitable jobs also found). Removed the scattered buttons and emoji.
4. **CV Help and Interview Prep work for every search mode.** Jobs from ATS and Role searches appear in both selectors (labelled "ATS 82 · …" / "Role 78 · …"), carry a full analysis
   (keywords present/missing, strengths, gaps, score breakdown) and a job-text excerpt, so AI tailoring, the requirement-coverage table, company research and personalised interview
   answers all work. Fixed a bug where interview answers and tailoring received empty requirement lists (the evaluator names them `text`, not `requirement`).
5. Smaller fixes: "Mandatory requirements" is labelled "Keywords this job screens for" for ATS jobs; a stray literal "\n\n" shown at the bottom of the page is gone; Deep and
   quick-mode entries for the same job no longer overwrite each other; the Jobs tab counter shows the current mode's count.

Tests: extended `test_v7562_quick_search.py` (ATS scoring, per-result analysis) and `test_v7558_ui.py` (dropdown, separate lists, CV Help / Interview Prep for ATS jobs); 30/30 test files pass offline.
Not yet run against a live search. ATS scores are only as good as the text available: Naukri via SearchApi has no description, so those jobs are scored on skills/experience lines unless the page can be read.
