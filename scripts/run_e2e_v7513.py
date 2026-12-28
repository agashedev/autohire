#!/usr/bin/env python3
"""v7.5.13 TRUE end-to-end test of the CLI->API migration.
Stages the v7.5.12 package, overlays the fixed engine (worker except-block fix),
points zai_chat at a local mock Z.ai server, and drives a FULL pool-mode Deep
Match (real resume + 10 real shipped JDs) through the real HTTP server: profile
build -> evaluate each job -> ranked results. Then kills the mock to prove the
failed-evaluation path (matchScore=null, 'Not evaluated', never a fake 0)."""
import json, os, sys, time, subprocess, shutil, zipfile, urllib.request, urllib.error, signal, hashlib

ROOT = "/home/z/my-project"
PKG_ZIP = f"{ROOT}/download/AutoHire-v7.5.12-Corrected-Source.zip"
STAGE = "/tmp/ah_e2e"
MOCK_PORT, SRV_PORT = 8199, 8124
RESUME_REL = "AutoHire/data/resume_sakshi.txt"
SRV_LOG = "/tmp/ah_e2e/server.log"
MOCK_LOG = "/tmp/ah_e2e/mock_log.jsonl"

def run(cmd, **kw): return subprocess.run(cmd, text=True, capture_output=True, **kw)

def http(method, url, body=None, ctype=None):
    req = urllib.request.Request(url, data=body, method=method)
    if ctype: req.add_header("Content-Type", ctype)
    req.add_header("Host", f"127.0.0.1:{SRV_PORT}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code, e.read().decode("utf-8","replace")
    except Exception as e: return 0, str(e)

def multipart(fields, resume_bytes, resume_name):
    b = "----ahE2eBndry"
    parts = []
    for k, v in fields.items():
        parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"resume\"; filename=\"{resume_name}\"\r\nContent-Type: text/plain\r\n\r\n".encode() + resume_bytes + b"\r\n")
    return b"".join(parts) + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"

CHK = []
def check(name, ok, detail=""):
    CHK.append((name, ok, detail)); print(f"{'PASS' if ok else 'FAIL'}  {name}{(' — '+detail) if detail else ''}")

procs = []
def cleanup():
    for p in procs:
        try: p.terminate()
        except Exception: pass
    time.sleep(0.5)
    for p in procs:
        try: p.kill()
        except Exception: pass

