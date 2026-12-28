# AutoHire v13 — AI Job Search Tool

A single-user tool that finds real senior-level job postings across the web,
evaluates each against your resume with a strict role-family gate, and delivers a
ranked shortlist you actually act on — plus resume upload & re-ranking, CV
tailoring help, and interview prep. **Nothing auto-applies. Every Apply click
opens the original posting for your review.**

Built 21 November 2026 for **Srikant Kollu** — Director – Operations, BPO &
Contact Center, 21+ years, Delhi NCR. Target role family: BPO / Contact Center /
Customer Experience / Business Transformation / Operations leadership at
Director / VP / Head level, India + remote.

## What's new in v13 (the tailored CV + cover letter, done properly)

This is a different approach, not another patch. The recurring CV/cover failures (raw text + appended summary, "skill names" showing as achievements, the 2-line cover letter, the garbled PDF bullets, "targeting the Jobs role") all came from one root cause: **the generators guessed at the resume line-by-line with regex instead of parsing it into structure.** v13 replaces that with a real section-aware parser.

- **New `parseResume()`** — parses the pasted resume into structured sections: name, contact, summary, skills, experience entries (each with company / position / dates / bullets), and education. Every generator now builds from this structure. Handles the common Indian resume format ("Company: X | City" / "Position : Role (dates)" / • bullets) plus the "Role — Company (dates)" single-line format.
- **Tailored resume is restructured, not raw text.** Header (name on one line, contact below) → targeted summary built from *your parsed headline* (so an Agency Development Leader in Life Insurance gets "Strategic and result driven Agency Development Leader with 14+ years…", not a generic "Operations professional") → core competencies (job keywords matched + your parsed skills) → professional experience (each role as "Position — Company (dates)" + its bullets) → education. The "(your experience details — paste or upload…)" placeholder is gone.
- **Cover letter is a real 4-paragraph letter (~200–280 words), not 2 lines.** Paragraph 1: the role + your own headline. Paragraph 2: 2–3 real achievement bullets pulled from your *experience* section — with numbers preferred (e.g. "recovered the total amount of 1 Cr", "Collected 40 lacs in a single day", "improved persistency to 57.5% from 55%"). Paragraph 3: your skill breadth + how the role's keywords map to your work. Paragraph 4: closing + call to action. Follows the standard structure (Indeed / Cornell HR / U Michigan Career Center): header, greeting, opening, body paragraphs with achievements, closing, signature.
- **`clientBullets` rewritten** to pull only EXPERIENCE-section bullets (via the parser), score them (result verbs like recovered/grew/improved + numbers rank highest; standing responsibilities like "managing a team" sink), dedupe, and cap 2 per role for variety. This is what stops skill names from ever appearing as "examples."
- **Garbage job titles fixed.** Pingidentity and Neweratech shipped with the parsed title "Jobs" (a fetch artifact). The build now derives a real title from the snippet (Pingidentity → "VP, Customer Experience Operations"); generators also fall back to "the open role" for any short/garbage title, so you never see "targeting the Jobs role" again.
- **PDF bullets fixed.** `resumeToPlain` now normalizes •/▪/◦ to "- " so jsPDF's standard font stops garbling them into "ð·". Verified: 0 garbled bullets in the generated PDF.

Verified against your actual resume (Shruti Kollu, 14+ years Life Insurance, 5 roles): cover letter 206 words / 4 paragraphs with real numbered achievements; tailored resume restructured with name header, targeted headline, competencies, all 5 roles + education; PDF clean. Srikant-leak regression 39/39, v5 26/26, v6 16/16, v7 14/14, v8 22/22, no overflow at 1280px or 375px.

## What's new in v12 (your 3 latest fixes)

