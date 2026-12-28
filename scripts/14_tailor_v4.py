#!/usr/bin/env python3
"""AutoHire v4 — regenerate tailored resumes + AI cover letters, accurately.

Fixes:
  - Extract message.content from the z-ai chat envelope (v3 bug: stored raw JSON).
  - Accurate career projection: 21+ yrs across MULTIPLE sectors, not "all BPO".
  - Brief, genuinely tailored: max ~2 pages, 4-6 bullets/role (select JD-relevant).
  - AI cover letter per job: full-career summary, human voice, no AI-tells.
  - Scrub AI-tell phrases from both resume and cover letter.

Output: data/tailored_resumes.json  [{url,company,title,rank,resumeText,coverLetter}, ...]
"""
import json, subprocess, re, textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TMP = DATA / "_llm_out"; TMP.mkdir(exist_ok=True)

JOBS = json.loads((DATA / "ranked_jobs.json").read_text())
RESUME = (DATA / "resume_srikant.txt").read_text()
TOP = [j for j in JOBS if j.get("eligible")][:4]

# Accurate career facts (derived from the resume) — injected so the LLM never
# mis-projects the candidate's career.
CAREER_FACTS = textwrap.dedent("""\
CANDIDATE CAREER FACTS (use these; verify against the resume):
Srikant Kollu — 21+ years across MULTIPLE sectors (NOT all in BPO):
  • ICICI Lombard General Insurance (May 2005–Oct 2007): Team Leader – Telesales, Medical & Health Insurance, Pune, 12-member team. [INSURANCE]
  • Max New York Life Insurance (Nov 2007–Jul 2012): Assistant Manager – Retention & Collection, ~30–40 offices across Pune/Nagpur/Nasik/Surat/Goa; persistency, collections, customer retention. [LIFE INSURANCE]
  • Motif India Infotech (Aug 2012–Nov 2014): Manager – Operations, MakeMyTrip domestic travel & hospitality, 100+ team, Ahmedabad. [TRAVEL & HOSPITALITY]
  • Galaxy BPM Services (Dec 2014–Mar 2023): Business Head – Sales Ops & Revenue Growth, Ahmedabad & Kolkata; scaled 150→600+; US Banking (Credit One Bank), International Travel, Digital Marketing, Loan/Business Loan, Insurance. [BPO — multi-sector]
  • Iron Man Lifestyle (Aug 2023–Sep 2023): Director – Operations, coaching/customer success/digital content (brief). [COACHING / CUSTOMER SUCCESS]
  • Inspiretek Software & Solutions (Jun 2024–Present): Director – Operations, 200+ BPO professionals, US & UK, NBFC, Recruitment & Staffing. [BPO + NBFC + RECRUITMENT]
So: ~7.5 yrs insurance, ~2 yrs travel & hospitality, ~10 yrs BPO (multi-sector), plus NBFC & recruitment.
Education: PGDBM – Sales & Marketing (NMD College, Gondia, 2002–2004); B.Sc. Environmental Science (D.B. Science College, Gondia, 1998–2002).
Certifications: AI Tools Workshop (Be10X, 2026), Generalist AI Mastermind (Outskill, 2025), Managerial Effectiveness (AMA, 2014), Leadership Development Training (AMA, 2013), Lean Six Sigma Green Belt (Motorola, 2010), Power to Delight (TMI, 2009), Six Sigma Yellow Belt (2008).
CRITICAL: The summary and cover letter MUST say "21+ years across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing and NBFC operations". NEVER write "21+ years in BPO" or project one sector onto the whole career.
""")

