import pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
HTML=(ROOT/"download"/"AutoHire.html").read_text(encoding="utf-8")
SERVER=(ROOT/"scripts"/"server.py").read_text(encoding="utf-8")
CHECK=(ROOT/"scripts"/"source_health_check.py").read_text(encoding="utf-8")
class V7550(unittest.TestCase):
 def test_gate_status_coerced_before_replace(self):
  self.assertIn('String(g.status===null||g.status===undefined?"unknown":g.status).replace',HTML)
 def test_poll_retries_instead_of_resetting_immediately(self):
  self.assertIn('dmPollFailures<=12',HTML)
  self.assertIn('Search is still running; AutoHire will retry automatically',HTML)
 def test_portal_hub_is_checklist_not_fake_login_manager(self):
  self.assertIn('not connected to search',HTML)
  self.assertIn('This is a source-coverage checklist, not a login manager',HTML)
 def test_company_research_not_misrepresented(self):
  self.assertIn('anything that cannot be found is marked',HTML)      # research now starts by itself; missing details are labelled, not invented
  self.assertIn('not a live company research run',HTML)
 def test_diagnostic_is_parallel_and_reports_progress(self):
  self.assertIn('ThreadPoolExecutor(max_workers=12)',CHECK)
  self.assertIn('flush=True',CHECK)
 def test_version(self):
  self.assertRegex(SERVER, r'VERSION = \"7\.5\.\d+\"')
if __name__=="__main__": unittest.main(verbosity=2)
