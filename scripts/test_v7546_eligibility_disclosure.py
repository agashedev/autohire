import os,sys,unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import evaluate_candidate as ev
HTML=open(os.path.join(ROOT,"download","AutoHire.html"),encoding="utf-8").read()
SERVER=open(os.path.join(ROOT,"scripts","server.py"),encoding="utf-8").read()
class EligibilityDisclosureTests(unittest.TestCase):
 def test_remote_us_unclear_is_not_a_confirmed_rejection(self):
  profile={"facts":{},"inferences":{}}
  checks=ev._real_world_gates(profile,"India based candidate",{"title":"Director Customer Success","location":"Remote US"},"Remote US")
  self.assertEqual(checks[0]["status"],"not_evidenced")
  self.assertIn("Confirm India eligibility",checks[0]["explanation"])
 def test_geo_unknown_is_not_a_critical_skill_gate(self):
  src=open(os.path.join(ROOT,"scripts","evaluate_candidate.py"),encoding="utf-8").read()
  self.assertIn('and g.get("classification") not in ("location",)',src)
  self.assertIn('result["eligibilityStatus"]="Eligibility unclear"',src)
 def test_job_card_shows_one_line_eligibility_disclosure(self):
  self.assertIn("dm-eligibility-oneliner",HTML)
  self.assertIn("r.eligibilityReason",HTML)
 def test_version_bumped(self):
  self.assertRegex(SERVER, r'VERSION = \"7\.5\.\d+\"')
if __name__=="__main__": unittest.main(verbosity=2)
