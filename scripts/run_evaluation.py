#!/usr/bin/env python3
"""Phase 1 — CLI driver + regression harness.

Runs the candidate-specific pipeline directly against the engine modules (no
HTTP), so it doubles as the regression harness for the 3-resume × 10-JD test.

Usage:
  python3 scripts/run_evaluation.py <resume_path> [count] [label]
  python3 scripts/run_evaluation.py data/resume_shruti.txt 2 shruti_tiny   # quick test
  python3 scripts/run_evaluation.py data/resume_shruti.txt 10 shruti       # full 10-JD
  python3 scripts/run_evaluation.py data/resume_srikant.txt 10 srikant     # regression
  python3 scripts/run_evaluation.py data/resume_sakshi.txt 10 sakshi       # regression

Saves download/<label>_evaluation.json + prints a ranked summary.
"""
import sys, json, time, pathlib
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import candidate_profile, evaluate_candidate, candidate_profile_manager

def load_jds(count):
    jd_dir = ROOT / "data" / "jd"
    paths = sorted(jd_dir.glob("*.txt"))[:count]
    return [{"url": p.stem, "title": p.stem[:60], "company": "", "jdText": p.read_text(errors="replace"), "jdSourceQuality": "full"} for p in paths]

def main():
    resume_path = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "resume_shruti.txt")
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    label = sys.argv[3] if len(sys.argv) > 3 else Path(resume_path).stem
    resume_text = Path(resume_path).read_text(errors="replace")
    print(f"[1/3] deriving profile for {label} ({resume_path})…", flush=True)
    profile = candidate_profile.derive_profile(resume_text)
    cid = candidate_profile_manager.register(profile["facts"].get("name", "anon"), profile["resumeHash"])
    print(f"      name={profile['facts'].get('name')!r}  hash={profile['resumeHash']}")
    print(f"      roleFamilies={[(r['name'],r.get('confidence')) for r in profile['inferences'].get('roleFamilies',[])][:4]}")
    print(f"      searchTitleSynonyms={profile['inferences'].get('searchTitleSynonyms',[])[:6]}")
    jobs = load_jds(count)
    print(f"[2/3] evaluating {len(jobs)} JDs…", flush=True)
    results = []
    for i, j in enumerate(jobs, 1):
        t0 = time.time()
        try:
            res = evaluate_candidate.evaluate(profile, resume_text, j, j["jdText"])
            candidate_profile_manager.record_eval(cid, profile["resumeHash"], res["job"].get("jdHash",""))
        except Exception as e:
            res = {"eligible": False, "eligibilityReason": f"error: {e}", "suitability": {"weightedScore": 0},
                   "recommendation": "Low Fit / Skip", "summary": str(e), "job": {"url": j["url"], "title": j["title"]},
                   "gates": [], "gaps": [str(e)], "strengths": [], "confidence": "Low"}
        results.append(res)
        ws = res.get("suitability", {}).get("weightedScore", 0)
        print(f"  [{i}/{len(jobs)}] {int(time.time()-t0)}s  elig={res.get('eligible')}  score={ws}  rec={res.get('recommendation')}  conf={res.get('confidence')}  {j['title'][:48]}", flush=True)
    results.sort(key=lambda r: (not r.get("eligible", False), -(r.get("suitability", {}).get("weightedScore", 0))))
    out = {"candidate": profile["facts"].get("name"), "resume": resume_path, "label": label,
           "resumeHash": profile["resumeHash"], "candidateId": cid, "profile": profile,
           "results": results, "ranAt": time.strftime("%Y-%m-%dT%H:%M:%S")}
    outpath = ROOT / "download" / f"{label}_evaluation.json"
    outpath.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"[3/3] saved {outpath}")
    elig = [r for r in results if r.get("eligible")]
    print(f"  eligible: {len(elig)}/{len(results)}")
    for r in results[:5]:
        ws = r.get("suitability", {}).get("weightedScore", 0)
        print(f"   [{ws:>3}] {'elig' if r.get('eligible') else 'inel'} {str(r.get('recommendation')):>16}  {r.get('job',{}).get('title','')[:50]}")
    # leak check: ensure no other candidate's name appears in this candidate's strengths/summary
    leaks = []
    for other in ["Srikant", "Sakshi", "Shruti"]:
        if other.lower() in profile["facts"].get("name","").lower(): continue
        for r in results:
            blob = " ".join(str(r.get(k,"")) for k in ["summary","eligibilityReason"]) + " ".join(s.get("resumeFact","") for s in r.get("strengths",[]))
            if other.lower() in blob.lower(): leaks.append((other, r.get("job",{}).get("url","")))
    print(f"  cross-candidate leak check: {'PASS' if not leaks else 'LEAKS: '+str(leaks)}")

if __name__ == "__main__":
    main()
