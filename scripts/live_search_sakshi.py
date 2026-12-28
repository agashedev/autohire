#!/usr/bin/env python3
"""Live-search PROOF for Sakshi: derive her career-graph profile, run a REAL
web search across job portals (LinkedIn/Naukri/Indeed/Glassdoor/Lever/Greenhouse/
Ashby/SmartRecruiters/Workday/etc. via z-ai web_search), fetch the top JDs, and
evaluate each. Prints yield-by-portal + per-job score/trajectory/recommendation.
Saves download/live_search_sakshi.json + .log."""
import sys, json, time, collections
sys.path.insert(0, "/home/z/my-project/scripts")
ROOT = "/home/z/my-project"
import candidate_profile, job_search, jd_fetch, evaluate_candidate

RESUME = open(f"{ROOT}/data/resume_sakshi.txt", encoding="utf-8").read()
log = []
def say(m):
    print(m, flush=True); log.append(m)

say("=== STEP 1: derive Sakshi's career-graph profile ===")
t0 = time.time()
profile = candidate_profile.derive_profile(RESUME, {})
say(f"profile derived in {time.time()-t0:.0f}s")
say(f"  name: {profile.get('facts',{}).get('name')}")
inf = profile.get("inferences", {}) or {}
say(f"  role families: {[r.get('name') for r in inf.get('roleFamilies',[])][:4]}")
tp = inf.get('trajectoryProfile',{}) or {}
say(f"  natural next steps: {tp.get('naturalNextSteps',[])[:6]}")
say(f"  likely lateral:     {tp.get('likelyLateral',[])[:6]}")
say(f"  domains: {[i.get('industry') for i in inf.get('industryExperience',[])][:6]}")

say("\n=== STEP 2: LIVE web search across job portals ===")
t0 = time.time()
jobs = job_search.search_jobs(profile)
say(f"search returned {len(jobs)} postings in {time.time()-t0:.0f}s")
hosts = collections.Counter(j.get("host","") for j in jobs)
say("yield by portal/host:")
for h, c in hosts.most_common():
    say(f"  {c:>2}  {h}")
say("by query group:")
for g, c in collections.Counter(j.get("group","") for j in jobs).most_common():
    say(f"  {c:>2}  {g}")

say("\n=== STEP 3: fetch + evaluate top jobs (full-JD sources first) ===")
top = jobs[:6]
results = []
for i, j in enumerate(top, 1):
    say(f"\n[{i}] {j.get('title','')[:55]} | {j.get('company','')[:25]} | {j.get('host','')}")
    t0 = time.time()
    try:
        jd_text, q = jd_fetch.fetch_jd_for_job(j)
    except Exception as e:
        say(f"  fetch failed: {e}"); continue
    j["jdText"] = jd_text; j["jdSourceQuality"] = q
    say(f"  JD fetched ({q}, {len(jd_text)} chars) in {time.time()-t0:.0f}s")
    t0 = time.time()
    res = evaluate_candidate.evaluate(profile, RESUME, j, jd_text)
    say(f"  evaluated in {time.time()-t0:.0f}s")
    s = res.get("suitability",{})
    say(f"  >> SCORE {s.get('weightedScore')} | rec={res.get('recommendation')} | conf={res.get('confidence')} | eligible={res.get('eligible')}")
    say(f"  trajectory: {res.get('trajectoryVerdict')} — {(res.get('trajectoryReason') or '')[:130]}")
    dims = s.get("dimensions",{})
    say(f"  dims: " + ", ".join(f"{k}={v.get('score')}" for k,v in dims.items()))
    for st in res.get("strengths",[])[:3]:
        say(f"    + {st.get('resumeFact','')} -> {st.get('jdRequirement','')}")
    res["_job"] = {"title": j.get("title"), "company": j.get("company"), "host": j.get("host"),
                   "url": j.get("url"), "group": j.get("group"), "sourceQuality": q}
    results.append(res)

say("\n=== SUMMARY ===")
eligible = [r for r in results if r.get("eligible")]
apply = [r for r in results if r.get("recommendation") in ("Strong Match","Apply","Consider")]
say(f"evaluated {len(results)} jobs | eligible={len(eligible)} | apply-or-consider={len(apply)}")
say(f"portals touched: {', '.join(h for h,_ in hosts.most_common()) or '(none)'}")

out = {"profile_name": profile.get("facts",{}).get("name"),
       "function_family": profile.get("graph",{}).get("functionFamily",""),
       "natural_next_steps": tp.get("naturalNextSteps",[]),
       "jobs_found": len(jobs), "portals": dict(hosts.most_common()),
       "evaluated": len(results), "eligible": len(eligible),
       "apply_or_consider": len(apply), "results": results}
open(f"{ROOT}/download/live_search_sakshi.json","w").write(json.dumps(out, ensure_ascii=False, indent=2))
open(f"{ROOT}/download/live_search_sakshi.log","w").write("\n".join(log))
say("\nsaved: download/live_search_sakshi.json + live_search_sakshi.log")
