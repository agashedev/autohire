"""v7.5.58 UI regression test (headless Chromium via Playwright). Skips cleanly when Playwright/Chromium is not installed."""
import os, sys, json, time, subprocess, urllib.request, tempfile, socket
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _p:
        _b = _p.chromium.launch(); _b.close()
except Exception as e:
    print("SKIP: Playwright/Chromium not available:", str(e)[:80]); sys.exit(0)

import evaluate_candidate as ev
from test_v7548_core_assessment import payload
from pathlib import Path

ev.CACHE = Path(tempfile.mkdtemp())
PROFILE = {"resumeHash": "t", "facts": {"name": "A B"}, "preferences": {"locations": ["India"]}, "inferences": {}}
def mk(title, co, url, score, loc, portal):
    p = payload()
    for d in p["suitability"]["dimensions"].values(): d["score"] = score
    ev._call_llm = lambda s, u: json.dumps(p)
    r = ev.evaluate(PROFILE, "Director of customer operations with customer retention experience in India.",
                    {"title": title, "company": co, "url": url, "location": loc, "portal": portal, "jdSourceQuality": "full"},
                    ("Lead customer operations at " + co + " as " + title + ". ") * 60)
    r["job"]["postedAt"] = "2 days ago"; r["job"]["discoveredAt"] = "2026-12-11T12:11:00"; r["job"]["locationFit"] = "Preferred city · Noida"; r["job"]["locationTier"] = 1
    return r
results = [mk("Head of Customer Support", "Lenskart", "https://www.naukri.com/job-listings-1", 90, "Gurugram, Haryana", "Naukri"),
           mk("Director Ops", "Acme", "https://www.shine.com/jobs/3", 66, "Noida, Uttar Pradesh", "Shine")]
fails = [{"evaluation_status": "failed", "error": "Gemini free-tier quota/rate limit reached (HTTP 429)", "eligible": False, "matchScore": None,
          "recommendation": "Not evaluated", "summary": "Evaluation failed: quota", "job": {"url": f"https://x.com/{i}", "title": f"F{i}", "company": "Z"},
          "gates": [], "gaps": [], "strengths": []} for i in range(5)]
DATA = {"results": results + fails, "startedAt": "2026-12-11T12:11:00", "progress": {"searchStats": {"providerStats": {}}}}
RESUME = open(os.path.join(ROOT, "data", "resume_srikant.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(ROOT, "data", "resume_srikant.txt")) else ""

s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "scripts", "server.py"), str(port), "-n"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
fails_list = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (("  -> " + str(detail)[:160]) if not cond else ""))
    if not cond: fails_list.append(name)
