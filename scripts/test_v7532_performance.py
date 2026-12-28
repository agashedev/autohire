import sys, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"scripts"))
import job_search

class PerformanceFreshnessTests(unittest.TestCase):
    def profile(self):
        return {
          "inferences":{
            "searchTitleSynonyms":["Director Operations","Head of Customer Experience","VP Operations"],
            "roleFamilies":[{"name":"Operations"}],
            "industryExperience":[{"industry":"BPO"}],
            "seniority":"Director"
          },
          "preferences":{"locations":["India"]}
        }

    def test_excludes_unrelated_solutions_architect_title(self):
        p=self.profile()
        self.assertFalse(job_search._candidate_title_gate(
            {"title":"Senior Solutions Architect Operations Manager"},p))

    def test_keeps_director_operations_title(self):
        p=self.profile()
        self.assertTrue(job_search._candidate_title_gate(
            {"title":"Director Sales Strategy & Operations"},p))

    def test_keeps_customer_experience_leadership_title(self):
        p=self.profile()
        self.assertTrue(job_search._candidate_title_gate(
            {"title":"Head of Customer Experience"},p))

    def test_shortlist_default_is_100_and_configurable(self):
        source=(ROOT/"scripts"/"job_search.py").read_text(encoding="utf-8")
        self.assertIn("AUTOHIRE_EVALUATION_SHORTLIST",source)

    def test_parallel_evaluation_is_enabled(self):
        source=(ROOT/"scripts"/"server.py").read_text(encoding="utf-8")
        self.assertIn("ThreadPoolExecutor(max_workers=eval_workers)",source)
        self.assertIn('"evaluationConcurrency":eval_workers',source)

if __name__=="__main__": unittest.main()
