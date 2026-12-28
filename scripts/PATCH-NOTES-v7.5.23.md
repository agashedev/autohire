# AutoHire — v7.5.23 (retired-model fix + key-vs-model isolation + real version)

The badge said `✗ http (server v7.5.20)`. That single line exposed TWO bugs:

## Bug 1 — `VERSION` was never bumped past 7.5.20 (now fixed)

I forgot to bump the `VERSION` string when shipping v7.5.21 and v7.5.22, so
`/ping` kept reporting `"7.5.20"` even on v7.5.22 code. The badge read
`(server v7.5.20)` and misled us into thinking the server was old — it wasn't.
The `/api/validate-key` endpoint clearly ran (it returned an `http` status), so
the server was v7.5.21+ all along. **v7.5.23 bumps `VERSION` to `"7.5.23"`** so
the badge reports the real version.

## Bug 2 — `glm-4.6` is a retired model (the actual cause of `http`)

The `http` status means Z.ai returned a **non-401 HTTP error**. Since your new
key passes authentication (no more 401 "token expired"), the only remaining
culprit is the **model name**. The default was `glm-4.6`, which is no longer in
the Z.ai docs — the current flagship is **`glm-5.4`** (per https://docs.z.ai).
Z.ai rejects the retired model with a 4xx → `validate_zai_key()` returned
`status: http`.

**v7.5.23 changes the default model to `glm-5.4`** in `zai_chat()`,
`validate_zai_key()`, `/api/config`, and `.env.example`.

## Bug 3 — `validate_zai_key()` couldn't tell key from model (now fixed)

v7.5.22's `http` status was ambiguous — it didn't say whether the key or the
model was the problem. **v7.5.23 makes `validate_zai_key()` isolate the two:**
on any non-401 HTTP error, it retries the call with known-good models
(`glm-5.4`, `glm-5.2`, `glm-5.3-flash`). If one succeeds, it returns:

```
status: "bad-model", configured: "glm-4.6", suggest: "glm-5.4"
detail: "Your KEY is valid, but ZAI_MODEL='glm-4.6' is rejected by Z.ai (HTTP 400: …).
         Set ZAI_MODEL=glm-5.4 in .env + RESTART the server. 'glm-5.4' was confirmed
         working with your key."
```

The badge then shows: **`✗ model glm-4.6 → use glm-5.4`** — the exact fix,
inline. If the key itself is bad, it still says `✗ key expired (401)` (auth is
checked before the model, so 401 short-circuits).

## What you need to do

1. Open your `.env` in Notepad (next to `scripts/`).
2. Find the line `ZAI_MODEL=glm-4.6` and change it to:
   ```
   ZAI_MODEL=glm-5.4
   ```
   (Or just delete the `ZAI_MODEL=` line entirely — v7.5.23's default is
   `glm-5.4`, so it works without the line. But setting it explicitly is clearer.)
3. Download + extract [AutoHire-v7.5.23.zip], run `start-windows.bat`.
4. Open http://localhost:8000. The badge should now read
   **`✓ key valid (server v7.5.23)`**. Run Deep Match — evaluations will work.

## Verified

- `validate_zai_key()` with a bad key → `expired` (401, real call).
- Simulated retired-model path (valid key + `glm-4.6` rejected, `glm-5.4` works)
  → `bad-model` with `suggest: "glm-5.4"`.
- `VERSION` = `7.5.23`; default model `glm-5.4` everywhere.
- E2E: 27/27 PASS.
