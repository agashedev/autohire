#!/usr/bin/env python3
"""
AutoHire v1 — Step 3: AI evaluator with strict role-family gate.

For each fetched JD:
  - Send JD text + the candidate's resume to z-ai chat.
  - The system prompt enforces:
      * ELIGIBILITY separate from FITMENT. A major function mismatch
        (HR-only, PR-only, Support Engineering-only, etc.) -> eligible=false
        and matchScore capped low. Do NOT hide a mismatch behind a high average.
      * Role-family gate: only BPO/Contact Center/CX/Customer Success
        (operations-side, not HR)/Sales Operations/Business Transformation/
        P&L operations count as eligible for this candidate.
      * Evidence-based: each strength must cite a resume fact + a JD requirement.
      * Confidence separate from fit; do not inflate to 90% on weak evidence.
  - Output: strict JSON the script parses back.

Writes data/evaluations.json (one entry per job, in input order).
"""
import json, subprocess, re, time, pathlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
JD_DIR = DATA / "jd"
OUT = DATA / "evaluations.json"
TMP = Path("/tmp/zai_eval.json")

RESUME = (DATA / "resume_srikant.txt").read_text(errors="replace")
# Truncate resume to keep prompt sized — keep head (summary + skills) + tail (recent roles)
if len(RESUME) > 7000:
    RESUME = RESUME[:5000] + "\n\n[...middle truncated...]\n\n" + RESUME[-2000:]

SYSTEM = """You are an expert technical recruiter evaluating whether a specific job posting is a genuine fit for ONE candidate.

CANDIDATE PROFILE (fixed):
- Srikant Kollu, "Director – Operations | BPO & Contact Center | 21+ years", Delhi NCR India.
- Core function: BPO / Contact Center / Customer Experience (operations side, NOT HR), BFSI operations, P&L management, workforce & capacity planning, business transformation, AI/GenAI automation in operations.
- Seniority: Director / VP / Head / C-level (15+ years leading large ops).
- Target: India (Delhi NCR, Mumbai, Bangalore, Hyderabad, Chennai, Pune) + remote-from-India.
- NOT a fit for: pure HR/Talent/People-ops, pure PR/Marketing/Communications, pure Software Engineering, pure Finance/Accounting, pure Sales (revenue-carrying), pure Supply Chain/Logistics, pure Healthcare-clinical, pure Market Access / Pharma-medical roles — even if the title is "Director".

EVALUATION RULES (non-negotiable):
1. ELIGIBILITY IS SEPARATE FROM FITMENT. First decide `eligible`:
   - eligible=true ONLY if the role's ACTUAL day-to-day function is in the candidate's role family (BPO/Contact Center/CX operations/Sales Operations/Business Transformation/P&L operations) AND the seniority is Director/VP/Head or higher.
   - If the role is specialist-but-operations-adjacent (HR Director, PR Director, Support Engineering Director, Market Access Director, Supply Chain Director, Finance Director, Clinical Director), set eligible=false. State the reason in eligibilityReason. Do NOT give these a high matchScore to "be nice".
2. ROLE-FAMILY GATE: a title containing "Director" is NOT sufficient. Read the JD's responsibilities. If they are mostly HR policy/talent, PR/communications, software engineering management, clinical/pharma-medical, market access, supply chain, or revenue-carrying sales, the role is NOT eligible.
3. EVIDENCE-BASED STRENGTHS: every entry in `strengths` must explicitly cite (a) a fact from the resume AND (b) a requirement from the JD. No generic praise.
4. CONFIDENCE IS SEPARATE FROM FIT: if the JD is thin, vague, or you have limited evidence, set confidence "Low" — do NOT inflate matchScore to compensate. matchScore must reflect actual evidence quality.
5. SCORING DISCIPLINE: never assign a score of 90-100 unless the role is an exceptional, near-exact match with strong evidence across all five dimensions. Most eligible roles should land 55-78. A "perfect" 85+ is rare and must be justified.
6. RECOMMENDATION mapping:
   - "Strong match" — eligible AND matchScore >= 80
   - "Apply" — eligible AND matchScore 65-79
   - "Consider" — eligible AND matchScore 50-64
   - "Skip" — eligible=false OR matchScore < 50

OUTPUT: respond with ONE JSON object and NOTHING else (no markdown fences, no prose). Schema:
{
  "roleFamilyActual": "<what this role actually is, 5-10 words>",
  "eligible": <true|false>,
  "eligibilityReason": "<one sentence>",
  "scores": {
    "roleFit": <0-100 int>,
    "seniorityFit": <0-100 int>,
    "responsibilityFit": <0-100 int>,
    "industryFit": <0-100 int>,
    "experienceFit": <0-100 int>
  },
  "matchScore": <0-100 int, weighted: roleFit .35, responsibilityFit .25, seniorityFit .15, experienceFit .15, industryFit .10; if eligible=false cap at 25>,
  "confidence": "<Low|Medium|High>",
  "confidenceReason": "<one sentence>",
  "strengths": ["<resume fact + JD requirement>", "..."],
  "gaps": ["<specific gap>", "..."],
  "recommendation": "<Strong match|Apply|Consider|Skip>",
  "summary": "<2-3 sentence plain-English summary for the candidate>"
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

Evaluate this job for the candidate. Remember: eligibility first, then fitment. Respond with the JSON object only."""