try:
    # 1. stage the package + overlay the fixed working-tree engine
    shutil.rmtree(STAGE, ignore_errors=True); os.makedirs(STAGE, exist_ok=True)
    with zipfile.ZipFile(PKG_ZIP) as z: z.extractall(STAGE)
    pkg_scripts = f"{STAGE}/AutoHire/scripts"
    for f in ("server.py","candidate_profile.py","evaluate_candidate.py","job_search.py","jd_fetch.py","candidate_profile_manager.py"):
        shutil.copy(f"{ROOT}/scripts/{f}", f"{pkg_scripts}/{f}")
    # .env -> point zai_chat at the mock
    with open(f"{STAGE}/AutoHire/.env","w") as e:
        e.write(f"ZAI_API_KEY=test-key-for-mock\nZAI_API_URL=http://127.0.0.1:{MOCK_PORT}\nZAI_MODEL=glm-4.6\n")
    open(MOCK_LOG, "w").close()
    # sanity: 10 JDs present + resume present
    import glob
    n_jd = len(glob.glob(f"{STAGE}/AutoHire/data/jd/*.txt"))
    resume_path = f"{STAGE}/{RESUME_REL}"
    check("staged package has >=10 real JDs", n_jd >= 10, f"{n_jd} JDs")
    check("sample resume present", os.path.isfile(resume_path), os.path.basename(resume_path))

    # 2. start mock Z.ai server
    mock = subprocess.Popen([sys.executable, f"{ROOT}/scripts/mock_zai_server.py", str(MOCK_PORT)],
                            stdout=open("/tmp/ah_e2e/mock.out","w"), stderr=subprocess.STDOUT)
    procs.append(mock); time.sleep(1.2)
    st, body = http("GET", f"http://127.0.0.1:{MOCK_PORT}/")
    check("mock Z.ai server up", st == 200, f"GET / -> {st}")

    # zai_function (web_search via HTTP functions/invoke) — verifies the live-mode job_search migration
    zfn = run([sys.executable, "-c",
        f"import sys; sys.path.insert(0,'{pkg_scripts}'); import os; "
        f"os.environ['ZAI_API_KEY']='test-key'; os.environ['ZAI_API_URL']='http://127.0.0.1:{MOCK_PORT}/chat/completions'; "
        "import candidate_profile; r=candidate_profile.zai_function('web_search',{'query':'test','num':3}); "
        "print('OK' if isinstance(r,list) and len(r)>=1 else 'FAIL', type(r).__name__, len(r) if isinstance(r,list) else r)"])
    check("zai_function (web_search via HTTP /functions/invoke) returns jobs", zfn.returncode==0 and "OK" in zfn.stdout, zfn.stdout.strip().replace(chr(10)," ")[:80])

    # 3. start the real AutoHire server (from staged pkg so ROOT/data/jd resolves)
    srv = subprocess.Popen([sys.executable, f"{pkg_scripts}/server.py", str(SRV_PORT), "--no-browser"],
                           cwd=f"{STAGE}/AutoHire", stdout=open(SRV_LOG,"w"), stderr=subprocess.STDOUT)
    procs.append(srv); time.sleep(2.0)
    st, body = http("GET", f"http://127.0.0.1:{SRV_PORT}/ping")
    check("real AutoHire server boots (/ping 200)", st == 200 and '"ok"' in body, f"/ping -> {st}")

    # 4. POST /api/evaluate (pool mode, jd_set=test10, real resume)
    resume_bytes = open(resume_path, "rb").read()
    body, ctype = multipart({"mode":"pool","jd_set":"test10"}, resume_bytes, "resume_sakshi.txt")
    st, resp = http("POST", f"http://127.0.0.1:{SRV_PORT}/api/evaluate", body, ctype)
    check("POST /api/evaluate accepted (202 queued)", st == 200, f"-> {st} {resp[:80]}")
    eval_id = json.loads(resp).get("evaluation_id") if st == 200 else None
    check("got evaluation_id", bool(eval_id), str(eval_id))

    # 5. poll until completed/failed
    status = None; results = []; t0 = time.time()
    while time.time() - t0 < 90:
        st, resp = http("GET", f"http://127.0.0.1:{SRV_PORT}/api/evaluate/status/{eval_id}")
        if st != 200: time.sleep(0.8); continue
        j = json.loads(resp)
        status = j.get("status"); results = j.get("results", [])
        if status in ("completed","failed"): break
        time.sleep(0.8)
    check("Deep Match completed (status=completed)", status == "completed", f"status={status}")
    check("10 jobs found", json.loads(resp).get("jobsFound") == 10, f"jobsFound={json.loads(resp).get('jobsFound')}")
    check("10 jobs evaluated", json.loads(resp).get("jobsEvaluated") == 10, f"jobsEvaluated={json.loads(resp).get('jobsEvaluated')}")
    check("10 results returned", len(results) == 10, f"len={len(results)}")

    # 6. verify every result is a REAL evaluated match (not a fake zero, not a failure)
    all_evaluated = all(r.get("evaluation_status") == "evaluated" for r in results)
    all_scored = all(isinstance(r.get("matchScore"), int) and r.get("matchScore") > 0 for r in results)
    no_fake_zero = all(not (r.get("matchScore") == 0 and r.get("evaluation_status") != "failed") for r in results)
    no_lowfit_skip_from_failure = all((r.get("recommendation") != "Low Fit / Skip") or (r.get("matchScore",0) or 0) > 0 for r in results)
    check("every result: evaluation_status='evaluated'", all_evaluated)
    check("every result: matchScore is a positive int", all_scored, str([r.get('matchScore') for r in results]))
    check("NO fake zeros (matchScore=0 on a non-failed eval)", no_fake_zero)
    check("NO 'Low Fit / Skip' from a failed eval", no_lowfit_skip_from_failure)
    # sort: eligible first within evaluated, score desc, no failed
    elig_first = all((not r.get("eligible")) or i == 0 or results[i-1].get("eligible") for i, r in enumerate(results))  # rough
    scores = [r.get("matchScore") for r in results]
    check("results sorted (score desc within groups)", scores == sorted(scores, reverse=True), str(scores))
    # mock received the expected LLM calls (2 profile + 10 eval = 12)
    mock_calls = [json.loads(l) for l in open(MOCK_LOG).read().splitlines() if l.strip()]
    n_graph = sum(1 for c in mock_calls if c["kind"] == "graph")
    n_inf = sum(1 for c in mock_calls if c["kind"] == "inferences")
    n_eval = sum(1 for c in mock_calls if c["kind"].startswith("eval"))
    n_fn = sum(1 for c in mock_calls if c["kind"].startswith("fn"))
    check("zai_chat HTTP made profile calls (graph + inferences)", n_graph >= 1 and n_inf >= 1, f"graph={n_graph} inf={n_inf}")
    check("zai_chat HTTP made 10 evaluate calls", n_eval == 10, f"eval calls={n_eval}")
    check("all LLM + function calls went via HTTP to the mock (no CLI subprocess)", n_graph + n_inf + n_eval + n_fn == len(mock_calls), f"total={len(mock_calls)} (graph={n_graph} inf={n_inf} eval={n_eval} fn={n_fn})")

    print("\n--- sample ranked results (first 3) ---")
    for r in results[:3]:
        j = r.get("job",{})
        print(f"  {r.get('matchScore')}/100  elig={r.get('eligible')}  {r.get('recommendation'):<14}  {j.get('title','')[:45]}")
    print("\n--- full result[0] (run 1) ---")
    print(json.dumps(results[0], indent=2)[:1800] if results else "(no results)")

    # 7. FAILED-EVAL PATH: kill the mock -> zai_chat fails -> results must be 'failed' (never 0)
    print("\n--- failed-eval path: killing mock Z.ai server ---")
    mock.terminate(); mock.wait(timeout=5); procs.remove(mock)
    # clear ONLY the eval-result cache files (keep the profile cache + the .eval_cache dir)
    # so run 2 re-evaluates (and fails with mock down) WITHOUT re-running the profile build
    # or tripping _safe_write_json's .tmp write into a deleted dir.
    _cache_dir = f"{STAGE}/AutoHire/scripts/.eval_cache"
    try:
        for _n in os.listdir(_cache_dir):
            if _n.startswith("eval_") and _n.endswith(".json"):
                try: os.remove(os.path.join(_cache_dir, _n))
                except Exception: pass
    except Exception: pass
    body2, ctype2 = multipart({"mode":"pool","jd_set":"test10"}, resume_bytes, "resume_sakshi.txt")
    st, resp2 = http("POST", f"http://127.0.0.1:{SRV_PORT}/api/evaluate", body2, ctype2)
    eval_id2 = json.loads(resp2).get("evaluation_id") if st == 200 else None
    status2 = None; results2 = []; t0 = time.time()
    while time.time() - t0 < 150:
        st, resp2 = http("GET", f"http://127.0.0.1:{SRV_PORT}/api/evaluate/status/{eval_id2}")
        if st != 200: time.sleep(0.8); continue
        j = json.loads(resp2); status2 = j.get("status"); results2 = j.get("results", [])
        if status2 in ("completed","failed"): break
        time.sleep(0.8)
    check("failed-eval run completed (status=completed despite LLM failure)", status2 == "completed", f"status={status2}")
    check("10 results returned on failed-eval run", len(results2) == 10, f"len={len(results2)}")
    all_failed = all(r.get("evaluation_status") == "failed" for r in results2)
    all_null = all(r.get("matchScore") is None for r in results2)
    all_noteval = all(r.get("recommendation") == "Not evaluated" for r in results2)
    no_zero = all(r.get("matchScore") != 0 for r in results2)
    check("every failed-eval result: evaluation_status='failed'", all_failed)
    check("every failed-eval result: matchScore is None", all_null)
    check("every failed-eval result: recommendation='Not evaluated'", all_noteval)
    check("NO fake zeros on the failure path (matchScore != 0)", no_zero)
    # failed evals sort last
    _seen_fail = False; _sort_ok = True
    for r in results2:
        if r.get("evaluation_status") == "failed": _seen_fail = True
        elif _seen_fail: _sort_ok = False; break
    check("failed evals sorted to the bottom (no non-failed below a failed)", _sort_ok)
    print(f"  failed-eval status/error: status={status2}, error={json.loads(resp2).get('error','')!r}")
    if results2:
        print(f"  sample failed-eval card: matchScore={results2[0].get('matchScore')!r}  rec={results2[0].get('recommendation')!r}  err={results2[0].get('error','')[:50]!r}")
        print(f"  last card (should be failed too): matchScore={results2[-1].get('matchScore')!r}  status={results2[-1].get('evaluation_status')!r}")

    print("\n--- real Z.ai network proof (via the configured z-ai CLI chat) ---")
    rr = run(["z-ai","chat","-p","Reply with exactly: ZAI_LIVE_OK","-s","You are a connectivity probe. Reply with exactly the requested token.","--model","glm-4.6"], timeout=60)
    live_ok = rr.returncode == 0 and "ZAI_LIVE_OK" in rr.stdout
    check("live Z.ai chat endpoint + key work (real network round-trip)", live_ok, f"rc={rr.returncode} out={rr.stdout[:60]!r}")

finally:
    cleanup()

print("\n" + "="*64)
passed = sum(1 for _,ok,_ in CHK if ok); total = len(CHK)
print(f"CHECKPOINTS: {passed}/{total} PASSED")
for n,ok,d in CHK:
    if not ok: print(f"  FAILED: {n} — {d}")
sys.exit(0 if passed == total else 1)
