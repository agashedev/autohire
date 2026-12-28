"""v7.5.56 regression tests - offline, mocked LLM, no machine-specific paths."""
import os, sys, json, tempfile, unittest, gzip, io
from pathlib import Path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import evaluate_candidate as ev
import candidate_profile as cp
from test_v7548_core_assessment import payload

RESUME = "Director of customer operations with customer retention experience in India. Led 300 agents, owned P&L, built SLA dashboards."
JD = "Remote India. Lead customer operations and customer retention. Full job description and requirements. " * 3

def base_env(tc):
    tc.tmp = tempfile.TemporaryDirectory(); ev.CACHE = Path(tc.tmp.name)
    tc.profile = {"resumeHash": "t", "facts": {"name": "C"}, "preferences": {"locations": ["India"]}, "inferences": {}}
    tc.job = {"title": "Director CX", "company": "X", "url": "https://x.com/j", "location": "India", "jdSourceQuality": "full"}
    tc.orig = ev._call_llm

class EvaluatorTests(unittest.TestCase):
    def setUp(self): base_env(self)
    def tearDown(self): ev._call_llm = self.orig

    def test_failed_evaluation_is_not_cached(self):
        calls = {"n": 0}
        def boom(s, u): calls["n"] += 1; raise RuntimeError("quota")
        ev._call_llm = boom
        orig_sleep = ev.time.sleep; ev.time.sleep = lambda *_: None
        try:
            r = ev.evaluate(self.profile, RESUME, self.job, JD)
        finally: ev.time.sleep = orig_sleep
        self.assertEqual(r["evaluation_status"], "failed"); self.assertIsNone(r["matchScore"])
        self.assertEqual(list(Path(self.tmp.name).glob("eval_*.json")), [])   # nothing cached

    def test_cache_key_changes_with_model_and_preferences(self):
        ev._call_llm = lambda s, u: json.dumps(payload())
        os.environ["GEMINI_MODEL"] = "model-a"
        ev.evaluate(self.profile, RESUME, self.job, JD)
        os.environ["GEMINI_MODEL"] = "model-b"
        r2 = ev.evaluate(self.profile, RESUME, self.job, JD)
        self.assertFalse(r2.get("cached"))                                     # new model => fresh evaluation
        self.profile["preferences"] = {"locations": ["India"], "targetRoles": ["Head of Sales"]}
        r3 = ev.evaluate(self.profile, RESUME, self.job, JD)
        self.assertFalse(r3.get("cached"))                                     # new preferences => fresh evaluation
        r4 = ev.evaluate(self.profile, RESUME, self.job, JD)
        self.assertTrue(r4.get("cached"))                                      # same inputs => cache hit
        os.environ.pop("GEMINI_MODEL", None)

    def test_unevidenced_critical_gate_is_soft_capped(self):
        p = payload()
        p["gates"][0].update({"importance": "critical", "status": "not_evidenced", "resumeEvidence": []})
        ev._call_llm = lambda s, u: json.dumps(p)
        r = ev.evaluate(self.profile, RESUME, self.job, JD)
        self.assertLessEqual(r["matchScore"], 74)
        self.assertEqual(r["criticalGatesUnevidenced"], 1)
        self.assertNotEqual(r["recommendation"], "Strong Match")

    def test_gate_reconciliation_only_lowers(self):
        p = payload()
        for g in p["gates"]: g.update({"mandatory": True, "importance": "high", "status": "not_evidenced", "resumeEvidence": []})
        p["suitability"]["dimensions"]["mandatoryRequirements"]["score"] = 95
        ev._call_llm = lambda s, u: json.dumps(p)
        r = ev.evaluate(self.profile, RESUME, self.job, JD)
        d = r["suitability"]["dimensions"]["mandatoryRequirements"]
        self.assertLess(d["score"], 95); self.assertEqual(d["llmScore"], 95)
        # met gates never raise a lower LLM score
        p2 = payload(); p2["suitability"]["dimensions"]["mandatoryRequirements"]["score"] = 50
        ev.CACHE = Path(tempfile.mkdtemp()); ev._call_llm = lambda s, u: json.dumps(p2)
        r2 = ev.evaluate(self.profile, RESUME, self.job, JD + " v2")
        self.assertEqual(r2["suitability"]["dimensions"]["mandatoryRequirements"]["score"], 50)

    def test_partial_evidence_keeps_verified_phrases(self):
        p = payload()
        p["gates"][0]["resumeEvidence"] = ["customer operations", "managed 900 doctors"]
        ev._call_llm = lambda s, u: json.dumps(p)
        r = ev.evaluate(self.profile, RESUME, self.job, JD)
        g = r["gates"][0]
        self.assertEqual(g["resumeEvidence"], ["customer operations"])
        self.assertNotEqual(g["status"], "not_evidenced")                      # not wiped out by one bad phrase

    def test_fuzzy_matcher_is_ordered(self):
        rn = ev._normalize("Led 300 agents and owned the P&L for customer operations")
        ok, _ = ev._evidence_in_resume("led three hundred agents", rn, set(rn.split()))
        self.assertFalse(ok)
        ok, _ = ev._evidence_in_resume("owned the P&L for customer operations", rn, set(rn.split()))
        self.assertTrue(ok)
        ok, _ = ev._evidence_in_resume("operations customer for P&L the owned", rn, set(rn.split()))
        self.assertFalse(ok)                                                    # same words, wrong order

    def test_prepare_jd_keeps_late_requirements(self):
        intro = "About the company\n\n" + ("We are a global company that does many things. " * 120)
        eeo = "\n\nWe are an equal opportunity employer and do not discriminate.\n\n"
        reqs = "Requirements\n\n10+ years leading contact centre operations\n\nMBA preferred"
        jd = intro * 3 + eeo + reqs
        self.assertGreater(len(jd), ev.jd_max_chars())
        out = ev.prepare_jd(jd)
        self.assertLessEqual(len(out), ev.jd_max_chars())
        self.assertIn("10+ years leading contact centre operations", out)
        self.assertNotIn("equal opportunity", out)

    def test_env_settings_resolve_at_call_time(self):
        os.environ["AUTOHIRE_JD_MAX_CHARS"] = "5000"; os.environ["AUTOHIRE_UNEVIDENCED_CAP"] = "0"
        try: self.assertEqual(ev.jd_max_chars(), 5000); self.assertEqual(ev.unevidenced_cap(), 0)
        finally: os.environ.pop("AUTOHIRE_JD_MAX_CHARS"); os.environ.pop("AUTOHIRE_UNEVIDENCED_CAP")
        self.assertEqual(ev.jd_max_chars(), 9000)

    def test_lean_prompt_drops_tailoring(self):
        full = ev._build_system("PROFILE", lean=False); lean = ev._build_system("PROFILE", lean=True)
        self.assertIn('"adjustedFitScore"', full); self.assertNotIn('"adjustedFitScore"', lean)
        self.assertIn("TRANSFERABLE SKILLS", full); self.assertNotIn("TRANSFERABLE SKILLS", lean)
        self.assertLess(len(lean), len(full))

    def test_self_consistency_averages_borderline(self):
        seq = []
        def llm(s, u):
            p = payload(); v = 78 if not seq else 66; seq.append(v)
            for d in p["suitability"]["dimensions"].values(): d["score"] = v
            return json.dumps(p)
        ev._call_llm = llm; ev.SELF_CONSISTENCY = True
        try: r = ev.evaluate(self.profile, RESUME, self.job, JD)
        finally: ev.SELF_CONSISTENCY = None
        self.assertEqual(len(seq), 2); self.assertEqual(r["selfConsistency"]["averaged"], r["matchScore"])

