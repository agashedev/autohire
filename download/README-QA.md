# AutoHire — Complete Source + QA Audit Package (v7.5.23)

This zip contains the **COMPLETE project source** for AutoHire v7.5.23 — every
file under the project root, excluding only non-source (`.git/`, `skills/`,
runtime caches, logs). **871 files** across `backup/`, `scripts/`, `download/`, `data/`,
`upload/`, `docs/`, and root config. Nothing was cherry-picked out.

## Top-level contents (complete)

| Dir / file | Files | What it is |
|---|---|---|
| `backup/` | 482 | Pre-patch source snapshots — 4 checkpoints (`pre_deepmatch_20261126`, `v13_baseline_20261124`, `v14_sections_pre_patch_20261124`, `v15_scoring_pre_patch_20261124`), each a full `scripts/`+html snapshot taken before a major change. Lets an auditor diff the before/after of each fix. |
| `scripts/` | 120 | **ALL engine source** (server.py, candidate_profile.py, evaluate_candidate.py, job_search.py, jd_fetch.py, candidate_profile_manager.py), the launcher trio (start.py, start-windows.bat, run-server.bat), the E2E + mocks (run_e2e_v7513.py, mock_zai_server.py, _fake_old_server.py), all unit tests (test_validate_v7523.py, test_force_restart.py, test_search_concurrency.py, test_selfheal.py, …), the v2 HTML builder (08_build_v2.py), the **14 patch notes** (PATCH-NOTES-v7.5.10.md … v7.5.23.md), the **14 build scripts** (build_v7510.sh … build_v7523.sh), the legacy v1–v13 batch pipeline (01_search_jobs.py … 06_word.py, 10/14/17_tailor*.py, …), and the JS audit/leak-check tools (audit_complete.js, *_check.js, 31_srikant_leak_check.js, …). |
| `download/` | 50 | `AutoHire.html` (the live single-file dashboard), **all 16 build zips** (AutoHire-app.zip + v7.5.10→v7.5.23 + v13_source, the full version lineage), the spec/audit docs (.docx/.pdf), screenshots, the JSON run logs (sakshi/shruti/srikant_evaluation.json, …), the launchers, **+ this audit's report** (AutoHire-QA-Audit-v7.5.23.docx/.pdf) **+ the issues log** (AutoHire-Issues-Log-v7.5.23.xlsx). |
| `data/` | 188 | Sample resumes (resume_sakshi/shruti/srikant.txt), **80 JD text files** (data/jd/), scraped HTML, result JSON (ranked_jobs.json, evaluations.json, company_briefs*.json, tailored_resumes.json, …). |
| `upload/` | 24 | Third-party input staging + the v7.5.11 integration QA report (INTEGRATION-QA-REPORT-v7.5.11.md). |
| `docs/` | 1 | `AutoHire_Automated_Search_Spec.md` — the spec. |
| root | 6 | `.env`, `.env.example`, `.gitignore`, `requirements.txt`, `start.sh`, `start.bat`. |

## The audit artefacts (in `download/`)

- **AutoHire-QA-Audit-v7.5.23.docx** / **.pdf** — the 13-page audit report (overview, architecture + endpoint table, file inventory, the full issues narrative, test coverage, QA steps, known limitations).
- **AutoHire-Issues-Log-v7.5.23.xlsx** — the 14-issue log as a filterable spreadsheet (Version · Phase · Issue · Root cause · Fix · Files · Verification · Status) + a "By Phase" summary.
- **README-QA.md** — this guide.

## Excluded (non-source only)

- `.git/` — version-control internals (89 MB).
- `skills/` — the agent's skill files (gitignored, not AutoHire source).
- `__pycache__/` + `*.pyc` — Python bytecode cache.
- `.eval_cache/` + `.taskstore/` — runtime LLM-output cache + the SQLite DB (runtime state, not source; may hold candidate data).
- `*.log` — runtime logs.

## Current state (v7.5.23)

- **E2E test: 27/27 PASS** (run_e2e_v7513.py against a mock Z.ai server).
- **VERSION = 7.5.23**; default model **glm-5.4** everywhere (glm-4.6 is retired).
- The single remaining **user-side** step: paste a valid `ZAI_API_KEY` + set
  `ZAI_MODEL=glm-5.4` in `.env`. The Validate-key badge confirms both work.

## How to run the QA

### 1. Unit tests (self-contained — no Z.ai key needed)

```bash
python3 scripts/test_validate_v7523.py      # key-vs-model isolation
python3 scripts/test_force_restart.py       # launcher force-restarts an old server
python3 scripts/test_search_concurrency.py  # concurrent search + fail-fast
python3 scripts/test_selfheal.py            # cached-failure self-heal
```

### 2. End-to-end test (needs the v7.5.23 build zip + the mock server)

```bash
# the runner points at download/AutoHire-v7.5.23.zip (in this package)
sed 's#AutoHire-v7.5.12-Corrected-Source.zip#AutoHire-v7.5.23.zip#g' \
    scripts/run_e2e_v7513.py > /tmp/run_e2e_v7523.py
python3 /tmp/run_e2e_v7523.py
```

Expected: `CHECKPOINTS: 27/27 PASSED`.

### 3. Live run (needs a real ZAI_API_KEY)

1. `cp .env.example .env` (next to `scripts/`).
2. Edit `.env`: `ZAI_API_KEY=<your key>` (https://z.ai/manage-apikey/apikey-list) + `ZAI_MODEL=glm-5.4`.
3. `python3 scripts/server.py` → open http://localhost:8000.
4. The **Validate-key** badge should read `✓ key valid (server v7.5.23)`.
5. Upload a resume → Deep Match → ranked results.

## The issues log (14 user-raised issues, v7.5.10 → v7.5.23)

Full detail in the xlsx + in §6 of the docx; primary source is the 14
`scripts/PATCH-NOTES-v7.5.*.md` files. One-line each:

| Ver | Issue |
|---|---|
| v7.5.10 | Initial source had scoring-safety gaps + hardcoded v1 engine → corrective source. |
| v7.5.11 | Security (open bind/CORS) + CLI not on PATH → loopback bind, Host/Origin validation. |
| v7.5.12 | "RuntimeError: z-ai CLI not found" (no Node.js/npm) → removed CLI; zai_chat() HTTP. |
| v7.5.13 | Failed evals STILL showed 0/Low-Fit → evaluate() early-return; E2E 27/27. |
| v7.5.14 | "key not set" only showed as failed card → startup log + /api/config. |
| v7.5.15 | "can't open file" / # not recognized → start-windows.bat launcher. |
| v7.5.16 | "curl: (7) Failed to connect" → launcher self-test window. |
| v7.5.17 | "no self-test window appeared" → self-test in the launcher window. |
| v7.5.18 | "black window flashes + dies" → all logic in Python (start.py). |
| v7.5.19 | "searching jobs 15+ min" → concurrent + fail-fast + live progress. |
| v7.5.20 | "every update didn't work" → launcher force-restarts old server on upgrade. |
| v7.5.21 | "HTTP 401 token expired" → _load_env override + Validate-key button. |
| v7.5.22 | "can't validate key" (vague badge) → self-diagnosing badge. |
| v7.5.23 | "✗ http (server v7.5.20)" → VERSION bump + glm-4.6→glm-5.4 + key-vs-model isolation. |
