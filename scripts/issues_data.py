"""Shared issues data for the AutoHire QA audit (v7.5.10 → v7.5.23).
Source of truth: scripts/PATCH-NOTES-v7.5.*.md (read in full this session).
Each entry = one user-raised issue → root cause → fix → verification.
"""

ISSUES = [
    {
        "version": "v7.5.10", "phase": "Corrective source",
        "issue": "Initial delivered source had scoring-safety gaps and a hardcoded v1 resume engine; user needed a corrected, production-ready source.",
        "root_cause": "Earlier v1/v2 engine used hardcoded logic and leaked scoring (fake zeros on failure, no transferable-skills bridge).",
        "fix": "Corrective source drop: smart / transferable-skills tailoring (evaluator rule 9 + tailoring panel), eval-v3 cache with cached-failure self-heal, SQLite startup purge of stale hard-failure rows, Deep Search uses the selected resume (no forced re-upload).",
        "files": "evaluate_candidate.py, candidate_profile.py, AutoHire.html",
        "verification": "py_compile + smoke tests", "status": "Fixed",
    },
    {
        "version": "v7.5.11", "phase": "Corrective source + security",
        "issue": "Security concerns (open bind / CORS) and 'z-ai CLI not found' on PATH.",
        "root_cause": "Server bound a wildcard interface with open CORS; the z-ai CLI was not resolvable on the user's PATH.",
        "fix": "Loopback bind (127.0.0.1), no wildcard CORS, Host/Origin validation on every request, POST-only /refresh; PATH-hardening resolver for the CLI.",
        "files": "server.py, candidate_profile.py",
        "verification": "smoke tests (loopback enforced, GET /refresh → 405)", "status": "Fixed",
    },
    {
        "version": "v7.5.12", "phase": "CLI removal",
        "issue": "'RuntimeError: z-ai CLI not found' — the user's Windows machine has Python but NO Node.js / npm / z-ai CLI.",
        "root_cause": "Deep Match's evaluation path called the z-ai CLI via subprocess. v7.5.10/11 PATH-hardening could not help — there was nothing on the machine to find.",
        "fix": "Removed the CLI dependency entirely. zai_chat(system, user) calls the Z.ai chat-completions HTTP API directly (stdlib urllib, no new dependency). Both _call_llm functions rerouted. Failed evals no longer render as fake zero-score matches (evaluation_status='failed', matchScore=null). Server-side _load_env reads .env at startup; key never sent to the browser.",
        "files": "candidate_profile.py, evaluate_candidate.py, server.py, AutoHire.html, .env.example",
        "verification": "py_compile + smoke (BUT the E2E run in v7.5.13 found the fake-zero bug survived — see v7.5.13)", "status": "Fixed (incomplete — see v7.5.13)",
    },
    {
        "version": "v7.5.13", "phase": "Fake-zero fix + E2E",
        "issue": "An end-to-end run revealed failed evaluations STILL showed '0 · Low Fit / Skip' cards — the exact complaint v7.5.12 was meant to fix.",
        "root_cause": "evaluate_candidate.evaluate() ran its full scoring post-processing on EVERY result, including _fallback_result — so the failed markers (matchScore=null) were silently clobbered back to matchScore=0. The worker's own except block also built a fake-zero result. The v7.5.12 unit smoke test missed this because it called _fallback_result() directly, not through evaluate(). Live mode also still used the CLI for web_search.",
        "fix": "evaluate() returns _fallback_result EARLY, before post-processing, when the LLM call fails (failed markers survive). Worker except emits failed markers too. zai_function(name, args) added (POST {base}/functions/invoke) and web_search rerouted to it — the last CLI call migrated, so BOTH pool and live modes are CLI-free.",
        "files": "evaluate_candidate.py, server.py, candidate_profile.py",
        "verification": "Full E2E 27/27 PASS — real mock Z.ai server, 10 jobs found/evaluated, every result matchScore a positive int (88..71), ZERO fake zeros, failed path → all 10 'failed' (matchScore=null, never 0), 13 LLM calls via HTTP (ZERO CLI subprocess).", "status": "Fixed + E2E-verified",
    },
    {
        "version": "v7.5.14", "phase": "Diagnostics",
        "issue": "'ZAI_API_KEY is not set' surfaced only as a failed Deep Match card — the user couldn't see what was wrong.",
        "root_cause": "No visibility into the key-loading state at startup or from the browser.",
        "fix": "Startup console log prints 'ZAI_API_KEY: loaded (N chars) from /path' OR 'NOT SET' + the exact path checked + whether the file is missing vs present-but-empty + the one-line fix. GET /api/config returns a key fingerprint without exposing the value. zai_chat/zai_function errors now name the absolute .env path + the two common mistakes (copied .env.example with no key; .env in the wrong folder).",
        "files": "server.py, candidate_profile.py",
        "verification": "smoke (startup log + /api/config + precise failed-eval error)", "status": "Fixed",
    },
    {
        "version": "v7.5.15", "phase": "Launcher",
        "issue": "'can't open file' / '#' not recognized errors — the user ran python from the wrong folder (home folder) and cmd doesn't understand # comments.",
        "root_cause": "User ran 'python scripts\\server.py' from C:\\Users\\<home> instead of inside the AutoHire folder; Windows cmd doesn't parse # comments (Linux/bash syntax); .env creation was manual.",
        "fix": "start-windows.bat double-click launcher: checks Python is installed, cd's to its own folder, verifies scripts\\server.py exists alongside, creates .env from .env.example, detects an empty ZAI_API_KEY and opens Notepad on .env with the exact line to edit, then starts the server.",
        "files": "start-windows.bat",
        "verification": "manual (double-click flow)", "status": "Fixed",
    },
    {
        "version": "v7.5.16", "phase": "Launcher self-test",
        "issue": "'curl: (7) Failed to connect' — the user had to type curl to check the server; nothing was listening on port 8000.",
        "root_cause": "No automated server-up check; the user had to manually run curl, which tests an already-up server (it cannot start one).",
        "fix": "Launcher spawns a self-test window that polls http://localhost:8000/api/config for ~12s and prints [OK] Server is running + the config, or [FAIL] + exactly how to start it. diagnose.bat added as a standalone double-click re-check.",
        "files": "start-windows.bat, diagnose.bat",
        "verification": "manual", "status": "Fixed",
    },
    {
        "version": "v7.5.17", "phase": "Launcher self-test",
        "issue": "'no self-test window appeared' — the v7.5.16 second window could fail to appear or close instantly before the user saw it.",
        "root_cause": "Two-window race: start-windows.bat spawned a separate self-test window via 'start diagnose.bat' before running the server; that window could fail to appear (user was on v7.5.15, which had no spawn line) or close instantly.",
        "fix": "Removed the second window entirely. The launcher does everything in the window the user double-clicked: ensures .env + key, starts the server in a background window, polls /api/config in the launcher window itself for ~16s, prints [OK]+config+opens browser, or [FAIL]+what to check.",
        "files": "start-windows.bat",
        "verification": "manual", "status": "Fixed",
    },
    {
        "version": "v7.5.18", "phase": "Launcher redesign",
        "issue": "'start-windows.bat opens a black window for a second then disappears, no HTML opens.'",
        "root_cause": "The v7.5.17 launcher was a 130-line batch file with :poll / :up labels and goto loops. Labels + goto are exactly the construct that breaks when a .bat has anything other than pristine CRLF line endings — an extractor or copy step can quietly mangle endings, cmd jumps off the end of the file, and the window flashes and vanishes.",
        "fix": "All logic moved to Python. start-windows.bat is now 4 lines (cd, python start.py, unconditional pause) — no labels, no goto, no findstr, nothing for cmd to mis-parse; even if python crashes, pause holds the window. start.py (the Python launcher) ensures .env + key, starts the server in its own window, polls /api/config ~20s, prints [OK]/[FAIL]. run-server.bat (4 lines) for the visible server window.",
        "files": "start.py, start-windows.bat, run-server.bat",
        "verification": "manual (no flash-and-die)", "status": "Fixed",
    },
    {
        "version": "v7.5.19", "phase": "Job search hang",
        "issue": "'Deep Match has been searching jobs for 15+ minutes with no jobs.'",
        "root_cause": "The live job search ran 30 web_search calls SEQUENTIALLY, each with a 120-second timeout. 30 × 120s = up to 60 minutes of 'Search: running'. No concurrency, no progress feedback, no fail-fast — a few slow/stuck calls (or rate-limiting) dragged it out.",
        "fix": "(1) zai_function timeout cut 120s → 25s. (2) search_jobs now concurrent via ThreadPoolExecutor (up to 5 parallel) — 30 queries finish in ~5-10s instead of ~45s+. (3) Fail-fast: if the first 5 completed calls ALL fail and 0 jobs found, remaining calls are cancelled (returns in ~0.6s). (4) Live progress callback: search_jobs calls on_progress(done,total,ok,fails); server writes it as progress.searchDetail ('searching 7/30 · 1 failed'); the HTML shows it next to the status.",
        "files": "candidate_profile.py, job_search.py, server.py, AutoHire.html, 08_build_v2.py",
        "verification": "test_search_concurrency: 12 queries in 5.2s (4× speedup), fail-fast aborts in 0.6s", "status": "Fixed",
    },
    {
        "version": "v7.5.20", "phase": "Deployment trap",
        "issue": "'Every previous update didn't work' — including the v7.5.19 search fix. The user was NEVER running v7.5.19.",
        "root_cause": "start.py checked 'is a server already running on port 8000?' and if yes, REUSED that server and just opened the browser to it — it never restarted with the new code. So the user downloaded v7.5.19, double-clicked the launcher, the launcher found the old v7.5.18 server still alive, reused it, and Deep Match ran the OLD code (30 sequential calls, 120s timeout) → 15+ minute hang.",
        "fix": "(1) server.py has VERSION = '7.5.20'; /ping returns it; the evaluate-status response includes serverVersion; a loud startup banner prints the version. (2) start.py reads the local VERSION, asks the running server its version via /ping, and if the running server is OLDER, it kills it (graceful POST /shutdown, then taskkill/fuser on the port) and starts the new one. (3) A green version pill in the UI header (fetched from /ping on page load).",
        "files": "start.py, server.py, AutoHire.html",
        "verification": "test_force_restart: fake old v7.5.10 server on port 8000 → start.py detected v7.5.10 < v7.5.20, force-killed, started v7.5.20, /ping returns v7.5.20. + E2E 27/27.", "status": "Fixed + verified",
    },
    {
        "version": "v7.5.21", "phase": "API-key 401",
        "issue": "'RuntimeError: Z.ai API HTTP 401: {\"error\":{\"code\":\"401\",\"message\":\"token expired or incorrect\"}}' — the user's ZAI_API_KEY was expired; also a stale system env var could silently override .env.",
        "root_cause": "(1) _load_env() used os.environ.setdefault(k, v) — so a stale ZAI_API_KEY already set in the system environment (an old Windows env var, or a value leaked from a previous process) would WIN over .env. The user could paste a brand-new valid key, restart, and still send the OLD expired key → 401, with no clue why. (2) The key itself was genuinely expired.",
        "fix": "(1) _load_env() now uses os.environ[k] = v (override) — .env is the source of truth; a stale system env var can no longer silently win. (2) 'Validate key' button in the header + /api/validate-key endpoint (a 1-token test call to Z.ai) that reports valid / expired(401) / unset; runs automatically on page load. (3) Key fingerprint in /api/config now shows 'set (N chars, ends …AB12)' so the user can verify WHICH key the server loaded.",
        "files": "server.py, candidate_profile.py, AutoHire.html",
        "verification": "validate_zai_key() with a bad key → expired (401, real call, exact user message); no key → unset. _load_env override confirmed. E2E 27/27.", "status": "Fixed (key replacement is the user's step)",
    },
    {
        "version": "v7.5.22", "phase": "Vague badge",
        "issue": "'the tool is not able to validate the key' — the v7.5.21 Validate-key badge said '✗ request failed' for every problem, which doesn't tell the user why.",
        "root_cause": "The badge's failure message was too generic: any problem (old server, file://, expired key, network) showed the same '✗ request failed'.",
        "fix": "The badge now calls /ping FIRST to confirm the server is up and read its version, then calls /api/validate-key. It distinguishes: '✓ key valid (server vX)' / '✗ key expired (401) (server vX)' / '✗ key not set' / '✗ no endpoint (HTTP 404, server v7.5.20)' [= old server, the endpoint didn't exist before v7.5.21] / '✗ server not running' [= opened via file:// or crashed] / '✗ Z.ai unreachable' [= network].",
        "files": "AutoHire.html, 08_build_v2.py",
        "verification": "badge logic review (handles 404/network/401/valid) + E2E 27/27", "status": "Fixed",
    },
    {
        "version": "v7.5.23", "phase": "Retired model",
        "issue": "'Validate key ✗ http (server v7.5.20)' — the badge reported an http status + a misleading server version.",
        "root_cause": "THREE bugs: (1) VERSION was never bumped past '7.5.20' when shipping v7.5.21/v7.5.22, so /ping lied and the badge said '(server v7.5.20)' even on v7.5.22 code — the server was NOT old. (2) The 'http' status = Z.ai returned a non-401 HTTP error. The user's new key passes auth (no more 401), so the culprit is the MODEL: the default glm-4.6 is RETIRED (Z.ai docs now list glm-5.4 as the flagship). (3) validate_zai_key() couldn't tell a bad key from a bad model.",
        "fix": "(1) VERSION bumped to '7.5.23' (badge reports the real version). (2) Default model changed glm-4.6 → glm-5.4 everywhere (zai_chat, validate_zai_key, /api/config, .env.example, MODEL_VERSION cache labels). (3) validate_zai_key() now ISOLATES key vs model: on any non-401 HTTP error it retries the call with known-good models (glm-5.4, glm-5.2, glm-5.3-flash); if one succeeds it returns status='bad-model' with configured + suggest, and the badge shows '✗ model glm-4.6 → use glm-5.4' inline. If the key is bad it still says '✗ key expired (401)' (auth is checked before the model, so 401 short-circuits).",
        "files": "server.py, candidate_profile.py, evaluate_candidate.py, .env.example, AutoHire.html, 08_build_v2.py",
        "verification": "test_validate_v7523: bad key → expired (401, real call); simulated retired-model (valid key + glm-4.6 rejected, glm-5.4 works) → bad-model, suggest='glm-5.4', probe order [glm-4.6, glm-5.4]. VERSION=7.5.23; default glm-5.4 everywhere. E2E 27/27.", "status": "Fixed + verified",
    },
]

# Phase ordering for the summary
PHASES = [
    "Corrective source", "Corrective source + security", "CLI removal",
    "Fake-zero fix + E2E", "Diagnostics", "Launcher", "Launcher self-test",
    "Launcher redesign", "Job search hang", "Deployment trap",
    "API-key 401", "Vague badge", "Retired model",
]