SYSTEM = textwrap.dedent("""\
You are an expert executive resume writer and career coach with 15 years placing
senior operations leaders. You write in the candidate's own human voice — never
AI-sounding prose.

HARD RULES:
1. Use ONLY the candidate's real experience from the resume + career facts.
   Never invent employers, titles, dates, degrees, or metrics.
2. ACCURATE CAREER PROJECTION: the candidate has 21+ years across MULTIPLE
   sectors (insurance, travel, BPO, NBFC, recruitment). NEVER claim all years
   were in BPO or one sector. The summary must reflect multi-sector breadth.
3. BRIEF & TAILORED: the resume must be ~2 pages max. For each role include
   only 4-6 bullets, selecting the ones MOST relevant to THIS target job.
   Condense and combine — do NOT copy every bullet from the source resume.
4. Match the target job's terminology (pull keywords from the JD).
5. AVOID these AI-tell words completely: spearheaded, orchestrated, leveraged,
   synergies, delve, tapestry, passionate, results-driven, proven track record,
   team player, think outside the box, go above and beyond, holistic, robust,
   cutting-edge, seamless, world-class, best-in-class, "highly motivated",
   "in today's fast-paced".
6. Use concrete varied verbs: led, built, grew, cut, ran, owned, fixed, started,
   scaled, drove, turned around, rebuilt, restructured, shipped. Vary sentence
   structure; don't start every bullet with the same verb.
7. Every experience bullet must have a number or concrete outcome where the
   resume supports it (headcount, %, $, SLA, CSAT, sites, countries).
8. Resume convention (implied first person, no "I"). Cover letter is first
   person, warm, direct, confident — like a real leader wrote it.

OUTPUT — produce TWO blocks with EXACTLY these delimiter lines on their own:

<<<RESUME>>>
### NAME & HEADER
Srikant Kollu | [target title for this job] | Delhi NCR, India | +00-0000000000 | candidate@example.com | linkedin.com/in/your-profile

### PROFESSIONAL SUMMARY
3-4 lines. Accurate multi-sector career framing. Tailored to this role.

### CORE COMPETENCIES
12 skills, comma-separated, matched to the JD.

### PROFESSIONAL EXPERIENCE
For each real role (most recent first), 4-6 bullets max:
**[Job Title]** — [Company] | [Location] | [Dates]
- bullet
- bullet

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
    """z-ai chat -o writes the full chat-completion JSON envelope; pull message.content."""
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            obj = json.loads(raw)
            if "choices" in obj:
                return obj["choices"][0]["message"]["content"]
        except Exception:
            # try to find content field via regex
            m = re.search(r'"content"\s*:\s*"((?:\\.|[^"\\])*)"', raw, re.S)
            if m:
                # unescape
                return json.loads('"' + m.group(1) + '"')
    return raw  # already plain text

def call_llm(system, user, label):
    out = TMP / f"v4_{label}.txt"
    subprocess.run(["z-ai","chat","-p",user,"-s",system,"-o",str(out)],
                   capture_output=True, text=True, timeout=240)
    if not out.exists() or out.stat().st_size < 100:
        subprocess.run(["z-ai","chat","-p",user,"-s",system,"-o",str(out)],
                       capture_output=True, text=True, timeout=240)
    if not out.exists():
        return {"resume":"[LLM failed]","cover":"[LLM failed]"}
    content = extract_content(out.read_text())
    # split into resume + cover letter
    rmatch = re.search(r"<<<RESUME>>>\s*(.*?)\s*<<<COVERLETTER>>>", content, re.S)
    cmatch = re.search(r"<<<COVERLETTER>>>\s*(.*)", content, re.S)
    resume = rmatch.group(1).strip() if rmatch else content.strip()
    cover = cmatch.group(1).strip() if cmatch else ""
    return {"resume":resume, "cover":cover}

# AI-tell scrub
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
    (r"highly motivated","driven"),
]
def scrub(t):
    for pat,rep in REPLS:
        t=re.sub(pat,rep,t,flags=re.I)
    return t

def main():
    out=[]
    for j in TOP:
        print(f"[v4] #{j['rank']} {j['company']} — {j['title']}",flush=True)
        user = f"{CAREER_FACTS}\n{jd_context(j)}\n\n=== CANDIDATE'S REAL RESUME ===\n{RESUME}\n\n=== TASK ===\nProduce the tailored resume AND cover letter per the output format."
        res = call_llm(SYSTEM, user, f"r{j['rank']}_{j['company'][:12]}")
        resume = scrub(res["resume"])
        cover = scrub(res["cover"])
        out.append({"url":j["url"],"company":j["company"],"title":j["title"],"rank":j["rank"],
                    "resumeText":resume,"coverLetter":cover})
        # quick check
        ai=["spearheaded","orchestrated","leverage","synerg","passionate","results-driven","proven track record","seamless","holistic"]
        rh=[w for w in ai if w.lower() in resume.lower()]
        ch=[w for w in ai if w.lower() in cover.lower()]
        has21allbpo = "21+ years in bpo" in resume.lower() or "21+ years in bpo" in cover.lower()
        print(f"   resume {len(resume)} chars | cover {len(cover)} chars | tells R={rh or 'none'} C={ch or 'none'} | '21yrs in BPO'={has21allbpo}",flush=True)
    (DATA/"tailored_resumes.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print(f"\nDONE — {len(out)} resumes+coverletters -> data/tailored_resumes.json")

if __name__=="__main__": main()
