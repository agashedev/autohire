import os,sys,unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import server,candidate_profile
HTML=open(os.path.join(ROOT,"download","AutoHire.html"),encoding="utf-8").read()
class SourceInventoryTests(unittest.TestCase):
 def test_registry_reports_real_ats_board_counts(self):
  d=server._search_source_registry()
  self.assertEqual(d["configuredEmployerBoards"],sum(len(v) for v in candidate_profile._ATS_BOARDS.values()))
  names=[x["name"] for x in d["activeProviders"]]
  self.assertIn("Remotive",names)
 def test_login_portals_are_not_claimed_as_search_sources(self):
  d=server._search_source_registry()
  self.assertGreater(d["summary"]["loginOnlyNotInSearch"],0)
  self.assertIn("yet",d["important"])
 def test_optional_apis_are_conditional(self):
  d=server._search_source_registry()
  self.assertIn("Adzuna",[x["name"] for x in d["activeProviders"]])
  self.assertIn("API key required",next(x["auth"] for x in d["activeProviders"] if x["name"]=="Adzuna"))
 def test_portal_hub_contains_three_checklists(self):
  self.assertIn("Search connectors",HTML)
  self.assertIn("Portal integrations not connected to search",HTML)
  self.assertIn("These portals need an authorised data integration",HTML)
  self.assertIn("/api/search-sources",HTML)
 def test_version(self):
  self.assertRegex(server.VERSION, r'^7\.5\.\d+$')
if __name__=="__main__": unittest.main(verbosity=2)
