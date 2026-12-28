#!/usr/bin/env python3
"""AutoHire companion server — Phase 1.

Serves download/ + the existing /ping, /refresh, /refresh-status endpoints, and
adds the async candidate-specific evaluation API (§4 of the frozen spec):

  POST /api/evaluate           multipart: resume file + optional preferences/mode
                               → {evaluation_id, status, status_url}
  GET  /api/evaluate/status/:id  → {status, progress, jobsFound, jobsEvaluated,
                                    results[], resultsAvailable, ...}
  POST /api/evaluate/cancel/:id → {cancelled}

The worker runs in a background thread per evaluation, persists state to SQLite
(scripts/.taskstore/autohire.db), and streams partial results. Modes:
  mode=live  — fresh profile-driven web search (job_search.search_jobs)
  mode=pool  — evaluate a preset JD set (jd_set=test10 → first 10 data/jd/*.txt)

No third-party deps beyond pdfplumber/python-docx (already installed). The z-ai
API key stays server-side — the browser never sees it.
"""
import json, os, sys, re, io, time, uuid, threading, subprocess, sqlite3, pathlib
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import webbrowser  # auto-open the browser to the correct http URL on start

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import candidate_profile, evaluate_candidate, job_search, candidate_profile_manager
from jd_fetch import fetch_jd_for_job

DL = ROOT / "download"
HTML = DL / "AutoHire.html"
VERSION = "7.5.67"
_CAPTURE_LOG = {}   # bumped every release; the launcher compares this to the running server's /ping version to force-restart on upgrade
REFRESH_SH = SCRIPTS / "refresh.sh"
LOG = SCRIPTS / ".refresh.log"
DB = SCRIPTS / ".taskstore" / "autohire.db"
DB.parent.mkdir(parents=True, exist_ok=True)

MAX_BYTES = 5 * 1024 * 1024
ALLOWED_EXT = {".pdf", ".docx", ".txt"}

_lock = threading.Lock()
_proc = {"p": None}
_workers = {}                                # eval_id → {"cancel": Event, "started": ts}
_portal_processes = {}                       # portal_id → subprocess handle
PORTAL_IDS = {"naukri","linkedin","indeed","iimjobs","foundit","shine","timesjobs","instahyre","cutshort","hirist","wellfound","glassdoor","remote","wework","googlejobs","simplyhired","ziprecruiter","monster","careerbuilder","dice","builtin","otta","adzuna","jooble","jobrapido","jobisjob","grabjobs","jora","jobstreet","seek","gulftalent","bayt","naukrigulf","efinancialcareers","jobsdb","careers24","workable","greenhouse","lever","ashby"}
PORTAL_HOSTS = {"naukri":"naukri.com","linkedin":"linkedin.com","indeed":"indeed.com","iimjobs":"iimjobs.com","foundit":"foundit.in","shine":"shine.com","timesjobs":"timesjobs.com","instahyre":"instahyre.com","cutshort":"cutshort.io","hirist":"hirist.tech","wellfound":"wellfound.com","glassdoor":"glassdoor.","remote":"remote.co","wework":"weworkremotely.com","googlejobs":"google.com","simplyhired":"simplyhired.com","ziprecruiter":"ziprecruiter.com","monster":"monster.com","careerbuilder":"careerbuilder.com","dice":"dice.com","builtin":"builtin.com","otta":"welcometothejungle.com","adzuna":"adzuna.","jooble":"jooble.","jobrapido":"jobrapido.","jobisjob":"jobisjob.com","grabjobs":"grabjobs.co","jora":"jora.","jobstreet":"jobstreet.com","seek":"seek.com","gulftalent":"gulftalent.com","bayt":"bayt.com","naukrigulf":"naukrigulf.com","efinancialcareers":"efinancialcareers.com","jobsdb":"jobsdb.com","careers24":"careers24.com","workable":"workable.com","greenhouse":"greenhouse.io","lever":"lever.co","ashby":"ashbyhq.com"}

_WINDOWS_JOB_HANDLE = None

def _enable_kill_on_server_exit():
    """Use a Windows Job Object so closing the AutoHire console kills all child processes."""
    global _WINDOWS_JOB_HANDLE
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        class IO_COUNTERS(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in (
                "ReadOperationCount","WriteOperationCount","OtherOperationCount",
                "ReadTransferCount","WriteTransferCount","OtherTransferCount")]
        class BASIC_LIMIT(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit",ctypes.c_longlong),("PerJobUserTimeLimit",ctypes.c_longlong),
                ("LimitFlags",wintypes.DWORD),("MinimumWorkingSetSize",ctypes.c_size_t),
                ("MaximumWorkingSetSize",ctypes.c_size_t),("ActiveProcessLimit",wintypes.DWORD),
                ("Affinity",ctypes.c_size_t),("PriorityClass",wintypes.DWORD),("SchedulingClass",wintypes.DWORD)]
        class EXT_LIMIT(ctypes.Structure):
            _fields_ = [("BasicLimitInformation",BASIC_LIMIT),("IoInfo",IO_COUNTERS),
                ("ProcessMemoryLimit",ctypes.c_size_t),("JobMemoryLimit",ctypes.c_size_t),
                ("PeakProcessMemoryUsed",ctypes.c_size_t),("PeakJobMemoryUsed",ctypes.c_size_t)]
        k32=ctypes.WinDLL("kernel32",use_last_error=True)
        k32.CreateJobObjectW.restype=wintypes.HANDLE
        handle=k32.CreateJobObjectW(None,None)
        if not handle:return False
        info=EXT_LIMIT()
        info.BasicLimitInformation.LimitFlags=0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k32.SetInformationJobObject(handle,9,ctypes.byref(info),ctypes.sizeof(info)):
            k32.CloseHandle(handle);return False
        k32.GetCurrentProcess.restype=wintypes.HANDLE
        if not k32.AssignProcessToJobObject(handle,k32.GetCurrentProcess()):
            k32.CloseHandle(handle);return False
        _WINDOWS_JOB_HANDLE=handle
        print("  Windows process-tree guard: enabled (closing AutoHire stops Playwright workers).",flush=True)
        return True
    except Exception as exc:
        print(f"  Windows process-tree guard: unavailable ({type(exc).__name__}); graceful cleanup remains enabled.",flush=True)
        return False

def _stop_portal_browsers():
    """Stop tracked portal workers and their Playwright/browser descendants."""
    for portal_id,proc in list(_portal_processes.items()):
        try:
            if proc.poll() is None:
                if os.name=="nt":
                    subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],
                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=8,check=False)
                else:
                    proc.terminate()
                    try: proc.wait(timeout=3)
                    except subprocess.TimeoutExpired: proc.kill()
        except Exception:
            pass
    _portal_processes.clear()


MIME = {".html": "text/html; charset=utf-8", ".js": "application/javascript", ".css": "text/css",
        ".json": "application/json", ".md": "text/markdown", ".png": "image/png",
        ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".pdf": "application/pdf"}

