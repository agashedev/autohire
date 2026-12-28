"""v7.5.61: gap-consistent scoring, sourced company research, verified resume tailoring, UTF-8 cache writes, .env hot reload."""
import os, sys, json, tempfile, unittest, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import evaluate_candidate as ev, candidate_profile as cp, ai_helpers as ai
from test_v7548_core_assessment import payload
from pathlib import Path

RES = "Director Operations INSPIRESTEK Jun 2024 - Present\nLead 200+ BPO professionals supporting US and UK operations\nScaled Galaxy BPM from 150 to 600 associates\nBuilt KPI dashboards and CSAT NPS governance\n" * 3
PROF = {"resumeHash": "t", "facts": {"name": "C"}, "preferences": {"locations": ["India"]}, "inferences": {}}
def run(gaps, details=None, score=91):
    ev.CACHE = Path(tempfile.mkdtemp()); p = payload()
    for d in p["suitability"]["dimensions"].values(): d["score"] = score
    p["gaps"] = gaps
    if details: p["gapDetails"] = details
    ev._call_llm = lambda s, u: json.dumps(p)
    job = {"title": "Head of CS", "company": "X", "url": "https://x.com/" + str(abs(hash(str(gaps)))), "location": "Noida", "jdSourceQuality": "full"}
    return ev.evaluate(PROF, "Director of customer operations with customer retention experience in India.", job, "Lead customer operations. " * 80 + str(gaps))

class Scoring(unittest.TestCase):
    def test_two_unresolved_gaps_no_longer_score_91(self):             # the ILJIN case from the screenshot
        r = run(["Lack of direct industry experience in electronics or Electronics Manufacturing Services (EMS).",
                 "Technical engineering background specific to PCB/hardware manufacturing is unevidenced."])
        self.assertLessEqual(r["matchScore"], 84); self.assertTrue(r["scoreAdjustments"])
        self.assertEqual({d["severity"] for d in r["gapDetails"]}, {"moderate"})
    def test_major_gaps_cap_hard_and_explain(self):
        r = run(["g1", "g2"], [{"gap": "g1", "severity": "major", "dimension": "domainIndustryFit"}, {"gap": "g2", "severity": "major", "dimension": "technicalSkillsFit"}])
        self.assertLessEqual(r["matchScore"], 69); self.assertTrue(any("Capped at 69" in x for x in r["scoreAdjustments"]))
        self.assertLessEqual(r["suitability"]["dimensions"]["domainIndustryFit"]["score"], 45)
        self.assertEqual(r["suitability"]["dimensions"]["domainIndustryFit"]["llmScore"], 91)
    def test_no_gaps_no_change(self):
        r = run([], score=88); self.assertEqual(r["matchScore"], 88); self.assertEqual(r["scoreAdjustments"], [])

class Research(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); ai.BRIEF_CACHE = Path(self.tmp.name) / "b.json"
        self.o = (ai._web_context, ai.llm_generate, ai._gemini_generate)
    def tearDown(self): ai._web_context, ai.llm_generate, ai._gemini_generate = self.o
    def test_search_route_cites_only_used_sources(self):
        ai._web_context = lambda c, t: [{"q": "q", "results": [{"title": "A", "link": "https://a.example/1", "snippet": "s"}, {"title": "B", "link": "https://b.example/2", "snippet": "s"}]}]
        ai.llm_generate = lambda *a, **k: json.dumps({"scope": "Makes PCBs [1].", "culture": "Mixed reviews [1][2].", "recruitment_process": "x", "requirements": "y", "salary_structure": "Not found in sources", "notable": "n"})
        b = ai.research_company("ILJIN Electronics", "Head of CS"); self.assertEqual(b["mode"], "search"); self.assertEqual(b["sources"], ["https://a.example/1", "https://b.example/2"]); self.assertNotIn("[1]", b["scope"])
    def test_falls_back_to_grounded_then_knowledge_then_clear_error(self):
        ai._web_context = lambda c, t: []
        def boom(*a, **k): raise RuntimeError("HTTP 429 quota")
        ai._gemini_generate = boom
        ai.llm_generate = lambda *a, **k: json.dumps({"scope": "s", "culture": "c", "recruitment_process": "r", "requirements": "q", "salary_structure": "n", "notable": "n"})
        b = ai.research_company("Acme"); self.assertEqual(b["mode"], "knowledge"); self.assertIn("NO live sources", b["note"])
        ai.llm_generate = boom
        with self.assertRaises(RuntimeError) as c: ai.research_company("Other Co")
        self.assertIn("SEARCHAPI_API_KEY", str(c.exception))

