"""v7.5.64 - job facts, link reader, portal-share shortlist, location gap, smart pre-filter, adaptive pacing."""
import os, sys, json, io, tempfile, unittest, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import job_facts as jf, page_reader as pr, location_pref as lp, evaluate_candidate as ev, candidate_profile as cp, job_search
from test_v7548_core_assessment import payload
from pathlib import Path

class Facts(unittest.TestCase):
    def test_salary_experience_mode(self):
        self.assertEqual(jf.salary_from_text("CTC ₹ 25 - 40 LPA"), "₹25–40 LPA"); self.assertEqual(jf.salary_from_text("30-45 Lacs P.A."), "₹30–45 LPA")
        self.assertEqual(jf.salary_from_text("INR 3,000,000 - 4,500,000"), "₹30–45 LPA"); self.assertEqual(jf.salary_from_text("$120,000 - $150,000"), "$120k–$150k")
        self.assertEqual(jf.salary_from_text("competitive salary"), ""); self.assertEqual(jf.salary_from_text("we pay $5 - 10"), "")
        self.assertEqual(jf.salary_from_item({"salary": {"text": "Not disclosed"}}), ""); self.assertEqual(jf.salary_from_item({"salary_min": 3500000, "salary_max": 4500000}), "₹35–45 LPA")
        self.assertEqual(jf.experience_from_text("12-18 Yrs"), "12–18 yrs"); self.assertEqual(jf.experience_from_text("Minimum 15 years of experience"), "15+ yrs")
        self.assertEqual(jf.extract({"location": "Remote, India", "title": "Head", "snippet": "₹ 40-60 LPA | 12-18 Yrs"}), {"salary": "₹40–60 LPA", "experience": "12–18 yrs", "workMode": "Remote"})
        self.assertEqual(jf.work_mode({"location": "Noida", "title": "Director (Hybrid)"}), "Hybrid"); self.assertEqual(jf.work_mode({"location": "Noida", "title": "Director"}), "On-site")
    def test_evaluation_carries_facts_and_cached_results_are_upgraded(self):
        ev.CACHE = Path(tempfile.mkdtemp()); ev._call_llm = lambda s, u: json.dumps(payload())
        prof = {"resumeHash": "t", "facts": {"name": "C"}, "preferences": {"locations": ["India"]}, "inferences": {}}
        job = {"title": "Head CS", "company": "X", "url": "https://x.com/1", "location": "Noida", "salary": "₹40–60 LPA", "jdSourceQuality": "full"}
        r = ev.evaluate(prof, "Director of customer operations with customer retention experience in India.", job, "Lead customer operations. Experience: 12-18 years. " * 40)
        self.assertEqual((r["jobFacts"]["salary"], r["jobFacts"]["experience"]), ("₹40–60 LPA", "12–18 yrs"))

class LinkReader(unittest.TestCase):
    def _open(self, html, code=200):
        class R:
            headers = {}
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s, n=-1): return html.encode()
            def geturl(s): return "https://www.example-portal.com/job/1"
        def fake(req, timeout=0):
            if code != 200: raise urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(b""))
            return R()
        self.o = urllib.request.urlopen; urllib.request.urlopen = fake
    def tearDown(self):
        if hasattr(self, "o"): urllib.request.urlopen = self.o
    def test_reads_structured_jobposting(self):
        import urllib.request as ur; globals()["urllib"].request = ur
        ld = {"@context": "https://schema.org", "@type": "JobPosting", "title": "Head of Customer Support", "hiringOrganization": {"name": "Lenskart"},
              "jobLocation": {"address": {"addressLocality": "Gurugram", "addressRegion": "Haryana", "addressCountry": "IN"}}, "datePosted": "2026-12-10",
              "description": "<p>Lead customer support operations.</p>" + "<li>Own CSAT, NPS and SLA governance across channels.</li>" * 20,
              "baseSalary": {"currency": "INR", "value": {"minValue": 3500000, "maxValue": 4500000}}}
        self._open(f'<html><head><script type="application/ld+json">{json.dumps(ld)}</script></head><body>x</body></html>')
        out = pr.read_job_page("https://www.example-portal.com/job/1")
        self.assertTrue(out["ok"]); self.assertEqual((out["title"], out["company"], out["location"], out["salary"]), ("Head of Customer Support", "Lenskart", "Gurugram, Haryana, IN", "₹35–45 LPA"))
        self.assertIn("CSAT", out["description"])
    def test_login_wall_and_blocked_are_reported_honestly(self):
        import urllib.request as ur; globals()["urllib"].request = ur
        self._open("<html><body>Sign in to view this job. Join now.</body></html>"); out = pr.read_job_page("https://www.linkedin.com/jobs/view/1")
        self.assertFalse(out["ok"]); self.assertIn("Paste the job description", out["reason"]); urllib.request.urlopen = self.o
        self._open("", code=999); out = pr.read_job_page("https://www.linkedin.com/jobs/view/1"); self.assertFalse(out["ok"]); self.assertIn("blocked", out["reason"])
    def test_not_a_link(self): self.assertFalse(pr.read_job_page("hello")["ok"])
