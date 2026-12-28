import os,sys,unittest
ROOT=os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import evaluate_candidate as ev
class FitmentConsistencyTests(unittest.TestCase):
    def test_legacy_score_aliases_are_normalized(self):
        raw={"scores":{"roleFit":80,"mandatoryFit":90,"trajectoryScore":85,
             "seniorityFit":90,"industryFit":70,"technicalFit":75,"educationFit":80}}
        got=ev._normalize_score_schema(raw)
        self.assertEqual(len(got["suitability"]["dimensions"]),7)
        self.assertEqual(got["suitability"]["dimensions"]["coreFunctionFit"]["score"],80)
    def test_missing_dimensions_raise_instead_of_becoming_zero(self):
        with self.assertRaisesRegex(ValueError,"Incomplete evaluator score schema"):
            ev._normalize_score_schema({"suitability":{"dimensions":{}}})
    def test_customer_success_target_families_are_explicit(self):
        profile={"facts":{"careerGraph":{"roles":[],"computed":{}}},"inferences":{}}
        block=ev._profile_block(profile)
        self.assertIn("Customer Success leadership",block)
        self.assertIn("Customer Experience / Customer Operations leadership",block)
    def test_evaluator_cache_version_bumped(self):
        self.assertRegex(ev.EVALUATOR_VERSION, r"^eval-v([6-9]|\d{2,})$")
if __name__=="__main__": unittest.main(verbosity=2)