class Tailor(unittest.TestCase):
    def setUp(self): self.l = ai.llm_generate
    def tearDown(self): ai.llm_generate = self.l
    def test_invented_figures_and_unevidenced_skills_are_rejected(self):
        prof = {"name": "C", "summary": "Operations leader with 21+ years", "experience": [{"company": "INSPIRESTEK", "position": "Director", "dates": "Jun 2024 - Present",
                "bullets": ["Lead 200+ BPO professionals supporting US and UK operations", "Built KPI dashboards and CSAT NPS governance", "Scaled operations"]}]}
        ai.llm_generate = lambda *a, **k: json.dumps({"summary": "Leader who grew revenue 400% across 12 countries", "competencies": ["BPO operations", "Blockchain engineering"],
            "experience": [{"company": "INSPIRESTEK", "bullets": ["Led 200+ BPO professionals supporting US and UK operations", "Delivered 75% cost reduction through robotics", "Built KPI dashboards and governed CSAT NPS"]}], "notClaimed": ["EMS industry"]})
        out = ai.tailor_resume_ai(prof, {"title": "H"}, {"gates": []}, RES + " 21+ years")
        self.assertEqual(out["summary"], "Operations leader with 21+ years")                    # invented 400% -> original kept
        self.assertEqual(out["competencies"], ["BPO operations"]); self.assertIn("Blockchain engineering", out["dropped"]["competencies"])
        b = out["experience"][0]["bullets"]; self.assertEqual(out["dropped"]["bullets"], 1); self.assertFalse(any("75%" in x for x in b))
        self.assertEqual(out["experience"][0]["dates"], "Jun 2024 - Present")                  # dates come from the source, not the model

class Plumbing(unittest.TestCase):
    def test_cache_files_are_written_as_utf8_even_with_odd_characters(self):
        d = Path(tempfile.mkdtemp()) / "x.json"; cp._safe_write_json(d, {"t": "non\u2011breaking hyphen \u2013 dash \u201cquotes\u201d \u20b9"})
        raw = d.read_bytes(); self.assertIn("\u2011".encode("utf-8"), raw); self.assertEqual(json.loads(raw.decode("utf-8"))["t"][3], "\u2011")
    def test_changed_env_key_applies_without_restart_and_clears_quota_block(self):
        td = Path(tempfile.mkdtemp()); (td / ".env").write_text("GEMINI_API_KEY=OLD\n"); oroot = cp.ROOT; cp.ROOT = td; cp._ENV_MTIME[0] = 0.0
        os.environ.pop("GEMINI_API_KEY", None)
        try:
            cp._refresh_env(); self.assertEqual(os.environ["GEMINI_API_KEY"], "OLD")
            cp._QUOTA_BLOCK.update(until=time.time() + 999, msg="blocked")
            time.sleep(0.05); (td / ".env").write_text("GEMINI_API_KEY=NEW\n"); os.utime(td / ".env", (time.time() + 5, time.time() + 5))
            cp._refresh_env(); self.assertEqual(os.environ["GEMINI_API_KEY"], "NEW"); self.assertEqual(cp._QUOTA_BLOCK["until"], 0.0)
        finally: cp.ROOT = oroot; os.environ.pop("GEMINI_API_KEY", None); cp._ENV_MTIME[0] = 0.0

if __name__ == "__main__":
    unittest.main(verbosity=1)