import urllib.request

class Shortlist(unittest.TestCase):
    def test_indian_portal_jobs_keep_a_guaranteed_share(self):
        boards = [{"url": f"b{i}", "host": "boards.greenhouse.io", "locationTier": 1} for i in range(200)]
        portals = [{"url": f"p{i}", "host": "www.naukri.com", "portal": "Naukri", "locationTier": 1} for i in range(40)]
        top = lp.shortlist(boards + portals, 100)
        self.assertGreaterEqual(sum(1 for j in top if j["url"].startswith("p")), 35)                 # 35 % reserved for Naukri/LinkedIn/etc.
    def test_location_bonus_demotes_non_preferred_cities(self):
        self.assertGreater(lp.SORT_BONUS[1] - lp.SORT_BONUS[3], 8)
    def test_non_preferred_city_is_stated_as_a_gap_not_ignored(self):
        ev.CACHE = Path(tempfile.mkdtemp()); ev._call_llm = lambda s, u: json.dumps(payload())
        prof = {"resumeHash": "t", "facts": {"name": "C"}, "preferences": {"locations": ["India"]}, "inferences": {}}
        job = {"title": "Director Operations BPO", "company": "Y", "url": "https://y.com/1", "location": "Chennai, Tamil Nadu", "locationTier": 3, "locationFit": "Other Indian city (relocation)", "jdSourceQuality": "full"}
        r = ev.evaluate(prof, "Director of customer operations with customer retention experience in India.", job, "Lead operations. " * 60)
        self.assertTrue(any("Chennai" in g and "preferred locations" in g for g in r["gaps"]))

class Prefilter(unittest.TestCase):
    def test_unrelated_jobs_are_skipped_before_ai(self):
        rows = [{"url": f"https://boards.greenhouse.io/x/jobs/{i}", "title": t, "company": f"Co{i}", "snippet": s, "host_name": "boards.greenhouse.io", "location": "Noida", "source": "greenhouse"} for i, (t, s) in enumerate(
            [("Director Operations", "Lead BPO operations, CSAT, SLA governance, workforce management") for _ in range(70)] + [("Gardener", "trim hedges and mow lawns") for _ in range(30)])]
        orig = job_search.web_search; job_search.web_search = lambda q, num=500: rows
        try:
            prof = {"resumeHash": "x", "facts": {}, "preferences": {}, "inferences": {"roleFamilies": [{"name": "Operations"}]}}
            resume = "Director Operations with 21+ years in BPO and contact centre operations. Owned P&L, CSAT, NPS, SLA governance, workforce management."
            jobs, stats = job_search.search_jobs(prof, per_group=1, locations=["India"], return_stats=True, resume_text=resume)
        finally: job_search.web_search = orig
        self.assertNotIn("Gardener", [j["title"] for j in jobs]); self.assertEqual(stats["unrelatedSkippedBeforeAI"], 30)

class Pacing(unittest.TestCase):
    def test_rate_halves_on_429_and_recovers(self):
        os.environ["GEMINI_API_KEY"] = "k"; os.environ["AUTOHIRE_LLM_RPM"] = "0"; cp._RPM_STATE.update(rpm=0.0, ok=0)
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s): return json.dumps({"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}).encode()
        state = {"n": 0}
        def fake(req, timeout=0):
            state["n"] += 1
            if state["n"] == 1: raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(b'{"error":{"details":[{"retryDelay":"1s"}]}}'))
            return R()
        orig, osl = urllib.request.urlopen, cp.time.sleep; urllib.request.urlopen = fake; cp.time.sleep = lambda *_: None
        os.environ["AUTOHIRE_LLM_RPM"] = "40"
        try:
            cp._gemini_generate("s", "u"); self.assertEqual(cp._RPM_STATE["rpm"], 20.0)                  # halved after the 429
            for _ in range(8): cp._gemini_generate("s", "u")
            self.assertGreater(cp._RPM_STATE["rpm"], 20.0)                                               # speeds up again after quiet calls
        finally: urllib.request.urlopen = orig; cp.time.sleep = osl; os.environ.pop("GEMINI_API_KEY", None); os.environ.pop("AUTOHIRE_LLM_RPM", None); cp._RPM_STATE.update(rpm=0.0, ok=0)

if __name__ == "__main__":
    unittest.main(verbosity=1)
