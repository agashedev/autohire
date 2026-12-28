import os, re, unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
HTML=open(os.path.join(ROOT,"download","AutoHire.html"),encoding="utf-8").read()
BROWSER=open(os.path.join(ROOT,"scripts","portal_browser.py"),encoding="utf-8").read()
SERVER=open(os.path.join(ROOT,"scripts","server.py"),encoding="utf-8").read()

class PortalHubFixTests(unittest.TestCase):
    def test_portal_css_is_in_main_document_stylesheet(self):
        self.assertIn(".coverage-list",HTML)
        self.assertIn(".coverage-item",HTML)

    def test_login_state_is_distinguished_from_open_browser(self):
        self.assertIn("source-coverage checklist, not a login manager",HTML)
        self.assertIn("not connected to search",HTML)
        self.assertIn("login_required",BROWSER)
        self.assertIn("authState",SERVER)

    def test_chromium_sandbox_enabled_and_bundled_first(self):
        self.assertIn('"chromium_sandbox":True',BROWSER)
        self.assertLess(BROWSER.find('"chromium_sandbox":True'),BROWSER.find('"channel":"msedge"'))

    def test_search_funnel_exposes_title_gate_rejections(self):
        self.assertIn("excluded by title-family gate",HTML)
        self.assertIn("raw aggregator listings",HTML)

if __name__=="__main__": unittest.main(verbosity=2)