#!/usr/bin/env python3
"""Mock Z.ai chat-completions server for the v7.5.13 end-to-end test.
Speaks the OpenAI/Z.ai chat-completions protocol exactly enough that zai_chat()
(request build -> HTTP POST -> response parse -> content extraction) is exercised
end-to-end. Detects the prompt type by keyword in the system message and returns
schema-valid JSON the engine can parse: career graph / inferences / minimal graph /
evaluation result (score varied per JD so the sort is testable). Logs each call."""
import json, sys, time, hashlib, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG = "/tmp/ah_e2e/mock_log.jsonl"
os.makedirs("/tmp/ah_e2e", exist_ok=True)

def career_graph_json():
    return {"roles": [
        {"title":"Senior Operations Manager","company":"Acme BPO","startDate":"2019-01","endDate":"Present",
         "location":"Mumbai","employmentType":"full-time","seniorityLevel":"senior-manager","industry":"Business Process Outsourcing",
         "teamSize":24,"skillsUsed":["Lean Six Sigma","Salesforce","SQL"],"evidence":"Senior Operations Manager, Acme BPO","classification":"explicit"},
        {"title":"Operations Manager","company":"Globex","startDate":"2015-06","endDate":"2018-12",
         "location":"Pune","employmentType":"full-time","seniorityLevel":"manager","industry":"Business Process Outsourcing",
         "teamSize":12,"skillsUsed":["Kaizen","Reporting"],"evidence":"Operations Manager, Globex","classification":"explicit"}],
        "education":[{"degree":"B.Com","field":"Commerce","institution":"Mumbai University","year":2013}],
        "certifications":[{"name":"Lean Six Sigma Green Belt","issuer":"ASQ","year":2017}],
        "skills":[{"name":"Lean Six Sigma","level":"advanced","context":"Acme BPO"},
                  {"name":"Salesforce","level":"intermediate","context":"Acme BPO"}],
        "warnings":[]}

def inferences_json():
    return {"experienceYears":{"value":11,"confidence":0.9,"source":"computed-from-roles"},
        "roleFamilies":[{"name":"BPO Operations Management","confidence":0.9,"evidence":["Senior Operations Manager","Operations Manager"]}],
        "seniority":"senior-manager","leadershipScope":"24 reports (current), 12 (prior)",
        "functionalExpertise":["BPO operations","Process improvement","Workforce management"],
        "industryExperience":[{"industry":"Business Process Outsourcing","years":9}],
        "searchTitleSynonyms":["Operations Manager","BPO Operations Manager","Service Delivery Manager"],
        "supportedMandatory":[{"skill":"Lean Six Sigma","evidence":"Green Belt certified","confidence":0.9}],
        "careerTransitions":[{"from":"Operations Manager","to":"Senior Operations Manager","plausibility":"high"}],
        "trajectoryProfile":{"progression":"ascending","naturalNextSteps":["Head of Operations","Director of BPO Operations"],
            "stretchMoves":["VP Operations"],"likelyLateral":["Service Delivery Manager"]},
        "warnings":[]}

def minimal_graph_json():
    return {"roles":[{"title":"Senior Operations Manager","company":"Acme BPO","startDate":"2019-01","endDate":"Present",
        "seniorityLevel":"senior-manager","industry":"Business Process Outsourcing"}],"warnings":[]}

