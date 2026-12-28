# AutoHire — v7.5.11 Corrective Source

## What this release is

AutoHire v7.5.11 is the **Python 3 + single-file HTML** line, continuing directly
from v7.5.10. It carries forward every fix from v7.5.10 (the hardened z-ai CLI
resolver, smart/transferable-skills tailoring, Deep Search using the selected
resume, the eval-v3 + self-heal + SQLite startup purge) and adds **local-server
security hardening** so the companion server is safe to run on a developer
machine.

> **Stack note (unchanged from v7.5.10):** the v7.5.x Python+HTML line and the
> v7.5.9 Next.js/TypeScript dashboard are different stacks implementing the same
> AutoHire features. This package is not a drop-in patch for the Next.js source.

## What changed in v7.5.11 (security hardening)

The companion server (`scripts/server.py`) is a local desktop app; it should not
be reachable from other machines or browser origins. v7.5.11 enforces that:

1. **Loopback-only bind.** `ThreadingHTTPServer(("127.0.0.1", port), Handler)` —
   the server now listens on loopback only, not `0.0.0.0`. No other machine on
   the LAN can reach it.
2. **Wildcard CORS removed.** The previous `Access-Control-Allow-Origin: *`
   headers (and the permissive `Access-Control-Allow-Headers: *`) were deleted
   from `_send()` and `do_OPTIONS()`. `do_OPTIONS()` now returns `405`.
3. **Host / Origin validation.** A new `_local_request_allowed()` guard runs at
   the top of `do_GET()` and `do_POST()`: it rejects any request whose `Host` is
   not `localhost`/`127.0.0.1`, and any request whose `Origin` (when present) is
   not `http://localhost` or `http://127.0.0.1`. Non-local requests get `403`.
4. **Refresh is POST-only.** `/refresh` was moved from `GET` to `POST` (it
   triggers a side-effecting ~5-minute pipeline). `GET /refresh` now returns
   `405 "use POST /refresh"`. The front-end refresh button was updated to
   `fetch("/refresh", {method:"POST",…})`.

Also corrected: the server's startup help text now accurately says
`Refresh: POST /refresh` (the v7.5.11 build it was derived from still printed
`GET /refresh` there — a minor inconsistency now fixed).

## What is carried forward from v7.5.10 (unchanged)

- **z-ai CLI resolver** (`_zai_base()` in `candidate_profile.py`): finds z-ai via
  PATH, then the standard npm-global locations (`%AppData%\npm`, etc.), then
  `npm config get prefix`, then `npx --yes z-ai`. The clear install+PATH+restart
  error is raised only as a last resort.
- **Smart / transferable-skills tailoring** in `evaluate_candidate.py` +
  the front-end "Smart fit & tailoring" panel.
- **Deep Search uses the selected resume** (no forced re-upload).
- **Stale-failure purge**: eval-v3 cache + cached-failure self-heal + SQLite
  startup purge.

## Run it (3 steps)

1. `npm i -g z-ai-web-dev-sdk`
2. `z-ai --help` — confirm the terminal sees it. If not, `npm config get prefix`,
   add that folder to PATH, reopen the terminal.
3. Extract this zip, then from that z-ai-visible terminal run
   `python scripts/server.py` → open `http://localhost:8000/AutoHire.html` →
   start a **new** Deep Match run.

The server now binds to 127.0.0.1 only; if you previously reached it from
another device on your LAN, that will no longer work by design.

## Verification (this build)

- Python syntax compile of all engine modules: passed.
- Server startup on a test port: passed.
- `GET /ping`: 200 JSON.
- `GET /refresh`: 405 (refresh is POST-only).
- External `Origin` header: 403.
- Invalid `POST /api/evaluate` (no multipart): 400.
- Front-end refresh button calls `POST /refresh`.

## Still NOT verified here

A real z-ai evaluation on your Windows machine (requires your local npm install
+ API access), live-search yield, and the three-resume regression against an
identical JD set. These remain the P0/P1 items for the next release.
