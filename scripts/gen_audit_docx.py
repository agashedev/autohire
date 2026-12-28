#!/usr/bin/env python3
"""Generate AutoHire-QA-Audit-v7.5.23.docx — the complete end-to-end QA audit
report (overview, architecture, file inventory, full issues log, test coverage,
QA steps, known limitations, configuration). python-docx, applies the docx
skill's key rules: 1.3x line spacing, heading styles, shaded table headers,
table margins, page break after the title page."""
import sys
sys.path.insert(0, "/home/z/my-project/scripts")
from issues_data import ISSUES, PHASES
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "/home/z/my-project/download/AutoHire-QA-Audit-v7.5.23.docx"
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x55, 0x55, 0x55)
GREEN = RGBColor(0x0A, 0x77, 0x33)
AMBER = RGBColor(0xB5, 0x65, 0x1D)
RED = RGBColor(0xC3, 0x33, 0x33)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

doc = Document()
# base style: 1.3x line spacing, Calibri 11
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(11)
pf = st.paragraph_format
pf.line_spacing = 1.3; pf.space_after = Pt(6)

# margins
for s in doc.sections:
    s.top_margin = Cm(2.2); s.bottom_margin = Cm(2.2)
    s.left_margin = Cm(2.4); s.right_margin = Cm(2.4)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)

def cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for name, val in (("top",top),("bottom",bottom),("start",left),("end",right)):
        e = OxmlElement(f"w:{name}"); e.set(qn("w:w"), str(val)); e.set(qn("w:type"),"dxa"); m.append(e)
    tcPr.append(m)

def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))

def header_repeat(row):
    trPr = row._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"),"true"); trPr.append(th)

def style_table(t, headers, rows, widths=None, header_fill="1F3A5F",
                font_size=9, header_size=9, alt_fill="E8EDF3"):
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    # header
    hdr = t.rows[0]
    header_repeat(hdr); cant_split(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.text = ""
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h); r.bold = True; r.font.size = Pt(header_size)
        r.font.color.rgb = WHITE; r.font.name = "Calibri"
        shade(c, header_fill); cell_margins(c)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    # body
    for ri, row in enumerate(rows, start=1):
        tr = t.rows[ri] if ri < len(t.rows) else t.add_row()
        cant_split(tr)
        for ci, val in enumerate(row):
            c = tr.cells[ci]
            c.text = ""
            p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15; p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val)); r.font.size = Pt(font_size); r.font.name = "Calibri"
            if ci == 0:
                r.bold = True; r.font.color.rgb = NAVY
            cell_margins(c); c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            if ri % 2 == 0:
                shade(c, alt_fill)
    if widths:
        for ci, w in enumerate(widths):
            for row in t.rows:
                row.cells[ci].width = Inches(w)