class ClientTests(unittest.TestCase):
    def test_api_key_sent_in_header_not_url_and_json_mode(self):
        import urllib.request
        seen = {}
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s): return json.dumps({"candidates": [{"content": {"parts": [{"text": "{}"}]}, "finishReason": "STOP"}]}).encode()
        def fake(req, timeout=0):
            seen["url"] = req.full_url; seen["hdr"] = {k.lower(): v for k, v in req.header_items()}; seen["body"] = json.loads(req.data); return R()
        orig = urllib.request.urlopen; urllib.request.urlopen = fake
        os.environ["GEMINI_API_KEY"] = "SECRET123"
        try: cp.llm_generate("s", "u")
        finally: urllib.request.urlopen = orig; os.environ.pop("GEMINI_API_KEY", None)
        self.assertNotIn("SECRET123", seen["url"]); self.assertEqual(seen["hdr"]["x-goog-api-key"], "SECRET123")
        self.assertEqual(seen["body"]["generationConfig"]["responseMimeType"], "application/json")
        self.assertEqual(seen["body"]["generationConfig"]["maxOutputTokens"], 8192)

    def test_retries_on_429_then_succeeds(self):
        import urllib.request, urllib.error
        n = {"c": 0}
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s): return json.dumps({"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}).encode()
        def fake(req, timeout=0):
            n["c"] += 1
            if n["c"] < 3: raise urllib.error.HTTPError(req.full_url, 429, "rl", {"Retry-After": "0"}, io.BytesIO(b"slow down"))
            return R()
        orig = urllib.request.urlopen; osl = cp.time.sleep
        urllib.request.urlopen = fake; cp.time.sleep = lambda *_: None; os.environ["GEMINI_API_KEY"] = "k"
        try: out = cp._gemini_generate("s", "u")
        finally: urllib.request.urlopen = orig; cp.time.sleep = osl; os.environ.pop("GEMINI_API_KEY", None)
        self.assertEqual(out["text"], "ok"); self.assertEqual(n["c"], 3)

    def test_fetch_json_handles_gzip_big_payload(self):
        import urllib.request
        big = {"jobs": [{"id": i, "content": "x" * 400} for i in range(20000)]}      # ~8 MB, like Cloudflare's board
        raw = gzip.compress(json.dumps(big).encode())
        class H(dict):
            def get(s, k, d=""): return {"Content-Encoding": "gzip"}.get(k, d)
        class R:
            status = 200; headers = H()
            def __enter__(s): return s
            def __exit__(s, *a): pass
            def read(s, n=-1): return raw
        orig = urllib.request.urlopen; urllib.request.urlopen = lambda req, timeout=0: R()
        os.environ["AUTOHIRE_FEED_CACHE_TTL"] = "0"
        try: data = cp._fetch_json("https://example.com/feed")
        finally: urllib.request.urlopen = orig; os.environ.pop("AUTOHIRE_FEED_CACHE_TTL", None)
        self.assertEqual(len(data["jobs"]), 20000)

    def test_boards_loaded_from_config(self):
        self.assertIn("cloudflare", cp._ATS_BOARDS["greenhouse"]); self.assertGreaterEqual(sum(len(v) for v in cp._ATS_BOARDS.values()), 36)

if __name__ == "__main__":
    unittest.main(verbosity=1)
