# AutoHire v7.5.62 — three search modes, separate tabs and lists

At the top of the Jobs tab: **🧠 Deep AI search · 🔑 Keyword search · 🎯 Role & industry search**. Each has its own settings and its own list.

| Mode | AI used? | What it does |
|---|---|---|
| 🧠 Deep AI search | Yes (Gemini) | Exactly what you had: discovers jobs, AI reads each against your resume, scores and explains |
| 🔑 Keyword search | **No** | Ranks **every** discovered job (thousands, not just the ~100 Deep evaluates) by how many of your skill keywords appear (title counts more). Synonyms are understood (call centre ≈ contact center, CSAT ≈ customer satisfaction, WFM ≈ workforce planning…). "Must match at least N keywords" slider |
| 🎯 Role & industry search | **No** | Matches designations by function **and** seniority ("Director Operations" will not return an "Operations Executive"), with industries either as a **filter** ("only these industries") or a **preference** (boost). Title strictness: Strict / Normal / Broad |

* **Terms come from your resume automatically** (no AI call, works even when Gemini quota is exhausted): skills, past designations (+ suggested variants such as Head of / VP / Senior Director), and industries. Click chips to remove, type to add, click suggestions to add.
* **Instant re-search**: every discovery (Deep or free modes) saves the pool of jobs it found (`data/last_pool.json.gz`, re-used for 6 h), so you can change keywords and re-rank in a second. Use "Fetch fresh jobs…" to rediscover.
* **Your location priorities still order every list** (remote-from-India / hybrid / your cities first); abroad on-site roles are excluded as before.
* **Comparison with Deep** in each free list: how many of the results Deep never evaluated, how many of Deep's suitable jobs these terms also found (and how many they missed), and a "🧠 Deep: 84 · Apply / excluded / not evaluated" badge per job — this is how you can check whether the free modes surface more matches.
* No Gemini calls are made by modes 2 and 3. Discovery itself uses your job-source APIs (SearchApi, Adzuna, …) within the existing request cap.

Limits (honest): free modes read the job text snippets saved with each job (up to ~900 characters; for Naukri via SearchApi that is experience + skills, not the full description), so they are broader but shallower than Deep. Industry detection is by wording in the title/company/snippet, not a company database. Tests are offline (`test_v7562_quick_search.py`, extended UI test, 30/30 files pass); not yet run on a live search.
