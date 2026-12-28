import os,sys,json,tempfile,unittest
from pathlib import Path
ROOT=os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0,os.path.join(ROOT,"scripts"))
import evaluate_candidate as ev

def payload():
    dims={}
    for name,weight in ev.DIMENSIONS:
        dims[name]={"score":80,"weight":weight}
    return {
      "requirements":[
        {"id":"r1","text":"Lead customer operations","classification":"operational","mandatory":True,"importance":"high","jdExcerpt":"Lead customer operations"},
        {"id":"r2","text":"Build customer retention","classification":"experience","mandatory":False,"importance":"important","jdExcerpt":"Build customer retention"}
      ],
      "gates":[
        {"id":"r1","text":"Lead customer operations","classification":"operational","mandatory":True,"importance":"high","status":"met","resumeEvidence":["customer operations"],"confidence":0.9,"explanation":"Relevant leadership experience."},
        {"id":"r2","text":"Build customer retention","classification":"experience","mandatory":False,"importance":"important","status":"partially_met","resumeEvidence":["customer retention"],"confidence":0.8,"explanation":"Adjacent experience."}
      ],
      "eligible":True,"eligibilityReason":"Relevant role family and seniority.",
      "trajectoryVerdict":"lateral","trajectoryReason":"Comparable leadership scope.",
      "suitability":{"dimensions":dims,"weightedScore":80},
      "confidence":"High","confidenceReason":"Full JD and evidence available.",
      "strengths":[{"resumeFact":"customer operations","jdRequirement":"r1"}],
      "gaps":[],"recommendation":"Apply","summary":"Relevant leadership match.",
      "transferable":[],"tailoring":[],"adjustedFitScore":82
    }

class CoreAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        ev.CACHE=Path(self.tmp.name)
        self.profile={"resumeHash":"qa-resume","facts":{"name":"Candidate"},"preferences":{"locations":["India"]},"inferences":{}}
        self.resume="Director of customer operations with customer retention experience in India."
        self.job={"title":"Director Customer Success","company":"Example","url":"https://example.com/job","location":"Remote US","jdSourceQuality":"full"}
        self.jd="Remote US. Lead customer operations and customer retention. Build relationships with clients. Full job description and requirements."
        self.original=ev._call_llm
        ev._call_llm=lambda system,user: json.dumps(payload())
    def tearDown(self):
        ev._call_llm=self.original
        self.tmp.cleanup()
    def test_remote_us_unknown_keeps_skills_score_and_discloses(self):
        out=ev.evaluate(self.profile,self.resume,self.job,self.jd)
        self.assertEqual(out["matchScore"],80)
        self.assertEqual(out["eligibilityStatus"],"Eligibility unclear")
        self.assertEqual(out["recommendation"],"Check eligibility")
        self.assertIn("Confirm India eligibility",out["eligibilityReason"])
    def test_explicit_us_only_blocks_apply_not_skills_score(self):
        self.job["location"]="Remote US"
        self.jd="Remote US. Must reside in the United States. Work must be performed in the US. Lead customer operations."
        out=ev.evaluate(self.profile,self.resume,self.job,self.jd)
        self.assertEqual(out["matchScore"],80)
        self.assertEqual(out["recommendation"],"Not eligible — location restriction")
        self.assertEqual(out["eligibilityStatus"],"Not eligible")
    def test_contradicted_critical_job_skill_caps_fitment(self):
        p=payload()
        p["gates"][0]["status"]="contradicted"; p["gates"][0]["importance"]="critical"; p["gates"][0]["mandatory"]=True
        ev._call_llm=lambda system,user: json.dumps(p)
        out=ev.evaluate(self.profile,self.resume,self.job,"Lead clinical surgery and perform operations. "+self.jd)
        self.assertLessEqual(out["matchScore"],49)
    def test_unverifiable_evidence_is_removed_and_not_claimed(self):
        p=payload()
        p["gates"][0]["resumeEvidence"]=["managed 900 doctors"]
        ev._call_llm=lambda system,user: json.dumps(p)
        out=ev.evaluate(self.profile,self.resume,self.job,"Lead customer operations. "+self.jd)
        self.assertEqual(out["gates"][0]["status"],"not_evidenced")
        self.assertEqual(out["gates"][0]["resumeEvidence"],[])
        self.assertEqual(out["confidence"],"Low")
    def test_met_gate_without_resume_evidence_is_downgraded(self):
        p=payload()
        p["gates"][0]["resumeEvidence"]=[]
        ev._call_llm=lambda system,user: json.dumps(p)
        out=ev.evaluate(self.profile,self.resume,self.job,"Lead customer operations. "+self.jd)
        self.assertEqual(out["gates"][0]["status"],"not_evidenced")
        self.assertFalse(out["gates"][0]["evidenceVerified"])
    def test_invalid_gate_reference_is_rejected(self):
        p=payload();p["gates"][0]["id"]="unknown_req"
        with self.assertRaisesRegex(ValueError,"unknown requirement"):
            ev._validate_evaluation_structure(p)
    def test_missing_score_dimension_is_rejected(self):
        p=payload();del p["suitability"]["dimensions"]["technicalSkillsFit"]
        with self.assertRaisesRegex(ValueError,"Missing score dimension"):
            ev._validate_evaluation_structure(p)
    def test_decimal_weighted_score_is_not_truncated_per_dimension(self):
        p=payload()
        p["suitability"]["dimensions"]["coreFunctionFit"]["score"]=81.9
        out=ev.evaluate(self.profile,self.resume,self.job,self.jd+" extra context")
        expected=round(sum(float(out["suitability"]["dimensions"][n]["score"])*w for n,w in ev.DIMENSIONS))
        self.assertEqual(out["matchScore"],expected)
    def test_cache_invalidated_for_new_evaluator(self):
        self.assertRegex(ev.EVALUATOR_VERSION, r"^eval-v([6-9]|\d{2,})$")

if __name__=="__main__": unittest.main(verbosity=2)