# ── SQLite task store ───────────────────────────────────────────────────────
_SCHEMA = """
  CREATE TABLE IF NOT EXISTS evaluations (
    eval_id TEXT PRIMARY KEY, candidate_id TEXT, resume_hash TEXT, mode TEXT,
    status TEXT, progress_json TEXT, jobs_found INT DEFAULT 0,
    jobs_evaluated INT DEFAULT 0, started_at TEXT, updated_at TEXT,
    error TEXT, params_json TEXT);
  CREATE TABLE IF NOT EXISTS eval_results (
    eval_id TEXT, job_url TEXT, result_json TEXT,
    PRIMARY KEY(eval_id, job_url));
"""
def _load_env():
    """Load KEY=VALUE pairs from ROOT/.env into os.environ (no dotenv dependency).
    Server-side only; called once at startup so the engine modules see GEMINI_API_KEY and GEMINI_MODEL when they call the AI adapter."""
    env = ROOT / ".env"
    if env.is_file():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k:
                # OVERRIDE, not setdefault: a stale GEMINI_API_KEY in the system
                # environment (e.g. an old Windows env var) must NOT silently win
                # over .env — that produces HTTP 401 "token expired" with the NEW
                # key sitting right there in .env. .env is the source of truth.
                os.environ[k] = v
    # Startup diagnostics: ALWAYS print the key state so a missing/empty key is
    # obvious in the console immediately, not as a failed Deep Match card minutes later.
    _key = os.environ.get("GEMINI_API_KEY", "")
    if _key:
        print(f"  GEMINI_API_KEY: loaded ({len(_key)} chars) from {env}", flush=True)
    else:
        _miss = " (optional .env file does not exist)" if not env.is_file() else " (optional key is empty)"
        print(f"  GEMINI_API_KEY: NOT SET — optional AI provider unavailable; core AutoHire remains available.", flush=True)
        print(f"    Checked: {env}{_miss}", flush=True)
        print(f"    Add a Gemini key only if you want Gemini-powered evaluation/tailoring; local app startup does not require it.", flush=True)
        print(f"    (.env must sit NEXT TO scripts/, not inside it.)", flush=True)

def _init_db():
    """Run schema + set WAL mode ONCE. Calling executescript (DDL) on every
    connection acquires a write lock and deadlocks the worker under polling."""
    c = sqlite3.connect(str(DB), timeout=10)
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=5000")
        c.executescript(_SCHEMA)
        # purge stale hard-failure rows left by older (buggy) runs: the status
        # endpoint serves results from this table, so old "Evaluation failed;
        # treat as Skip." entries would otherwise persist + show forever. eval-v3
        # + the evaluate() self-heal keep NEW runs clean; this clears old ones.
        c.execute("""DELETE FROM eval_results
                     WHERE result_json LIKE '%Evaluation failed; treat as Skip.%'
                        OR result_json LIKE '%"trajectoryReason": "evaluation failed"%'""")
        c.commit()
    finally:
        c.close()
    candidate_profile_manager.init_db()   # candidates / prefs / eval_deps tables

