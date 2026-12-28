import os,re,unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
CP=open(os.path.join(ROOT,"scripts","candidate_profile.py"),encoding="utf-8").read()
JS=open(os.path.join(ROOT,"scripts","job_search.py"),encoding="utf-8").read()
SV=open(os.path.join(ROOT,"scripts","server.py"),encoding="utf-8").read()
class V7544CoverageTests(unittest.TestCase):
    def test_himalayas_and_arbeitnow_adapters_exist(self):
        for x in ('"himalayas"','"arbeitnow"','himalayas.app/jobs/api','arbeitnow.com/api/job-board-api','arbeitnow.co.uk/api/job-board-api'):
            self.assertIn(x,CP)
    def test_paginated_himalayas_feed(self):
        self.assertIn("range(0,200,20)",CP)
        self.assertIn("limit=20&offset=",CP)
    def test_optional_aggregator_keys_are_retained(self):
        self.assertIn("ADZUNA_APP_ID",CP)
        self.assertIn("JOOBLE_API_KEY",CP)
    def test_title_family_is_not_a_hard_exclusion(self):
        self.assertIn("role_gate_rejected=0",JS)
        self.assertIn("Never discard a posting solely",JS)
        self.assertIn("_discoveryRank",JS)
    def test_shortlist_is_wider(self):
        self.assertRegex(JS, r'AUTOHIRE_EVALUATION_SHORTLIST","(100|150)"')
    def test_jd_fetch_is_parallel(self):
        self.assertIn("AUTOHIRE_JD_FETCH_WORKERS",SV)
        self.assertIn("for future in as_completed(jd_futures)",SV)
    def test_release_version(self):
        self.assertRegex(SV, r'VERSION = \"7\.5\.\d+\"')
if __name__=="__main__": unittest.main(verbosity=2)
