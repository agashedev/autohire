"""v7.5.62 - free Keyword and Role/Industry searches (no AI) over the saved pool of discovered jobs."""
import os, sys, json, time, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import quick_search as q
from pathlib import Path

POOL = [
 {"url": "https://a/1", "title": "Head of Customer Success", "company": "Lenskart", "location": "Gurugram", "snippet": "Own CSAT, NPS and retention for a BPO partner network. P&L ownership. Contact centre SLA governance.", "host": "x", "locationTier": 2, "locationFit": "Near Delhi NCR"},
 {"url": "https://a/2", "title": "Director - Operations", "company": "Acme BFSI", "location": "Noida", "snippet": "Lead banking operations and workforce planning for a call centre of 800 FTE", "host": "x", "locationTier": 1, "locationFit": "Preferred city · Noida"},
 {"url": "https://a/3", "title": "Software Engineer", "company": "Foo", "location": "Pune", "snippet": "Python, SQL, cloud", "host": "x", "locationTier": 3},
 {"url": "https://a/4", "title": "VP Service Delivery", "company": "Globex", "location": "Remote, India", "snippet": "Insurance claims service delivery, KPI and SLA governance", "host": "x", "locationTier": 1},
 {"url": "https://a/5", "title": "Senior Manager - Operations", "company": "Bar", "location": "Mumbai", "snippet": "Manage operations team", "host": "x", "locationTier": 3},
 {"url": "https://a/6", "title": "Operations Executive", "company": "Baz", "location": "Noida", "snippet": "entry level data entry", "host": "x", "locationTier": 1},
]

class Terms(unittest.TestCase):
    def test_extraction_from_a_resume(self):
        txt = ("SRIKANT SAMPLE\nDirector – Operations | Noida\nJun 2024 – Present  Inspiretek\nLead 200+ BPO professionals; owned P&L, CSAT, NPS and SLA governance for US and UK contact centre operations\n"
               "Head of Customer Success at Galaxy BPM (insurance, BFSI, travel). Built workforce management and capacity planning.\nSkills: Six Sigma | Customer Retention | CRM\n") * 2
        t = q.extract_terms(txt)
        self.assertTrue(any(d.startswith("Director Operations") for d in t["designations"])); self.assertTrue(any(d.startswith("Head Customer Success") or d.startswith("Head of Customer") for d in t["designations"]), t["designations"])
        self.assertTrue({"bpo", "p&l", "csat", "workforce management", "six sigma"} <= set(t["keywords"])); self.assertIn("BPO / BPM / Contact centre", t["industries"])
        self.assertTrue(all("\n" not in d and "\t" not in d for d in t["designations"]))

class Scoring(unittest.TestCase):
    def test_keyword_mode_uses_synonyms_and_min_hits(self):
        pats = q._kw_patterns(["contact center", "workforce management", "csat", "p&l"])
        hits = {j["url"]: q.score_keywords(j, pats, 2) for j in POOL}
        self.assertEqual(hits["https://a/1"][1], ["contact center", "csat", "p&l"])         # 'contact centre' matched by synonym
        self.assertEqual(hits["https://a/2"][1], ["contact center", "workforce management"])  # 'call centre' + 'workforce planning' synonyms
        self.assertIsNone(hits["https://a/3"]); self.assertIsNone(hits["https://a/6"])
    def test_role_mode_matches_seniority_and_function(self):
        r = {j["url"]: q.score_roles(j, ["Director Operations", "VP Service Delivery"], [], "prefer", 50) for j in POOL}
        self.assertTrue(r["https://a/2"][0] >= 90); self.assertTrue(r["https://a/4"][0] >= 90)
        self.assertIsNone(r["https://a/3"]); self.assertIsNone(r["https://a/6"])             # executive != director
        self.assertTrue(0 < r["https://a/5"][0] < r["https://a/2"][0])                       # senior manager ranks below director
    def test_industry_filter_vs_prefer(self):
        flt = [j["url"] for j in POOL if q.score_roles(j, ["Operations Director"], ["BFSI"], "filter", 40)]
        pref = {j["url"]: q.score_roles(j, ["Operations Director"], ["BFSI"], "prefer", 40) for j in POOL if q.score_roles(j, ["Operations Director"], ["BFSI"], "prefer", 40)}
        self.assertEqual(flt, ["https://a/2"]); self.assertGreater(len(pref), len(flt))
        self.assertGreater(pref["https://a/2"][0], pref["https://a/5"][0])                  # industry match boosts

