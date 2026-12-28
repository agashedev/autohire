#!/usr/bin/env python3
"""AutoHire v5 — regenerate tailored resumes with FULL chronology + completeness.

Fixes vs v4:
  - Include ALL 6 real roles in reverse-chronological order. NEVER drop a role
    (v4 dropped the two insurance roles, losing ~7.5 yrs and breaking chronology).
  - More bullets per role: 6-9 for the 2 most recent/relevant, 4-6 mid, 3-5 early.
    Cover ALL relevant experience/skills — not just 4-5 lines per company.
  - Normalize dates to full "Mon YYYY – Mon YYYY" / "Mon YYYY – Present".
  - Accurate multi-sector summary (21+ yrs across BPO, BFSI, Insurance, Travel,
    Digital Marketing, Recruitment, NBFC — NOT "21+ years in BPO").
  - AI cover letter per job: full-career summary, human voice, no AI-tells.
"""
import json, subprocess, re, textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TMP = DATA / "_llm_out"; TMP.mkdir(exist_ok=True)

JOBS = json.loads((DATA / "ranked_jobs.json").read_text())
RESUME = (DATA / "resume_srikant.txt").read_text()
TOP = [j for j in JOBS if j.get("eligible")][:4]

CAREER_FACTS = textwrap.dedent("""\
CANDIDATE CAREER FACTS (use these; verify against the resume):
Srikant Kollu — 21+ years across MULTIPLE sectors (NOT all in BPO):
  • Inspiretek Software & Solutions (Jun 2024–Present): Director – Operations, 200+ BPO professionals, US & UK, NBFC, Recruitment & Staffing. Noida. [BPO + NBFC + RECRUITMENT]
  • Iron Man Lifestyle (Aug 2023–Sep 2023): Director – Operations, coaching/customer success/digital content (brief). New Delhi/NCR. [COACHING / CUSTOMER SUCCESS]
  • Galaxy BPM Services (Dec 2014–Mar 2023): Business Head – Sales Ops & Revenue Growth, Ahmedabad & Kolkata; scaled 150→600+; US Banking (Credit One Bank), International Travel, Digital Marketing, Loan/Business Loan, Insurance. [BPO — multi-sector]
  • Motif India Infotech (Aug 2012–Nov 2014): Manager – Operations, MakeMyTrip domestic travel & hospitality, 100+ team, Ahmedabad. [TRAVEL & HOSPITALITY]
  • Max New York Life Insurance (Nov 2007–Jul 2012): Assistant Manager – Retention & Collection, ~30–40 offices across Pune/Nagpur/Nasik/Surat/Goa; persistency, collections, customer retention. [LIFE INSURANCE]
  • ICICI Lombard General Insurance (May 2005–Oct 2007): Team Leader – Telesales, Medical & Health Insurance, Pune, 12-member team. [INSURANCE]
So: ~7.5 yrs insurance, ~2 yrs travel & hospitality, ~10 yrs BPO (multi-sector), plus NBFC & recruitment. Total 21+ years.
Education: PGDBM – Sales & Marketing (NMD College, Gondia, 2002–2004); B.Sc. Environmental Science (D.B. Science College, Gondia, 1998–2002).
Certifications: AI Tools Workshop (Be10X, 2026), Generalist AI Mastermind (Outskill, 2025), Managerial Effectiveness (AMA, 2014), Leadership Development Training (AMA, 2013), Lean Six Sigma Green Belt (Motorola, 2010), Power to Delight (TMI, 2009), Six Sigma Yellow Belt (2008).
CRITICAL: The summary and cover letter MUST say "21+ years across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing and NBFC operations". NEVER write "21+ years in BPO" or project one sector onto the whole career.
""")