def H1(text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(16)
    r.font.color.rgb = NAVY; r.font.name = "Calibri"
    p.paragraph_format.space_before = Pt(14); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    # bottom border
    pPr = p._p.get_or_add_pPr(); pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"),"single"); bottom.set(qn("w:sz"),"6")
    bottom.set(qn("w:space"),"2"); bottom.set(qn("w:color"),"1F3A5F")
    pbdr.append(bottom); pPr.append(pbdr)
    return p

def H2(text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(12.5)
    r.font.color.rgb = NAVY; r.font.name = "Calibri"
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    return p

def body(text, after=6):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(after)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p

def bullet(text):
    p = doc.add_paragraph(text, style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    return p

# ============ TITLE PAGE ============
for _ in range(3):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("AutoHire"); r.bold = True; r.font.size = Pt(40); r.font.color.rgb = NAVY
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("End-to-End QA Audit Package"); r.font.size = Pt(22); r.font.color.rgb = GREY
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Source review · Issues log · Test coverage"); r.font.size = Pt(13); r.font.color.rgb = GREY
doc.add_paragraph()
# meta table
mt = doc.add_table(rows=4, cols=2); mt.alignment = WD_TABLE_ALIGNMENT.CENTER
meta = [("Version", "v7.5.23 (latest)"),
        ("Date", "2026-12-02"),
        ("E2E test result", "27 / 27 PASS"),
        ("Prepared by", "Z.ai")]
for ri,(k,v) in enumerate(meta):
    c0 = mt.rows[ri].cells[0]; c1 = mt.rows[ri].cells[1]
    c0.text=""; c1.text=""
    rr=c0.paragraphs[0].add_run(k); rr.bold=True; rr.font.size=Pt(11); rr.font.color.rgb=NAVY
    rr=c1.paragraphs[0].add_run(v); rr.font.size=Pt(11)
    shade(c0,"E8EDF3"); cell_margins(c0); cell_margins(c1)
    c0.width=Inches(1.8); c1.width=Inches(2.6)
# remove borders on meta table
for row in mt.rows:
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        borders = OxmlElement("w:tcBorders")
        for edge in ("top","bottom","start","end","insideH","insideV"):
            e=OxmlElement(f"w:{edge}"); e.set(qn("w:val"),"none"); borders.append(e)
        tcPr.append(borders)
# page break after title
doc.add_page_break()

# ============ 1. EXECUTIVE SUMMARY ============
H1("1. Executive summary")
body("AutoHire is a local-desktop candidate-to-job matching tool: a user uploads a resume, "
     "the engine derives a two-layer career profile, runs a live or pool job search, fetches each "
     "job description, and evaluates the candidate against each JD with a 3-stage LLM scorer. "
     "Results render as a ranked dashboard in a single-file HTML page served by a localhost Python "
     "server — no Node.js, npm, or z-ai CLI is required.")
body("This audit package documents the complete source, the 14 issues the user raised across "
     "v7.5.10 → v7.5.23, the test coverage that proves each fix, and the steps to run the QA. "
     "The current build (v7.5.23) passes the full end-to-end test suite (27/27 checkpoints). "
     "The single remaining user-side step is configuration: paste a valid ZAI_API_KEY and set "
     "ZAI_MODEL=glm-5.4 in .env (the old glm-4.6 model is retired). The Validate-key badge in "
     "the dashboard header confirms both key and model work before a full Deep Match run.")
body("The issue arc falls into seven phases: corrective source (v7.5.10–11), CLI removal (v7.5.12), "
     "the fake-zero fix verified end-to-end (v7.5.13), key diagnostics (v7.5.14), the Windows "
     "launcher evolution (v7.5.15–18), a concurrent job-search fix (v7.5.19), the deployment "
     "force-restart trap (v7.5.20), API-key diagnostics (v7.5.21–22), and the retired-model fix "
     "(v7.5.23). Each phase is detailed in §6; the full machine-readable log is in the companion "
     "spreadsheet AutoHire-Issues-Log-v7.5.23.xlsx.")

# ============ 2. PROJECT OVERVIEW ============
H1("2. Project overview")
body("AutoHire runs entirely on the user's machine. A Python ThreadingHTTPServer (server.py) serves "
     "the dashboard (download/AutoHire.html) and exposes a small REST API for starting an evaluation, "
     "polling its progress, cancelling it, refreshing the HTML, validating the Z.ai key, and shutting "
     "down for a clean upgrade. The Z.ai API key is loaded from a .env file at server startup and is "
     "never sent to the browser.")
body("Two run modes: pool mode evaluates the candidate against a pre-loaded set of JD text files "
     "(data/jd/*.txt); live mode runs a profile-driven web_search via the Z.ai functions API, fetches "
     "each posting's full JD, then evaluates. Both modes call the Z.ai chat-completions HTTP API "
     "directly from Python (stdlib urllib) for the profile + evaluation LLM calls.")
H2("2.1 Key capabilities")
for b in [
    "Two-layer candidate profile: regex-extracted facts + a staged LLM career graph + inferred target titles, domains, and seniority trajectory.",
    "3-stage per-JD evaluation: extract requirements → critical-gate enforcement → eligibility/suitability scoring with evidence validation + trajectory caps.",
    "Concurrent job search (5 parallel web_search calls, 25 s per-call cap, fail-fast) with live progress feedback.",
    "SSRF-safe JD fetch (pinned IP, redirect-bounded) + JSON-LD / ATS / keyword-window extraction.",
    "Failed evaluations are never fake zero-score matches — they surface as 'Not evaluated' with the real error.",
    "Server-side score recompute, frozen rule §9 (a non-full JD source cannot yield High confidence), and cached-failure self-heal.",
]:
    bullet(b)

# ============ 3. ARCHITECTURE ============
H1("3. Architecture")
H2("3.1 Module responsibilities")
body("server.py is the orchestrator and the only HTTP surface. At import it pulls in candidate_profile, "
     "evaluate_candidate, job_search, candidate_profile_manager, and jd_fetch.fetch_jd_for_job. "
     "candidate_profile.py owns all Z.ai I/O: zai_chat() (chat-completions), zai_function() "
     "(web_search via /functions/invoke), and validate_zai_key() (the 1-token key+model probe). "
     "evaluate_candidate.py runs the 3-stage scorer with server-side evidence validation + caps. "
     "job_search.py builds 3 query groups and runs concurrent web_search. jd_fetch.py does the "
     "SSRF-safe fetch + extraction. candidate_profile_manager.py is the SQLite persistence layer.")
H2("3.2 HTTP endpoints")
ep_rows = [
    ["/ping", "GET", "Health + version: {ok, server, version, lastFetch}. Used by the launcher for version-compare restart."],
    ["/api/config", "GET", "Key fingerprint (set (N chars, ends …XXXX) / NOT SET), zai_api_url, zai_model. Key never exposed in full."],
    ["/api/validate-key", "POST", "1-token probe via validate_zai_key(); status valid | expired | bad-model | http | network | unset."],
    ["/api/evaluate", "POST (multipart)", "Accepts resume file (+ preferences, mode, jd_set); extracts text, inserts a row, spawns a worker thread; returns {evaluation_id, status_url}. Max 5 MB; .pdf/.docx/.txt."],
    ["/api/evaluate/status/:id", "GET", "Polls: {status, progress, jobsFound, jobsEvaluated, results[], serverVersion}. Results sorted failed-last/eligible-first/score-desc."],
    ["/api/evaluate/cancel/:id", "POST", "Sets the worker's cancel Event; returns {cancelled} or {cancelled:false, status}."],
    ["/refresh", "POST", "Starts scripts/refresh.sh (regenerates the HTML); returns {started, running, lastFetch}."],
    ["/shutdown", "POST", "Graceful self-exit so the launcher can cleanly restart on upgrade; returns {ok, shutdown:true, version}."],
    ["/ and /download/*", "GET", "302 → /AutoHire.html; static file serving from download/ (MIME-mapped, path-confined)."],
]
t = doc.add_table(rows=1, cols=3)
style_table(t, ["Path", "Method", "Purpose"], ep_rows, widths=[1.5, 1.1, 4.2])
H2("3.3 Data flow")
body("The browser POSTs a resume to /api/evaluate. The server extracts the text (multi-backend PDF/docx/txt), "
     "inserts an evaluations row, and spawns a worker thread. The worker calls candidate_profile.derive_profile "
     "(2 LLM calls: career graph + inferences + server-side enrichment), registers the candidate, then — in live "
     "mode — runs job_search (3 query groups × locations, max 30 queries, 5 concurrent) and deduplicates postings. "
     "For each job it fetches the JD (jd_fetch) and evaluates (evaluate_candidate). Each result is appended to "
     "eval_results; the browser polls /api/evaluate/status/:id and renders ranked cards (eligible-first, "
     "score-desc, failed-last).")
H2("3.4 Persistence")
body(".eval_cache/ is a flat JSON file cache for expensive LLM outputs: profiles keyed by resume hash + profile-v2 "
     "+ glm-5.4; evaluations keyed by resume hash + JD hash + eval-v3 + glm-5.4. Writes are atomic via _safe_write_json "
     "(write .tmp → Path.replace with 6 retries → direct-write fallback; the Windows Defender / WinError 87 workaround). "
     "evaluate() self-heals: a cached entry whose summary contains 'Evaluation failed' is unlinked and re-evaluated. "
     ".taskstore/autohire.db (SQLite, WAL mode) holds the evaluations + eval_results tables + the candidate manager tables.")

# ============ 4. FILE INVENTORY ============
H1("4. File inventory (core engine)")
inv_rows = [
    ["server.py", "541", "ThreadingHTTPServer companion: serves download/, the async evaluate API, refresh, validate-key, config. Entry point. VERSION=7.5.23."],
    ["candidate_profile.py", "759", "Two-layer resume parser + zai_chat/zai_function/validate_zai_key HTTP clients; HMAC resume hash + JSON cache."],
    ["evaluate_candidate.py", "390", "3-stage per-JD evaluator; server-side score recompute, evidence validation, trajectory caps, self-heal cache."],
    ["job_search.py", "234", "Profile-driven web search (3 query groups, concurrent ThreadPool, fail-fast, dedup, source-quality tagging)."],
    ["jd_fetch.py", "212", "SSRF-safe full-JD fetcher (pinned IP, redirect-bounded) + JSON-LD/ATS/keyword-window extractor."],
    ["candidate_profile_manager.py", "130", "SQLite candidate/prefs/eval-deps store; resume-hash invalidation; multiple resume versions."],
    ["start.py", "244", "Python launcher: ensures .env, force-restarts old server on version upgrade, polls /api/config."],
    ["start-windows.bat", "4", "Double-click launcher → python start.py + unconditional pause (no flash-and-die)."],
    ["run-server.bat", "4", "Opens a persistent visible console running python scripts\\server.py + pause."],
    ["08_build_v2.py", "~4200", "Monolithic v2/v13 HTML/JS builder that generates download/AutoHire.html."],
]
t = doc.add_table(rows=1, cols=3)
style_table(t, ["File", "Lines", "Purpose"], inv_rows, widths=[1.9, 0.6, 4.3])
body("Tests + build tooling live alongside the engine in scripts/: run_e2e_v7513.py (27-checkpoint E2E), "
     "mock_zai_server.py, _fake_old_server.py, test_validate_v7523.py, test_force_restart.py, "
     "test_search_concurrency.py, test_selfheal.py, and 14 per-version build scripts (build_v7510.sh … build_v7523.sh). "
     "The complete issues history is in 14 patch-note files (PATCH-NOTES-v7.5.10.md … PATCH-NOTES-v7.5.23.md).", after=4)

# ============ 5. CONFIGURATION ============
H1("5. Configuration")
body("The .env file sits next to scripts/ (NOT inside it) and is read once at server startup by _load_env, which "
     "OVERRIDES (not setdefault) os.environ so a stale system env var can never silently win. Three keys matter:")
cfg_rows = [
    ["ZAI_API_KEY", "Bearer token for all Z.ai calls (zai_chat, zai_function, validate_zai_key). Server-side only; never sent to the browser. User must paste a real key."],
    ["ZAI_API_URL", "Chat-completions endpoint. Default https://api.z.ai/api/paas/v4/chat/completions. zai_function derives its /functions/invoke base by stripping /chat/completions."],
    ["ZAI_MODEL", "Model name. Default glm-5.4 (current flagship per docs.z.ai). glm-4.6 is RETIRED — if set, Z.ai returns a non-401 HTTP error and the badge reports bad-model suggesting glm-5.4."],
]
t = doc.add_table(rows=1, cols=2)
style_table(t, ["Key", "Controls"], cfg_rows, widths=[1.5, 5.3], font_size=9)
body("requirements.txt: pdfplumber, python-docx, requests (the engine itself uses stdlib urllib for Z.ai; "
     "pdfplumber/python-docx are for resume parsing, imported lazily so a missing pip install does not block startup).", after=4)

# ============ 6. ISSUES LOG ============
H1("6. Issues log (the complete user-raised history)")
body("This is the centerpiece of the audit: every issue the user raised across the project, with root cause, fix, "
     "and verification. The full machine-readable log with filters is in AutoHire-Issues-Log-v7.5.23.xlsx; the "
     "narrative for each version follows the summary table below.")

def status_color_for(status):
    if "verified" in status.lower(): return GREEN
    if "incomplete" in status.lower() or "user's step" in status.lower(): return AMBER
    return GREY

# summary table
sum_rows = []
for it in ISSUES:
    sum_rows.append([it["version"], it["phase"], it["issue"][:70] + ("…" if len(it["issue"])>70 else ""), it["status"]])
t = doc.add_table(rows=1, cols=4)
style_table(t, ["Version", "Phase", "Issue (short)", "Status"], sum_rows,
            widths=[0.7, 1.3, 3.6, 1.2], font_size=8, header_size=9)
# color the status column
for ri, it in enumerate(ISSUES, start=1):
    cell = t.rows[ri].cells[3]
    for p in cell.paragraphs:
        for r in p.runs:
            r.font.color.rgb = status_color_for(it["status"]); r.bold = True

H2("6.1 Detailed issue-by-version narrative")
for it in ISSUES:
    p = doc.add_paragraph()
    r = p.add_run(f"{it['version']} — {it['phase']}"); r.bold = True; r.font.size = Pt(11.5)
    r.font.color.rgb = NAVY
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    # issue
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Issue: "); r.bold = True; r.font.size = Pt(10); r.font.color.rgb = GREY
    r = p.add_run(it["issue"]); r.font.size = Pt(10)
    # root cause
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Root cause: "); r.bold = True; r.font.size = Pt(10); r.font.color.rgb = RED
    r = p.add_run(it["root_cause"]); r.font.size = Pt(10)
    # fix
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Fix: "); r.bold = True; r.font.size = Pt(10); r.font.color.rgb = GREEN
    r = p.add_run(it["fix"]); r.font.size = Pt(10)
    # verification
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
    r = p.add_run("Verification: "); r.bold = True; r.font.size = Pt(10); r.font.color.rgb = GREY
    r = p.add_run(it["verification"]); r.font.size = Pt(10)
    r = p.add_run("  Status: "); r.bold = True; r.font.size = Pt(10)
    r = p.add_run(it["status"]); r.font.size = Pt(10); r.bold = True; r.font.color.rgb = status_color_for(it["status"])

# ============ 7. TEST COVERAGE ============
H1("7. Test coverage")
body("The engine is covered by an end-to-end test (27 checkpoints) plus targeted unit tests for each non-trivial "
     "fix. All tests are in scripts/ and run with python3.")
test_rows = [
    ["run_e2e_v7513.py", "Full E2E: stages the package, overlays the engine, drives a pool-mode Deep Match via a mock Z.ai server, verifies 10 found/10 evaluated/10 results with positive scores, NO fake zeros, results sorted, failed path → all 'failed' (matchScore=null, never 0), all calls via HTTP (ZERO CLI).", "27/27 PASS"],
    ["test_validate_v7523.py", "validate_zai_key(): bad key → expired (401, real call); no key → unset; simulated retired-model (valid key + glm-4.6 rejected, glm-5.4 works) → bad-model with suggest=glm-5.4.", "3/3 PASS"],
    ["test_force_restart.py", "Fake old v7.5.10 server (no /shutdown) on :8000 → start.py detects it, force-kills, starts v7.5.20; /ping returns the new version.", "PASS"],
    ["test_search_concurrency.py", "Mocks web_search: 12 calls finish <15s (concurrent, 5 workers) with progress callbacks; all-failing aborts <8s after ~5 calls (fail-fast), 0 jobs.", "PASS"],
    ["test_selfheal.py", "Seeds a stale 'Evaluation failed' cache entry under the current eval-v3 key; evaluate() purges + re-evaluates (real result served).", "PASS"],
    ["test_validate_key.py", "Earlier validate-key test: bad key → expired/http/network; no key → unset.", "PASS"],
    ["test_zai_base.py", "_zai_base() normal PATH lookup + the fallback path (npm prefix / npx) + z-ai chat --help runs.", "PASS"],
]
t = doc.add_table(rows=1, cols=3)
style_table(t, ["Test file", "What it verifies", "Result"], test_rows,
            widths=[1.7, 4.5, 0.9], font_size=8, header_size=9)

# ============ 8. HOW TO RUN THE QA ============
H1("8. How to run the QA")
H2("8.1 Unit tests (self-contained, no Z.ai key needed)")
for b in [
    "python3 scripts/test_validate_v7523.py — proves the key-vs-model isolation.",
    "python3 scripts/test_force_restart.py — proves the launcher force-restarts an old server.",
    "python3 scripts/test_search_concurrency.py — proves concurrent search + fail-fast.",
    "python3 scripts/test_selfheal.py — proves cached-failure self-heal.",
]:
    bullet(b)
H2("8.2 End-to-end test (needs the v7.5.23 build zip + the mock server)")
for b in [
    "Ensure download/AutoHire-v7.5.23.zip exists (it is in this audit package).",
    "python3 scripts/run_e2e_v7513.py (the runner points at the v7.5.23 zip via a one-line sed; see README-QA.md inside the zip).",
    "The test stages the zip, overlays the engine, starts the mock Z.ai server + the real AutoHire server, runs a pool-mode Deep Match, and checks 27 checkpoints.",
    "Expected: CHECKPOINTS: 27/27 PASSED.",
]:
    bullet(b)
H2("8.3 Live run (needs a real ZAI_API_KEY)")
for b in [
    "Copy .env.example → .env (next to scripts/).",
    "Set ZAI_API_KEY=<your key> (get one at https://z.ai/manage-apikey/apikey-list).",
    "Set ZAI_MODEL=glm-5.4 (the old glm-4.6 is retired).",
    "python3 scripts/server.py → open http://localhost:8000 → the Validate-key badge should read ✓ key valid (server v7.5.23).",
    "Upload a resume → Deep Match → ranked results populate the dashboard.",
]:
    bullet(b)

# ============ 9. KNOWN LIMITATIONS ============
H1("9. Known limitations")
body("These are documented for the QA record; none block the v7.5.23 release.")
for b in [
    "Hardcoded HMAC keys (candidate_profile.py, candidate_profile_manager.py) for resume/candidate hashing — stable within a deploy, not exposed, but committed in source (low severity).",
    "Hardcoded /home/z/my-project absolute paths in the test fixtures (run_e2e_v7513.py, test_*.py) — the tests are not portable to a differently-located clone.",
    "Hardcoded port 8000 in start.py (PORT=8000) and server.py; start.py ignores CLI port overrides.",
    "DATABASE_URL is dead config — present in the live .env but never read by the engine (the engine hardcodes the SQLite path at scripts/.taskstore/autohire.db).",
    "requests in requirements.txt is unused by the live engine (it uses stdlib urllib); likely a v13 leftover.",
    "The local HTTP server rejects all cross-origin requests (do_OPTIONS → 405) and enforces loopback-only Host/Origin — by design for a desktop app; no remote/dashboard access.",
    "_load_env overrides (not merges) env vars — intentional to kill stale keys, but a legit shell ZAI_API_KEY is silently clobbered by an empty .env.",
    "_extract_pdf_text reads only the first 12 pages; very long PDFs may lose content. JD extraction is capped at 8000 chars.",
]:
    bullet(b)

# ============ 10. BUILD / VERSION LINEAGE ============
H1("10. Build + version lineage")
body("14 patch-note files (PATCH-NOTES-v7.5.10.md … PATCH-NOTES-v7.5.23.md) and 14 per-version build scripts "
     "(build_v7510.sh … build_v7523.sh) are included in the source zip. Each build script stages the previous "
     "version's zip, overlays the current engine + HTML + patch notes, strips caches, and re-zips. The latest "
     "shipped build is AutoHire-v7.5.23.zip (download/). The arc: v7.5.10–13 corrective source + CLI removal "
     "+ E2E; v7.5.14–18 diagnostics + launcher; v7.5.19 concurrent search; v7.5.20 force-restart; v7.5.21–22 "
     "API-key diagnostics; v7.5.23 retired-model fix.")

doc.save(OUT)
print(f"saved: {OUT}")
import os
print(f"size: {os.path.getsize(OUT)} bytes")
