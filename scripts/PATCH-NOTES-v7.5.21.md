# AutoHire — v7.5.21 (API-key diagnostics + the stale-env-var fix)

v7.5.20's deployment fix worked: the launcher now force-restarts the old server,
and you confirmed it — Deep Match now completes the **Search** step and finds
jobs (you saw "5/10 jobs evaluated", "Search: completed"). The new error is
different and unambiguous:

```
RuntimeError: Z.ai API HTTP 401: {"error":{"code":"401","message":"token expired or incorrect"}}
```

**Your ZAI_API_KEY is expired or incorrect.** This is not a code bug in the
search/eval engine — the key Z.ai receives is rejected. There are two ways that
happens, and v7.5.21 fixes/diagnoses both.

## Cause 1 — a stale system environment variable was overriding .env (now fixed)

`_load_env()` used `os.environ.setdefault(k, v)`. `setdefault` means: if
`ZAI_API_KEY` is **already set in the system environment** (e.g. an old Windows
env var you set once, or a value leaked from a previous process), **.env does
not override it**. So you could paste a brand-new valid key into .env, restart
the server, and still send the OLD expired key → 401, with no clue why.

**Fix:** `_load_env()` now uses `os.environ[k] = v` (override). **.env is the
source of truth** — a stale system env var can no longer silently win.

## Cause 2 — the key in .env is genuinely expired (diagnosed, you must replace it)

If the key itself is expired, no code change can revive it. You need a new one.
v7.5.21 adds a one-click check so you know **before** running a full Deep Match:

- **"Validate key" button** in the header (next to the live indicator). It
  POSTs to a new `/api/validate-key` endpoint that makes a 1-token test call to
  Z.ai and reports back. It also **runs automatically on page load**, so the
  badge shows the key status the moment you open AutoHire:
  - `✓ key valid` — green. Evaluations will work.
  - `✗ key expired (401)` — red. Your key is bad; replace it.
  - `✗ key not set` — red. .env has no key.
- **Key fingerprint in /api/config** — now shows `set (N chars, ends …AB12)`
  instead of just the length, so you can verify WHICH key the server actually
  loaded (catches "I edited .env but the server is still holding the old one").

Verified by reproducing your exact error: with a bad key,
`validate_zai_key()` returns `status=expired, detail="HTTP 401 — token expired
or incorrect. {"error":{"code":"401","message":"token expired or incorrect"}}"`.

## What you need to do

1. **Get a valid key** at https://docs.z.ai → API Keys (your current one is
   expired — the 401 message says so explicitly).
2. Put it in `.env` (the file next to `scripts/`, NOT inside it):
   ```
   ZAI_API_KEY=your-new-key-here
   ```
3. Download + extract **AutoHire-v7.5.21.zip**, double-click `start-windows.bat`.
   The launcher will detect the running v7.5.20 server is older → force-restart
   on v7.5.21 (which also reloads the new .env).
4. Open AutoHire. The **"Validate key"** badge in the header should now read
   `✓ key valid`. If it still says `✗ key expired (401)`, the new key is also
   bad — re-check you copied the whole key with no spaces/quotes.
5. Run Deep Match. Evaluations will now succeed and the dashboard will populate
   with match scores.

## Carried forward

Everything from v7.5.20 (force-restart launcher, version stamp, header badge) and
v7.5.19 (concurrent job search, 25 s per-call cap, fail-fast, "searching X/30…"
counter).

## Verified

- `validate_zai_key()` with a bad key → `expired` (401, exact user message);
  with no key → `unset`. Real call to api.z.ai confirmed.
- `_load_env` override: .env now always wins over a stale system env var.
- E2E: 27/27 PASS.
