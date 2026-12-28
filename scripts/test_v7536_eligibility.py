import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate_candidate as e

class EligibilityGateTests(unittest.TestCase):
    def test_us_remote_is_not_india_remote(self):
        gates=e._real_world_gates({"preferences":{"locations":["India"]}},"Delhi NCR",{"title":"Head of Sales","location":"Remote US"},"Remote US role. Must reside in the United States.")
        self.assertEqual(gates[0]["status"],"contradicted")
    def test_remote_us_label_alone_is_unclear(self):
        gates=e._real_world_gates({"preferences":{"locations":["India"]}},"Delhi NCR",{"title":"Head of Sales","location":"Remote US"},"Remote US position.")
        self.assertEqual(gates[0]["status"],"not_evidenced")
    def test_global_remote_is_not_blocked(self):
        gates=e._real_world_gates({"preferences":{"locations":["India"]}},"Delhi NCR",{"title":"Operations Director"},"Remote worldwide; open to candidates worldwide.")
        self.assertEqual(gates[0]["status"],"met")
    def test_personal_licence_not_inferred_from_team_management(self):
        gates=e._real_world_gates({},"Managed a team of licensed insurance agents and sales leaders",{"title":"Head of Sales"},"Must hold an active US state life insurance producer licence.")
        self.assertEqual(gates[0]["status"],"not_evidenced")
    def test_personal_licence_evidence_recognized(self):
        gates=e._real_world_gates({},"I hold an active insurance producer license",{"title":"Sales Director"},"Must hold an active US state life insurance producer licence.")
        self.assertEqual(gates[0]["status"],"met")
    def test_unclear_eligibility_does_not_change_capability_score(self):
        r={"eligible":True,"gates":[],"gaps":[],"matchScore":88}
        out=e._apply_real_world_eligibility(r,{},"Led licensed agents",{"title":"Head of Sales"},"Must hold an active US state life insurance producer licence.")
        self.assertTrue(out["eligible"]); self.assertEqual(out["eligibilityStatus"],"Eligibility unclear"); self.assertEqual(out["matchScore"],88)

if __name__=="__main__": unittest.main(verbosity=2)
