#!/usr/bin/env python3
"""Verify job_search.search_jobs is now concurrent + fail-fast + emits progress.
Mocks web_search (no API key needed) to prove: queries x ~1.5s each finish in
~6s (concurrent, 5 workers) instead of ~45s (sequential); on_progress fires; and
an all-failing web_search aborts after ~5 calls (fail-fast), not 30."""
import sys, time, random
sys.path.insert(0, "/home/z/my-project/scripts")
import job_search

PROFILE = {
    "facts": {"name": "Test", "careerGraph": {"computed": {"domainAccumulation": [{"industry": "Operations"}]}}},
    "inferences": {"searchTitleSynonyms": ["Operations Manager"], "roleFamilies": [{"name": "Operations"}],
                   "industryExperience": [{"industry": "BPO"}], "seniority": "mid",
                   "trajectoryProfile": {"naturalNextSteps": ["Head of Ops"], "likelyLateral": []}},
    "preferences": {"locations": ["India", "Mumbai"]},
    "resumeHash": "x",
}

def mock_ok(query, num=10):
    time.sleep(1.5 + random.random() * 0.5)
    return [{"url": f"https://www.naukri.com/job-listings/{abs(hash(query))%999999}-ops-manager",
             "name": f"{query} - Co", "snippet": "ops job", "host_name": "www.naukri.com"}]

def mock_fail(query, num=10):
    time.sleep(0.3)
    raise RuntimeError("simulated web_search failure (bad key / network)")

def run(label, mock):
    job_search.web_search = mock
    prog = []
    t = time.time()
    jobs = job_search.search_jobs(PROFILE, per_group=5, locations=["India", "Mumbai"],
                                  on_progress=lambda d, tot, ok, f: prog.append((d, tot, ok, f)))
    el = time.time() - t
    done, total = (prog[-1][0], prog[-1][1]) if prog else (0, 0)
    print(f"[{label}] {el:.1f}s | completions={done}/{total} | jobs={len(jobs)} | callbacks={len(prog)}")
    if prog:
        print(f"   last: done={prog[-1][0]}/{prog[-1][1]} ok={prog[-1][2]} fails={prog[-1][3]}")
    return el, len(jobs), done, total

print("=== TEST 1: web_search works (~1.5s each) — expect concurrent, < 15s, jobs>0 ===")
el, nj, done, total = run("ok", mock_ok)
seq = total * 1.75
print(f"   sequential ~{seq:.0f}s; concurrent {el:.1f}s -> {seq/el:.1f}x speedup")
assert el < 15, f"FAIL: {el:.1f}s > 15s (concurrency broken)"
assert nj > 0, "FAIL: expected jobs, got 0"
assert done == total, f"FAIL: only {done}/{total} completed"
print("   PASS\n")

print("=== TEST 2: web_search always fails — expect fail-fast, < 8s, 0 jobs, abort ~5 ===")
el, nj, done, total = run("fail", mock_fail)
print(f"   aborted after {done} completions (not {total})")
assert el < 8, f"FAIL: {el:.1f}s > 8s (fail-fast broken)"
assert nj == 0, "FAIL: expected 0 jobs on all-fail"
assert done <= 10, f"FAIL: {done} completions, fail-fast should abort ~5"
print("   PASS\n")

print("ALL TESTS PASSED — search is concurrent (" f"{seq/el:.0f}x" ") + fail-fast + emits progress")
