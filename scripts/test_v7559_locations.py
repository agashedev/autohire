"""v7.5.59 - location priorities: remote-from-India / hybrid / preferred cities first; abroad only when remote + flagged."""
import os, sys, json, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import location_pref as lp, evaluate_candidate as ev, job_search
from test_v7548_core_assessment import payload
from pathlib import Path

class Tiers(unittest.TestCase):
    def test_your_priorities(self):
        c = lambda *a: lp.classify(*a)
        for loc in ("Noida, Uttar Pradesh", "New Delhi", "Hyderabad, Telangana", "Vizag", "Nagpur, Maharashtra", "Ahemedabad", "Remote, India", "Remote"):
            self.assertEqual(c(loc)["tier"], 1, loc)
        self.assertEqual(c("Gurugram, Haryana")["tier"], 2); self.assertEqual(c("Pune")["tier"], 3); self.assertEqual(c("Mumbai", "Director (Hybrid)")["tier"], 3)
        self.assertEqual(c("Noida", "Head - Hybrid")["fit"], "Hybrid · Noida")
        self.assertEqual(c("London, UK", "Remote Director")["tier"], 4); self.assertEqual(c("Sydney")["tier"], 5)
    def test_foreign_policy(self):
        remote_abroad = lp.classify("Remote - US"); onsite_abroad = lp.classify("Austin, TX")
        self.assertTrue(lp.keep_by_policy(remote_abroad)); self.assertFalse(lp.keep_by_policy(onsite_abroad))
        self.assertTrue(lp.keep_by_policy(onsite_abroad, {"foreignPolicy": "include"})); self.assertFalse(lp.keep_by_policy(remote_abroad, {"foreignPolicy": "exclude"}))
    def test_foreign_share_is_capped_and_refilled(self):
        jobs = [{"id": i, "locationTier": 4} for i in range(30)] + [{"id": 100 + i, "locationTier": 1} for i in range(10)]
        top = lp.shortlist(jobs, 20)                       # 25% cap = 5 foreign, but only 10 domestic -> refill with foreign
        self.assertEqual(len(top), 20); self.assertEqual(sum(1 for j in top if j["locationTier"] == 4), 10)
        jobs2 = [{"locationTier": 4}] * 30 + [{"locationTier": 1}] * 30
        self.assertEqual(sum(1 for j in lp.shortlist(jobs2, 20) if j["locationTier"] == 4), 5)
    def test_prompt_contains_priorities(self):
        t = lp.profile_text(); self.assertIn("Noida", t); self.assertIn("Visakhapatnam", t); self.assertIn("remotely from India", t)

class Pipeline(unittest.TestCase):
    def test_search_orders_by_priority_and_drops_onsite_abroad(self):
        rows = [{"url": f"https://boards.greenhouse.io/x/jobs/{i}", "title": "Director Customer Operations", "company": f"Co{i}", "snippet": loc + " | lead customer operations", "host_name": "boards.greenhouse.io", "location": loc, "source": "greenhouse"}
                for i, loc in enumerate(["Sydney", "Remote - US", "Noida", "Mumbai", "Remote, India", "Austin, TX"])]
        orig = job_search.web_search; job_search.web_search = lambda q, num=500: rows
        try:
            prof = {"resumeHash": "x", "facts": {}, "preferences": {}, "inferences": {"roleFamilies": [{"name": "Customer Operations"}]}}
            jobs, stats = job_search.search_jobs(prof, per_group=1, locations=["India"], return_stats=True)
        finally: job_search.web_search = orig
        locs = [j["location"] for j in jobs]
        self.assertNotIn("Sydney", locs); self.assertNotIn("Austin, TX", locs)
        self.assertEqual(set(locs[:2]), {"Noida", "Remote, India"}); self.assertEqual(locs[-1], "Remote - US")
        self.assertTrue(all(j.get("locationFit") for j in jobs)); self.assertEqual(stats["outsideCountryPrefiltered"], 2)
    def test_evaluator_flags_abroad_remote_as_check_with_recruiter(self):
        ev.CACHE = Path(tempfile.mkdtemp()); ev._call_llm = lambda s, u: json.dumps(payload())
        prof = {"resumeHash": "t", "facts": {"name": "C"}, "preferences": {"locations": ["India"]}, "inferences": {}}
        job = {"title": "Director", "company": "Acme UK", "url": "https://x.com/1", "location": "London, UK", "locationFit": "Abroad · remote", "locationTier": 4, "jdSourceQuality": "full"}
        r = ev.evaluate(prof, "Director of customer operations with customer retention experience in India.", job, "Remote role for a customer operations leader. " * 40)
        self.assertEqual(r["eligibilityStatus"], "Eligibility unclear"); self.assertIn("recruiter", r["eligibilityReason"].lower())
        self.assertEqual(r["recommendation"], "Check eligibility"); self.assertEqual(r["job"]["locationFit"], "Abroad · remote")
        r2 = ev.evaluate(prof, "Director of customer operations with customer retention experience in India.", dict(job, url="https://x.com/2", location="London, UK"), "Remote role, open to candidates worldwide, work from anywhere. " * 40)
        self.assertNotEqual(r2["eligibilityStatus"], "Eligibility unclear")                # employer explicitly allows it
    def test_system_prompt_carries_priorities(self):
        self.assertIn("LOCATION PRIORITIES", ev._build_system(ev._profile_block({"facts": {}, "preferences": {}, "inferences": {}})))

if __name__ == "__main__":
    unittest.main(verbosity=1)
