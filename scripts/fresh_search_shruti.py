#!/usr/bin/env python3
"""Fresh job search + honest candidate-specific evaluation for Shruti Kollu.

Searches the web for CURRENT senior life-insurance operations jobs in India
(Shruti's actual role family: agency development / persistency / retention /
collections / bancassurance operations), then evaluates each against her REAL
resume via z-ai chat — eligibility separate from fitment, evidence-based
strengths, mandatory gates, no inflated scores.

This is the candidate-specific evaluation the AutoHire safety fix defers to.
Output: download/shruti_fresh_job_search.json (+ a ranked summary on stdout).
"""
import json, subprocess, re, time, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT_JSON = ROOT / "download" / "shruti_fresh_job_search.json"
TMP_EVAL = Path("/tmp/zai_shruti_eval.json")

RESUME = (DATA / "resume_shruti.txt").read_text(errors="replace")
if len(RESUME) > 7000:
    RESUME = RESUME[:5000] + "\n\n[...middle truncated...]\n\n" + RESUME[-2000:]

SYSTEM = """You are an expert technical recruiter evaluating whether a specific job posting is a genuine fit for ONE candidate.

CANDIDATE PROFILE (fixed):
- Shruti Kollu, "Agency Development Leader | Life Insurance | 14+ years", Ghaziabad / Delhi NCR India.
- Core function: Life Insurance operations — Agency Development/Distribution, Persistency & Renewal Collections, Customer Retention, Bancassurance operations, team management (26/15/12-member teams across regions), MIS/analytics/control charts, customer engagement & productivity campaigns, HNI customer retention.
- Seniority: Manager / Zonal Agency Development Manager / Area Collection Manager (mid-senior operations leadership; NOT Director/VP/Head/C-level — she has 14+ years and is currently a Zonal Agency Development Manager at HDFC Life).
- Target geography: India (Delhi NCR, Mumbai, Bangalore, Hyderabad, Chennai, Pune, Kolkata, Ahmedabad) + remote-from-India. Languages: English, Hindi, Gujarati, Telugu, Bengali.
- Systems: Ingenium, My Money, Bancs, CRM, Life Asia, MS Office.
- Education: MBA Insurance Management (Amity), PG Diploma Insurance Management, English Hons (Delhi Univ), Six Sigma Yellow Belt.

EVALUATION RULES (non-negotiable):
1. ELIGIBILITY IS SEPARATE FROM FITMENT. eligible=true ONLY if the role's ACTUAL day-to-day function is in Shruti's role family (Life Insurance agency development/distribution, persistency/renewal collections, customer retention, bancassurance operations, insurance operations management) AND the seniority is in her range (Manager / Senior Manager / Agency Manager / Zonal Manager / Head-of-Department for agency/retention/persistency — NOT Director/VP of shared-services or BPO which is a DIFFERENT family).
2. ROLE-FAMILY GATE: a title containing "Head" or "Director" or "VP" is NOT sufficient. Read the responsibilities. If they are mostly BPO/contact-center voice ops, 24x7 shared services, SaaS operations, production AI/RPA engineering, software engineering, pure HR/talent, pure revenue-carrying agency SALES (agent), pure finance/accounting, supply chain, clinical/pharma — set eligible=false with a reason. Do NOT give these a high matchScore to "be nice".
3. MANDATORY GATES — a failed mandatory gate must be listed in gaps AND cap matchScore:
   - 14+ years in life-insurance operations (Shruti MEETS: 14+ yrs across HDFC Life, Max Life, Pramerica Life).
   - Agency development/distribution OR persistency/retention/collections (Shruti MEETS).
   - Team management (Shruti MEETS: 26/15/12-member teams).
   If a job's mandatory requirement is something Shruti does NOT have (e.g. 24x7 voice ops, production AI/RPA deployment, SaaS operations, shared-services transition/migration, BPO contact-center, software engineering, actuarial/underwriting, Pune-only relocation), list it in gaps and cap matchScore accordingly. Do NOT credit her for experience she does not have.
4. EVIDENCE-BASED STRENGTHS: every entry in strengths must cite (a) a fact from Shruti's resume AND (b) a requirement from the JD. No generic praise. If you cannot cite a resume fact, do not list the strength.
5. CONFIDENCE IS SEPARATE FROM FIT: if the JD/snippet is thin or vague, set confidence "Low" — do NOT inflate matchScore to compensate.
6. SCORING DISCIPLINE: never 90-100 unless near-exact match with strong evidence. Most eligible roles should land 55-78. A "perfect" 85+ is rare and must be justified. If eligible=false, cap matchScore at 25.
7. RECOMMENDATION mapping: "Strong match" (eligible AND matchScore>=80), "Apply" (eligible AND 65-79), "Consider" (eligible AND 50-64), "Skip" (eligible=false OR matchScore<50).

OUTPUT: respond with ONE JSON object and NOTHING else (no markdown fences, no prose). Schema:
{
  "roleFamilyActual": "<what this role actually is, 5-10 words>",
  "eligible": <true|false>,
  "eligibilityReason": "<one sentence>",
  "scores": {"roleFit":<0-100>,"seniorityFit":<0-100>,"responsibilityFit":<0-100>,"industryFit":<0-100>,"experienceFit":<0-100>},
  "matchScore": <0-100 int, weighted roleFit .35 responsibilityFit .25 seniorityFit .15 experienceFit .15 industryFit .10; if eligible=false cap 25>,
  "confidence": "<Low|Medium|High>",
  "confidenceReason": "<one sentence>",
  "strengths": ["<resume fact + JD requirement>", "..."],
  "gaps": ["<specific gap>", "..."],
  "recommendation": "<Strong match|Apply|Consider|Skip>",
  "summary": "<2-3 sentence plain-English summary for Shruti>"
}
"""

