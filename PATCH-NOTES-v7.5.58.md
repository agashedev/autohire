# AutoHire v7.5.58 — fixes from your first live run

You ran v7.5.57 with real keys; this release fixes what the screenshots showed. Every item has an automated test
(`test_v7558_ui.py` drives the real page in headless Chromium; `test_v7558_backend.py`). Not yet run against live APIs/Gemini.

| # | What you saw | Cause | Fix |
|---|---|---|---|
| 1 | Same jobs listed before AND after "Excluded by eligibility checks"; "#undefined" on cards | Old card list still rendered; merged jobs had no rank | Matched jobs now appear **once** (the compact list you liked). Cards show **location · portal · Posted/Found date · Likely eligible · recommendation**; ranks assigned |
| 2 | 100 evaluated but only 9 shown + 9 excluded | **~82 evaluations silently failed** (page hid every failed evaluation). Most likely Gemini limits: 4 parallel workers, no pacing, free-tier quota; plus slots wasted on jobs in Sydney/Austin/etc. | New **"N of M evaluations did not finish"** panel with reasons + retry hint; Gemini **pacing** (`AUTOHIRE_LLM_RPM`), 429 `retryDelay` honoured, **daily-quota fail-fast** (no more burning calls), optional `GEMINI_FALLBACK_MODELS`; **outside-country prefilter** removes foreign-located postings *before* evaluation; failed jobs are retried next run (successes are cached) |
| 3 | CV Help: "No employment entries were confidently parsed" | The tailoring parser is strict and had no fallback when uploaded text came out flattened/odd | Tolerant re-flow of flattened text, then an **AI read of the resume that is verified against your text** (invented employers/bullets are dropped); error box shows status + retry |
| 4 | Interview Prep dead-ends ("No verified company brief") and generic sample answers | No research connector; sample answers belong to a different profile | **"Research <company> now"** (Gemini + live Google Search, with source links, cached 30 days, labelled AI-researched); **"Write my answers"** builds Q&A from *your* resume + the job's requirements, each tied to a verbatim resume line (unverified lines flagged) |
| 5 | Portals "not yet connected" with no way in | Naukri/Foundit/Shine/TimesJobs/IIMJobs have no public API | Portal Hub shows how each portal is reached; new **alert import** (paste / .eml / .html / optional IMAP) feeds portal alert e-mails into the normal search |

Also: fixed the coverage panel mislabelling implemented connectors as "API key required"; added `scripts/ui_smoke` coverage in the suite (skips if Playwright is absent).

**Honest limits**: I could not see your actual failed-evaluation errors — the new panel will show them. If they are not quota-related, send me the reasons list.
