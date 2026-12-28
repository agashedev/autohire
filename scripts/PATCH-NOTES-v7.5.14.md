# AutoHire — v7.5.14 (diagnostics for the ZAI_API_KEY config step)

No engine logic change — v7.5.13's end-to-end-verified evaluation path is
unchanged (still 27/27 PASS). This release makes the "ZAI_API_KEY is not set"
failure self-diagnosing, so you can see exactly what's wrong in seconds instead
of as a failed Deep Match card.

## What's new

1. **Startup console log** — when the server boots, it prints one of:
   - `ZAI_API_KEY: loaded (N chars) from /path/to/.env`
   - `ZAI_API_KEY: NOT SET — Deep Match evaluations will fail.` + the exact path
     checked + whether the file is missing vs. present-but-empty + the one-line fix.
   This runs even when `.env` doesn't exist at all.

2. **`GET /api/config`** — a browser-curlable check that returns (without ever
   exposing the key value):
   ```json
   {"zai_api_key": "set (25 chars)" | "NOT SET — edit .env + restart",
    "zai_api_url": "https://api.z.ai/api/paas/v4/chat/completions",
    "zai_model": "glm-4.6"}
   ```

3. **Precise error in the failed-eval card** — `zai_chat()`/`zai_function()` now
   name the absolute `.env` path the server checked, and call out the two common
   mistakes: a copied `.env.example` still has `ZAI_API_KEY=` with no key, or
   `.env` is in the wrong place (it sits **next to** `scripts/`, not inside it).

## The fix for "ZAI_API_KEY is not set" (the actual user step)

1. Get a key: https://docs.z.ai → API Keys.
2. In the `AutoHire/` folder (the one **containing** `scripts/`), create a file
   named exactly `.env` with one line: `ZAI_API_KEY=your-actual-key` (no quotes,
   no spaces around `=`). The shipped `.env.example` is a template — copying it
   isn't enough; you must fill in the key.
3. **Restart the server** (it reads `.env` only at startup). The console should
   now print `ZAI_API_KEY: loaded (N chars)`.
4. Confirm from a browser: `http://localhost:8000/api/config` → `"set (N chars)"`.
5. Re-run Deep Match — you'll get real scores.

If the startup log says "file does not exist", `.env` is in the wrong folder. If
it says "file exists but ZAI_API_KEY is empty", you copied `.env.example` without
filling in the key.

## Carried forward

All of v7.5.13 (the evaluate() early-return fix that killed the fake-zero clobber,
worker except fix, web_search via HTTP, 27/27 E2E) + v7.5.12 + v7.5.11.