SYSTEM = textwrap.dedent("""\
You are an expert executive resume writer with 15 years placing senior operations
leaders. You write in the candidate's own human voice — never AI-sounding prose.

HARD RULES:
1. Use ONLY the candidate's real experience from the resume + career facts.
   Never invent employers, titles, dates, degrees, or metrics.
2. ACCURATE CAREER PROJECTION: 21+ years across MULTIPLE sectors (insurance,
   travel, BPO, NBFC, recruitment). NEVER "21+ years in BPO" or one sector.
3. FULL CHRONOLOGY — include ALL 6 real roles in reverse-chronological order
   (Inspirestek, Iron Man Lifestyle, Galaxy BPM, Motif, Max New York Life,
   ICICI Lombard). NEVER drop or merge a role. The reader must see the complete
   21-year career arc.
4. COMPLETENESS with discipline — enough bullets to cover the relevant
   experience/skills for THIS job, but SELECTED and CONDENSED, never a verbatim
   copy of the source resume. Use EXACTLY these counts (hard cap — never exceed):
   - Inspiretek (current, most relevant): 8-10 bullets
   - Galaxy BPM (large, multi-sector): 8-10 bullets
   - Motif (travel ops): 5-7 bullets
   - Max New York Life (insurance retention): 4-6 bullets
   - ICICI Lombard (insurance telesales): 4-5 bullets
   - Iron Man Lifestyle (brief): 3-4 bullets
   Total ~32-42 bullets, ~3 pages. NEVER write more than 10 bullets for any role.
   Combine related points; drop low-relevance ones; keep every bullet JD-relevant.
5. DATES: every role shows full "Mon YYYY – Mon YYYY" or "Mon YYYY – Present"
   (e.g. Jun 2024 – Present, Aug 2012 – Nov 2014). Never abbreviated years.
6. Match the target job's terminology (pull keywords from the JD).
7. AVOID these AI-tell words completely: spearheaded, orchestrated, leveraged,
   synergies, delve, tapestry, passionate, results-driven, proven track record,
   team player, think outside the box, go above and beyond, holistic, robust,
   cutting-edge, seamless, world-class, best-in-class.
8. Use concrete varied verbs: led, built, grew, cut, ran, owned, fixed, started,
   scaled, drove, turned around, rebuilt, restructured. Vary sentence structure.
9. Every experience bullet should carry a number or concrete outcome where the
   resume supports it (headcount, %, $, SLA, CSAT, sites, countries).
10. Resume convention (implied first person, no "I"). Cover letter is first
    person, warm, direct, confident.

OUTPUT — produce TWO blocks with EXACTLY these delimiter lines on their own:

<<<RESUME>>>
### NAME & HEADER
Srikant Kollu | [target title for this job] | Delhi NCR, India | +00-0000000000 | candidate@example.com | linkedin.com/in/your-profile

### PROFESSIONAL SUMMARY
3-4 lines. Accurate multi-sector career framing. Tailored to this role.

### CORE COMPETENCIES
12 skills, comma-separated, matched to the JD.

### PROFESSIONAL EXPERIENCE
**[Job Title]** — [Company] | [Location] | [Mon YYYY – Mon YYYY/Present]
- bullet
- bullet
(Repeat for ALL 6 roles, reverse-chronological: Inspirestek, Iron Man Lifestyle,
 Galaxy BPM, Motif, Max New York Life, ICICI Lombard.)

### EDUCATION
[As per career facts.]

### CERTIFICATIONS
[As per career facts.]

<<<COVERLETTER>>>
Dear Hiring Team,

[250-350 words. Open with genuine interest in this specific role at this company.
Then a paragraph summarizing the FULL 21-year career trajectory accurately —
insurance → travel → BPO (banking, travel, digital marketing, loans, insurance)
→ current BPO/NBFC/recruitment leadership — showing breadth, not one sector.
Then 2-3 specific achievements with real numbers that fit this role. Close with
a confident, specific call to action. Human voice, no AI-tells, no clichés.]

Sincerely,
Srikant Kollu
+00-0000000000 | candidate@example.com

Output ONLY the two delimited blocks. No preamble, no commentary.
""")

def jd_context(j):
    return "\n".join([
        f"TARGET ROLE: {j['title']} at {j['company']}",
        f"Function: {j.get('function','')}  |  Seniority: {j.get('seniority','')}",
        f"AI match score: {j['matchScore']} ({j['recommendation']})",
        f"Role family: {j.get('roleFamilyActual','')}",
        "JD SUMMARY: " + (j.get('summary','') or ''),
        "STRENGTHS: " + " | ".join(j.get('strengths',[])[:5]),
        "GAPS to address: " + " | ".join(j.get('gaps',[])[:3]),
    ])

