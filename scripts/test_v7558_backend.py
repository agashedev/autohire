"""v7.5.58 backend tests: location prefilter, Gemini pacing/quota, AI helpers (grounded + verified), alert importer."""
import os, sys, json, time, tempfile, unittest, io
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import candidate_profile as cp, ai_helpers as ai, alert_import as al, ranking
from pathlib import Path

RESUME = ("SRIKANT SAMPLE\nDirector Operations at INSPIRESTEK SOFTWARE Jun 2024 - Present\nLead 200+ BPO professionals supporting US and UK operations\n"
          "Built SLA dashboards and owned P&L for customer operations across Noida and Delhi NCR\nGalaxy BPM Director 2018 - 2024 scaled sites to 600 FTE\n") * 3

class Prefilter(unittest.TestCase):
    def test_outside_country_is_dropped_but_doubt_is_kept(self):
        jobs = [{"location": l} for l in ["Sydney", "Austin, TX", "Remote - US", "London, UK", "Gurugram, Haryana", "Remote", "", "Anywhere", "Remote, India", "Indianapolis, IN"]]
        kept, dropped = ranking.location_prefilter(jobs, {"preferences": {}})
        self.assertEqual([j["location"] for j in dropped], ["Sydney", "Austin, TX", "Remote - US", "London, UK"])
        self.assertEqual(len(kept), 6)
    def test_relocation_preference_disables_it(self):
        kept, dropped = ranking.location_prefilter([{"location": "Sydney"}], {"preferences": {"notes": "open to relocation abroad"}})
        self.assertEqual((len(kept), len(dropped)), (1, 0))

class Pacing(unittest.TestCase):
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("AUTOHIRE_LLM_RPM", "GEMINI_API_KEY", "GEMINI_FALLBACK_MODELS")}
        os.environ["GEMINI_API_KEY"] = "k"; cp._QUOTA_BLOCK.update(until=0.0, msg=""); cp._RPM_STATE.update(rpm=0.0, ok=0)
    def tearDown(self):
        for k, v in self.env.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v
        cp._QUOTA_BLOCK.update(until=0.0, msg=""); cp._LLM_NEXT[0] = 0.0; cp._RPM_STATE.update(rpm=0.0, ok=0)
    def test_pace_spaces_calls(self):
        os.environ["AUTOHIRE_LLM_RPM"] = "600"; cp._LLM_NEXT[0] = 0.0
        slept = []; orig = cp.time.sleep; cp.time.sleep = lambda s: slept.append(s)
        try: cp._llm_pace(); cp._llm_pace(); cp._llm_pace()
        finally: cp.time.sleep = orig
        self.assertEqual(len(slept), 2); self.assertTrue(all(0 < s <= 0.35 for s in slept)); self.assertLess(slept[0], slept[1])
    def test_daily_quota_fails_fast_for_all_following_calls(self):
        import urllib.request, urllib.error
        calls = {"n": 0}
        def fake(req, timeout=0):
            calls["n"] += 1
            raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(b'{"error":{"message":"Quota exceeded ... GenerateRequestsPerDayPerProjectPerModel-FreeTier"}}'))
        os.environ["AUTOHIRE_LLM_RPM"] = "0"; orig = urllib.request.urlopen; urllib.request.urlopen = fake
        try:
            with self.assertRaises(RuntimeError) as c1: cp._gemini_generate("s", "u")
            self.assertIn("DAILY quota", str(c1.exception)); first = calls["n"]
            with self.assertRaises(RuntimeError): cp._gemini_generate("s", "u")
            self.assertEqual(calls["n"], first)                        # second call made NO network request
        finally: urllib.request.urlopen = orig
    def test_fallback_model_is_tried_on_429(self):
        import urllib.request, urllib.error
        seen = []
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s): return json.dumps({"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}).encode()
        def fake(req, timeout=0):
            seen.append(req.full_url)
            if "model-a" in req.full_url: raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(b"rate"))
            return R()
        os.environ["AUTOHIRE_LLM_RPM"] = "0"; os.environ["GEMINI_FALLBACK_MODELS"] = "model-b"
        orig = urllib.request.urlopen; urllib.request.urlopen = fake
        try: out = cp._gemini_generate("s", "u", model="model-a")
        finally: urllib.request.urlopen = orig
        self.assertEqual(out["text"], "ok"); self.assertTrue(seen[-1].endswith("model-b:generateContent"))

class AiHelpers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); ai.BRIEF_CACHE = Path(self.tmp.name) / "briefs.json"
        self.g, self.l = ai._gemini_generate, ai.llm_generate
    def tearDown(self): ai._gemini_generate, ai.llm_generate = self.g, self.l
    def test_company_research_returns_sources_and_caches(self):
        n = {"c": 0}
        def fake(system, user, **k):
            n["c"] += 1
            return {"text": json.dumps({"scope": "Eyewear retailer", "culture": "c", "recruitment_process": "r", "requirements": "q", "salary_structure": "Not found in sources", "notable": "n"}),
                    "grounding": {"groundingChunks": [{"web": {"uri": "https://example.com/a"}}, {"web": {"uri": "https://example.com/a"}}]}}
        ai._gemini_generate = fake
        b = ai.research_company("Lenskart", "Head of CS", "Gurugram")
        self.assertEqual(b["sources"], ["https://example.com/a"]); self.assertTrue(b["live"])
        b2 = ai.research_company("Lenskart"); self.assertTrue(b2.get("cached")); self.assertEqual(n["c"], 1)
    def test_interview_answers_keep_only_verified_resume_evidence(self):
        ai.llm_generate = lambda *a, **k: json.dumps({"questions": [
            {"category": "Leadership", "question": "Scale?", "answer": "I led 200+ professionals.", "resumeEvidence": ["Lead 200+ BPO professionals supporting US and UK operations", "Won a Nobel prize"], "gapNote": ""},
            {"category": "Gap", "question": "D2C?", "answer": "x", "resumeEvidence": ["invented employer Google"], "gapNote": "bridge"}], "questionsToAsk": ["a"], "risks": ["b"]})
        r = ai.interview_prep({"title": "Head", "company": "Lenskart"}, {"summary": "s", "gates": []}, RESUME)
        q0, q1 = r["questions"]
        self.assertEqual(q0["resumeEvidence"], ["Lead 200+ BPO professionals supporting US and UK operations"]); self.assertTrue(q0["grounded"])
        self.assertEqual(q1["resumeEvidence"], []); self.assertFalse(q1["grounded"])
    def test_ai_resume_parse_drops_invented_employers_and_bullets(self):
        ai.llm_generate = lambda *a, **k: json.dumps({"name": "Srikant Sample", "experience": [
            {"company": "INSPIRESTEK SOFTWARE", "title": "Director", "dates": "Jun 2024 - Present", "bullets": ["Lead 200+ BPO professionals supporting US and UK operations", "Won company of the year award"]},
            {"company": "Totally Invented Corp", "title": "CEO", "bullets": ["Did things"]}]})
        p = ai.parse_resume_ai(RESUME)
        self.assertEqual([e["company"] for e in p["experience"]], ["INSPIRESTEK SOFTWARE"])
        self.assertEqual(p["experience"][0]["bullets"], ["Lead 200+ BPO professionals supporting US and UK operations"])

