"""v7.5.65 - level / field-of-work gates, requirement-line reading, fast key check, JSearch v2 + Jooble fallbacks, comprehensive resume."""
import os, sys, json, io, time, tempfile, unittest, urllib.error, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import fit_gates as fg, quick_search as q, evaluate_candidate as ev, candidate_profile as cp, ai_helpers as ai
from test_v7548_core_assessment import payload
from pathlib import Path

RESUME = open(os.path.join(ROOT, "data", "resume_srikant.txt"), encoding="utf-8").read()
BAD = ["Director HR Operations", "Senior Security Operations Engineer", "Clinical Operations Manager", "Operations Manager", "Ad Sales (KAM) - Manager",
       "Director - Clinical Operations", "Operations Executive", "Assistant Manager Retention & Collection"]
GOOD = ["Director of Operations - BPO", "Head of Customer Success", "VP Service Delivery", "Associate Director Operations", "Business Head - Sales Operations", "Head of Customer Support", "Chief Customer Officer"]

class Gates(unittest.TestCase):
    def test_titles_from_the_screenshot(self):
        g = fg.Gate(RESUME)
        self.assertGreaterEqual(g.cand, 4)
        for t in BAD: self.assertTrue(g.reject(t), t)
        for t in GOOD: self.assertEqual(fg.Gate(RESUME).reject(t), "", t)
    def test_reasons_are_counted_and_levels_can_be_relaxed(self):
        g = fg.Gate(RESUME); [g.reject(t) for t in BAD]
        self.assertGreater(g.counts["below your level"], 0); self.assertGreater(g.counts["different field of work"], 0)
        self.assertEqual(fg.Gate(RESUME, "any").reject("Operations Manager"), "") ; self.assertEqual(fg.Gate(RESUME, "lower1").reject("Senior Manager Customer Operations"), "")
    def test_suggested_designations_are_your_current_band(self):
        d = q.extract_terms(RESUME)["designations"]
        self.assertTrue(d and all(fg.title_level(x) >= 3.5 for x in d), d)
    def test_jd_about_another_profession_is_rejected_by_its_text(self):
        jd = "Clinical trial operations. Patient safety, GCP, hospital sites, pharma sponsors, clinical monitoring, patient recruitment. " * 4
        self.assertEqual(fg.text_conflict(jd, RESUME), "clinical")

class Ats(unittest.TestCase):
    JD = ("Head of Customer Operations\nAbout us\nWe are a large company.\nRequirements\n- 12+ years of experience leading contact centre operations at scale\n"
          "- Proven ownership of P&L, CSAT, NPS and SLA governance\n- Experience in workforce management and capacity planning\n- Hands-on with Salesforce and Zendesk administration\n"
          "- Knowledge of kubernetes clusters and terraform pipelines\nBenefits\n- Health insurance")
    def test_requirement_lines_are_read_and_checked_against_the_resume(self):
        lines = fg.requirement_lines(self.JD); self.assertGreaterEqual(len(lines), 4)
        cov, miss = fg.requirement_coverage(lines, RESUME)
        self.assertTrue(any("workforce management" in l for l, _ in cov)); self.assertTrue(any("kubernetes" in l for l in miss)); self.assertTrue(all(e for _, e in cov))
    def test_run_hides_wrong_level_and_field_and_explains_requirements(self):
        tmp = tempfile.TemporaryDirectory(); q.POOL_FILE = Path(tmp.name) / "p.json.gz"
        mk = lambda i, t, s: {"url": f"https://a/{i}", "title": t, "company": "Co", "location": "Noida", "snippet": s, "host": "x", "locationTier": 1}
        sn = "Own P&L, CSAT, NPS, SLA governance, workforce management, contact center operations, BPO operations, customer experience"
        q.save_pool([mk(1, "Head of Customer Operations", self.JD)] + [mk(10 + i, t, sn) for i, t in enumerate(BAD)] + [mk(30, "VP Service Delivery", sn)])
        rid = q.start_run("ats", {"resumeText": RESUME, "keywords": [], "minScore": 0, "readTop": 0})
        for _ in range(100):
            if q.RUNS[rid]["state"] != "running": break
            time.sleep(0.05)
        r = q.RUNS[rid]; titles = [x["title"] for x in r["results"]]
        self.assertEqual(r["state"], "done"); self.assertEqual(sorted(titles), ["Head of Customer Operations", "VP Service Delivery"])
        self.assertEqual(sum(r["stats"]["hidden"].values()), len(BAD))
        ev0 = [x for x in r["results"] if x["title"].startswith("Head")][0]["evaluation"]
        self.assertTrue(any(g["classification"] == "requirement" and g["status"] == "met" and g["resumeEvidence"] for g in ev0["gates"]))
        self.assertTrue(any("kubernetes" in g["text"] and g["status"] == "not_evidenced" for g in ev0["gates"]))

