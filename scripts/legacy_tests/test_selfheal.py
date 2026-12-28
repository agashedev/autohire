#!/usr/bin/env python3
"""Prove the cache self-heal: seed a stale 'Evaluation failed' entry under the
current (eval-v3) key, call evaluate(), and confirm it is purged + re-evaluated
rather than served verbatim."""
import sys, glob, time, json; sys.path.insert(0, "/home/z/my-project/scripts")
import py_compile
py_compile.compile("/home/z/my-project/scripts/evaluate_candidate.py", doraise=True)
print("compile OK")
import candidate_profile, evaluate_candidate
ROOT = "/home/z/my-project"

profile = candidate_profile.derive_profile(open(f"{ROOT}/data/resume_srikant.txt").read(), {})
rhash = profile["resumeHash"]
jd_file = glob.glob(f"{ROOT}/data/jd/*associate_director_business_transformation_at_firstsource*")[0]
jd_text = open(jd_file, encoding="utf-8", errors="replace").read()
jhash = evaluate_candidate._jd_hash(jd_text)
ck = evaluate_candidate._cache_key(rhash, jhash)
print(f"version={evaluate_candidate.EVALUATOR_VERSION}  cache key={ck.name}")

# seed a STALE failure entry (the exact OLD signature the user keeps seeing)
stale = {"eligible": False, "eligibilityReason": "x",
         "trajectoryVerdict": "mismatch", "trajectoryReason": "evaluation failed",
         "suitability": {"dimensions": {}, "weightedScore": 0},
         "confidence": "Low", "confidenceReason": "evaluator call failed",
         "requirements": [], "gates": [], "strengths": [], "gaps": ["evaluation failed"],
         "recommendation": "Low Fit / Skip", "summary": "Evaluation failed; treat as Skip.",
         "job": {"url": "", "company": "Firstsource", "title": "AD", "jdHash": "", "jdSourceQuality": "full"},
         "candidate": {"resumeHash": rhash}}
ck.write_text(json.dumps(stale))
print(f"seeded stale failure: exists={ck.exists()}  summary={(json.loads(ck.read_text())['summary'])!r}")

job = {"url": jd_file, "title": "Associate Director - Business Transformation @ Firstsource",
       "company": "Firstsource", "jdSourceQuality": "full"}
t = time.time()
res = evaluate_candidate.evaluate(profile, open(f"{ROOT}/data/resume_srikant.txt").read(), job, jd_text)
print(f"\nevaluate() returned in {time.time()-t:.0f}s  cached={res.get('cached')}")
print(f"  summary   : {(res.get('summary') or '')[:90]}")
print(f"  score     : {res['suitability']['weightedScore']}  rec={res['recommendation']}")
print(f"  trajReason: {(res.get('trajectoryReason') or '')[:90]}")

if "Evaluation failed" in (res.get("summary") or ""):
    print("\n  >>> FAIL: stale failure was served (self-heal did NOT work)")
else:
    print("\n  >>> PASS: stale failure purged + re-evaluated with real result")
