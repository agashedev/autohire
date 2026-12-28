import sys, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"scripts"))
import candidate_profile, job_search, evaluate_candidate

class ATSFeedTests(unittest.TestCase):
    def test_greenhouse_normalization(self):
        row=candidate_profile._normalize_ats_job("greenhouse","sample",{
            "title":"Director, Customer Operations","absolute_url":"https://job-boards.greenhouse.io/sample/jobs/123456",
            "location":{"name":"India, Remote"},"content":"<p>Lead customer operations</p>","first_published":"2026-11-30"})
        self.assertEqual(row["title"],"Director, Customer Operations")
        self.assertIn("Lead customer operations",row["snippet"])
        self.assertTrue(job_search._is_posting(row["url"]))

    def test_lever_normalization(self):
        row=candidate_profile._normalize_ats_job("lever","sample",{
            "text":"VP Operations","hostedUrl":"https://jobs.lever.co/sample/12345678-abcd",
            "categories":{"location":"India","team":"Operations"},"descriptionPlain":"Run multi-site operations"})
        self.assertEqual(row["company"],"Sample")
        self.assertIn("multi-site",row["snippet"])
        self.assertTrue(job_search._is_posting(row["url"]))

    def test_ashby_normalization(self):
        row=candidate_profile._normalize_ats_job("ashby","sample",{
            "title":"Head of Customer Experience","jobUrl":"https://jobs.ashbyhq.com/sample/12345678-abcd",
            "location":"India","descriptionPlain":"Own customer experience"})
        self.assertEqual(row["title"],"Head of Customer Experience")
        self.assertTrue(job_search._is_posting(row["url"]))

    def test_unlisted_ashby_job_is_rejected(self):
        row=candidate_profile._normalize_ats_job("ashby","sample",{
            "title":"Hidden Role","jobUrl":"https://jobs.ashbyhq.com/sample/12345678-abcd","isListed":False})
        self.assertIsNone(row)

    def test_feed_aggregation_without_network(self):
        old=candidate_profile._fetch_json
        def fake(url,timeout=8):
            if "greenhouse" in url:
                return {"jobs":[{"title":"Director Operations","absolute_url":"https://job-boards.greenhouse.io/sample/jobs/123456","location":{"name":"India"},"content":"Operations leader"}]}
            if "lever.co" in url:
                return [{"text":"VP Customer Experience","hostedUrl":"https://jobs.lever.co/sample/12345678-abcd","categories":{"location":"India"},"descriptionPlain":"Customer experience"}]
            return {"jobs":[{"title":"Head of Service Delivery","jobUrl":"https://jobs.ashbyhq.com/sample/12345678-abcd","location":"India","descriptionPlain":"Service delivery"}]}
        candidate_profile._fetch_json=fake
        oldboards=candidate_profile._ATS_BOARDS
        candidate_profile._ATS_BOARDS={"greenhouse":["sample"],"lever":["sample"],"ashby":["sample"]}
        try:
            rows,stats=candidate_profile._ats_public_search("Director Operations India",10)
            self.assertGreaterEqual(len(rows),1)
            self.assertEqual(stats["boardsSucceeded"],3)
            self.assertGreaterEqual(stats["feedJobsReceived"],3)
        finally:
            candidate_profile._fetch_json=old
            candidate_profile._ATS_BOARDS=oldboards

    def test_job_search_uses_one_aggregated_feed_pass(self):
        oldfetch=candidate_profile._fetch_json
        oldboards=candidate_profile._ATS_BOARDS
        candidate_profile._ATS_BOARDS={"greenhouse":["sample"],"lever":[],"ashby":[]}
        candidate_profile._fetch_json=lambda url,timeout=8: {"jobs":[
            {"title":"Director Operations","absolute_url":"https://job-boards.greenhouse.io/sample/jobs/123456",
             "location":{"name":"India"},"content":"Director Operations role leading customer service and BPO delivery"}]}
        profile={"inferences":{"searchTitleSynonyms":["Director Operations"],"roleFamilies":[{"name":"Operations"}],
                  "industryExperience":[],"seniority":"Director"},
                 "preferences":{"locations":["India"]},"facts":{}}
        try:
            rows,stats=job_search.search_jobs(profile,per_group=3,return_stats=True)
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["title"],"Director Operations")
            self.assertEqual(stats["queriesAttempted"],1)
            self.assertEqual(stats["providerStats"]["boardsSucceeded"],1)
        finally:
            candidate_profile._fetch_json=oldfetch
            candidate_profile._ATS_BOARDS=oldboards

    def test_seniority_gate_rejects_entry_level_for_director_candidate(self):
        profile={"inferences":{"seniority":"Director","searchTitleSynonyms":["Director Operations"],"roleFamilies":[{"name":"Operations"}]}}
        self.assertFalse(job_search._candidate_title_gate({"title":"Customer Service Associate"},profile))
        self.assertTrue(job_search._candidate_title_gate({"title":"Director Service Delivery"},profile))

    def test_adjusted_fit_cannot_jump_90_from_zero(self):
        self.assertEqual(evaluate_candidate._bound_adjusted_fit_score(0,90,True,False),15)
        self.assertEqual(evaluate_candidate._bound_adjusted_fit_score(80,95,True,False),95)
        self.assertEqual(evaluate_candidate._bound_adjusted_fit_score(80,99,False,False),49)

if __name__=="__main__": unittest.main()
