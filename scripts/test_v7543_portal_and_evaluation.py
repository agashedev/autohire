import os, re, unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
HTML=open(os.path.join(ROOT,"download","AutoHire.html"),encoding="utf-8").read()
SERVER=open(os.path.join(ROOT,"scripts","server.py"),encoding="utf-8").read()
SEARCH=open(os.path.join(ROOT,"scripts","job_search.py"),encoding="utf-8").read()
class V7543Tests(unittest.TestCase):
    def test_only_user_login_portals_are_listed(self):
        block=HTML[HTML.index("const PORTAL_ITEMS=["):HTML.index("\n];",HTML.index("const PORTAL_ITEMS=["))]
        ids=re.findall(r"id:'([^']+)'",block)
        self.assertTrue({"naukri","foundit","iimjobs","shine","timesjobs","linkedin","indeed"}.issubset(set(ids)))
        for auto_source in ("remote","wework","googlejobs","adzuna","jooble"):
            self.assertNotIn("id:'"+auto_source+"'",block)
    def test_portal_hub_has_no_job_search_button(self):
        block=HTML[HTML.index("function renderPortalHub"):HTML.index("function portalCopyQuery")]
        self.assertNotIn("Open job search",block)
    def test_evaluation_uses_bounded_concurrency_and_completion_order(self):
        self.assertIn("AUTOHIRE_EVALUATION_WORKERS",SERVER)
        self.assertIn("max_workers=eval_workers",SERVER)
        self.assertIn("for future in as_completed(futures)",SERVER)
    def test_title_gate_includes_transferable_leadership_synonyms(self):
        for token in ('"client"','"support"','"commercial"','"workforce"','"fulfillment"','"enablement"'):
            self.assertIn(token,SEARCH)
    def test_version(self):
        self.assertRegex(SERVER, r'VERSION = \"7\.5\.\d+\"')
if __name__=="__main__": unittest.main(verbosity=2)
