# AutoHire v7.5.64 — one toolbar, faster Deep AI, clearer cards, link assessment, LinkedIn/Naukri coverage

**Layout**
* One toolbar: **Search mode ▾ · Search · Cancel** (+ Fast/Standard/Thorough depth for Deep AI, "Assess a job link"). The old "Find & assess" box and its duplicate "Live search" dropdown are gone; the dead **Auto: off** dropdown and the Refresh button in the header are removed (automatic refresh was already disabled).
* ATS and Role settings collapse to a single summary line after you search, so the jobs stay at the top; "Fetch fresh jobs first" is now a setting instead of a second button.
* Job cards: the three chips that were identical on every job (Relevant leadership role · Senior leadership · Likely eligible) are replaced by **Salary** (or "not disclosed"), **Experience required** and **Work mode** (Remote / Hybrid / On-site). An eligibility chip appears only when something needs checking.
* Analysis body rewritten without repeated paragraphs: one verdict sentence · Why it fits (top 3) · Watch-outs (with severity) · a "Check before applying" box only when needed · collapsible Requirements and Score breakdown · one footer line (basis + confidence).
* Requirement status wording is human ("In your resume", "Not shown on your resume", "Not mentioned in the job text") and shows the actual resume evidence. Role search: an industry missing from the *job text* no longer looks like missing from your resume (your resume evidence is shown), and a title match with no industry mention scores 80, not 100.
* Portal Hub: one clear card (paste ONE job link, or paste many via alert e-mails); old "Found 0 job link(s)…" noise removed; capture moved under "Advanced".

**Assess any job** — paste a link (Jobs tab or Portal Hub): AutoHire reads the page (schema.org JobPosting data, no login) and runs the Deep AI assessment; if the portal blocks it you paste the description. Jobs found by ATS/Role search have an **Assess with Deep AI** button. Results land in the Deep list and in CV Help / Interview Prep.

**Preferences** — Chennai (and any non-priority Indian city) now loses ranking points and gets an explicit gap line: "outside your preferred locations — relocation needed". Remote/hybrid/Noida/Delhi/Hyderabad/Visakhapatnam/Nagpur/Ahmedabad rank first.

**Why Deep AI took 30+ minutes, and what changed** (no change to what the AI reads or how it scores)
* My own v7.5.58 safety limit (12 requests/min) alone made 150 jobs take 12+ minutes before any AI time; it is now **adaptive** (starts at 30/min, halves on a 429, speeds back up).
* 8 jobs are evaluated in parallel (was 4) and Gemini 503 "high demand" errors are retried.
* AI answers are shorter (tailoring moved to the on-demand CV Help button).
* **Smart pre-filter** skips jobs with no title similarity and almost no keyword overlap with your resume before the AI sees them.
* **Fast / Standard / Thorough** (50 / 100 / 150 jobs) selector.

**Coverage** — 35 % of the AI shortlist is reserved for Naukri/LinkedIn/Indeed/Foundit… jobs; SearchApi `linkedin_jobs` added to the defaults; if a source fails (out of credits, bad key) the Jobs tab says so.

Tests: `test_v7564_facts_speed.py`, extended UI + quick-search tests (31/31 files pass offline). Not run against live services; expected Deep time is minutes rather than half an hour if your Gemini tier allows ~30 requests/min — on a stricter tier it will slow itself down automatically.
