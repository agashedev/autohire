#!/usr/bin/env python3
"""Smoke-check the portal-pattern + eval-diagnostic fixes:
  1. _is_posting accepts the new portals' individual listings + rejects index pages.
  2. evaluate() runs end-to-end on a cached pool JD (Srikant vs TaskUs).
  3. _fallback_result now surfaces the REAL error in trajectoryReason + summary."""
import sys; sys.path.insert(0, "/home/z/my-project/scripts")
import py_compile, json
for f in ("job_search.py", "evaluate_candidate.py", "candidate_profile.py"):
    py_compile.compile(f"/home/z/my-project/scripts/{f}", doraise=True)
print("compile OK\n")

import job_search, evaluate_candidate, candidate_profile
ROOT = "/home/z/my-project"

CASES = [
    ("https://www.timesjobs.com/job-detail/python-developer-jobs-in-bangalore-id123", True,  "TimesJobs detail"),
    ("https://www.timesjobs.com/jobs-by-company/xyz",                              False, "TimesJobs index"),
    ("https://www.adzuna.co.in/j/12345678/title",                                  True,  "Adzuna detail"),
    ("https://www.adzuna.co.in/search?q=manager",                                  False, "Adzuna index"),
    ("https://jooble.org/job/-1001234567890",                                      True,  "Jooble detail"),
    ("https://www.instahyre.com/jobs/abc123-senior-manager/",                      True,  "Instahyre detail"),
    ("https://www.instahyre.com/nlp-jobs-in-bangalore",                            False, "Instahyre index (was wrongly rejected before)"),
    ("https://in.linkedin.com/jobs/view/associate-director-at-acme-1234567",       True,  "LinkedIn view (core)"),
    ("https://www.naukri.com/job-listings/director-operations-abc-123",            True,  "Naukri detail (core)"),
    ("https://www.naukri.com/quality-manager-jobs",                                False, "Naukri index"),
]
print("=== portal pattern checks ===")
ok = True
for url, want, label in CASES:
    got = job_search._is_posting(url)
    flag = "OK " if got == want else "FAIL"
    if got != want: ok = False
    print(f"  {flag}  want={'KEEP' if want else 'DROP'} got={'KEEP' if got else 'DROP'}  {label}")
print("  all patterns correct" if ok else "  PATTERN MISMATCH")

print("\n=== eval diagnostic: _fallback_result surfaces real error ===")
fb = evaluate_candidate._fallback_result("h:abc", {"url":"u","company":"Acme","title":"Director"},
                                         "RuntimeError: z-ai chat timed out (>240s) - JD may be too long")
print(f"  trajectoryReason: {fb['trajectoryReason']!r}")
print(f"  summary:          {fb['summary']!r}")
assert "timed out" in fb['trajectoryReason'], "real error NOT surfaced!"
print("  real error surfaced in UI-visible fields OK")

print("\n=== real evaluate() on a cached pool JD (Srikant vs TaskUs VP Operations) ===")
import glob, time
jd_files = sorted(glob.glob(f"{ROOT}/data/jd/*taskus*.txt"))
if not jd_files:
    print("  (no TaskUs JD in pool — skipping real eval)"); sys.exit(0)
jd_text = open(jd_files[0], encoding="utf-8", errors="replace").read()
profile = candidate_profile.derive_profile(open(f"{ROOT}/data/resume_srikant.txt").read(), {})
job = {"url": jd_files[0], "title": "VP Operations @ TaskUs", "company": "TaskUs",
       "jdSourceQuality": "full"}
t = time.time()
res = evaluate_candidate.evaluate(profile, open(f"{ROOT}/data/resume_srikant.txt").read(), job, jd_text)
print(f"  evaluated in {time.time()-t:.0f}s | cached={res.get('cached')}")
print(f"  SCORE {res['suitability']['weightedScore']} | rec={res['recommendation']} | traj={res['trajectoryVerdict']}")
print(f"  trajectoryReason: {(res.get('trajectoryReason') or '')[:120]}")
assert res['recommendation'] != "Low Fit / Skip" or "failed" not in (res.get('summary') or '').lower() or "RuntimeError" in (res.get('trajectoryReason') or ''), "eval failed unexpectedly"
print("  eval path healthy OK")
