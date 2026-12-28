# AutoHire — v7.5.12 Corrective Source

## The fix you asked for: Deep Match no longer needs Node.js, npm, or the z-ai CLI

The root cause of "RuntimeError: z-ai CLI not found" was structural: your Windows
machine has Python but **no Node.js / npm / z-ai CLI**, and Deep Match's
evaluation path called the z-ai CLI via `subprocess`. The v7.5.10/v7.5.11
PATH-hardening could not help — there was nothing on the machine to find.

**v7.5.12 removes the CLI dependency entirely.** Deep Match now calls the Z.ai
chat-completions HTTP API directly from Python (stdlib `urllib` only — no new
dependency, no Node.js, no npm, no CLI). This is the targeted fix you described.

## What changed

1. **`zai_chat(system, user)` in `candidate_profile.py`** — a direct HTTP POST to
   the Z.ai API (`https://api.z.ai/api/paas/v4/chat/completions` by default) with
   `Authorization: Bearer $ZAI_API_KEY`. Returns the assistant message text. The
   response shape (`choices[0].message.content`) is identical to what the CLI
   wrote, so the rest of the evaluation pipeline is unchanged. Clear, actionable
   errors for: missing key, HTTP error (with status + body), non-JSON, wrong
   shape, or an API-level `{error: ...}`.

2. **Both `_call_llm` functions rerouted** — `candidate_profile._call_llm` and
   `evaluate_candidate._call_llm` now call `zai_chat()` instead of
   `subprocess.run(_zai_base() + ["chat", ...])`. The z-ai CLI / `_zai_base()`
   resolver is no longer on the evaluation path. (`_zai_base()` is retained as a
   harmless legacy helper; nothing on the eval path calls it.)

3. **Failed evaluations are no longer fake zero-score matches.** A technical
   failure (bad key, wrong model, network) now produces:
   - `evaluation_status: "failed"`
   - `matchScore: null` (never `0` for a technical failure)
   - `recommendation: "Not evaluated"`
   - `error: "<the reason>"`
   
   A successful evaluation produces `evaluation_status: "evaluated"` +
   `matchScore: <weightedScore>`. The server sorts failed evals to the bottom.

4. **Front end renders failed evals distinctly.** `dmRenderJob()` now shows a
   `—` score + a grey "Not evaluated" badge + the error text + a fix hint, instead
   of a misleading "0 · Low Fit / Skip" card.

5. **Server-side env config.** `server.py` loads `ROOT/.env` at startup
   (`_load_env()`, no dotenv dependency) so the engine sees `ZAI_API_KEY` /
   `ZAI_API_URL` / `ZAI_MODEL`. The key is server-side only — it is **never** sent
   to or readable from `AutoHire.html`. A new `.env.example` documents the three
   variables.

## Configure it (one-time, on the server machine)

1. Copy `.env.example` to `.env` (next to `scripts/`).
2. Set `ZAI_API_KEY=` to your Z.ai API key (get one at https://docs.z.ai → API Keys).
3. Leave `ZAI_API_URL` as-is. Verify `ZAI_MODEL` (`glm-4.6` default) against your
   account's available models — if it's wrong, Deep Match will show
   "Not evaluated (error: …)" with the API's message, **not** a fake zero.
4. Restart the server.

## Run it

1. Extract this zip.
2. Create `.env` with your `ZAI_API_KEY` (see above).
3. `python scripts/server.py` → open `http://localhost:8000/AutoHire.html` →
   start a **new** Deep Match run.

**No Node.js / npm / z-ai CLI install is required anymore.** Python 3.9+ alone is
enough (plus your Z.ai API key).

## Carried forward from v7.5.10 / v7.5.11 (unchanged)

- Smart / transferable-skills tailoring (evaluator rule 9 + tailoring panel).
- Deep Search uses the selected resume (no forced re-upload).
- eval-v3 cache + cached-failure self-heal + SQLite startup purge.
- v7.5.11 security hardening: loopback bind (`127.0.0.1`), no wildcard CORS,
  Host/Origin validation, POST-only refresh.

## Verification (this build)

- `py_compile` of all 6 engine modules: passed.
- Server boots cleanly with no `.env` (`_load_env` returns gracefully); `/ping`
  200, `/AutoHire.html` 200, `GET /refresh` 405 (security retained).
- `zai_chat()` with no `ZAI_API_KEY`: raises a clear RuntimeError naming the key
  + the `.env` fix.
- `_fallback_result()`: returns `evaluation_status="failed"`, `matchScore=None`,
  `recommendation="Not evaluated"`, `error` set, `adjustedFitScore=None`.
- Sort key: failed evals sort last, eligible first, score descending.

## Still NOT verified here

A real end-to-end Deep Match run against your Z.ai account (requires your
`ZAI_API_KEY` + a valid model name + network access). Set the key + run a fresh
Deep Match to confirm. If the model name is wrong, the failed-eval card will tell
you the API's exact error.
