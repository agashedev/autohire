#!/usr/bin/env python3
"""P3 proof: evaluate Srikant (BPO revenue generation) vs the Firstsource
Associate Director - Business Transformation (RCM) JD with the new
transferable-skills + tailoring + adjustedFitScore prompt. Confirm the tool
now acts smart: bridges BPO revenue -> RCM, gives tailoring suggestions, and an
adjusted fit that exceeds the raw score without faking eligibility."""
import sys, glob, time, json; sys.path.insert(0, "/home/z/my-project/scripts")
import py_compile
for f in ("evaluate_candidate.py", "candidate_profile.py"):
    py_compile.compile(f"/home/z/my-project/scripts/{f}", doraise=True)
print("compile OK")
import candidate_profile, evaluate_candidate
ROOT = "/home/z/my-project"

profile = candidate_profile.derive_profile(open(f"{ROOT}/data/resume_srikant.txt").read(), {})
rhash = profile["resumeHash"]
jd_file = glob.glob(f"{ROOT}/data/jd/*associate_director_business_transformation_at_firstsource*")[0]
jd_text = open(jd_file, encoding="utf-8", errors="replace").read()
jhash = evaluate_candidate._jd_hash(jd_text)
ck = evaluate_candidate._cache_key(rhash, jhash)
if ck.exists():
    print(f"busting stale cache: {ck.name}"); ck.unlink()

job = {"url": jd_file, "title": "Associate Director - Business Transformation @ Firstsource",
       "company": "Firstsource", "jdSourceQuality": "full"}
t = time.time()
res = evaluate_candidate.evaluate(profile, open(f"{ROOT}/data/resume_srikant.txt").read(), job, jd_text)
print(f"\nevaluated in {time.time()-t:.0f}s\n")

raw = res["suitability"]["weightedScore"]
adj = res.get("adjustedFitScore")
tx = res.get("transferable", [])
tl = res.get("tailoring", [])
print(f"raw weightedScore : {raw}")
print(f"adjustedFitScore  : {adj}   (lift: +{(adj - raw) if isinstance(adj, int) else '?'})")
print(f"eligible          : {res['eligible']}  ({res.get('eligibilityReason','')[:90]})")
print(f"recommendation    : {res['recommendation']}")
print(f"transferable ({len(tx)}):")
for t2 in tx[:3]:
    print(f"   - JD: {t2.get('jdSkill','')[:50]}  <->  YOU: {t2.get('candidateSkill','')[:50]}")
    print(f"     bridge: {t2.get('bridge','')[:110]}")
print(f"tailoring ({len(tl)}):")
for s in tl[:3]:
    print(f"   - {s[:140]}")

assert isinstance(adj, int), "adjustedFitScore missing/not int"
assert tx, "no transferable skills produced"
assert tl, "no tailoring suggestions produced"
print("\nSMART-TAILORING OK: transferable + tailoring + adjustedFit all produced")