ALERT_HTML = """<html><body><table>
<tr><td><a href="https://www.naukri.com/job-listings-director-customer-operations-hexaware-170626015636?src=mail">Director - Customer Operations</a></td></tr>
<tr><td>Hexaware Technologies</td></tr><tr><td>Noida, Pune</td></tr>
<tr><td><a href="https://www.naukri.com/mailers/unsubscribe">Unsubscribe</a></td></tr>
<tr><td><a href="https://www.foundit.in/job/vp-service-delivery-globex-12345">VP Service Delivery</a></td></tr><tr><td>Globex</td></tr><tr><td>Mumbai</td></tr>
</table></body></html>"""
class Alerts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); al.STORE = Path(self.tmp.name) / "imp.json"
    def test_html_alert_parsing(self):
        rows = al.parse_alert_text("", ALERT_HTML)
        self.assertEqual([r["portal"] for r in rows], ["Naukri", "Foundit"])
        self.assertEqual((rows[0]["title"], rows[0]["company"], rows[0]["location"]), ("Director - Customer Operations", "Hexaware Technologies", "Noida, Pune"))
    def test_pasted_links_and_dedupe_and_store(self):
        txt = "Head of Customer Support\nhttps://in.linkedin.com/jobs/view/head-of-customer-support-3456\nLenskart\nGurugram\nhttps://www.naukri.com/job-listings-x-1 Senior Director Ops\nhttps://example.com/not-a-job"
        rows = al.parse_alert_text(txt)
        self.assertEqual(sorted(r["portal"] for r in rows), ["LinkedIn", "Naukri"])
        r1 = al.save_imported(rows); r2 = al.save_imported(rows)
        self.assertEqual((r1["added"], r2["added"], r2["alreadyKnown"]), (2, 0, 2))
    def test_eml_parsing(self):
        raw = ("From: alerts@naukri.com\nSubject: jobs\nMIME-Version: 1.0\nContent-Type: text/html; charset=utf-8\n\n" + ALERT_HTML).encode()
        self.assertEqual(len(al.parse_eml(raw)), 2)
    def test_imported_jobs_join_search(self):
        import job_search
        al.save_imported(al.parse_alert_text("", ALERT_HTML))
        orig = job_search.web_search; job_search.web_search = lambda q, num=500: []
        import alert_import; alert_import.STORE = al.STORE
        try:
            prof = {"resumeHash": "x", "facts": {}, "preferences": {}, "inferences": {"roleFamilies": [{"name": "Customer Operations"}]}}
            jobs = job_search.search_jobs(prof, per_group=1, locations=["India"])
        finally: job_search.web_search = orig
        self.assertTrue(any(j.get("portal") == "Naukri" and j.get("sourceAttribution", "").startswith("Portal alert") for j in jobs), [j.get("title") for j in jobs])

if __name__ == "__main__":
    unittest.main(verbosity=1)
