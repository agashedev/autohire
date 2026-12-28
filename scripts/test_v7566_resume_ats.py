"""v7.5.66: resume builder works even when the page could not parse the resume; short-snippet ATS scores are capped."""
import os, sys, json, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ai_helpers as ai, quick_search as q

RESUME = ("SRIKANT SAMPLE\nDirector Operations at INSPIRESTEK Jun 2024 - Present\nLead 200+ BPO professionals supporting US and UK operations\nBuilt SLA dashboards and owned P&L for customer operations\n"
          "Business Head at Galaxy BPM 2018 - 2024\nScaled sites from 150 to 600 associates across voice and chat\nMBA Delhi University 2005\n") * 2

class Tailor(unittest.TestCase):
    def setUp(self): self.o = ai.llm_generate
    def tearDown(self): ai.llm_generate = self.o
    def test_empty_profile_from_the_page_is_parsed_on_the_server(self):
        def fake(system, user, **k):
            if "Extract the structure" in system:
                return json.dumps({"name": "Srikant Sample", "contact": "Delhi", "summary": "", "skills": ["BPO"], "experience": [
                    {"company": "INSPIRESTEK", "title": "Director Operations", "dates": "Jun 2024 - Present", "bullets": ["Lead 200+ BPO professionals supporting US and UK operations", "Built SLA dashboards and owned P&L for customer operations"]},
                    {"company": "Galaxy BPM", "title": "Business Head", "dates": "2018 - 2024", "bullets": ["Scaled sites from 150 to 600 associates across voice and chat"]}],
                    "education": [{"degree": "MBA", "institution": "Delhi University", "dates": "2005"}], "certifications": []})
            return json.dumps({"summary": "Operations leader", "achievements": [], "competencies": ["BPO"], "experience": [{"company": "INSPIRESTEK", "bullets": ["Lead 200+ BPO professionals supporting US and UK operations"]}, {"company": "Galaxy BPM", "bullets": []}], "notClaimed": []})
        ai.llm_generate = fake
        out = ai.tailor_resume_ai({"name": "", "experience": []}, {"title": "Head of CS"}, {"gates": []}, RESUME)
        self.assertEqual([e["company"] for e in out["experience"]], ["INSPIRESTEK", "Galaxy BPM"])
        self.assertEqual(out["base"]["name"], "Srikant Sample"); self.assertTrue(any("MBA" in x for x in out["base"]["education"]))
        self.assertTrue(all(e["bullets"] for e in out["experience"]))             # never empty: topped up from the candidate's own bullets

class AtsCap(unittest.TestCase):
    def test_a_short_snippet_can_never_read_100(self):
        cand = q.cand_profile("Director Operations 21+ years BPO CRM sales operations revenue growth customer service travel leadership", [])
        j = {"title": "Business Head Sales Operations", "company": "X"}
        short = q.ats_score(j, "crm revenue growth sales operations customer service travel leadership", cand)
        self.assertTrue(short["capped"]); self.assertLessEqual(short["score"], 69)
        ev = q.ats_eval(j, short, "snippet"); self.assertTrue(ev["scoreAdjustments"]); self.assertEqual(ev["confidence"], "Low")

if __name__ == "__main__":
    unittest.main(verbosity=1)
