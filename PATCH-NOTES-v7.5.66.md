# AutoHire v7.5.66

**1. "✗ no answer from the key check" / Deep search could not run — my bug, fixed.** When I added "assess a job link" in v7.5.64 I wrote `import candidate_profile` inside the server's request handler. In Python that makes the name local to the *whole* handler, so the key check crashed (`UnboundLocalError`) before it ever reached Gemini and the connection was dropped. It had nothing to do with your key or with job search. Fixed, and a new test (`test_v7566_server_routes.py`) calls every server route and fails if any of them drops the connection. I re-introduced the bug on purpose to confirm the test catches it (it does: `RemoteDisconnected`, exactly what your page saw).

**2. Message simplified** — "Finding jobs from all sources — about 1–3 minutes".

**3. Company research starts by itself** when you open Interview Prep for a job: the warning box is gone; you see "Researching <company>…" and then the findings, with anything that could not be found marked "Not found" (a failure shows the reason and a Try-again button). If web search is unavailable it says so and falls back to clearly labelled general knowledge instead of leaving the page empty.

**4. Results from every search stay visible.** One list shows Deep AI, ATS and Role results together; a job found by several searches appears once with a badge for each ("Deep AI", "ATS 82", "Role 78"). "Showing: All searches · Deep AI · ATS · Role & industry" chips (with counts) filter the list. Running a search never hides the others; AI-read (Deep) results rank slightly above keyword-only results.

**5. Source names.** Cards, headers and run details now show only job-portal names (Naukri, LinkedIn, Indeed, Foundit, RemoteOK…). Employer ATS pages (Greenhouse, Lever, Ashby…) show as "Company careers page"; Adzuna/Jooble/APIs show as "Aggregator"; API provider names (SearchApi, SerpApi, JSearch…) are never shown.

**6. Also fixed from your screenshots**
* "ATS 100" for "Business Head Sales Operations – Aluminium Doors/Facades": the score came from 6 keywords in a short snippet. A score built on a short snippet is now capped at 69 with the reason shown ("use Assess with Deep AI for a reliable score").
* "AI tailoring failed: no parsed work history": the resume builder no longer depends on the page's resume parser; if the page cannot read your resume, the server reads it (AI parse verified against your text) and returns name, education and certifications too.
* CV Help heading says "ATS match for this vacancy" for ATS jobs (it said "Deep Match assessment").

Tests: 34/34 files pass offline (new: server routes, resume fallback, ATS cap, source labels, all-searches view). Not run against live services.