USER_TMPL = """CANDIDATE RESUME:
<<<
{resume}
>>>

JOB POSTING (URL: {url}; company hint: {company}; title hint: {title}):
<<<
{jd}
>>>

Evaluate this job for Shruti. Eligibility first, then fitment. Respond with the JSON object only."""

QUERIES = [
    '"Agency Development Manager" life insurance India site:linkedin.com',
    '"Zonal Agency Manager" life insurance India site:linkedin.com',
    '"Persistency Manager" life insurance India site:linkedin.com',
    '"Customer Retention Manager" life insurance India site:linkedin.com',
    '"Bancassurance Operations Manager" India site:linkedin.com',
    '"Agency Distribution Head" life insurance India site:naukri.com',
    '"Renewal Persistency Head" life insurance India site:naukri.com',
    '"Agency Operations Head" insurance India site:naukri.com',
    '"Head Agency Development" life insurance India',
    '"Collection Manager" life insurance renewals India',
]

POSTING_PATTERNS = [
    re.compile(r'linkedin\.com/jobs/view/', re.I),
    re.compile(r'jobs\.lever\.co/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'boards\.greenhouse\.com/[^/]+/jobs/\d+', re.I),
    re.compile(r'jobs\.ashbyhq\.com/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'careers\.smartrecruiters\.com/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'naukri\.com/job-listings/', re.I),
    re.compile(r'myworkdayjobs\.com/.*/job/', re.I),
]
REJECT_PATTERNS = [
    re.compile(r'google\.com/(goto|search)', re.I),
    re.compile(r'linkedin\.com/jobs/[^v]', re.I),
    re.compile(r'naukri\.com/[^j].*jobs', re.I),
    re.compile(r'naukri\.com/job-listings/?$', re.I),
]

def is_posting(url):
    if not url: return False
    if any(p.search(url) for p in REJECT_PATTERNS): return False
    return any(p.search(url) for p in POSTING_PATTERNS)

def web_search(query, num=10):
    proc = subprocess.run(["z-ai","function","-n","web_search","-a",json.dumps({"query":query,"num":num})],
                          capture_output=True, text=True, timeout=90)
    m = re.search(r"\[\s*\{.*\}\s*\]", proc.stdout, re.S)
    if not m: return []
    try: arr = json.loads(m.group(0))
    except Exception: return []
    return arr if isinstance(arr, list) else []

def parse_name(raw):
    # raw is usually "Job Title - Company - LinkedIn" or "Job Title · Company"
    parts = re.split(r'\s+[-·|]\s+', raw)
    title = parts[0].strip() if parts else raw.strip()
    company = parts[1].strip() if len(parts) > 1 else ""
    return title, company

def call_llm(user_prompt):
    TMP_EVAL.unlink(missing_ok=True)
    proc = subprocess.run(["z-ai","chat","-p",user_prompt,"-s",SYSTEM,"-o",str(TMP_EVAL)],
                          capture_output=True, text=True, timeout=150)
    if not TMP_EVAL.exists():
        raise RuntimeError(f"no output. stderr={proc.stderr[:200]}")
    data = json.loads(TMP_EVAL.read_text())
    return data["choices"][0]["message"]["content"]

def parse_json_obj(text):
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\n?","",t); t = re.sub(r"\n?```$","",t)
    s = t.find("{"); e = t.rfind("}")
    if s < 0 or e < 0: raise ValueError("no JSON object found")
    return json.loads(t[s:e+1])

def main():
    seen = {}
    for i, q in enumerate(QUERIES, 1):
        print(f"[search {i}/{len(QUERIES)}] {q}", flush=True)
        try: results = web_search(q, num=10)
        except subprocess.TimeoutExpired: print("   timeout, skip"); continue
        kept = 0
        for r in results:
            url = r.get("url") or ""
            if not is_posting(url) or url in seen: continue
            raw_name = (r.get("name") or "").strip()
            title, company = parse_name(raw_name)
            if not company: company = r.get("host_name") or urllib.parse.urlparse(url).netloc
            seen[url] = {"url": url, "title": title, "company": company,
                         "snippet": (r.get("snippet") or "").strip(),
                         "host": r.get("host_name") or urllib.parse.urlparse(url).netloc, "query": q}
            kept += 1
        print(f"   raw={len(results)} kept_new={kept} total_unique={len(seen)}", flush=True)
        time.sleep(0.4)
    jobs = list(seen.values())
    cap = 12
    print(f"\nsearch done: {len(jobs)} unique postings. Evaluating top {min(len(jobs),cap)} against Shruti's resume...", flush=True)
    results = []
    for i, j in enumerate(jobs[:cap], 1):
        jd = (j["title"] + "\n" + j["snippet"]) if j["snippet"] else j["title"]
        if len(jd) < 80:
            print(f"[{i}] skip (thin snippet): {j['title'][:50]}"); continue
        user = USER_TMPL.format(resume=RESUME[:7000], url=j["url"], company=j["company"], title=j["title"], jd=jd[:3000])
        print(f"[{i}/{min(len(jobs),cap)}] {j['company'][:25]:25} — {j['title'][:45]}", flush=True)
        obj = None
        for attempt in range(1, 4):
            try:
                raw = call_llm(user); obj = parse_json_obj(raw); break
            except Exception as e:
                print(f"   attempt {attempt} fail: {type(e).__name__}: {str(e)[:80]}", flush=True)
                time.sleep(1.5 * attempt)
        if not obj:
            obj = {"roleFamilyActual":"eval-error","eligible":False,"eligibilityReason":"evaluator failed",
                   "scores":{k:0 for k in ["roleFit","seniorityFit","responsibilityFit","industryFit","experienceFit"]},
                   "matchScore":0,"confidence":"Low","confidenceReason":"evaluator call failed",
                   "strengths":[],"gaps":[],"recommendation":"Skip","summary":"Evaluation failed; treat as Skip."}
        obj["url"]=j["url"]; obj["company"]=j["company"]; obj["title"]=j["title"]; obj["snippet"]=j["snippet"]; obj["host"]=j["host"]; obj["query"]=j["query"]
        results.append(obj)
        print(f"   eligible={obj.get('eligible')} matchScore={obj.get('matchScore')} rec={obj.get('recommendation')} conf={obj.get('confidence')}", flush=True)
        time.sleep(0.5)
    results.sort(key=lambda x: (not x.get("eligible"), -(x.get("matchScore") or 0)))
    OUT_JSON.write_text(json.dumps({"candidate":"Shruti Kollu","resume_source":"data/resume_shruti.txt (original, untailored)",
        "searched_at":time.strftime("%Y-%m-%d %H:%M:%S"),"queries":QUERIES,"results":results}, indent=2, ensure_ascii=False))
    print(f"\nDONE. evaluated={len(results)} -> {OUT_JSON}")
    elig = [r for r in results if r.get("eligible")]
    apply_like = [r for r in elig if r.get("matchScore",0) >= 50]
    print(f"  eligible: {len(elig)} / {len(results)}; Apply-or-better: {len(apply_like)}")
    print("  ranked:")
    for r in results:
        print(f"   [{r.get('matchScore'):>3}] {'elig' if r.get('eligible') else 'inel'} {str(r.get('recommendation')):>12}  {r.get('company','')[:25]:25} — {r.get('title','')[:40]}")

if __name__ == "__main__":
    main()
