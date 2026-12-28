#!/usr/bin/env python3
"""AutoHire v3 — generate tailored resumes + interview Q&A seed via LLM.

For the top 4 eligible matches: produces a complete, human-sounding tailored
resume grounded in the candidate's real experience, matching each JD's
terminology. Also seeds an interview Q&A bank for the #1 match (TaskUs).

Output:
  data/tailored_resumes.json  — [{url, company, title, resumeText}, ...]
  data/interview_seed.json    — [{question, answer, jobUrl}, ...]
"""
import json, subprocess, re, textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TMP = ROOT / "data" / "_llm_out"
TMP.mkdir(exist_ok=True)

JOBS = json.loads((DATA / "ranked_jobs.json").read_text())
RESUME = (DATA / "resume_srikant.txt").read_text()

# Top 4 eligible matches (the Strong matches)
TOP = [j for j in JOBS if j.get("eligible")][:4]

SYSTEM = textwrap.dedent("""\
You are an expert executive resume writer with 15 years' experience placing
senior operations leaders at BPO, CX, and BFSI firms. You write resumes that
read like a real person wrote them — the candidate's own voice, not AI prose.

HARD RULES (violating any one fails the task):
1. Use ONLY the candidate's real experience, employers, titles, dates, and
   achievements from the resume provided. Never invent employers, titles, dates,
   degrees, or metrics. If a detail is missing, omit it — do not fabricate.
2. Match the target job's terminology exactly (pull keywords from the JD summary,
   strengths, and requirements given).
3. AVOID these AI-tell words and phrases completely: spearheaded, orchestrated,
   leveraged, synergies, synergy, delve, tapestry, "in today's fast-paced",
   passionate, results-driven, proven track record, team player, think outside
   the box, go above and beyond, holistic, robust, cutting-edge, seamless,
   world-class, best-in-class, "I am writing to", "highly motivated".
4. Use concrete, varied verbs instead: led, built, grew, cut, ran, owned, fixed,
   started, scaled, drove, turned around, rebuilt, restructured, shipped.
5. Every experience bullet must have a number or concrete outcome where the
   resume supports it (headcount, %, $, SLA, CSAT, sites, countries).
6. Vary sentence structure. Do not start every bullet with the same verb.
7. Write in resume convention (implied first person, no "I"). Professional,
   direct, confident — like a senior leader describing their own work.

OUTPUT FORMAT (exactly these section markers, nothing else):
### NAME & HEADER
Srikant Kollu | [target title for this job] | Delhi NCR, India | [phone from resume] | [email from resume]

### PROFESSIONAL SUMMARY
3-4 lines. Tailored to this role. Specific to the candidate's real background.

### CORE COMPETENCIES
12 skills as a comma-separated list, pulled from the resume and matched to the JD.

### PROFESSIONAL EXPERIENCE
For each real role from the resume (most recent first):
**[Job Title] — [Company]** | [Location] | [Dates]
- bullet
- bullet
- bullet
(3-5 bullets per role, quantified where the resume supports it. Reorder/emphasize
achievements that match THIS job's requirements.)

### EDUCATION
[From resume, as-is.]

### CERTIFICATIONS
[From resume, as-is. If none, omit this section entirely.]

Do not add any commentary, preamble, or closing. Just the resume.
""")

def jd_context(j):
    bits = [f"TARGET ROLE: {j['title']} at {j['company']}",
            f"Function: {j.get('function','')}  |  Seniority: {j.get('seniority','')}",
            f"AI match score: {j['matchScore']} ({j['recommendation']})",
            f"Role family: {j.get('roleFamilyActual','')}",
            "JD SUMMARY: " + (j.get('summary','') or ''),
            "STRENGTHS (candidate→JD alignment): " + " | ".join(j.get('strengths',[])[:5]),
            "GAPS to address: " + " | ".join(j.get('gaps',[])[:3])]
    return "\n".join(bits)

def call_llm(system, user, label):
    out = TMP / f"{label}.txt"
    p = subprocess.run(["z-ai","chat","-p",user,"-s",system,"-o",str(out)],
                       capture_output=True, text=True, timeout=180)
    if not out.exists() or out.stat().st_size < 200:
        # retry once
        p = subprocess.run(["z-ai","chat","-p",user,"-s",system,"-o",str(out)],
                           capture_output=True, text=True, timeout=180)
    if not out.exists():
        return f"[LLM call failed for {label}: {p.stderr[:200]}]"
    return out.read_text().strip()

def make_resume(j):
    user = f"{jd_context(j)}\n\n=== CANDIDATE'S REAL RESUME (use only this) ===\n{RESUME}\n\n=== TASK ===\nWrite the complete tailored resume now, following the output format exactly."
    return call_llm(SYSTEM, user, f"resume_{j['rank']}_{j['company'][:15]}")

def make_interview_seed(j):
    sys2 = textwrap.dedent("""\
You are a senior executive coach preparing Srikant Kollu for a VP/Director-level
operations interview. You give human-sounding answers in Srikant's own voice —
grounded ONLY in his real resume. Answers must NOT sound AI-generated: no
"spearheaded/orchestrated/leveraged", no clichés, varied sentences, specific
numbers from his resume, confident and direct like a real leader talking.
Each answer: 90-150 words, first person ("I"), conversational but professional.
Output STRICT JSON only: [{"question":"...","answer":"..."}, ...] (3 items).
No prose outside the JSON array.
""")
    user = f"Target role: {j['title']} at {j['company']}.\nJD summary: {j.get('summary','')}\nStrengths: {' | '.join(j.get('strengths',[])[:4])}\n\n=== SRIKANT'S REAL RESUME ===\n{RESUME}\n\n=== TASK ===\nGenerate exactly 3 likely interview questions for this role (one on leadership/team, one on operations/SLA, one behavioral/STAR) AND a human-sounding answer for each in Srikant's voice. Output as JSON array."
    raw = call_llm(sys2, user, f"iseed_{j['rank']}")
    m = re.search(r"\[.*\]", raw, re.S)
    if not m: return []
    try:
        arr = json.loads(m.group(0))
        for x in arr: x["jobUrl"] = j["url"]; x["company"] = j["company"]
        return arr
    except Exception:
        return []

def main():
    resumes = []
    for j in TOP:
        print(f"[resume] #{j['rank']} {j['company']} — {j['title']}", flush=True)
        txt = make_resume(j)
        resumes.append({"url":j["url"],"company":j["company"],"title":j["title"],"rank":j["rank"],"resumeText":txt})
        print(f"   {len(txt)} chars", flush=True)
    (DATA/"tailored_resumes.json").write_text(json.dumps(resumes, indent=2, ensure_ascii=False))
    print(f"\ntailored_resumes.json: {len(resumes)} resumes")

    print(f"\n[interview seed] for #{TOP[0]['rank']} {TOP[0]['company']}", flush=True)
    seed = make_interview_seed(TOP[0])
    (DATA/"interview_seed.json").write_text(json.dumps(seed, indent=2, ensure_ascii=False))
    print(f"interview_seed.json: {len(seed)} Q&A pairs")
    print("\nDONE.")

if __name__=="__main__": main()