- **The tailored CV + cover letter are finally, genuinely yours.** The persistent Srikant leak was in the *content generators*, not the routing: `clientTailorResume` and `clientCoverLetter` were pulling the summary and "why it fits" lines from `j.strengths` / `j.summary` — analysis baked into the data *about the built-in Srikant profile* ("21+ years across BPO, BFSI… leading 200+ BPO professionals at Inspiretek"). So even with your resume active, those Srikant-framed lines were stitched into your tailored CV and cover letter. Both now derive their content **only** from your uploaded resume (your years, your matched keywords, and two of *your* real achievement bullets). The Genie's "why &lt;company&gt;?" and "summarize &lt;company&gt;" answers are also resume-aware now — for an uploaded resume they explain fit against *your* resume, not Srikant's. Verified across the top 6 jobs (CV, cover, bullets) and 3 companies (Genie why/summarize): zero Srikant-framed phrases, all Sakshi's content. A new regression check (`scripts/31_srikant_leak_check.js`, 39 assertions) locks this in so it can't silently come back.
- **Prep Q&A is now flowing first-person voice, not a STAR scaffold.** All 19 readymade answers are rewritten as natural first-person answers — as if you're the candidate preparing, with concrete numbers (Galaxy 150→600+, CSAT 78→89, Credit One 40k→120k calls, etc.) you swap for your own. The SITUATION/TASK/ACTION/RESULT labels are gone, the "Behavioral (use STAR)" category is just "Behavioral", the questions no longer append "(STAR)", and the disclaimer now says "how to answer each question in a natural first-person voice." The structure was the problem; the voice is now human and precise.
- **The Genie now answers "how does the AutoHire tool work?"** Added a dedicated how-it-works matcher that catches *"how does the Autohire tool works"*, *"how does this tool work"*, *"what is autohire"*, *"explain how it works"*, *"how do you work"*, *"how does the app function"* — and replies with a real mechanics explanation (5-dimension scoring, resume re-ranking, CV tailoring from your resume, sub-tabbed prep, the Genie's data scope, daily refresh) instead of falling through to the Sorry message.

## What's new in v11 (your 4 latest fixes)

- **Interview Prep is now a full company briefing, sub-tabbed.** Pick a job and you get six sub-tabs — **Company Overview · Selection Process · Salary & increments · Scope after hiring · Employee Reviews · Interview Prep** — so everything you need to prepare is one click deep instead of one long scroll. "Cached answer" is renamed to **"saved answer"** with an ⓘ tooltip explaining what the answer bank is and how to use it.
- **The Genie is now the only help you need — the Help tab is gone.** Ask the Genie *anything about the tool* — "how does refresh work?", "what does the badge mean?", "how is the match score computed?", "where does the data come from?", "what is the answer bank?" — and it answers. For anything genuinely outside its reach (live web fetch on demand, writing a resume from scratch) it says **"Sorry, I can't …"** with the reason and a concrete alternative, instead of a generic fallback.
- **Refresh toast fixed.** The toast box now has a proper title + body layout, left-aligned text, word-wrapping for long messages, and a sensible size — no more cramped or misaligned text.
- **The Srikant-leak is fixed everywhere this time — comprehensively.** The tailored resume now renders **structured** (bold role headers + bullet points) instead of a paragraph dump, because a pasted resume is auto-converted into the section/bullet format. The **"Suggested resume bullets" are now pulled from YOUR uploaded resume** (your real achievements, scored by the job's keywords) — not generic boilerplate. Two more Srikant-leak paths I'd missed are closed: the `co-read` prep answer no longer hardcodes "Inspiretek" for a non-Srikant resume (it becomes a fill-in template), and the prep disclaimer now explicitly says the seeded answers are "grounded in a different sample profile (not yours)" when your own resume is active. Cover letter + tailored resume + bullets all verified to use the uploaded resume end-to-end.

## What's new in v10 (your 4 latest fixes)

- **Your resume is now actually yours everywhere (top-priority fix).** Uploading a different resume (e.g. Sakshi) no longer leaves "Srikant" all over the tool. The Genie greets you by your name (the hello was frozen at load time — now dynamic), the header badge reads "Your resume: Sakshi (uploaded)", and on **CV Help** the tailored resume and cover letter are **generated from your uploaded resume** — a targeted summary + your real experience matched to the JD, signed with your name — instead of the built-in Srikant sample. Interview Prep speaks to you in "you/your" and re-ranks by your fit; the 19 STAR answers stay as clearly-labelled illustrative templates.
- **The Genie answers guidance questions, not just data.** Ask *"how do I prepare for an interview?"*, *"how can you help me?"*, *"how do I upload my resume?"*, *"when do jobs refresh?"* — it opens the right tab and walks you through concrete steps. (Previously *"prepare for the interview"* was misrouted to a copy-paste prompt because "interview" triggered the generation path — fixed: guidance is now checked first, generation only on explicit "prep me / give me answers".)
- **No more readymade chips — just ask.** The Genie chat card is now a clean input: type your question (with the company in it, e.g. *"why TaskUs?"*, *"my fit at WNS?"*) and it answers about *that* company — no generic chip answers. Voice (🎤) and read-aloud (🔊) remain as small header buttons.
- **Help tab replaces the cluttered header.** The "ⓘ How refresh works" button is gone from the top of the home page; a new **Help** tab gathers everything you might wonder but don't need day-to-day: what the header badges mean (incl. the renamed "Your resume:" badge), how the daily auto-refresh works, how the Genie answers, how to use your own resume, how the match score is computed, and where the data comes from.

## What's new in v9 (your 6 latest fixes)

- **Moving Genie, rethought.** The old top "Ask the Genie" bar is gone. The Genie is now a **floating orb** (🧞, bottom-right, gently bobbing) you drag anywhere — tap it to open a **chat card**. It **answers from the tool's own data**: ask *"what kind of company is TaskUs?"* and it replies from the researched brief (scope, culture, salary, sources) — no more "here's a prompt to copy." Ask *"my fit at WNS?"*, *"why Dutch?"*, *"top match"*, *"summarize…"*, *"how many eligible?"*, *"compare"* — all answered instantly from the job data. Only true **generation** tasks (tailor a resume, write a cover letter, draft interview answers) fall back to a clearly-labeled prompt for your LLM. It also **proactively comments** when you open a card, mark a status, or upload a resume ("Re-ranked for Ishu — top fit: TaskUs 78%"), and **reads aloud** any reply (Web Speech API). ✕ closes the card (orb stays); the orb's ✕ fully hides it (recall button brings it back).
- **Inbuilt auto-refresh (no manual server).** A scheduled daily job runs the full refresh pipeline (search → rank → tailor → rebuild) every day at 9 AM IST — you don't run anything. Just open the latest AutoHire.html and the jobs are fresh. (The 🔄 button still reloads to pick up the latest fetch; the Live/offline companion-server path from v8 remains available as an optional power-user mode via `scripts/server.py`, but is no longer required.)
- **Prep answers restructured + disclaimer.** All 19 readymade interview answers are now concise **Situation / Task / Action / Result** (labeled, bolded), grounded in the same real roles. A prominent banner on the Interview Prep tab makes clear these are **illustrative templates** — swap in your own real numbers, %, tools, methods and dates before using them; the tool shows *how* to answer each question, not facts to recite.
- Plus everything from v8 (live/auto refresh wiring, transparency data-notes, greeting + Candidate→name personalization).

## What's new in v8 (your 7 latest fixes)

- **Live + auto refresh (companion server).** A pure static file can't search the web from a browser click (no cross-origin scraping, no Python in the browser). So I added a tiny zero-dependency companion server — `python3 scripts/server.py` — that serves the file AND exposes `/refresh` (runs the real pipeline: LinkedIn, Greenhouse, Lever, Ashby, BPO career pages → rank → tailor → rewrite). Open `http://localhost:8000/AutoHire.html` (instead of the file:// path) and: the header shows **Live**; the 🔄 button does a **real web search** (~5 min) then reloads; the **Auto** dropdown re-fetches on a cadence (3h/6h/12h/daily) while the page is open; and the page auto-refreshes once on reopen if the data is stale. In **Offline** mode (file opened directly) 🔄 reloads the latest fetched data + a toast explains how to go Live. Always-on deployed auto-refresh (the old Vercel experience) is a separate serverless port — say the word.
- **Transparency everywhere.** When the tool can't fully do something, it says so. Jobs with no company research show a **Data note**: "Company research unavailable for X — the job was sourced via {Lever/Greenhouse/LinkedIn…}, but public info couldn't be confirmed. Verify with your recruiter." Salary/process fields that couldn't be verified are marked "not publicly available" rather than invented. Low-confidence matches are flagged. When a non-Srikant resume is active, a note explains the per-card analysis reflects the built-in profile.
- **Personal voice + greeting.** "Hello, {Name}!" greets you at the top (from the active resume — also confirms whose resume the tool is using). "Candidate has 21+ years…" in every Strengths card now reads "{Name} has…" (built-in) or "You have…" (uploaded), grammar-safe across strengths, summary, gaps, eligibility and confidence.
- **Moving Genie.** A draggable helper (drag by its header; position is remembered) that: gives **section guidance** as you switch tabs (Jobs/Resume/CV/Prep); explains **"Why this job?"** in plain English (rank, score, the 5 fit dimensions, your-fit %, why it's a fit, eligibility, confidence); **reads aloud** any of that via the Web Speech API; and hides/recalls to a corner button. Real-time Q&A answers still need the backend — without it the top Genie bar assembles the prompt for you (as before).
- Plus everything from v7 (resume-aware re-rank, CV-Help "Using" banner, company-specific prep with researched briefs).

## What's new in v7 (your 4 latest fixes)

- **Resume-aware, end to end.** Upload a different resume (e.g. Ishu Rustagi) and the whole tool follows: a header badge shows whose resume is active ("Active: Ishu (uploaded)" vs "Active: Srikant (built-in)"); clicking **Analyze & re-rank** now auto-switches the Jobs sort to "Your resume fit" and shows a green "Top fit for Ishu: <company> — <title> (n% fit)" banner, so the re-rank is visibly different; and CV Help leads with a "Using: Ishu's resume" banner and labels the built-in tailored resumes as samples (with a Genie prompt to tailor a fresh one for the active resume).
- **Refresh, honestly explained.** The 🔄 button reloads the page to pick up the latest fetched data; the header badge now reads "Jobs fetched: <date>" (distinct from "page reloaded"), and a toast appears after reload explaining what just happened. AutoHire is a static file with no server, so a browser click cannot search the web — new jobs come from running `scripts/refresh.sh` (ask the assistant "refresh my jobs", or cron it on your own machine once/twice daily). The "How refresh works" modal lays this out. Note: senior-ops roles don't turn over daily, so a similar list day-to-day is the market, not a stuck tool.
- **Interview Prep is now company-specific.** Each eligible company has a researched brief (culture, scope, recruitment process, requirements, salary structure, notable facts, sources — from Glassdoor/AmbitionBox/company sites/news). Selecting a job shows an "About <company>" panel, company-specific "Questions to ask them", and 2 company-specific Q&A (your read on their business; how your style fits their culture) — on top of the 19 human-voice answers. No more identical questions for every company. (Dutch couldn't be confirmed from public sources — its brief flags this and asks you to verify the name with the recruiter.)

## What's new in v6 (your 5 latest fixes)

- **🔄 Refresh button.** A Refresh button now sits in the header next to the "Refreshed" date. Click it any time to reload the page and pick up the latest jobs and resumes. For a full data refresh (fetch brand-new postings, re-rank, re-tailor), run `bash scripts/refresh.sh` first — then click Refresh.
- **Interview Prep now shows readymade answers.** Each likely question is a dropdown — click it to reveal a full answer underneath. The layout you liked is unchanged; answers were just hidden until now.
- **Answers in your voice, with real numbers.** 19 readymade answers written as you'd actually speak — no AI-sounding words. Every answer carries concrete numbers, %, achievements, and projects from your career: 200+ BPO professionals at Inspiretek, scaling Galaxy 150→600+, Credit One Bank US banking, MakeMyTrip travel ops, 30–40 offices at Max New York Life, 12-person team at ICICI Lombard, Six Sigma Green Belt, GenAI cutting after-call work by a third, and more.
- **📌 "Upload your complete master resume" note.** The My Resume tab now leads with a prominent note: include every single role, project, and activity — even small or short-term ones. The richer your master resume, the better the tool can tailor resumes, write cover letters, and generate interview answers with real examples. Don't trim — leave nothing out.
- **🧞 Genie moved to the very top.** The Genie box no longer sits in the middle of the Jobs list — it's now a slim bar at the very top of the page, always visible above the tabs. Type or 🎤 speak your wish from any tab and hit Ask (or press Enter).

## What's new in v5 (earlier)

- **The tool talks to YOU, not your name.** Since there's only one user, every match rationale, strength, and gap now addresses you directly — "This VP of Operations role at TaskUs is an excellent match for **your** 21+ years… particularly **your** background…" — instead of "Srikant Kollu's… his background". Scrubbed across all 50 jobs (summary, reasoning, strengths, gaps): 0 leftover name references.
- **"21+ years of BPO operations" fixed EVERYWHERE, not just one place.** This single-sector mistake was living in 12 job rationales (not only the resume/cover letter). All are now "21+ years across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing and NBFC operations". Verified 0 single-sector "21+ years … BPO" left anywhere — job cards, CV Help, resumes, cover letters, and the Genie prompt.
- **🧞 One Genie box on the home page — type or speak, no fixed format.** The separate Genie tab is gone. The Jobs (home) tab now has a single Genie box at the top: type your wish in one line, or tap **🎤 Voice** and speak it (Chrome). The Genie reads your resume, uploaded certificates, links, and the jobs here, figures out the target role and intent from your words, and hands you one ready-to-send prompt. For top matches, the deliverable is delivered instantly (download buttons appear). No dropdowns, no rigid format — just ask.
- **Tailored resumes now complete and chronological.** v4 had dropped the two early insurance roles (only 4 companies, 3–5 bullets each). Every resume now shows **all 6 roles in reverse-chronological order** (Inspiretek → Iron Man Lifestyle → Galaxy BPM → Motif → Max New York Life → ICICI Lombard) with full "Mon YYYY – Mon YYYY" dates, and 8–10 bullets for the two large multi-sector roles, 4–7 for the rest — covering your relevant experience and skills without bloating (hard cap of 10 bullets/role, enforced).

## What's new in v4 (earlier)

- **Proper resume formatting.** The tailored resume now renders as a real resume — your name as the large header, section headings with rules, bold role lines, and proper bullet lists — not a wall of text. Same clean layout in the in-browser preview, the DOC (Word), and the PDF. (Root cause fixed: the resume content was trapped inside the AI response envelope; it's now extracted and parsed into structured sections.)
- **Accurate career projection — no more "21+ years in BPO".** Your career spans 21+ years across MULTIPLE sectors (~7.5 yrs insurance, ~2 yrs travel & hospitality, ~10 yrs multi-sector BPO, plus NBFC & recruitment). Every tailored resume and cover letter now reflects this breadth correctly — verified zero occurrences of "21+ years in BPO". The generation is grounded in your real trajectory (ICICI Lombard → Max New York Life → Motif/MakeMyTrip → Galaxy BPM → Inspiretek).
- **AI cover letters with a full-career summary.** Each top-match job now has an AI-written cover letter (~300 words) that summarizes your entire 21-year multi-sector career, ties it to the role, and cites 2–3 real achievements with numbers — written in a human voice, downloadable as DOC. Replaces the old template that wrongly projected one sector onto your whole career.
- **🧞 Genie tab — minimal typing, maximum automation.** Pick a wish from a dropdown (tailor resume / write cover letter / prep interview / compare my chances / referral message / salary negotiation), pick a target job, add an optional one-liner, and the Genie assembles everything about you (resume + uploaded certificates + links + notes + the job's JD) into **one ready-to-send prompt**. Copy it, send it to your assistant, get the deliverable back. For the top matches, tailored resumes and cover letters are delivered instantly (download buttons) — no waiting.
- **Upload-based extras instead of typing.** The My Resume tab's extras panel now takes **file uploads** (certificates / awards / diplomas — .txt/.pdf/.docx, text extracted in-browser) and **pasted links** (LinkedIn, portfolio, JD URLs) instead of asking you to type skills and certifications. The Genie folds all of it into every request.

## What's new in v3 (earlier)

- **Resume upload now supports .pdf and .docx** (not just .txt). Parsed in your browser via pdf.js and mammoth.js — your resume never leaves your device. Falls back to paste if offline.
- **Complete tailored resumes, downloadable as DOC and PDF.** For the top 4 eligible matches (★ marked), the CV Help tab shows a full, human-sounding tailored resume generated from your real experience and matched to the JD's terminology — download as **DOC** (opens in Word, formatting preserved) or **PDF** (rendered in-browser), or copy the text. No copy-paste formatting loss.
- **Human voice, not AI-sounding.** The tailored resumes are generated with a prompt that bans AI-tell phrases (spearheaded, orchestrated, leveraged, synergies, passionate, results-driven, proven track record, seamless, holistic…) and requires concrete, varied verbs with real numbers from your resume. Every resume is auto-scrubbed before embedding — verified zero AI-tell phrases.
- **Profile extras capture.** A new panel in the My Resume tab for certifications/diplomas, achievements/awards, education, extracurriculars, hobbies, and languages. Saved in your browser; the keywords feed the job re-rank. To bake extras into tailored resumes, share them with the assistant when asking for a regeneration.
- **Interview Q&A answer bank.** The Interview Prep tab now has a cached answer bank: type any question, click "Find answer" — if it's been answered before (or is in the seeded bank), the cached human-sounding answer appears instantly. Add new answers by pasting one from the assistant and clicking Save. The TaskUs role ships with 3 seeded answers; everything persists across reopens so repeat questions never make you wait.
- **★ markers** on job cards and the CV selector show which roles have a tailored resume ready.

## What's in v2 (still present)

- **Header:** a 🔄 Refresh button + the last-refresh date, then a slim 🧞 Genie bar (type or 🎤 speak your wish) that stays visible above the tabs.
- **Four tabs:** Jobs · My Resume · CV Help · Interview Prep.
- **Expanded filters:** search, verdict chips, location, work type, function, seniority, min-score slider, eligible-only, hide-tracked, and four sort modes (AI score / your resume fit / company / seniority).
- **Resume re-rank:** paste/upload your resume; the tool detects your skills in-browser and re-ranks all 50 jobs against it, showing a "Your fit %" badge on every card. (Keyword-based, done locally.)
- **CV Help (every job):** gap analysis vs your resume, tailored bullet-point drafts, and a cover-letter starter.
- **Interview Prep (every job):** likely questions in four categories (Leadership / Operations / Behavioral-STAR / Strategic), questions to ask the interviewer, and a prep checklist.
- **Refresh info:** the header badge shows the last-refreshed date and a modal explains how to pull fresh jobs.

## Files in this folder

| File | What it is | How to open |
| --- | --- | --- |
| **AutoHire.html** | The tool. Self-contained dashboard — no internet needed to view, no login, no server. | Double-click; opens in any browser. |
| **AutoHire_Shortlist.xlsx** | The shortlist as a spreadsheet. Sheet 1 = all 50 ranked jobs (filterable). Sheet 2 = full detail on the 11 eligible matches. Sheet 3 = methodology. | Excel / Google Sheets / LibreOffice. |
| **AutoHire_Shortlist_Report.docx** | The shortlist as a readable report — cover, eligible match detail, rejected-jobs table, methodology, next steps. | Word / Google Docs / LibreOffice. |
| **AutoHire_Shortlist_Report.pdf** | Same report as PDF, for sharing or printing. | Any PDF viewer. |

## How to use the HTML tool

1. Open `AutoHire.html` in your browser. Four tabs across the top: **Jobs · My Resume · CV Help · Interview Prep**.
2. **Jobs tab** — the stat boxes show total jobs, eligible matches, strong matches, apply-or-better, and tracked count. Filter with the search box, verdict chips (All / Strong / Apply / Consider / Skip), and the dropdowns for location, work type, function, seniority, plus a min-score slider and eligible-only / hide-tracked toggles. Sort by AI score, your resume fit, company, or seniority.
3. Click any job card to expand the full analysis: 5-dimension fitment scores, summary, strengths, gaps, confidence reason.
4. Use the **Saved / Applying / Applied / Skip** buttons to track status — saved in your browser only (persists across reopens).
5. Click **View original posting →** to open the job on the source site and apply.
6. **My Resume tab** — paste or upload a .txt resume. The tool detects your skills across 5 categories and re-ranks every job against your resume. Switch the Jobs tab sort to "Your resume fit" and each card shows a "Your fit %" badge.
7. **CV Help tab** — pick an eligible job. See which of its required skills your resume has vs. lacks, get tailored bullet-point drafts and a cover-letter starter (copy buttons included). Edit before sending — these are template-based drafts.
8. **Interview Prep tab** — pick an eligible job. Get likely questions in four categories (Leadership & people / Operations & delivery / Behavioral with STAR / Strategic), questions to ask the interviewer, and a prep checklist.
9. **Refresh** — click the ⓘ badge in the header to see how to pull fresh jobs (tell the assistant "refresh my jobs").

## What the shortlist contains (this run)

- **50 real jobs evaluated** — sourced from LinkedIn, Greenhouse, Lever, Ashby across 49 targeted queries including BPO firms (TaskUs, Concentrix, WNS, Accenture, Genpact, Teleperformance, Sutherland, EXL, Firstsource, HGS, IBM, Cognizant, Wipro, TCS, Infosys BPM, Mphasis, CSS Corp, NTT Data, Sitel).
- **11 eligible matches** (passed the role-family gate):
  - **#1 TaskUs — Vice President, Operations** · score 85 · Strong match (High confidence)
  - **#2 Dutch — Director of Customer Experience** · score 83 · Strong match
  - **#3 AM InfoWeb — Head of Service Delivery (Pune)** · score 83 · Strong match
  - **#4 Concentrix — Associate Director, Service Delivery (US Telecom)** · score 81 · Strong match
  - **#5 Finkraft — Head of Call Center Operations** · score 79 · Apply
  - **#6 Paytm — GM Business Operations (CST Travel)** · score 78 · Apply
  - **#7 Entrata India — Head of Service Operations India** · score 77 · Apply
  - **#8 Accenture — Business Operations Associate Director** · score 73 · Apply
  - **#9 SmartRent — Director, Customer Service** · score 72 · Apply
  - **#10 WNS — Senior Director, Transition** · score 69 · Apply
  - **#11 Ping Identity — Director role** · score 68 · Apply
- **39 correctly rejected** — HR Director, PR Director, Support Engineering
  Director, People & Talent Director, Clinical Operations, Market Access, etc.
  These carry "Director" in the title but are not your function, so they are
  shown as Skip rather than inflated to 90%.

## How it works (brief)

1. **Search** — 87 targeted web queries across three rounds covering LinkedIn / Greenhouse / Lever / Ashby / Naukri, the major BPO outsourcing firms (TaskUs, Concentrix, WNS, Teleperformance, Sutherland, Genpact, EXL, Firstsource, HGS, IBM, Accenture, Cognizant, Wipro, TCS, Infosys BPM, Mphasis, CSS Corp, NTT Data, Sitel), Indeed and Glassdoor India. Only individual posting URLs kept.
2. **Fetch** — each posting retrieved with SSRF-safe, DNS-pinned HTTPS; job description text extracted.
3. **Evaluate** — each JD + your resume sent to the AI with a strict prompt that enforces: eligibility separate from fitment (specialist "Director" roles that aren't actually ops are not eligible), evidence-based strengths, confidence separate from fit, scoring discipline (90–100 reserved for near-exact matches).
4. **Score** — five dimensions: Role fit 35%, Responsibility fit 25%, Seniority fit 15%, Experience fit 15%, Industry fit 10%. Ineligible roles capped at 25 so they never outrank an eligible one.
5. **Rank** — eligible first by score, then ineligible by score.

Full methodology is in the Excel (Sheet 3) and the Word/PDF report (Section 4).

## To get a fresh shortlist

Ask for a new run. You can request:
- Different search terms (specific companies, additional markets, other title variants).
- A different resume — the tool was built so that swapping the resume file and re-running produces a new shortlist for that profile. The other two resumes from the original project (Shruti, Shakshi) were not present in this sandbox; if you upload them, the tool can run for them too.

## What this tool does NOT do

- **Never auto-applies.** Every application decision is yours.
- **Never stores your resume on a server.** The resume text lives only in the local data file.
- **No login, no database, no public URL, no tunnel.** Nothing is exposed.
- **No carry-over from the old AutoHire.** The only thing reused from v7.5.9 is the resume text itself. No old code, schema, env vars, SQLite database, benchmark jobs, tests directory, Cloudflare tunnel, or NextAuth credentials were carried forward. Delete the old project on your end when you're ready.

## Honest limitations of this run

- This run broadened the search to LinkedIn /jobs/view URLs (via JSON-LD extraction) and the major BPO outsourcing firms, lifting eligible matches from 2 to 11. TaskUs, Concentrix, WNS, Accenture, AM InfoWeb, Finkraft, Entrata and Paytm now appear — real BPO / CX / BFSI ops roles, not the "Director of People / Support / PR" noise the first round surfaced.
- A few postings still couldn't be fetched or evaluated: some LinkedIn URLs returned 404 / 429 (login wall or rate limit), and a handful of AI evaluations timed out. Those are shown with score 0 and a "manual review recommended" note rather than a fabricated score. Naukri and Indeed individual-posting URLs remained hard to surface via public web search — those firms' own career pages would need direct scraping to add more.
- To get a bigger list still, ask for a fresh run and name 5–10 specific companies you'd target; the fetcher will go straight at their career pages.


## v7.5.34 — Portal Hub

The Portal Hub provides one AutoHire page to launch profile-targeted job searches and account pages for major Indian and international job portals. Sign in separately on each portal in the same browser; the portal itself manages its own session. AutoHire does not collect or store portal passwords.

Important: this is a portal access/launch hub, not a universal single-sign-on or authenticated data connector. Independent portals do not share a login. Private account/job data can only be retrieved through a portal-approved API/partner integration or an explicit user-provided export. Direct ATS feeds (Greenhouse, Lever and Ashby) remain separate live-search connectors. Portal search links open the portal's own search page; they do not guarantee that results are automatically imported into AutoHire.


## v7.5.35 — Persistent portal sessions and fresh-job workflow fix

- Added 36 portal cards covering major Indian portals, international aggregators, remote boards and specialist sources.
- Added one isolated persistent browser profile per portal using Playwright; users sign in directly in the portal window and complete OTP/CAPTCHA themselves.
- Added local server endpoints to open a portal profile, navigate to that portal's targeted search URL in the same profile, and report whether the profile browser is running/saved.
- Added Playwright driver auto-install on first launch; uses installed Microsoft Edge or Chrome, with bundled Chromium as a fallback if available.
- Fixed v7.5.34 live-result retention: new records now always receive a discovery timestamp, so the cleanup step no longer deletes the newly discovered vacancies before CV Help / Interview Prep selectors populate.
- Carried the full retrieved job description and posting metadata from the evaluation worker into the shared job record. CV Help and Interview Prep now use that same job record.
- Rebuilds the CV Help and Interview Prep selectors when opening either tab.
- Portal session persistence does not imply permission to scrape private/restricted portal pages. Automated job ingestion remains limited to public feeds or authorised integrations; user-visible portal search can be opened in the saved session.
- Portal browser profiles are stored locally in `portal_profiles/` and are excluded from the ZIP/repository. Never share those folders; they contain authentication cookies.
