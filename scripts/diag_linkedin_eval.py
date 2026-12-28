#!/usr/bin/env python3
"""Decisive test: evaluate Srikant against the EXACT LinkedIn Firstsource JD
the user sees failing, with the new diagnostic code, cache-busted. Prints the
full result so we can see whether it succeeds or fails-with-real-reason."""
import sys, glob, time, json; sys.path.insert(0, "/home/z/my-project/scripts")
import candidate_profile, evaluate_candidate
ROOT = "/home/z/my-project"

# 1. Srikant profile (cached -> fast)
profile = candidate_profile.derive_profile(open(f"{ROOT}/data/resume_srikant.txt").read(), {})
rhash = profile["resumeHash"]
print(f"profile: {rhash}  name={profile['facts']['name']!r}")

# 2. the EXACT JD the user sees failing
jd_file = glob.glob(f"{ROOT}/data/jd/*associate_director_business_transformation_at_firstsource*")[0]
jd_text = open(jd_file, encoding="utf-8", errors="replace").read()
print(f"JD: {jd_file.split('/')[-1][:60]}...  {len(jd_text)} chars")

# 3. BUST THE CACHE for this (rhash, jhash) so we re-run with the new code
jhash = evaluate_candidate._jd_hash(jd_text)
ck = evaluate_candidate._cache_key(rhash, jhash)
if ck.exists():
    print(f"deleting stale cache: {ck.name}")
    ck.unlink()
print(f"cache key: {ck.name}  exists_now={ck.exists()}")

# 4. evaluate with the NEW code
job = {"url": jd_file, "title": "Associate Director - Business Transformation @ Firstsource",
       "company": "Firstsource", "jdSourceQuality": "full"}
t = time.time()
res = evaluate_candidate.evaluate(profile, open(f"{ROOT}/data/resume_srikant.txt").read(), job, jd_text)
dt = time.time() - t
print(f"\n=== RESULT ({dt:.0f}s, cached={res.get('cached')}) ===")
print(f"  SCORE          : {res['suitability']['weightedScore']}")
print(f"  recommendation : {res['recommendation']}")
print(f"  eligible       : {res['eligible']}  ({res.get('eligibilityReason','')[:80]})")
print(f"  trajectoryVerd : {res['trajectoryVerdict']}")
print(f"  trajectoryReasn: {(res.get('trajectoryReason') or '')[:160]}")
print(f"  summary        : {(res.get('summary') or '')[:160]}")
print(f"  confidence     : {res['confidence']}  ({res.get('confidenceReason','')[:80]})")
print(f"  strengths({len(res.get('strengths',[]))}) gaps({len(res.get('gaps',[]))})")

# 5. Is this the OLD hardcoded text or the NEW diagnostic?
old_sig = "Evaluation failed; treat as Skip."
new_sig = "Evaluation failed:"
if old_sig in (res.get('summary') or ''):
    print("\n  >>> STILL OLD TEXT (semicolon) — new code NOT running, or stale cache served")
elif new_sig in (res.get('summary') or ''):
    print(f"\n  >>> NEW DIAGNOSTIC SURFACED: {res['summary']}")
else:
    print("\n  >>> EVAL SUCCEEDED (no failure signature)")