@contextmanager
def _db():
    """Open, yield, commit-on-success, close. No DDL here (see _init_db)."""
    c = sqlite3.connect(str(DB), timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=5000")
    try:
        yield c
    except Exception:
        c.rollback()
        raise
    else:
        c.commit()
    finally:
        c.close()

def _now():
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%dT%H:%M:%S")

def _set_status(eval_id, status, *, progress=None, jobs_found=None, jobs_evaluated=None, error=None):
    with _db() as c:
        cols, vals = ["status=?", "updated_at=?"], [status, _now()]
        if progress is not None: cols.append("progress_json=?"); vals.append(json.dumps(progress))
        if jobs_found is not None: cols.append("jobs_found=?"); vals.append(jobs_found)
        if jobs_evaluated is not None: cols.append("jobs_evaluated=?"); vals.append(jobs_evaluated)
        if error is not None: cols.append("error=?"); vals.append(error)
        vals.append(eval_id)
        c.execute(f"UPDATE evaluations SET {', '.join(cols)} WHERE eval_id=?", vals)

def _append_result(eval_id, job_url, result):
    with _db() as c:
        c.execute("INSERT OR REPLACE INTO eval_results(eval_id, job_url, result_json) VALUES(?,?,?)",
                  (eval_id, job_url, json.dumps(result, ensure_ascii=False)))

def _get_eval(eval_id):
    with _db() as c:
        r = c.execute("SELECT * FROM evaluations WHERE eval_id=?", (eval_id,)).fetchone()
        if not r: return None
        rows = c.execute("SELECT result_json FROM eval_results WHERE eval_id=?", (eval_id,)).fetchall()
        d = dict(r)
        d["progress"] = json.loads(r["progress_json"] or "{}")
        d["results"] = [json.loads(x["result_json"]) for x in rows]
        return d

# ── multipart parser (no external deps) ─────────────────────────────────────
def parse_multipart(body: bytes, ctype: str) -> dict:
    m = re.search(r'boundary=(.+)$', ctype)
    if not m: raise ValueError("no multipart boundary")
    boundary = ("--" + m.group(1).strip().strip('"')).encode()
    parts = {}
    for chunk in body.split(boundary):
        if not chunk or chunk in (b"--", b"--\r\n", b"\r\n", b"\r\n--\r\n"): continue
        hdr_end = chunk.find(b"\r\n\r\n")
        if hdr_end < 0: continue
        hdr = chunk[:hdr_end].decode("utf-8", "replace")
        data = chunk[hdr_end+4:]
        # Strip ONLY the multipart framing (the \r\n before each boundary + the
        # closing '--' on the final part). Over-stripping changes the resume
        # bytes → different resume_hash → cache misses vs run_evaluation.py.
        if data.endswith(b"\r\n--"): data = data[:-4]
        elif data.endswith(b"--\r\n"): data = data[:-4]
        if data.endswith(b"\r\n"): data = data[:-2]
        name_m = re.search(r'name="([^"]+)"', hdr)
        if not name_m: continue
        fname_m = re.search(r'filename="([^"]*)"', hdr)
        ct_m = re.search(r'Content-Type:\s*([^\r\n]+)', hdr)
        parts[name_m.group(1)] = {"filename": fname_m.group(1) if fname_m else None,
                                  "content_type": ct_m.group(1).strip() if ct_m else None, "data": data}
    return parts

# ── resume text extraction (§6 safeguards) ─────────────────────────────────
def extract_resume_text(data: bytes, filename: str) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise ValueError(f"unsupported file type '{ext}' — allowed: {sorted(ALLOWED_EXT)}")
    if ext == ".txt":
        for enc in ("utf-8", "latin-1"):
            try: return data.decode(enc)
            except UnicodeDecodeError: continue
        return data.decode("utf-8", "replace")
    if ext == ".pdf":
        out = _extract_pdf_text(data)
        if len(out) < 100:
            raise ValueError("scanned or empty PDF — no text layer found. "
                "Install a PDF backend (pip install pdfplumber) or re-save as a text-based PDF / .docx / .txt.")
        return out
    if ext == ".docx":
        import docx
        doc = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    raise ValueError("unsupported file")


def _extract_pdf_text(data: bytes) -> str:
    """Multi-backend PDF text extraction. Tries pdfplumber → pdfminer → pypdf →
    PyPDF2 → PyMuPDF(fitz) so a resume uploads even if only one is installed.
    Returns the longest text found; raises if no backend is available."""
    candidates = []
    def _keep(name, text):
        t = (text or "").strip()
        if len(t) > 20: candidates.append((name, t))
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            _keep("pdfplumber", "\n".join((pg.extract_text() or "") for pg in pdf.pages[:12]))
    except Exception: pass
    try:
        from pdfminer.high_level import extract_text
        _keep("pdfminer", extract_text(io.BytesIO(data)))
    except Exception: pass
    try:
        from pypdf import PdfReader
        _keep("pypdf", "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages[:12]))
    except Exception: pass
    try:
        import PyPDF2
        r = PyPDF2.PdfReader(io.BytesIO(data))
        _keep("PyPDF2", "\n".join((pg.extract_text() or "") for pg in r.pages[:12]))
    except Exception: pass
    try:
        import fitz
        doc = fitz.open(stream=data, filetype="pdf")
        _keep("fitz", "\n".join(doc[i].get_text() for i in range(min(len(doc), 12))))
        doc.close()
    except Exception: pass
    if not candidates:
        raise ValueError("no PDF library installed — run `pip install pdfplumber` "
                         "(or pdfminer.six / pypdf / PyMuPDF)")
    candidates.sort(key=lambda c: len(c[1]), reverse=True)
    return candidates[0][1]

# ── pool-mode JD loader ────────────────────────────────────────────────────
def _load_jd_set(jd_set):
    jd_dir = ROOT / "data" / "jd"
    if jd_set == "test10": paths = sorted(jd_dir.glob("*.txt"))[:10]
    elif jd_set: paths = [Path(p) for p in jd_set.split(",") if p]
    else: paths = sorted(jd_dir.glob("*.txt"))[:10]
    jobs = []
    for p in paths:
        jd = p.read_text(errors="replace")
        jobs.append({"url": p.stem, "title": p.stem[:60], "company": "", "jdText": jd, "jdSourceQuality": "full"})
    return jobs

# ── worker ─────────────────────────────────────────────────────────────────
def _worker(eval_id, resume_text, preferences, mode, jd_set):
    """Runs the pipeline in a background thread. Uses ONE SQLite connection
    for the whole loop (per-job open/close was the bottleneck) + commits after
    each job so partial results are visible to the status poll."""
    with _lock: _workers[eval_id] = {"cancel": threading.Event(), "started": time.time()}
    conn = sqlite3.connect(str(DB), timeout=10)
    conn.execute("PRAGMA busy_timeout=5000")
    def _setst(status, *, progress=None, jobs_found=None, jobs_evaluated=None, error=None):
        cols, vals = ["status=?", "updated_at=?"], [status, _now()]
        if progress is not None: cols.append("progress_json=?"); vals.append(json.dumps(progress))
        if jobs_found is not None: cols.append("jobs_found=?"); vals.append(jobs_found)
        if jobs_evaluated is not None: cols.append("jobs_evaluated=?"); vals.append(jobs_evaluated)
        if error is not None: cols.append("error=?"); vals.append(error)
        vals.append(eval_id)
        conn.execute(f"UPDATE evaluations SET {', '.join(cols)} WHERE eval_id=?", vals)
    def _appendr(job_url, result):
        conn.execute("INSERT OR REPLACE INTO eval_results(eval_id, job_url, result_json) VALUES(?,?,?)",
                     (eval_id, job_url, json.dumps(result, ensure_ascii=False)))
    try:
        _setst("extracting_resume", progress={"profile": "pending", "search": "pending", "fetch": "pending", "evaluation": "pending"}); conn.commit()
        _setst("building_profile", progress={"profile": "running", "search": "pending", "fetch": "pending", "evaluation": "pending"}); conn.commit()
        profile = candidate_profile.derive_profile(resume_text, preferences)
        cid = candidate_profile_manager.register(profile["facts"].get("name", "anonymous"), profile["resumeHash"])
        if preferences: candidate_profile_manager.set_preferences(cid, preferences)

        if mode == "pool":
            _setst("searching_jobs", progress={"profile": "completed", "search": "running", "fetch": "pending", "evaluation": "pending"}); conn.commit()
            jobs = _load_jd_set(jd_set)
            _setst("fetching_jds", progress={"profile": "completed", "search": "completed", "fetch": "completed", "evaluation": "running"}, jobs_found=len(jobs)); conn.commit()
        else:
            _setst("searching_jobs", progress={"profile": "completed", "search": "running", "fetch": "pending", "evaluation": "pending"}); conn.commit()
            def _sp(done, total, ok, fails):
                # Thread-safe progress from the search worker pool: _set_status opens
                # its OWN connection (the nested _setst reuses this thread's conn and
                # must NOT be called from the pool threads).
                _set_status(eval_id, "searching_jobs",
                            progress={"profile": "completed", "search": "running", "fetch": "pending", "evaluation": "pending",
                                      "searchDetail": f"searching {done}/{total}" + (f" · {fails} failed" if fails else "")},
                            jobs_found=0)
            _depth = str(preferences.get("shortlist") or "").strip()
            if _depth.isdigit(): os.environ["AUTOHIRE_EVALUATION_SHORTLIST"] = str(max(30, min(int(_depth), 300)))
            jobs, search_stats = job_search.search_jobs(profile, per_group=3, locations=preferences.get("locations") or None, on_progress=_sp, return_stats=True, resume_text=resume_text)
            search_progress = {"profile": "completed", "search": "completed", "fetch": "pending", "evaluation": "pending", "searchStats": search_stats}
            if not jobs:
                reason = ("Live search returned no direct job postings. "
                          f"Queries: {search_stats.get('queriesCompleted',0)}/{search_stats.get('queriesAttempted',0)}; "
                          f"successful: {search_stats.get('queriesSucceeded',0)}; failed: {search_stats.get('queriesFailed',0)}; "
                          f"search results: {search_stats.get('rawResults',0)}; filtered non-postings: {search_stats.get('nonPostingLinksFiltered',0)}.")
                provider = search_stats.get("providerStats") or {}
                if provider:
                    reason += (f" ATS boards: {provider.get('boardsSucceeded',0)}/"
                               f"{provider.get('boardsAttempted',0)} successful; "
                               f"feed jobs received: {provider.get('feedJobsReceived',0)}; "
                               f"role-filtered out: {search_stats.get('roleGateRejected',0)}.")
                samples = (provider.get("sampleErrors") or []) + (search_stats.get("sampleErrors") or [])
                if samples: reason += " First source error: " + samples[0]
                _setst("partial", progress=search_progress, jobs_found=0, jobs_evaluated=0, error=reason); conn.commit()
                return
            _setst("fetching_jds", progress={**search_progress, "fetch": "running"}, jobs_found=len(jobs)); conn.commit()
            fetched = 0
            from concurrent.futures import ThreadPoolExecutor, as_completed
            jd_workers=max(1,min(int(os.environ.get("AUTOHIRE_JD_FETCH_WORKERS","16")),32))
            def _fetch_one_jd(job):
                try:
                    jd_text, quality = fetch_jd_for_job(job)
                    return job, jd_text or "", quality or "partial", None
                except Exception as exc:
                    return job, "", "none", str(exc)[:160]
            with ThreadPoolExecutor(max_workers=jd_workers) as pool:
                jd_futures=[pool.submit(_fetch_one_jd,j) for j in jobs]
                for future in as_completed(jd_futures):
                    job,jd_text,quality,fetch_error=future.result()
                    job["jdText"]=jd_text
                    job["jdSourceQuality"]=quality
                    if len(jd_text)>=80: fetched+=1
                    _setst("fetching_jds",progress={**search_progress,"fetch":"running",
                        "jdFetchConcurrency":jd_workers,"jdFetchedCompleted":fetched,
                        "jdFetchTotal":len(jobs),"currentJD":job.get("title","")},jobs_found=len(jobs))
                    conn.commit()
            fetch_stats = {"postingsFound": len(jobs), "jdTextFetched": fetched, "jdFetchFailedOrShort": len(jobs)-fetched,
                           "jdFetchConcurrency":jd_workers}
            search_progress["fetchStats"] = fetch_stats
            if not fetched:
                reason = f"Found {len(jobs)} posting links, but could not fetch usable job descriptions. Check the posting links or try another search."
                _setst("partial", progress={**search_progress, "fetch": "completed", "evaluation": "pending"}, jobs_found=len(jobs), jobs_evaluated=0, error=reason); conn.commit()
                return
            _setst("fetching_jds", progress={**search_progress, "fetch": "completed", "evaluation": "running"}, jobs_found=len(jobs)); conn.commit()

        done = 0
        # Evaluate the best shortlisted jobs concurrently. The former 3-worker
        # queue took ~20 minutes for 73 jobs; use a bounded 8-worker pool and
        # consume completed futures immediately so one slow first item cannot
        # stall visible progress.
        from concurrent.futures import ThreadPoolExecutor
        eval_jobs=[j for j in jobs if len(j.get("jdText",""))>=80]
        skipped=len(jobs)-len(eval_jobs)
        def _evaluate_one(j):
            job_meta={"url":j.get("url",""),"company":j.get("company",""),"title":j.get("title",""),
                      "jdSourceQuality":j.get("jdSourceQuality","partial"),
                      "postedAt":j.get("postedAt",""),"discoveredAt":j.get("discoveredAt",""),
                      "jdText":j.get("jdText",""),"location":j.get("location") or j.get("locationHint",""),
                      "workType":j.get("workType",""),"host":j.get("host",""),"source":j.get("source") or j.get("host",""),"sourceAttribution":j.get("sourceAttribution") or j.get("source") or j.get("host","")}
            try:
                res=evaluate_candidate.evaluate(profile,resume_text,job_meta,j.get("jdText",""))
                res.setdefault("job",{}).update({k:job_meta.get(k,"") for k in ("postedAt","discoveredAt","jdText","location","workType","host","source")})
                if job_meta["jdSourceQuality"]!="full" and res.get("confidence")=="High":
                    res["confidence"]="Medium"
                    res["confidenceReason"]=(res.get("confidenceReason","")+" capped (JD source: "+job_meta["jdSourceQuality"]+").").strip()
                candidate_profile_manager.record_eval(cid,profile["resumeHash"],res["job"].get("jdHash",""))
                return j,job_meta,res,None
            except Exception as e:
                short=str(e)[:180]
                return j,job_meta,{"evaluation_status":"failed","error":short,"eligible":False,
                    "eligibilityReason":f"eval error: {short}",
                    "suitability":{"dimensions":{},"weightedScore":0},"matchScore":None,
                    "recommendation":"Not evaluated","summary":f"Evaluation failed: {short}",
                    "job":job_meta,"gates":[],"gaps":[short],"strengths":[],"transferable":[],"tailoring":[]},short

        from concurrent.futures import as_completed
        eval_workers=max(1,min(12,int(os.environ.get("AUTOHIRE_EVALUATION_WORKERS","8"))))
        with ThreadPoolExecutor(max_workers=eval_workers) as pool:
            futures=[pool.submit(_evaluate_one,j) for j in eval_jobs]
            for future in as_completed(futures):
                with _lock:
                    w=_workers.get(eval_id)
                    if w and w["cancel"].is_set():
                        for f in futures:f.cancel()
                        _setst("cancelled");conn.commit();return
                j,job_meta,res,err=future.result()
                _appendr(job_meta["url"],res)
                done+=1
                _setst("evaluating_jobs",progress={"profile":"completed","search":"completed","fetch":"completed",
                    "evaluation":"running","evaluationConcurrency":eval_workers,"evaluationShortlist":len(eval_jobs),
                    "currentEvaluation":job_meta.get("title",""),
                    "searchStats":locals().get("search_stats",{}),"fetchStats":locals().get("fetch_stats",{})},
                    jobs_evaluated=done+skipped)
                conn.commit()
        done += skipped

        _setst("ranking", progress={"profile": "completed", "search": "completed", "fetch": "completed", "evaluation": "completed"}, jobs_evaluated=done); conn.commit()
        final_progress = {"profile": "completed", "search": "completed", "fetch": "completed", "evaluation": "completed"}
        if mode == "live":
            final_progress.update({k: v for k, v in locals().get("search_progress", {}).items() if k in ("searchStats", "fetchStats")})
        _setst("completed", progress=final_progress, jobs_evaluated=done); conn.commit()
    except Exception as e:
        _setst("failed", error=f"{type(e).__name__}: {e}"); conn.commit()
    finally:
        conn.close()
        with _lock: _workers.pop(eval_id, None)

# ── existing refresh helpers ────────────────────────────────────────────────
def _is_running():
    with _lock:
        p = _proc["p"]
        if p and p.poll() is None: return True
        _proc["p"] = None; return False

def _start_refresh():
    with _lock:
        if _proc["p"] and _proc["p"].poll() is None: return False
        try: logf = open(LOG, "ab", buffering=0)
        except Exception: logf = subprocess.DEVNULL
        _proc["p"] = subprocess.Popen(["bash", str(REFRESH_SH)], cwd=str(ROOT), stdout=logf if logf != subprocess.DEVNULL else None, stderr=subprocess.STDOUT)
        return True

def _last_fetch():
    try: return datetime.fromtimestamp((DL / "AutoHire.html").stat().st_mtime, tz=timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    except Exception: return "?"

# ── Persistent portal browser sessions ────────────────────────────────────────
def _portal_profile_dir(portal_id):
    return ROOT / "portal_profiles" / portal_id

def _open_portal_session(portal_id, initial_url=None):
    if portal_id not in PORTAL_IDS:
        return None, "Unknown portal"
    proc = _portal_processes.get(portal_id)
    if proc is not None and proc.poll() is None:
        return proc, None
    script = SCRIPTS / "portal_browser.py"
    if not script.is_file():
        return None, "Portal browser component is missing"
    log_dir = ROOT / "portal_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{portal_id}.log"
    try:
        cmd = [sys.executable, str(script), portal_id]
        if initial_url: cmd.append(initial_url)
        log_handle = open(log_path, "a", encoding="utf-8")
        kwargs = {"cwd": str(ROOT), "stdout": log_handle, "stderr": subprocess.STDOUT}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        proc = subprocess.Popen(cmd, **kwargs)
        _portal_processes[portal_id] = proc
        # Detect immediate Playwright/browser startup failures instead of falsely
        # telling the user that a login window opened.
        time.sleep(1.0)
        if proc.poll() is not None:
            try:
                log_handle.close()
                detail = log_path.read_text(encoding="utf-8", errors="replace")[-1200:]
            except Exception:
                detail = "Browser process exited during startup."
            return None, "Browser did not stay open. " + (detail.strip() or "Check the Playwright browser installation.")
        return proc, None
    except Exception as e:
        return None, str(e)

def _navigate_portal_session(portal_id, target_url):
    from urllib.parse import urlparse
    if portal_id not in PORTAL_IDS:
        return None, "Unknown portal"
    parsed = urlparse(target_url or "")
    host = (parsed.hostname or "").lower()
    allowed = PORTAL_HOSTS.get(portal_id, "")
    if parsed.scheme != "https" or not allowed or allowed not in host:
        return None, "Search URL does not belong to the selected portal"
    command_dir = ROOT / "portal_commands"
    command_dir.mkdir(parents=True, exist_ok=True)
    command_file = command_dir / f"{portal_id}.json"
    proc = _portal_processes.get(portal_id)
    if proc is not None and proc.poll() is None:
        command_file.write_text(json.dumps({"url": target_url}), encoding="utf-8")
        return proc, None
    return _open_portal_session(portal_id, target_url)

def _portal_status():
    out = {}
    status_dir = ROOT / "portal_status"
    for portal_id in PORTAL_IDS:
        proc = _portal_processes.get(portal_id)
        running = bool(proc is not None and proc.poll() is None)
        saved_marker = _portal_profile_dir(portal_id) / ".autohire-profile-saved"
        saved = saved_marker.exists()
        snapshot = {}
        status_file = status_dir / f"{portal_id}.json"
        try:
            snapshot = json.loads(status_file.read_text(encoding="utf-8"))
            # A stale heartbeat must not be shown as a live authenticated session.
            updated = snapshot.get("updatedAt", "")
            if updated and (time.time() - os.path.getmtime(status_file)) > 20:
                snapshot = {}
        except Exception:
            snapshot = {}
        state = snapshot.get("state", "profile_saved" if saved else "not_connected")
        if not running and state not in ("closed",):
            state = "profile_saved" if saved else "not_connected"
        if not running and saved:
            state = "profile_saved"
        out[portal_id] = {"running": running, "saved": saved,
            "authState": state, "detail": snapshot.get("detail", ""),
            "lastChecked": snapshot.get("updatedAt", "")}
    return out


def _search_source_registry():
    """Describe real discovery connectors separately from login-only portal shortcuts."""
    boards = getattr(candidate_profile, "_ATS_BOARDS", {}) or {}
    ats_count = sum(len(v) for v in boards.values())
    providers = [
        {"name":"Greenhouse public job boards","kind":"Employer ATS","status":"implemented","auth":"No login","coverage":f"{len(boards.get('greenhouse',[]))} configured employer boards","detail":"Public employer job-board API; one request per configured employer board."},
        {"name":"Lever public postings","kind":"Employer ATS","status":"implemented","auth":"No login","coverage":f"{len(boards.get('lever',[]))} configured employer boards","detail":"Public employer postings API."},
        {"name":"Ashby public job boards","kind":"Employer ATS","status":"implemented","auth":"No login","coverage":f"{len(boards.get('ashby',[]))} configured employer boards","detail":"Public employer job-board API."},
        {"name":"RemoteOK","kind":"Remote","status":"implemented","auth":"No login","coverage":"Public feed","detail":"Fetched directly during live discovery."},
        {"name":"Jobicy","kind":"Remote","status":"implemented","auth":"No login","coverage":"Public feed","detail":"Fetched directly during live discovery."},
        {"name":"Remotive","kind":"Remote","status":"implemented","auth":"No login","coverage":"Public API","detail":"New public API connector; results are deduplicated with other sources."},
        {"name":"Himalayas","kind":"Remote","status":"implemented","auth":"No login","coverage":"10 pages / 200 records per scan","detail":"Public paginated feed."},
        {"name":"Arbeitnow (Germany)","kind":"Aggregator / regional","status":"implemented","auth":"No login","coverage":"Public feed","detail":"Fetched directly during live discovery."},
        {"name":"Arbeitnow (UK)","kind":"Aggregator / regional","status":"implemented","auth":"No login","coverage":"Public feed","detail":"Fetched directly during live discovery."},
        {"name":"Adzuna","kind":"Aggregator / global","status":"api_key_required","auth":"API key required","coverage":"India, US, UK, UAE, Australia; up to 3 role queries each","detail":"Used only when ADZUNA_APP_ID and ADZUNA_APP_KEY are configured."},
        {"name":"Jooble","kind":"Aggregator / global","status":"api_key_required","auth":"API key required","coverage":"India; up to 4 role queries","detail":"Used only when JOOBLE_API_KEY is configured."},
        {"name":"Google Jobs via SerpApi","kind":"Portal aggregator / India","status":"implemented" if os.environ.get("SERPAPI_API_KEY","").strip() else "api_key_required","auth":"API key required (SERPAPI_API_KEY)","coverage":"Google Jobs listings sourced from Naukri, LinkedIn, Indeed, Foundit, Shine, TimesJobs and others; India location","detail":"Licensed search API (no portal scraping, no portal login). Full job text is used directly; the portal apply link is kept."},
        {"name":"SearchApi (Naukri / Google Jobs / LinkedIn / Indeed)","kind":"Portal aggregator / India","status":"implemented" if os.environ.get("SEARCHAPI_API_KEY","").strip() else "api_key_required","auth":"API key required (SEARCHAPI_API_KEY)","coverage":"naukri_jobs engine returns Naukri.com listings directly; google_jobs adds full job text from many portals","detail":"Licensed search API. Naukri results carry experience, salary and skills but no job description; the Google Jobs engine supplies full text."},
        {"name":"RapidAPI jobs (LinkedIn Job Search + your own in config/portal_apis.json)","kind":"Portal aggregator / India","status":"implemented" if os.environ.get("RAPIDAPI_KEY","").strip() else "api_key_required","auth":"API key required (RAPIDAPI_KEY)","coverage":"LinkedIn listings; add Naukri/other RapidAPI products in config/portal_apis.json","detail":"One RapidAPI key works for every product you have subscribed to."},
        {"name":"Apify actor (Naukri by default)","kind":"Portal scraper actor / India","status":"implemented" if os.environ.get("APIFY_API_TOKEN","").strip() else "api_key_required","auth":"API token required (APIFY_API_TOKEN)","coverage":"Whatever actor is set in config/portal_apis.json or AUTOHIRE_APIFY_ACTOR","detail":"Third-party actor run on Apify's platform; pay-per-result and slower (up to ~2 min). Actors can break when portals change."},
        {"name":"JSearch (RapidAPI)","kind":"Portal aggregator / India","status":"implemented" if os.environ.get("JSEARCH_API_KEY","").strip() else "api_key_required","auth":"API key required (JSEARCH_API_KEY)","coverage":"Aggregates Google for Jobs, LinkedIn, Indeed, Naukri and others; country=in","detail":"Licensed search API. Request volume is capped by AUTOHIRE_PORTAL_API_MAX_REQUESTS."},
    ]
    for _p in providers:
        if _p["name"]=="Adzuna" and os.environ.get("ADZUNA_APP_ID","").strip() and os.environ.get("ADZUNA_APP_KEY","").strip(): _p["status"]="implemented"
        if _p["name"]=="Jooble" and os.environ.get("JOOBLE_API_KEY","").strip(): _p["status"]="implemented"
        if _p["name"].startswith("JSearch") and os.environ.get("RAPIDAPI_KEY","").strip(): _p["status"]="implemented"
    _covered={"Naukri","LinkedIn","Indeed","foundit","Shine","TimesJobs","Glassdoor","Instahyre","Hirist","Cutshort","IIMJobs","Wellfound"}
    _via_api = bool(os.environ.get("SERPAPI_API_KEY","").strip() or os.environ.get("JSEARCH_API_KEY","").strip() or os.environ.get("SEARCHAPI_API_KEY","").strip() or os.environ.get("RAPIDAPI_KEY","").strip() or os.environ.get("APIFY_API_TOKEN","").strip())
    portals = [
        ("Naukri","India"),("LinkedIn","Global"),("Indeed","Global"),("IIMJobs","India"),
        ("foundit","India"),("Shine","India"),("TimesJobs","India"),("Instahyre","India"),
        ("Cutshort","India"),("Hirist","India"),("Wellfound","Global"),("Glassdoor","Global"),
        ("ZipRecruiter","US"),("Monster","Global"),("CareerBuilder","US"),("Dice","US"),
        ("Built In","US"),("Welcome to the Jungle / Otta","UK + Global"),("Jora","Global"),
        ("JobStreet","APAC"),("SEEK","Australia / NZ"),("GulfTalent","Middle East"),
        ("Bayt","Middle East"),("NaukriGulf","Middle East"),("eFinancialCareers","Global"),
        ("JobsDB","APAC"),("Careers24","Africa"),("Workable hosted career sites","Global"),
    ]
    # Portal Hub sessions are not yet wired into live discovery. Make that explicit.
    login_portals=[{"name":n,"region":r,"status":"login integration not connected","auth":"User account may be needed",
                    "coveredViaAggregator": bool(_via_api and n in _covered)} for n,r in portals]
    return {"version":VERSION,"activeProviders":providers,"loginPortals":login_portals,
            "configuredEmployerBoards":ats_count,
            "summary":{"activeNoLogin":sum(1 for p in providers if p["status"]=="implemented"),
                       "conditionalApi":sum(1 for p in providers if p["status"]=="api_key_required"),
                       "loginOnlyNotInSearch":len(login_portals)},
            "important":"Saved browser profiles are not read by the live discovery engine yet, and AutoHire does not scrape portals. Indian-portal listings (Naukri, LinkedIn, Indeed, Foundit, Shine...) arrive through the licensed Google Jobs / JSearch / Adzuna / Jooble APIs when their keys are set in .env."}

# ── HTTP handler ────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    def _local_request_allowed(self):
        """Reject non-loopback Host/Origin requests; this server is a local desktop app."""
        host = (self.headers.get("Host") or "").split(":", 1)[0].strip("[]").lower()
        if host not in ("localhost", "127.0.0.1"):
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            origin_host = (parsed.hostname or "").lower()
            if parsed.scheme != "http" or origin_host not in ("localhost", "127.0.0.1"):
                return False
        return True

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str): body = body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)

    def do_OPTIONS(self):
        # Cross-origin browser access is intentionally disabled for this local app.
        self.send_response(405)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _json(self, obj, code=200): self._send(code, json.dumps(obj))

    def do_POST(self):
        if not self._local_request_allowed():
            return self._json({"error": "local access only"}, 403)
        path = urlparse(self.path).path
        if path == "/api/portals/navigate":
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
                portal_id = str(payload.get("portal", "")).lower()
                target_url = str(payload.get("url", ""))
            except Exception:
                return self._json({"error": "Invalid portal navigation request"}, 400)
            proc, err = _navigate_portal_session(portal_id, target_url)
            if err: return self._json({"error": err}, 400)
            return self._json({"ok": True, "portal": portal_id, "navigating": target_url})
        if path == "/api/portals/open":
            try:
                length = int(self.headers.get("Content-Length", 0))
                payload = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
                portal_id = str(payload.get("portal", "")).lower()
            except Exception:
                return self._json({"error": "Invalid portal request"}, 400)
            already = portal_id in _portal_processes and _portal_processes[portal_id].poll() is None
            proc, err = _open_portal_session(portal_id)
            if err: return self._json({"error": err}, 400)
            return self._json({"ok": True, "portal": portal_id, "already_open": already,
                               "profile_dir": str(_portal_profile_dir(portal_id))})
        if path == "/refresh":
            return self._json({"started": _start_refresh(), "running": _is_running(), "lastFetch": _last_fetch()})
        if path == "/shutdown":
            _stop_portal_browsers()
            # Graceful self-shutdown so a newer launcher can restart us cleanly
            # (the launcher falls back to taskkill for servers older than v7.5.24).
            def _stop():
                time.sleep(0.3)  # let this JSON response flush first
                os._exit(0)
            threading.Thread(target=_stop, daemon=True).start()
            return self._json({"ok": True, "shutdown": True, "version": VERSION})
        if path == "/api/assess-job":
            # Deep-AI assessment of ONE job: from a pasted link, or from a job already found by the free search modes.
            try:
                length = int(self.headers.get("Content-Length", 0)); body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                resume_text = body.get("resumeText", "")
                if len(resume_text) < 300: return self._json({"ok": False, "error": "Upload and activate your resume first (My Resume tab)."}, 400)
                import page_reader, location_pref, alert_import
                url = (body.get("url") or "").strip(); jd = (body.get("jdText") or "").strip()
                job = {"url": url, "title": body.get("title", ""), "company": body.get("company", ""), "location": body.get("location", ""), "snippet": jd[:900], "jdSourceQuality": "full" if len(jd) > 1200 else "partial"}
                if len(jd) < 600:                                   # no usable text supplied: read the page
                    pg = page_reader.read_job_page(url)
                    if not pg["ok"] and len(jd) < 200: return self._json({"ok": False, "error": pg["reason"], "needsText": True}, 422)
                    if pg["ok"]:
                        jd = pg["description"]; job.update(title=job["title"] or pg["title"], company=job["company"] or pg["company"], location=job["location"] or pg["location"], salary=pg["salary"], postedAt=pg["postedAt"], jdSourceQuality="full", snippet=jd[:900])
                if not url: job["url"] = "manual:" + str(abs(hash(jd)))[:12]
                job["portal"] = alert_import.portal_of(url) or body.get("portal", "")
                c = location_pref.classify(job["location"], job["title"], jd[:200]); job["locationTier"] = c["tier"]; job["locationFit"] = c["fit"]
                job["title"] = job["title"] or "Job posting"; job["company"] = job["company"] or (urlparse(url).netloc or "Company")
                from candidate_profile import derive_profile as _derive_profile       # NOT "import candidate_profile": a local import would make that name
                from evaluate_candidate import evaluate as _evaluate_job              # local to all of do_POST and break /api/validate-key (v7.5.64 bug)
                profile = _derive_profile(resume_text, {})
                res = _evaluate_job(profile, resume_text, job, jd)
                if res.get("evaluation_status") == "failed": return self._json({"ok": False, "error": res.get("error") or res.get("summary") or "evaluation failed"}, 502)
                res["jdText"] = jd[:3000]; res.setdefault("job", {}).update({"postedAt": job.get("postedAt", ""), "discoveredAt": time.strftime("%Y-%m-%dT%H:%M:%S")})
                return self._json({"ok": True, "result": res})
            except Exception as e: return self._json({"ok": False, "error": re.sub(r"https?://\S+", "<url>", f"{type(e).__name__}: {e}")[:300]}, 502)
        if path in ("/api/quick/terms", "/api/quick/run"):
            try:
                length = int(self.headers.get("Content-Length", 0)); body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                import quick_search
                if path == "/api/quick/terms": return self._json({"ok": True, **quick_search.extract_terms(body.get("resumeText", ""))})
                kind = "ats" if body.get("kind") in ("ats", "keywords") else "roles"
                return self._json({"ok": True, "runId": quick_search.start_run(kind, body)})
            except Exception as e: return self._json({"ok": False, "error": re.sub(r"https?://\S+", "<url>", f"{type(e).__name__}: {e}")[:300]}, 502)
        if path == "/api/portals/capture":
            # v7.5.60: ONE read of the job page you are currently looking at in YOUR signed-in portal window. Opt-in; throttled; no crawling.
            if os.environ.get("AUTOHIRE_ENABLE_PAGE_CAPTURE", "0") != "1":
                return self._json({"ok": False, "error": "Page capture is switched off. Set AUTOHIRE_ENABLE_PAGE_CAPTURE=1 in .env and restart (read the warning in INDIAN-PORTALS.md first)."}, 403)
            try:
                length = int(self.headers.get("Content-Length", 0)); body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                pid = re.sub(r"[^a-z0-9]", "", str(body.get("portal", "")).lower())
                if not pid: return self._json({"ok": False, "error": "portal is required"}, 400)
                stf = ROOT / "portal_status" / f"{pid}.json"
                try: st = json.loads(stf.read_text(encoding="utf-8"))
                except Exception: st = {}
                fresh = st and st.get("state") != "closed" and (time.time() - time.mktime(time.strptime(st.get("updatedAt", "2000-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S"))) < 20
                if not fresh: return self._json({"ok": False, "error": "That portal's browser window is not open. Open it from Portal Hub, sign in, run your search there, then capture."}, 409)
                now = time.time(); hist = _CAPTURE_LOG.setdefault(pid, [])
                hist[:] = [x for x in hist if now - x < 86400]
                if hist and now - hist[-1] < 15: return self._json({"ok": False, "error": "Please wait 15 seconds between captures - this tool is deliberately slow, like a person."}, 429)
                if len(hist) >= int(os.environ.get("AUTOHIRE_CAPTURE_DAILY_LIMIT", "40")): return self._json({"ok": False, "error": "Daily capture limit reached for this portal."}, 429)
                hist.append(now)
                rid = uuid.uuid4().hex; cmdf = ROOT / "portal_commands" / f"{pid}.json"; outf = ROOT / "portal_captures" / f"{pid}.json"
                cmdf.parent.mkdir(exist_ok=True); outf.unlink(missing_ok=True); cmdf.write_text(json.dumps({"capture": rid}), encoding="utf-8")
                payload = None
                for _ in range(60):
                    time.sleep(0.5)
                    try:
                        d = json.loads(outf.read_text(encoding="utf-8"))
                        if d.get("requestId") == rid: payload = d; break
                    except Exception: pass
                if payload is None: return self._json({"ok": False, "error": "The portal window did not answer in 30 s (is it still open?)."}, 504)
                import alert_import
                rows = alert_import.parse_capture(payload, pid)
                res = alert_import.save_imported(rows); res.update(ok=True, found=len(rows), pageUrl=payload.get("url", "")[:120], hasDescription=any(r.get("prefetchedJD") for r in rows),
                                                            sample=[{"title": r["title"], "company": r["company"]} for r in rows[:4]])
                if not rows: res["hint"] = "No job links recognised on that page. Open a job search results page (or one job) in the portal window and capture again."
                return self._json(res)
            except Exception as e: return self._json({"ok": False, "error": re.sub(r"https?://\S+", "<url>", f"{type(e).__name__}: {e}")[:300]}, 502)
        if path == "/api/import-alerts":
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length > 12_000_000: return self._json({"error": "payload too large"}, 400)
                body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                import alert_import, base64
                if body.get("clear"): return self._json({"ok": True, "cleared": alert_import.clear_imported()})
                rows = []
                if body.get("imap"):
                    rows += alert_import.import_from_imap(os.environ.get("IMAP_HOST", ""), os.environ.get("IMAP_USER", ""), os.environ.get("IMAP_APP_PASSWORD", ""),
                                                          os.environ.get("IMAP_FOLDER", "INBOX") or "INBOX", int(body.get("days", 7) or 7))
                if body.get("text"): rows += alert_import.parse_alert_text(body["text"], "")
                if body.get("html"): rows += alert_import.parse_alert_text("", body["html"])
                if body.get("eml_b64"): rows += alert_import.parse_eml(base64.b64decode(body["eml_b64"]))
                res = alert_import.save_imported(rows); res["ok"] = True; res["found"] = len(rows)
                res["sample"] = [{"title": r["title"], "company": r["company"], "portal": r["portal"]} for r in rows[:5]]
                return self._json(res)
            except ValueError as e: return self._json({"ok": False, "error": str(e)}, 400)
            except Exception as e: return self._json({"ok": False, "error": re.sub(r"https?://\S+", "<url>", f"{type(e).__name__}: {e}")[:300]}, 502)
        if path in ("/api/company-brief", "/api/interview-prep", "/api/parse-resume", "/api/tailor-resume"):
            # JSON in, JSON out. AI features (v7.5.58): grounded company research, resume-based interview answers, AI resume parsing.
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length > 2_000_000: return self._json({"error": "payload too large"}, 400)
                body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                import ai_helpers
                if path == "/api/company-brief":
                    return self._json({"ok": True, "brief": ai_helpers.research_company(body.get("company", ""), body.get("title", ""), body.get("location", ""), bool(body.get("force")))})
                if path == "/api/interview-prep":
                    return self._json({"ok": True, **ai_helpers.interview_prep(body.get("job") or {}, body.get("evaluation") or {}, body.get("resumeText", ""))})
                if path == "/api/tailor-resume":
                    return self._json({"ok": True, "tailored": ai_helpers.tailor_resume_ai(body.get("profile") or {}, body.get("job") or {}, body.get("evaluation") or {}, body.get("resumeText", ""))})
                return self._json({"ok": True, "profile": ai_helpers.parse_resume_ai(body.get("resumeText", ""))})
            except ValueError as e: return self._json({"ok": False, "error": str(e)}, 400)
            except Exception as e:
                msg = re.sub(r"https?://\S+", "<url>", f"{type(e).__name__}: {e}")[:300]
                return self._json({"ok": False, "error": msg}, 502)
        if path == "/api/validate-key":
            # One-token test call against Gemini — validates the configured model and key.
            return self._json(candidate_profile.validate_zai_key())
        if path == "/api/evaluate":
            ctype = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in ctype:
                return self._json({"error": "expected multipart/form-data"}, 400)
            length = int(self.headers.get("Content-Length", 0))
            if length > MAX_BYTES + 1024:
                return self._json({"error": f"payload too large (max {MAX_BYTES} bytes)"}, 400)
            body = self.rfile.read(length)
            try: parts = parse_multipart(body, ctype)
            except Exception as e: return self._json({"error": f"malformed multipart: {e}"}, 400)
            if "resume" not in parts or not parts["resume"]["data"]:
                return self._json({"error": "missing 'resume' file field"}, 400)
            r = parts["resume"]
            if len(r["data"]) > MAX_BYTES:
                return self._json({"error": f"resume too large (max {MAX_BYTES} bytes)"}, 400)
            try: resume_text = extract_resume_text(r["data"], r.get("filename") or "resume.txt")
            except ValueError as e: return self._json({"error": str(e)}, 400)
            except Exception as e: return self._json({"error": f"extraction failed: {e}"}, 400)
            prefs = {}
            if "preferences" in parts:
                try: prefs = json.loads(parts["preferences"]["data"].decode("utf-8"))
                except Exception: pass
            mode = "live"
            if "mode" in parts:
                try: mode = parts["mode"]["data"].decode("utf-8").strip() or "live"
                except Exception: pass
            jd_set = None
            if "jd_set" in parts:
                try: jd_set = parts["jd_set"]["data"].decode("utf-8").strip() or None
                except Exception: pass
            eval_id = "eval_" + datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
            with _db() as c:
                c.execute("INSERT INTO evaluations(eval_id,status,mode,started_at,updated_at,progress_json,params_json) VALUES(?,?,?,?,?,?,?)",
                          (eval_id, "queued", mode, _now(), _now(), "{}", json.dumps({"preferences": prefs, "mode": mode, "jd_set": jd_set})))
            threading.Thread(target=_worker, args=(eval_id, resume_text, prefs, mode, jd_set), daemon=True).start()
            return self._json({"evaluation_id": eval_id, "status": "queued", "status_url": f"/api/evaluate/status/{eval_id}"})

        m = re.match(r"^/api/evaluate/cancel/([^/]+)$", path)
        if m:
            eval_id = m.group(1)
            with _lock:
                w = _workers.get(eval_id)
                if w: w["cancel"].set()
            with _db() as c:
                row = c.execute("SELECT status FROM evaluations WHERE eval_id=?", (eval_id,)).fetchone()
                if not row: return self._json({"error": "not found"}, 404)
                if row["status"] in ("completed", "failed", "cancelled"):
                    return self._json({"cancelled": False, "status": row["status"]})
            return self._json({"cancelled": True})
        self._json({"error": "not found"}, 404)

    def do_GET(self):
        if not self._local_request_allowed():
            return self._json({"error": "local access only"}, 403)
        path = urlparse(self.path).path
        if path == "/ping": return self._json({"ok": True, "server": "AutoHire companion", "version": VERSION, "lastFetch": _last_fetch()})
        if path == "/api/portals/status":
            return self._json({"portals": _portal_status(), "version": VERSION})
        if path == "/api/quick/status":
            import quick_search
            rid = (parse_qs(urlparse(self.path).query).get("id") or [""])[0]
            run = quick_search.RUNS.get(rid)
            return self._json(run if run else {"state": "error", "message": "unknown run"}, 200 if run else 404)
        if path == "/api/imported-jobs":
            _open = []
            for _f in (ROOT / "portal_status").glob("*.json") if (ROOT / "portal_status").exists() else []:
                try:
                    _s = json.loads(_f.read_text(encoding="utf-8"))
                    if _s.get("state") != "closed" and time.time() - time.mktime(time.strptime(_s.get("updatedAt", "2000-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S")) < 20: _open.append(_f.stem)
                except Exception: pass
            import alert_import
            rows = alert_import.load_imported()
            return self._json({"count": len(rows), "captureEnabled": os.environ.get("AUTOHIRE_ENABLE_PAGE_CAPTURE", "0") == "1", "openPortals": sorted(_open), "imapConfigured": bool(os.environ.get("IMAP_HOST") and os.environ.get("IMAP_USER") and os.environ.get("IMAP_APP_PASSWORD")),
                               "byPortal": {p: sum(1 for r in rows if (r.get("portal") or "other") == p) for p in {(r.get("portal") or "other") for r in rows}}})
        if path == "/api/job-sites":
            import job_sites
            q = parse_qs(urlparse(self.path).query)
            return self._json(job_sites.report((q.get("role") or [""])[0], (q.get("location") or [""])[0]))
        if path == "/api/search-sources":
            return self._json(_search_source_registry())
        if path == "/api/config":
            _k = os.environ.get("GEMINI_API_KEY", "")
            _fp = f"…{_k[-4:]}" if len(_k) >= 8 else ("?" * 4)
            return self._json({"gemini_api_key": f"set ({len(_k)} chars, ends {_fp})" if _k else "Optional — AI provider not configured",
                               "gemini_api_url": os.environ.get("GEMINI_API_URL", "https://generativelanguage.googleapis.com"),
                               "gemini_model": os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"), "version": VERSION})
        if path == "/refresh": return self._json({"error": "use POST /refresh"}, 405)
        if path == "/refresh-status": return self._json({"running": _is_running(), "lastFetch": _last_fetch()})
        m = re.match(r"^/api/evaluate/status/([^/]+)$", path)
        if m:
            ev = _get_eval(m.group(1))
            if not ev: return self._json({"error": "not found"}, 404)
            results = ev["results"]
            results.sort(key=lambda r: (r.get("evaluation_status") == "failed", not r.get("eligible", False), -(r.get("matchScore") if r.get("matchScore") is not None else -1)))
            return self._json({"status": ev["status"], "progress": ev["progress"], "jobsFound": ev["jobs_found"],
                               "jobsEvaluated": ev["jobs_evaluated"], "jobsPending": max(0, ev["jobs_found"] - ev["jobs_evaluated"]),
                               "results": results, "resultsAvailable": len(results) > 0,
                               "startedAt": ev["started_at"], "updatedAt": ev["updated_at"], "error": ev["error"],
                               "serverVersion": VERSION})
        if path in ("/", ""): return self._redirect("/AutoHire.html")
        rel = path.lstrip("/")
        fp = (DL / rel).resolve()
        try: fp.relative_to(DL)
        except ValueError: return self._send(403, '{"error":"forbidden"}')
        if not fp.is_file(): return self._send(404, '{"error":"not found: ' + path + '"}')
        self._send(200, fp.read_bytes(), MIME.get(fp.suffix.lower(), "application/octet-stream"))

    def _redirect(self, to):
        self.send_response(302); self.send_header("Location", to); self.send_header("Content-Length", "0"); self.end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (self.address_string(), fmt % args))

def _open_browser(url):
    # best-effort: never let a browser-launch failure kill the server.
    try: webbrowser.open(url, new=2)
    except Exception: pass

def main():
    _enable_kill_on_server_exit()
    args = [a for a in sys.argv[1:] if a not in ("-n", "--no-browser")]
    open_browser = not any(a in sys.argv for a in ("-n", "--no-browser"))
    port = 8000
    if args:
        try: port = int(args[0])
        except ValueError: pass
    _load_env()
    _init_db()
    url = f"http://localhost:{port}/AutoHire.html"
    try:
        httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        print(f"\n✗ Port {port} is already in use (another server, or a stuck process).")
        print(f"  → Either close the other program, or run on a different port:")
        print(f"      python3 scripts/server.py 8080")
        sys.exit(1)
    print("\n" + "=" * 62)
    print(f"  AutoHire companion server   —   v{VERSION}")
    print("  Shutdown: close this black AutoHire console window; the Windows Job Object")
    print("  terminates the server and all tracked Playwright/browser child processes.")
    print(f"  If this line does NOT say v{VERSION}, you are running an OLD version.")
    print(f"  Close THIS window + re-run start-windows.bat to pick up the fix.")
    print("=" * 62)
    print(f"   ➜  {url}   (root '/' redirects here)")
    if open_browser:
        print("   ➜  Opening your browser automatically… if it doesn't, open the URL above by hand.")
        threading.Timer(0.7, _open_browser, args=(url,)).start()
    else:
        print("   ➜  (--no-browser) open the URL above in your browser.")
    print("   ⚠️  Do NOT open AutoHire.html by double-clicking it (file://) —")
    print("       Deep Match and live jobs only work through the URL above.")
    print(f"   Evaluate API:  POST /api/evaluate (multipart) → GET /api/evaluate/status/:id")
    print(f"   Refresh:       dashboard reload only; Live discovery uses public ATS feeds")
    print(f"   SQLite store:  {DB}\n")
    try: httpd.serve_forever()
    except KeyboardInterrupt: print("\nbye.")

if __name__ == "__main__":
    main()