try:
    for _ in range(40):
        try: urllib.request.urlopen(f"http://localhost:{port}/ping", timeout=1); break
        except Exception: time.sleep(0.4)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1300, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.route("**/api/company-brief", lambda r: r.fulfill(json={"ok": True, "brief": {"company": "Lenskart", "scope": "Eyewear retailer SCOPE-OK", "culture": "c", "recruitment_process": "r", "requirements": "q", "salary_structure": "Not found in sources", "notable": "n", "sources": ["https://example.com/a"], "live": True, "researchedAt": "2026-12-11", "note": "AI-researched"}}))
        pg.route("**/api/interview-prep", lambda r: r.fulfill(json={"ok": True, "questions": [{"category": "Leadership", "question": "Tell me about scaling ops", "answer": "ANSWER-FROM-RESUME", "resumeEvidence": ["Lead 200+ BPO professionals"], "grounded": True, "gapNote": ""}], "questionsToAsk": ["Q1"], "risks": ["R1"]}))
        pg.route("**/api/import-alerts", lambda r: r.fulfill(json={"ok": True, "found": 2, "added": 2, "alreadyKnown": 0, "total": 2, "byPortal": {"Naukri": 2}}))
        pg.add_init_script("localStorage.setItem('autohire_autoresearch','0')")
        pg.route("**/api/tailor-resume", lambda r: r.fulfill(json={"ok": True, "tailored": {"summary": "TAILORED-SUMMARY-OK", "competencies": ["Operations Leadership"], "experience": [{"company": "Acme BPO", "position": "Director", "dates": "2020 – Present", "bullets": ["Led 200+ agents"]}], "notClaimed": ["EMS industry"], "dropped": {"bullets": 1, "competencies": []}, "generatedAt": "2026-12-14 10:00"}}))
        pg.goto(f"http://localhost:{port}/AutoHire.html"); pg.wait_for_timeout(1200)
        pg.evaluate("(d)=>{dmLastMode='live';dmRenderResults(d)}", DATA); pg.wait_for_timeout(300)
        check("no duplicate card list", pg.evaluate("document.querySelectorAll('#dm-list .dm-job, #dm-list .job').length") == 0)
        check("failed evaluations are reported", "5 of 7 evaluations did not finish" in pg.evaluate("document.getElementById('dm-list').innerText"), pg.evaluate("document.getElementById('dm-list').innerText"))
        meta = pg.evaluate("[...document.querySelectorAll('#job-list .job')].map(e=>e.innerText)")
        check("both matched jobs listed once", len(meta) == 2, len(meta))
        check("no '#undefined' badge", all("#undefined" not in m for m in meta))
        check("card chips: location, portal, posted, salary", any("naukri" in m.lower() and "Posted: 2 days ago" in m and "Gurugram" in m and "Salary" in m for m in meta), meta[:1])
        check("repeated chips removed", all("Likely eligible" not in m and "Senior leadership" not in m and "Relevant leadership role" not in m for m in meta))
        check("location-priority chip + default sort", any("Preferred city · Noida" in m for m in meta) and pg.evaluate("document.getElementById('sort').value") == "priority", meta[:1])
        check("header shows the last LIVE search date", "Last live search: 2026-12-11 12:11" in pg.evaluate("document.querySelector('.refresh-badge').innerText"), pg.evaluate("document.querySelector('.refresh-badge').innerText"))
        dl = pg.evaluate("document.getElementById('dm-list').textContent")
        check("one compact run summary (details collapsed)", "Run details" in dl and "AI read 7" in dl and "Where the 7 evaluated" not in dl)
        cnt = pg.evaluate("document.getElementById('dm-count').textContent")
        check("short headline, no duplicated source lists", "suitable jobs" in cnt and "Aggregators" not in cnt and len(cnt) < 140, cnt)
        body = pg.evaluate("document.querySelector('#job-list .job').textContent")
        check("matching jobs use the compact analysis", all(x in body for x in ("Why it fits", "Watch-outs", "Requirements", "Score breakdown", "Industry / domain fit")), body[:300])
        check("no all-zero score bars", "Role fit" not in body)
        # auto-research of top matches
        pg.evaluate("localStorage.setItem('autohire_autoresearch','1')"); pg.evaluate("autoResearchTop()"); pg.wait_for_timeout(3500)
        check("top matches are researched automatically", pg.evaluate("!!COMPANY_BRIEFS['lenskart']"))
        pg.evaluate("delete COMPANY_BRIEFS['lenskart']; localStorage.setItem('autohire_autoresearch','0'); localStorage.removeItem('autohire_live_briefs')")
        # one mode selector; quick-mode results use the same list + analysis, and feed CV Help / Interview Prep
        import quick_search as qs
        def qrow(url, title, sc, score_kind="ats"):
            j = {"url": url, "title": title, "company": "Globex", "location": "Noida", "portal": "Naukri", "postedAt": "2 days ago", "locationTier": 1, "locationFit": "Preferred city · Noida", "host": "naukri.com"}
            r = qs.ats_score(j, "Own P&L, CSAT, NPS, SLA governance, workforce management, salesforce, zendesk. 12+ years. MBA preferred.", qs.cand_profile("Director Operations 21+ years BPO CSAT NPS SLA P&L MBA", []))
            return {"url": url, "title": title, "company": "Globex", "location": "Noida", "portal": "Naukri", "postedAt": "2 days ago", "locationTier": 1, "score": r["score"], "jdText": "Own P&L, CSAT…", "evaluation": qs.ats_eval(j, r, "snippet")}
        pg.route("**/api/quick/terms", lambda r: r.fulfill(json={"ok": True, "keywords": ["bpo", "csat", "sla"], "designations": ["Director Operations"], "designationVariants": ["Head of Operations"], "industries": ["BFSI"], "allIndustries": ["BFSI", "Insurance"]}))
        pg.route("**/api/quick/run", lambda r: r.fulfill(json={"ok": True, "runId": "abc"}))
        QRES = {"state": "done", "message": "Done", "stats": {"poolSize": 6900, "matched": 2, "shown": 2, "byPortal": {"Naukri": 2}, "poolAgeMinutes": 5, "fullTextRead": 1},
                "results": [qrow("https://www.naukri.com/job-listings-1", "Head of Customer Support", 0), qrow("https://www.naukri.com/job-listings-new", "Director Customer Operations", 0)]}
        pg.route("**/api/quick/status*", lambda r: r.fulfill(json=QRES))
        pg.evaluate("(t)=>{resumeText=t}", RESUME)
        check("mode selector offers 3 modes", pg.evaluate("[...document.querySelectorAll('#search-mode option')].map(o=>o.textContent)") == ["Deep AI search", "ATS search", "Role & industry search"])
        pg.select_option("#search-mode", "ats"); pg.wait_for_timeout(900)
        check("single toolbar: mode + Search (Cancel hidden)", pg.evaluate("document.getElementById('quick-panel').style.display") == "block" and pg.locator("#tb-search").count() == 1 and pg.evaluate("document.getElementById('tb-cancel').hidden") and pg.evaluate("getComputedStyle(document.querySelector('.dm-bar')).display") == "none")
        check("old Auto/Refresh header controls are gone", pg.locator("#auto-interval").count() == 0)
        check("ATS keywords suggested from resume", "bpo" in pg.evaluate("document.getElementById('quick-panel').textContent").lower())
        check("Deep jobs stay visible while the ATS panel is open", pg.evaluate("document.querySelectorAll('#job-list .job').length") == 2)
        pg.locator("#tb-search").click(); pg.wait_for_timeout(2800)
        n = pg.evaluate("document.querySelectorAll('#job-list .job').length")
        check("ATS results are added; a job found by both searches is listed once", n == 3, n)
        check("badges show which search found each job", pg.evaluate("document.querySelector('#job-list').textContent").count("ATS ") >= 2 and "Deep AI" in pg.evaluate("document.querySelector('#job-list').textContent"))
        check("view chips with counts", all(x in pg.evaluate("document.getElementById('view-chips').innerText") for x in ("All searches", "Deep AI", "ATS", "Role")))
        card = pg.locator("#job-list .job", has_text="Globex").first; card.click(); pg.wait_for_timeout(300)
        body = card.text_content()
        check("ATS card uses the compact analysis", all(x in body for x in ("Keyword coverage", "Title match", "Keywords this job screens for", "Keywords you already have", "Missing keywords", "Assess with Deep AI")), body[:200])
        check("results line shows the Deep comparison", "never seen by Deep AI" in pg.evaluate("document.getElementById('qp-summary').innerText"), pg.evaluate("document.getElementById('qp-summary').innerText"))
        check("settings are collapsed after a search (jobs stay near the top)", pg.evaluate("document.querySelector('#quick-panel details.qp-acc').open") is False)
        labels = pg.evaluate("[{url:'https://job-boards.greenhouse.io/x/1'},{source:'Google Jobs via Naukri',url:'https://careers.acme.com/1'},{source:'Adzuna',url:'https://www.adzuna.in/details/1'},{portal:'LinkedIn',url:'https://in.linkedin.com/jobs/view/1'},{url:'https://jobs.lever.co/x/2'},{source:'JSearch via Foundit'}].map(srcLabelRaw)")
        check("source labels: portals by name, ATS hosts as careers page, APIs hidden", labels == ["Company careers page", "Naukri", "Aggregator", "LinkedIn", "Company careers page", "Foundit"], labels)
        check("no source/API names on cards", all(x not in pg.evaluate("document.getElementById('job-list').textContent") for x in ("SearchApi", "SerpApi", "JSearch", "greenhouse.io", "jobs.lever.co", "Google Jobs")))
        pg.select_option("#search-mode", "roles"); pg.wait_for_timeout(600)
        check("Role mode shows its own settings; earlier results stay", "Industry rule" in pg.evaluate("document.getElementById('quick-panel').textContent") and pg.evaluate("document.querySelectorAll('#job-list .job').length") == 3)
        pg.locator("#view-chips").get_by_role("button", name="Role").click(); pg.wait_for_timeout(300)
        check("filtering to a search with no results empties the list", pg.evaluate("document.querySelectorAll('#job-list .job').length") == 0)
        pg.locator("#view-chips").get_by_role("button", name="All searches").click(); pg.wait_for_timeout(300)
        pg.select_option("#search-mode", "ats"); pg.wait_for_timeout(300)
        ASSESS = {"ok": True, "result": dict(DATA["results"][0], jdText="Lead customer ops", job=dict(DATA["results"][0]["job"], url="https://www.linkedin.com/jobs/view/777/", title="Pasted Link Job", company="LinkCo"))}
        pg.route("**/api/assess-job", lambda r: r.fulfill(json=ASSESS))
        card = pg.locator("#job-list .job", has_text="Globex").first; card.click(); pg.wait_for_timeout(300)
        card.get_by_role("button", name="Assess with Deep AI").first.click(); pg.wait_for_timeout(900)
        check("Assess with Deep AI adds the job as a Deep result", "LinkCo" in pg.evaluate("document.getElementById('job-list').innerText"))
        # CV Help and Interview Prep see jobs from every mode
        opts = pg.evaluate("(()=>{buildJobSelectors();return [...document.querySelectorAll('#cv-job-select option, #prep-job-select option')].map(o=>o.textContent)})()")
        check("CV Help / Interview Prep list ATS jobs", any(o.startswith("ATS ") for o in opts) and any("Lenskart" in o for o in opts), opts[:4])
        pg.evaluate("switchTab('cv')")
        pg.evaluate("()=>{const s=document.getElementById('cv-job-select');s.value='https://www.naukri.com/job-listings-new';s.dispatchEvent(new Event('change'))}"); pg.wait_for_timeout(400)
        cvt = pg.evaluate("document.getElementById('cv-out').textContent")
        check("CV Help renders for an ATS job and builds the detailed resume by itself", "Globex" in cvt and ("detailed" in cvt.lower()), cvt[:200])
        pg.evaluate("switchTab('prep')")
        pg.evaluate("()=>{const s=document.getElementById('prep-job-select');s.value='https://www.naukri.com/job-listings-new';s.dispatchEvent(new Event('change'))}"); pg.wait_for_timeout(400)
        prt = pg.evaluate("document.getElementById('prep-out').textContent")
        check("Interview Prep renders for an ATS job", "Globex" in prt and "Company Overview" in prt, prt[:200])
        pg.evaluate("switchTab('jobs')"); pg.select_option("#search-mode", "deep"); pg.wait_for_timeout(300)
        pg.locator("#view-chips").get_by_role("button", name="Deep AI").click(); pg.wait_for_timeout(300)
        check("Deep list keeps its own jobs (+ the one assessed from a link)", pg.evaluate("document.querySelectorAll('#job-list .job').length") == 3 and pg.evaluate("document.getElementById('quick-panel').style.display") == "none")
        pg.locator("#link-row").evaluate("e=>e.hidden=false"); pg.fill("#link-url", "https://www.linkedin.com/jobs/view/777/"); pg.locator("#link-row >> text=Read & assess").click(); pg.wait_for_timeout(900)
        check("assess-by-link from the Jobs tab", "Done" in pg.evaluate("document.getElementById('link-status').innerText"), pg.evaluate("document.getElementById('link-status').innerText"))
        # CV help on a flattened resume text
        if RESUME:
            flat = " ".join(RESUME.split("\n"))
            pg.evaluate("(t)=>{resumeText=t}", flat)
            ok = pg.evaluate("(()=>{try{const o=clientTailorResume(JOBS[0]);return typeof o==='string'?o.length:1}catch(e){return 'ERR '+e.message}})()")
            check("CV help works on flattened resume text (or defers cleanly to AI)", isinstance(ok, int) or "AI" in str(ok) or "employment" in str(ok).lower(), ok)
            pg.evaluate("(t)=>{resumeText=t}", RESUME)
            ok2 = pg.evaluate("(()=>{try{const o=clientTailorResume(JOBS[0]);return typeof o==='string'?o.length:1}catch(e){return 'ERR '+e.message}})()")
            check("CV help works on normal resume text", isinstance(ok2, int), ok2)
        # AI fallback: single-line text fails locally, then the (mocked) AI parse makes CV help work
        if RESUME:
            ai = {"ok": True, "profile": {"name": "Asha Verma", "contact": "Delhi NCR | asha@example.com", "summary": "S", "skills": ["Ops"], "certifications": [], "education": [],
                  "experience": [{"company": "Acme BPO", "title": "Director", "location": "Noida", "dates": "2020 – Present", "bullets": ["Led 200 agents"]}]}}
            pg.route("**/api/parse-resume", lambda r: r.fulfill(json=ai))
            flat1 = " ".join(RESUME.split())
            pg.evaluate("(t)=>{resumeText=t;try{clientTailorResume(JOBS[0])}catch(e){}}", flat1); pg.wait_for_timeout(700)
            ok3 = pg.evaluate("(()=>{try{const o=clientTailorResume(JOBS[0]);return typeof o==='string'?o.length:1}catch(e){return 'ERR '+e.message}})()")
            check("AI resume parse rescues unparseable text", isinstance(ok3, int), ok3)
        # detailed AI-tailored resume
        if RESUME:
            pg.evaluate("(t)=>{resumeText=t}", RESUME); pg.evaluate("switchTab('cv')")
            pg.evaluate("()=>{const s=document.getElementById('cv-job-select');s.selectedIndex=1;s.dispatchEvent(new Event('change'))}"); pg.wait_for_timeout(300)
            pg.wait_for_timeout(900)           # created automatically when the job is selected
            cv = pg.evaluate("document.getElementById('cv-out').textContent")
            check("AI tailored resume shown with coverage + do-not-claim", "TAILORED-SUMMARY-OK" in cv and "Requirement coverage" in cv and "EMS industry" in cv, cv[:150])
            check("downloads use the tailored text", "TAILORED-SUMMARY-OK" in pg.evaluate("clientTailorResume(jobByUrl(document.getElementById('cv-job-select').value))"))
        # interview prep
        pg.evaluate("switchTab('prep')")
        pg.evaluate("()=>{const s=document.getElementById('prep-job-select');s.selectedIndex=1;s.dispatchEvent(new Event('change'))}"); pg.wait_for_timeout(200)
        check("no 'No verified company brief' dead end", "No verified company brief" not in pg.evaluate("document.getElementById('prep-out').innerText"))
        pg.wait_for_timeout(1500)          # research starts by itself when the job is opened
        check("company research ran by itself and is shown", "SCOPE-OK" in pg.evaluate("document.getElementById('prep-out').innerText"), pg.evaluate("document.getElementById('prep-out').innerText")[:300])
        pg.locator("#prep-out .subtab", has_text="Interview Prep").first.click(); pg.wait_for_timeout(200)
        if RESUME:
            pg.evaluate("(t)=>{resumeText=t}", RESUME); pg.evaluate("renderPrepSafe()")
            pg.locator("#pp-btn").click(); pg.wait_for_timeout(500)
            check("personalised answers rendered", "Tell me about scaling ops" in pg.evaluate("document.getElementById('prep-out').innerText"))
        # portal hub
        pg.route("**/api/imported-jobs", lambda r: r.fulfill(json={"count": 0, "byPortal": {}, "imapConfigured": False, "captureEnabled": True, "openPortals": ["linkedin"]}))
        pg.route("**/api/portals/capture", lambda r: r.fulfill(json={"ok": True, "found": 12, "added": 9, "alreadyKnown": 3, "hasDescription": False}))
        pg.evaluate("switchTab('portals')"); pg.evaluate("loadSearchCoverage()"); pg.wait_for_timeout(1200)
        check("capture control offered when a portal window is open", pg.locator("#capture-portal").count() == 1)
        pg.evaluate("document.querySelector('#alert-import-card details').open=true")
        pg.locator("#capture-box >> text=Capture this page").click(); pg.wait_for_timeout(400)
        check("capture result shown", "Found 12 job(s): 9 new" in pg.evaluate("document.getElementById('capture-out').innerText"))
        check("alert-import card mounted in Portal Hub", pg.locator("#alert-import-card").count() == 1 and pg.locator("#hub-link").count() == 1)
        pg.fill("#alert-import-text", "https://www.naukri.com/job-listings-x-1"); pg.locator("#alert-import-card").get_by_role("button", name="Import", exact=True).click(); pg.wait_for_timeout(400)
        check("import result shown", "2 new" in pg.evaluate("document.getElementById('alert-import-out').innerText"), pg.evaluate("document.getElementById('alert-import-out').innerText"))
        check("no JavaScript errors", not errs, errs[:2])
        b.close()
finally:
    srv.terminate()
print("\nUI tests:", "FAILED " + str(fails_list) if fails_list else "all passed"); sys.exit(1 if fails_list else 0)
