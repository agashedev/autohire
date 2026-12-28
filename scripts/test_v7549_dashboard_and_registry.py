import os,re,unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
HTML=open(os.path.join(ROOT,"download","AutoHire.html"),encoding="utf-8").read()
SERVER=open(os.path.join(ROOT,"scripts","server.py"),encoding="utf-8").read()
class DashboardRegistryTests(unittest.TestCase):
 def test_html_escape_coerces_non_string_poll_fields(self):
  self.assertIn('function esc(s){return String(s===null||s===undefined?"":s)',HTML)
 def test_progress_dates_are_string_safe(self):
  self.assertIn('safeText(j.startedAt).replace("T"',HTML)
  self.assertIn('String(j.startedAt)).replace("T"',HTML)
 def test_counters_are_action_based(self):
  for x in ('["Jobs",JOBS.length]','["Saved",','["Applying",','["Applied",','["Skipped",'):
   self.assertIn(x,HTML)
  self.assertNotIn('["Eligible",elig.length]',HTML)
  self.assertNotIn('["Tracked",Object.keys(status).length]',HTML)
 def test_registry_does_not_claim_portal_logins_are_search(self):
  self.assertIn("Portal Hub sessions are not yet wired into live discovery",SERVER)
  self.assertIn("Not integrated",HTML)
 def test_version(self):
  self.assertRegex(SERVER, r'VERSION = \"7\.5\.\d+\"')
if __name__=="__main__":unittest.main(verbosity=2)