class DeepCaps(unittest.TestCase):
    def _run(self, title):
        ev.CACHE = Path(tempfile.mkdtemp()); p = payload()
        for d in p["suitability"]["dimensions"].values(): d["score"] = 92
        ev._call_llm = lambda s, u: json.dumps(p)
        job = {"title": title, "company": "X", "url": "https://x.com/" + title.replace(" ", "-"), "location": "Noida", "jdSourceQuality": "full"}
        return ev.evaluate({"resumeHash": "t", "facts": {"name": "C"}, "preferences": {"locations": ["India"]}, "inferences": {}}, RESUME, job, "Lead customer operations. " * 80)
    def test_wrong_level_or_field_can_no_longer_score_as_suitable(self):
        r = self._run("Operations Manager"); self.assertLessEqual(r["matchScore"], 59); self.assertTrue(any("below your level" in a for a in r["scoreAdjustments"]))
        r = self._run("Director HR Operations"); self.assertLessEqual(r["matchScore"], 49); self.assertTrue(any("different field" in a for a in r["scoreAdjustments"]))
        r = self._run("Head of Customer Success"); self.assertGreaterEqual(r["matchScore"], 60)

class Plumbing(unittest.TestCase):
    def test_key_check_is_fast_and_does_not_retry_or_wait(self):
        os.environ["GEMINI_API_KEY"] = "k"; calls = {"n": 0}; slept = []
        def fake(req, timeout=0): calls["n"] += 1; raise urllib.error.HTTPError(req.full_url, 503, "x", {}, io.BytesIO(b"high demand"))
        o, osl = urllib.request.urlopen, cp.time.sleep; urllib.request.urlopen = fake; cp.time.sleep = lambda s: slept.append(s)
        try: out = cp.validate_zai_key()
        finally: urllib.request.urlopen = o; cp.time.sleep = osl; os.environ.pop("GEMINI_API_KEY", None)
        self.assertEqual((calls["n"], slept), (1, [])); self.assertEqual(out["status"], "busy"); self.assertFalse(out["ok"])
    def test_jsearch_uses_v2_and_falls_back_on_404(self):
        os.environ.update(JSEARCH_API_KEY="k", AUTOHIRE_FEED_CACHE_TTL="0"); seen = []; orig = cp._fetch_json
        def fake(url, timeout=20, headers=None):
            seen.append(url)
            if "rapidapi.com/search-v2" in url: raise urllib.error.HTTPError(url, 404, "nf", {}, io.BytesIO(b""))
            if "rapidapi.com/search?" in url: return {"data": []}
            return {}
        cp._fetch_json = fake
        try: rows, stats = cp._fetch_aggregator_sources("director operations")
        finally: cp._fetch_json = orig; os.environ.pop("JSEARCH_API_KEY", None)
        self.assertTrue(any("/search-v2" in u for u in seen) and any("rapidapi.com/search?" in u for u in seen)); self.assertEqual([e for e in stats["aggregatorErrors"] if "jsearch" in e], [])
    def test_jooble_falls_back_to_the_global_domain(self):
        os.environ.update(JOOBLE_API_KEY="k", JOOBLE_API_DOMAIN="in.jooble.org", AUTOHIRE_FEED_CACHE_TTL="0"); seen = []; o = urllib.request.urlopen; orig = cp._fetch_json
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s, n=-1): return json.dumps({"jobs": []}).encode()
        def fake(req, timeout=0):
            u = req.full_url if hasattr(req, "full_url") else req; seen.append(u)
            if "in.jooble.org" in u: raise urllib.error.HTTPError(u, 403, "Forbidden", {}, io.BytesIO(b""))
            return R()
        urllib.request.urlopen = fake; cp._fetch_json = lambda *a, **k: {}
        try: rows, stats = cp._fetch_aggregator_sources("director operations")
        finally: urllib.request.urlopen = o; cp._fetch_json = orig; os.environ.pop("JOOBLE_API_KEY", None); os.environ.pop("JOOBLE_API_DOMAIN", None)
        self.assertTrue(any("://jooble.org" in u for u in seen)); self.assertEqual([e for e in stats["aggregatorErrors"] if "jooble" in e.lower()], [])

class Resume(unittest.TestCase):
    def test_tailored_resume_is_never_thinner_than_the_original_and_adds_achievements(self):
        bullets = [f"Delivered result number {i} across {100 + i} associates in customer operations" for i in range(12)]
        prof = {"name": "C", "summary": "Operations leader with 21+ years", "experience": [{"company": "Inspiretek", "position": "Director", "dates": "2024", "bullets": bullets}]}
        res = " ".join(bullets) + " 21+ years Inspiretek"
        o = ai.llm_generate; ai.llm_generate = lambda *a, **k: json.dumps({"summary": "Operations leader with 21+ years", "achievements": ["Delivered result number 3 across 103 associates in customer operations", "Grew revenue 900% overnight"],
            "competencies": ["customer operations"], "experience": [{"company": "Inspiretek", "bullets": [bullets[0]]}]})
        try: out = ai.tailor_resume_ai(prof, {"title": "Head"}, {"gates": []}, res)
        finally: ai.llm_generate = o
        self.assertGreaterEqual(len(out["experience"][0]["bullets"]), 8)                       # topped up with the candidate's own bullets
        self.assertEqual(out["achievements"], ["Delivered result number 3 across 103 associates in customer operations"])   # invented 900% rejected

if __name__ == "__main__":
    unittest.main(verbosity=1)