def call_llm(user_prompt: str) -> str:
    TMP.unlink(missing_ok=True)
    proc = subprocess.run(
        ["z-ai", "chat", "-p", user_prompt, "-s", SYSTEM, "-o", str(TMP)],
        capture_output=True, text=True, timeout=120,
    )
    if not TMP.exists():
        raise RuntimeError(f"no output file. stderr={proc.stderr[:300]}")
    data = json.loads(TMP.read_text())
    return data["choices"][0]["message"]["content"]

def parse_json_obj(text: str) -> dict:
    # strip markdown fences if present
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\n?", "", t)
        t = re.sub(r"\n?```$", "", t)
    # find first { ... last }
    s = t.find("{"); e = t.rfind("}")
    if s < 0 or e < 0:
        raise ValueError("no JSON object found")
    return json.loads(t[s:e+1])

def main():
    fetched = json.loads((DATA / "fetched_jobs.json").read_text())
    # carry forward previously evaluated results (by url)
    prev = {}
    if OUT.exists():
        for x in json.loads(OUT.read_text()):
            prev[x.get("url")] = x
    results = list(prev.values())
    # only evaluate jobs with enough JD text AND not already evaluated
    todo = [j for j in fetched if j["jd_chars"] >= 400 and j["url"] not in prev]
    print(f"already evaluated: {len(prev)}; to evaluate: {len(todo)}")
    jobs = todo
    for i, j in enumerate(jobs, 1):
        jd_text = (JD_DIR / j["jd_file"]).read_text(errors="replace")
        # trim JD to keep prompt reasonable
        if len(jd_text) > 6500:
            jd_text = jd_text[:6500]
        user = USER_TMPL.format(
            resume=RESUME[:7000],
            url=j["url"],
            company=j.get("company_hint", "") or "(unknown)",
            title=j.get("title_hint", "") or "(unknown)",
            jd=jd_text,
        )
        print(f"[{i}/{len(jobs)}] {j['company_hint']} — {j['title_hint'][:50]}", flush=True)
        for attempt in range(1, 4):
            try:
                raw = call_llm(user)
                obj = parse_json_obj(raw)
                break
            except Exception as e:
                print(f"   attempt {attempt} fail: {type(e).__name__}: {str(e)[:120]}", flush=True)
                if attempt == 3:
                    obj = {
                        "roleFamilyActual": "eval-error",
                        "eligible": False,
                        "eligibilityReason": f"evaluator failed: {type(e).__name__}",
                        "scores": {k: 0 for k in ["roleFit","seniorityFit","responsibilityFit","industryFit","experienceFit"]},
                        "matchScore": 0, "confidence": "Low",
                        "confidenceReason": "evaluator call failed",
                        "strengths": [], "gaps": [],
                        "recommendation": "Skip",
                        "summary": "Evaluation failed; treat as Skip.",
                        "_raw": raw[:500] if 'raw' in dir() else "",
                    }
                time.sleep(1.5 * attempt)
        obj["url"] = j["url"]
        obj["final_url"] = j.get("final_url", j["url"])
        obj["host"] = j["host"]
        obj["company"] = j.get("company_hint", "") or ""
        obj["title"] = j.get("title_hint", "") or ""
        obj["snippet"] = j.get("snippet", "")
        obj["jd_chars"] = j["jd_chars"]
        results.append(obj)
        ms = obj.get("matchScore", "?")
        elig = obj.get("eligible")
        rec = obj.get("recommendation")
        print(f"   eligible={elig} matchScore={ms} rec={rec} conf={obj.get('confidence')}", flush=True)
        time.sleep(0.5)
    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\nDONE. evaluated={len(results)} -> {OUT}")
    elig = [r for r in results if r.get("eligible")]
    apply_like = [r for r in elig if r.get("matchScore", 0) >= 50]
    print(f"  eligible: {len(elig)} / {len(results)}")
    print(f"  Apply-or-better (>=50): {len(apply_like)}")

if __name__ == "__main__":
    main()
