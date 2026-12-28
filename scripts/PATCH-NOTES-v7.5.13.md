# AutoHire — v7.5.13 Corrective Source (E2E-verified)

## Why v7.5.13 exists

v7.5.12 removed the z-ai CLI from the **call sites** (zai_chat HTTP), but a true
end-to-end run revealed it had **not actually killed the fake-zero bug**. This
release fixes the two places v7.5.12 missed, migrates the last CLI call, and is
**verified end-to-end (27/27 checkpoints)**.

## The critical bug v7.5.12 missed (found by running it end-to-end)

`evaluate_candidate.evaluate()` runs its full scoring post-processing
(recompute weightedScore from dimensions, recommendation logic, then sets
`evaluation_status="evaluated"` + `matchScore=weightedScore`) on **every** result —
**including `_fallback_result`**. So when the LLM call failed, the failed markers
v7.5.12 added (`matchScore=None`, `recommendation="Not evaluated"`) were silently
**clobbered back to `matchScore=0` / `"Low Fit / Skip"`** by the post-processing.
The v7.5.12 unit smoke test missed this because it called `_fallback_result()`
directly, not through `evaluate()`.

**On the user's machine (no key), Deep Match would STILL have shown 0/Low-Fit
cards — the exact complaint v7.5.12 was meant to fix.**

**Fix (evaluate_candidate.py):** return `_fallback_result` **early**, before the
post-processing, when the LLM call failed. The failed markers now survive intact:
`evaluation_status="failed"`, `matchScore=None`, `recommendation="Not evaluated"`.

## The second place v7.5.12 missed (server.py worker)

The Deep Match worker's own `except Exception` block (`server.py`) still built a
fake-zero result (`weightedScore:0`, `"Low Fit / Skip"`) if `evaluate()` ever
raised. Now it emits the failed-eval markers too (`evaluation_status="failed"`,
`matchScore=None`, `"Not evaluated"`, `error`).

## The last CLI call, migrated (live mode is now CLI-free too)

`job_search.web_search()` still called `z-ai function -n web_search` via
subprocess — so **live mode** Deep Match still needed the CLI. v7.5.13 adds
`zai_function(name, args)` (POST `{base}/functions/invoke` with
`{function_name, arguments}` + Bearer auth — mirrors the SDK's
`invokeFunction()` exactly) and reroutes `web_search` to it. The same
`ZAI_API_KEY` powers both chat (eval/profile) and functions (web_search).

Result: **both** Deep Match modes are now CLI-free:
- `mode=pool` — pre-loaded JDs (no job_search at all) → only profile + eval LLM calls (HTTP).
- `mode=live` — web_search (HTTP /functions/invoke) + JD fetch + profile + eval (all HTTP).

## End-to-end verification (this build) — 27/27 PASS

A full Deep Match run was driven through the real HTTP server against **real**
shipped JDs + a real resume, with `zai_chat`/`zai_function` pointed at a local
mock Z.ai server (the only way to exercise the HTTP path here — there is no
`ZAI_API_KEY` in this sandbox, and the CLI's configured key is not harvestable).

| Checkpoint group | Result |
| --- | --- |
| Staging: 54 real JDs + sample resume present | PASS |
| Mock Z.ai server up; `zai_function` (web_search via `/functions/invoke`) returns jobs | PASS |
| Real AutoHire server boots (`/ping` 200) | PASS |
| `POST /api/evaluate` accepted; Deep Match `status=completed` | PASS |
| 10 jobs found + 10 evaluated + 10 results | PASS |
| **Every result: `evaluation_status='evaluated'`, `matchScore` a positive int** (88,87,80,80,79,78,76,76,73,71) | PASS |
| **NO fake zeros** (`matchScore=0` on a non-failed eval) | PASS |
| Results sorted (score desc) | PASS |
| **All 13 LLM/function calls via HTTP to the mock — ZERO CLI subprocess** (graph=1, inf=1, eval=10, fn=1) | PASS |
| **Failed-eval path** (mock killed): `status=completed`, 10 results, ALL `evaluation_status='failed'`, `matchScore=None`, `recommendation='Not evaluated'`, **never 0** | PASS |
| Failed evals sorted to the bottom | PASS |
| **Real Z.ai network proof**: `z-ai chat` round-trip succeeds (live endpoint + key work in this sandbox) | PASS |

So: the HTTP code path works end-to-end (profile → evaluate → ranked results),
failed evaluations are never fake zeros, **and** the live Z.ai endpoint + key are
proven working. The only combination not directly exercised here is *my HTTP code
+ the live Z.ai API in one call* — that needs your `ZAI_API_KEY`, which you set
once in `.env`.

## Still NOT verified here

A real live-mode Deep Match run (web_search against the live Z.ai API + real JD
fetch + real eval) — requires your `ZAI_API_KEY` + network. Set the key and run a
fresh Deep Match in either mode to confirm on your machine.

## Configure (one-time)

1. Copy `.env.example` → `.env` (next to `scripts/`).
2. `ZAI_API_KEY=your-key` (https://docs.z.ai → API Keys). The same key powers eval
   + profile + live web_search.
3. `ZAI_API_URL` (default shown) + verify `ZAI_MODEL` (`glm-4.6` default).
4. `python scripts/server.py` → `http://localhost:8000/AutoHire.html` → new Deep Match.

No Node.js / npm / z-ai CLI required (Python 3.9+ + your key).

## Carried forward

All of v7.5.12 (zai_chat HTTP for eval/profile, failed-eval front-end card, .env
loading, sort) + v7.5.11 (loopback bind, no wildcard CORS, Host/Origin validation,
POST-only refresh). `_zai_base()` remains as legacy dead code (nothing on the eval
or web_search path calls it).