class Runs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); q.POOL_FILE = Path(self.tmp.name) / "pool.json.gz"; q.save_pool(POOL)
    def _wait(self, rid):
        for _ in range(100):
            if q.RUNS[rid]["state"] != "running": return q.RUNS[rid]
            time.sleep(0.05)
        self.fail("run did not finish")
    def test_run_uses_saved_pool_and_orders_by_location_priority(self):
        r = self._wait(q.start_run("ats", {"keywords": ["csat", "sla", "workforce management", "banking"], "minScore": 0, "readTop": 0}))
        self.assertEqual(r["state"], "done"); self.assertEqual(r["stats"]["poolSize"], len(POOL))
        urls = [x["url"] for x in r["results"]]; self.assertIn("https://a/2", urls); self.assertNotIn("https://a/3", urls)
        self.assertEqual(r["results"][0]["locationTier"], 1)                                   # Noida / Remote India first
    def test_role_run(self):
        r = self._wait(q.start_run("roles", {"designations": ["Director Operations"], "industries": ["BFSI"], "industryMode": "filter"}))
        self.assertEqual([x["url"] for x in r["results"]], ["https://a/2"]); self.assertIn("BFSI", r["results"][0]["evaluation"]["summary"] + " ".join(r["results"][0]["evaluation"]["strengths"]))
    def test_stale_pool_triggers_discovery(self):
        q.POOL_FILE.unlink(); called = {}
        orig = q._discover; q._discover = lambda p, st: (called.setdefault("x", True), list(POOL))[1]
        try: r = self._wait(q.start_run("ats", {"keywords": ["csat", "sla"], "minScore": 0, "readTop": 0}))
        finally: q._discover = orig
        self.assertTrue(called) ; self.assertEqual(r["state"], "done")

RESUME = ("Director Operations with 21+ years in BPO and contact centre operations. Owned P&L, CSAT, NPS, SLA governance, workforce management and capacity planning. "
          "MBA. Six Sigma certified. Head of Customer Success for insurance and BFSI clients.") * 2
JD_FULL = ("Head of Customer Operations. Requirements: 15+ years of experience. MBA preferred. Must have P&L ownership, CSAT/NPS, SLA governance, workforce management, "
           "salesforce, zendesk, power bi and sql. Contact centre transformation experience.")

class Ats(unittest.TestCase):
    def test_ats_compares_job_keywords_with_resume(self):
        cand = q.cand_profile(RESUME, [])
        r = q.ats_score({"title": "Head of Customer Operations", "company": "X"}, JD_FULL, cand)
        self.assertIn("p&l", r["matched"]); self.assertIn("workforce management", r["matched"]); self.assertIn("contact center", r["matched"])   # synonym: 'contact centre'
        self.assertTrue({"salesforce", "zendesk", "power bi", "sql"} <= set(r["missing"]))
        self.assertEqual(r["reqYears"], 15); self.assertGreaterEqual(r["candYears"], 21)
        self.assertEqual(r["dims"]["experienceFit"][0], 100); self.assertEqual(r["dims"]["educationFit"][0], 100)       # MBA present
        self.assertTrue(0 < r["score"] < 100)
    def test_more_matched_keywords_scores_higher_and_chips_count_as_skills(self):
        base = q.cand_profile("Director Operations with 10 years in operations", [])
        s1 = q.ats_score({"title": "Head of Operations"}, JD_FULL, base)["score"]
        s2 = q.ats_score({"title": "Head of Operations"}, JD_FULL, q.cand_profile("Director Operations with 10 years in operations", ["salesforce", "zendesk", "power bi", "sql", "p&l", "csat"]))["score"]
        self.assertGreater(s2, s1)
    def test_too_few_job_keywords_is_not_scored(self):
        self.assertIsNone(q.ats_score({"title": "Gardener"}, "trim hedges", q.cand_profile(RESUME, [])))
    def test_each_result_carries_a_full_analysis_for_cv_help_and_interview_prep(self):
        tmp = tempfile.TemporaryDirectory(); q.POOL_FILE = Path(tmp.name) / "p.json.gz"; q.save_pool([dict(POOL[0], snippet=JD_FULL), POOL[1]])
        rid = q.start_run("ats", {"resumeText": RESUME, "keywords": [], "minScore": 0, "readTop": 0})
        for _ in range(100):
            if q.RUNS[rid]["state"] != "running": break
            time.sleep(0.05)
        row = q.RUNS[rid]["results"][0]; ev = row["evaluation"]
        self.assertEqual(ev["engine"], "ats"); self.assertEqual(ev["matchScore"], row["score"]); self.assertTrue(ev["eligible"])
        for k in ("summary", "strengths", "gaps", "gates", "suitability", "job", "recommendation", "eligibilityStatus", "confidence"): self.assertIn(k, ev)
        self.assertTrue(any(g["status"] == "met" for g in ev["gates"]) and any(g["status"] == "not_evidenced" for g in ev["gates"]))
        self.assertEqual(set(ev["suitability"]["dimensions"]), {"skillsCoverage", "titleMatch", "seniorityFit", "experienceFit", "educationFit"}); self.assertIn("jdText", row)

if __name__ == "__main__":
    unittest.main(verbosity=1)
