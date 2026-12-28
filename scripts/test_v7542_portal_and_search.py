import os, re, unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
HTML=open(os.path.join(ROOT,"download","AutoHire.html"),encoding="utf-8").read()
SERVER=open(os.path.join(ROOT,"scripts","server.py"),encoding="utf-8").read()
BROWSER=open(os.path.join(ROOT,"scripts","portal_browser.py"),encoding="utf-8").read()
CP=open(os.path.join(ROOT,"scripts","candidate_profile.py"),encoding="utf-8").read()
JS=open(os.path.join(ROOT,"scripts","job_search.py"),encoding="utf-8").read()

class PortalSearchRegression(unittest.TestCase):
    def test_only_requested_categories(self):
        for x in ['"Indian"','"Global"']: self.assertIn(x,HTML)
        self.assertNotIn('"India-focused","Global & remote","Direct employer ATS"',HTML)
    def test_open_job_search_removed_from_cards(self):
        self.assertNotIn('Open job search ↗',HTML)
        self.assertNotIn('onclick="portalSearch(',HTML)
    def test_cards_are_minimal(self):
        self.assertIn('not connected to search',HTML)
        self.assertIn('authorised data integration',HTML)
        self.assertNotIn('onclick="portalConnect(',HTML)
    def test_saved_means_detected_once(self):
        self.assertIn('.autohire-profile-saved',BROWSER)
        self.assertIn('saved_marker.exists()',SERVER)
    def test_retrieval_ceiling_above_500(self):
        self.assertIn('count: int = 2000',CP)
        self.assertIn(')),2000)',CP)
        self.assertIn('"num": max(num,2000)',JS)
    def test_fitment_threshold_not_lowered(self):
        self.assertIn('60-point',HTML) # user-visible existing threshold copy
        self.assertIn('AUTOHIRE_EVALUATION_SHORTLIST',JS)

if __name__=="__main__": unittest.main(verbosity=2)