def eval_json(user_prompt):
    h = int(hashlib.md5(user_prompt.encode("utf-8")).hexdigest(), 16)
    score = 55 + (h % 35)  # 55..89
    eligible = score >= 65
    rec = "Strong Match" if score >= 85 else ("Apply" if score >= 70 else "Consider")
    return {
        "requirements":[{"id":"r1","text":"5+ years operations leadership","classification":"experience","mandatory":True,"importance":"high","jdExcerpt":"5+ years"}],
        "gates":[{"id":"r1","text":"5+ years operations leadership","classification":"experience","mandatory":True,"importance":"high",
                  "status":"met","resumeEvidence":[],
                  "confidence":0.85,"explanation":"met via current senior ops role"}],
        "eligible": eligible,
        "eligibilityReason": "Candidate meets the core BPO operations requirement." if eligible else "Partial meet on experience depth.",
        "trajectoryVerdict":"natural-next-step" if eligible else "lateral",
        "trajectoryReason":"Senior ops manager -> head/director of operations is a natural next step.",
        "suitability":{"dimensions":{
            "coreFunctionFit":{"score":score,"weight":0.25},
            "mandatoryRequirements":{"score":score if eligible else 40,"weight":0.25},
            "trajectoryFit":{"score":score,"weight":0.15},
            "leadershipScopeFit":{"score":min(score+5,100),"weight":0.10},
            "domainIndustryFit":{"score":score,"weight":0.10},
            "technicalSkillsFit":{"score":max(score-10,0),"weight":0.10},
            "educationCertsFit":{"score":70,"weight":0.05}},
            "weightedScore":score},
        "confidence":"Medium","confidenceReason":"Mock evaluation; medium confidence.",
        "strengths":[{"resumeFact":"Senior Operations Manager, 24 reports","jdRequirement":"r1"}],
        "gaps":[], "recommendation":rec,
        "summary":f"Mock evaluation: {score}/100. Candidate is {'eligible' if eligible else 'a partial fit'} for this role.",
        "transferable":[{"jdRequirement":"r1","jdSkill":"workforce management","candidateSkill":"team management (24 reports)","bridge":"direct transfer"}],
        "tailoring":["Lead with team size + Lean Six Sigma certification."],
        "adjustedFitScore":min(score+5,100)}

class H(BaseHTTPRequestHandler):
    def _send(self, code, body=b""):
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        length=int(self.headers.get("Content-Length",0))
        body=self.rfile.read(length)
        try: req=json.loads(body)
        except Exception: req={}
        # functions/invoke endpoint (web_search etc.) — detect by function_name in body or path
        if "function_name" in req or self.path.endswith("/functions/invoke"):
            fn = req.get("function_name","?")
            if fn == "web_search":
                jobs = [{"url":"https://example.com/jobs/ops-mgr-1","name":"Operations Manager - Acme","snippet":"BPO ops manager"},
                        {"url":"https://example.com/jobs/ops-mgr-2","name":"Senior Ops Manager - Globex","snippet":"operations leadership"}]
                resp_body = {"result": jobs}
            else:
                resp_body = {"result": None}
            with open(LOG,"a") as f: f.write(json.dumps({"kind":f"fn({fn})","ts":time.time()})+"\n")
            self._send(200, json.dumps(resp_body).encode()); return
        messages=req.get("messages",[])
        system=(messages[0].get("content","") if messages else "") or ""
        user=(messages[1].get("content","") if len(messages)>1 else "") or ""
        sl=system.lower(); ul=user.lower()
        if "evaluate this job" in ul:  # eval USER prompt is the reliable signal (system carries profile_block w/ "career graph")
            obj = eval_json(user); kind = f"eval(score={obj['suitability']['weightedScore']},elig={obj['eligible']})"
        elif "titles-only" in sl: obj, kind = minimal_graph_json(), "minimal"
        elif "inference" in sl: obj, kind = inferences_json(), "inferences"
        elif "career graph" in sl: obj, kind = career_graph_json(), "graph"
        else:
            obj = eval_json(user); kind = "eval(default)"
        resp={"choices":[{"message":{"content":json.dumps(obj,ensure_ascii=False)}}]}
        with open(LOG,"a") as f: f.write(json.dumps({"kind":kind,"ts":time.time()})+"\n")
        self._send(200, json.dumps(resp).encode())
    def do_GET(self):
        # health probe used by the driver
        self._send(200, b'{"ok":true}')
    def do_OPTIONS(self):
        self._send(204)
    def log_message(self,*a): pass

if __name__=="__main__":
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8199
    httpd=ThreadingHTTPServer(("127.0.0.1",port),H)
    print(f"mock Z.ai on :{port}",flush=True)
    httpd.serve_forever()