def extract_content(raw):
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            obj = json.loads(raw)
            if "choices" in obj: return obj["choices"][0]["message"]["content"]
        except Exception:
            m = re.search(r'"content"\s*:\s*"((?:\\.|[^"\\])*)"', raw, re.S)
            if m: return json.loads('"' + m.group(1) + '"')
    return raw

def call_llm(system, user, label):
    out = TMP / f"v5_{label}.txt"
    subprocess.run(["z-ai","chat","-p",user,"-s",system,"-o",str(out)],
                   capture_output=True, text=True, timeout=300)
    if not out.exists() or out.stat().st_size < 100:
        subprocess.run(["z-ai","chat","-p",user,"-s",system,"-o",str(out)],
                       capture_output=True, text=True, timeout=300)
    if not out.exists(): return {"resume":"[LLM failed]","cover":"[LLM failed]"}
    content = extract_content(out.read_text())
    rmatch = re.search(r"<<<RESUME>>>\s*(.*?)\s*<<<COVERLETTER>>>", content, re.S)
    cmatch = re.search(r"<<<COVERLETTER>>>\s*(.*)", content, re.S)
    return {"resume":(rmatch.group(1).strip() if rmatch else content.strip()),
            "cover":(cmatch.group(1).strip() if cmatch else "")}

REPLS = [
    (r"\bspearheaded\b","led"),(r"\bspearheading\b","leading"),
    (r"\borchestrated?\b","coordinated"),(r"\borchestrating\b","coordinating"),
    (r"\bleveraged?\b","used"),(r"\bleveraging\b","using"),
    (r"\bsynerg(y|ies|istic)\w*","alignment"),(r"\bdelve\b","look"),
    (r"\btapestry\b","mix"),(r"\bpassionate\b","committed"),(r"\bpassion\b","commitment"),
    (r"results-driven","performance-focused"),(r"proven track record","consistent record"),
    (r"\bteam player\b","collaborative leader"),(r"think outside the box","find creative paths"),
    (r"go above and beyond","take ownership"),(r"\bholistic\b","end-to-end"),
    (r"\bseamless(ly)?\b","smooth"),(r"world-class","strong"),(r"best-in-class","top-tier"),
    (r"cutting-edge","modern"),(r"\brobust\b","solid"),
    (r"in today'?s fast-paced (world|environment|market)","in a demanding market"),
]
def scrub(t):
    for pat,rep in REPLS: t=re.sub(pat,rep,t,flags=re.I)
    return t

def main():
    out=[]
    for j in TOP:
        print(f"[v5] #{j['rank']} {j['company']} — {j['title']}",flush=True)
        user = f"{CAREER_FACTS}\n{jd_context(j)}\n\n=== CANDIDATE'S REAL RESUME ===\n{RESUME}\n\n=== TASK ===\nProduce the tailored resume (ALL 6 roles, full chronology) AND cover letter per the output format."
        res = call_llm(SYSTEM, user, f"r{j['rank']}_{j['company'][:12]}")
        resume = scrub(res["resume"]); cover = scrub(res["cover"])
        out.append({"url":j["url"],"company":j["company"],"title":j["title"],"rank":j["rank"],
                    "resumeText":resume,"coverLetter":cover})
        # checks
        roles=re.findall(r"\*\*.+?\*\*.+?\|.+?\|.+?(20\d\d|Present)",resume)
        ai=["spearheaded","orchestrated","leverage","synerg","passionate","results-driven","proven track record","seamless","holistic"]
        rh=[w for w in ai if w.lower() in resume.lower()]
        ch=[w for w in ai if w.lower() in cover.lower()]
        bpo21 = "21+ years in bpo" in resume.lower() or "21 years in bpo" in cover.lower()
        # verify all 6 companies present
        comps=["Inspiretek","Iron Man","Galaxy","Motif","Max New York","ICICI"]
        present=[c for c in comps if c.lower() in resume.lower()]
        print(f"   resume {len(resume)}c cover {len(cover)}c | roles={len(roles)} companies={len(present)}/6 {present} | tells R={rh or 'none'} C={ch or 'none'} | 21inBPO={bpo21}",flush=True)
    (DATA/"tailored_resumes.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print(f"\nDONE — {len(out)} resumes+coverletters -> data/tailored_resumes.json")

if __name__=="__main__": main()
