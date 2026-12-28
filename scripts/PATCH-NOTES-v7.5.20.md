# AutoHire — v7.5.20 (the real fix: launcher now force-restarts the old server on upgrade)

This fixes the actual reason every previous update "didn't work" for you —
including the v7.5.19 search fix. **You were never running v7.5.19.** The launcher
was silently reusing your old server.

## Root cause (the deployment trap)

`start.py` checked "is a server already running on port 8000?" and if yes, it
**reused that server and just opened the browser to it** — it never restarted
with the new code. So the sequence that trapped you:

1. You ran v7.5.18 → a server started in the "AutoHire server - keep open" window.
2. You downloaded v7.5.19, extracted it, double-clicked `start-windows.bat`.
3. The launcher found your old v7.5.18 server still alive on port 8000 → reused it
   → opened the browser to the **old** server.
4. Deep Match ran the **old** v7.5.18 code (30 sequential web_search calls, 120 s
   timeout each) → 15+ minute hang, no "searching X/30" counter, no jobs.

The server window showed only the browser polling (`GET /api/evaluate/status/…`
repeating) because the old server was serving the old code — my fix never loaded.

## The fix (v7.5.20)

1. **The server now reports its version.** `server.py` has `VERSION = "7.5.20"`;
   `/ping` returns it; the evaluate-status response includes `serverVersion`; and
   the server prints a loud banner on startup:
   ```
   ==============================================================
     AutoHire companion server   —   v7.5.20
     If this line does NOT say v7.5.20, you are running an OLD version.
     Close THIS window + re-run start-windows.bat to pick up the fix.
   ==============================================================
   ```
2. **The launcher now force-restarts on upgrade.** `start.py` reads the local
   `VERSION`, asks the running server its version via `/ping`, and **if the
   running server is older, it kills it (graceful `POST /shutdown`, then
   `taskkill`/`fuser` on the port) and starts the new one.** If the running
   server is current, it reuses it (fast). Verified: with a fake old v7.5.10
   server on port 8000, `start.py` detected it, force-killed it, and started
   v7.5.20 — `/ping` then returns `v7.5.20`.
3. **A version badge in the UI.** The header now shows a green **v7.5.20** pill
   (fetched from `/ping` on page load). If it ever says an older version, you
   know immediately the launcher didn't restart — close the server window and
   re-run `start-windows.bat`.
4. **Carried forward:** v7.5.19's concurrent job search (5 parallel web_search
   calls, 25 s per-call cap, fail-fast, live "searching 7/30…" counter) — which
   you never actually got until now.

## How to upgrade this time (and know it worked)

1. Download + extract **AutoHire-v7.5.20.zip**.
2. Double-click `start-windows.bat`. The launcher window will print:
   ```
   [upgrade] Running server is v7.5.18, local code is v7.5.20 — the old server would ignore the fix.
   [upgrade] Stopping the old server so the new code can take over ...
   [start] Old server stopped. Launching v7.5.20 ...
   [OK] Server is running on http://127.0.0.1:8000   (v7.5.20)
   ```
3. In the browser, the header shows the green **v7.5.20** pill. The "AutoHire
   server" window's top banner says **v7.5.20**. Both must match — if either
   shows an older version, the restart didn't take.
4. Run Deep Match. You should now see **"searching 5/30…"** climbing in the
   status line, and jobs within ~10–60 s.

## If the auto-restart ever fails

The launcher prints exact steps: close the window titled **"AutoHire server -
keep open"** (or press Ctrl+C in it), then re-run `start-windows.bat`. That
guarantees a clean start on the new code.

## Verified

- Force-restart test: fake old v7.5.10 server on port 8000 → `start.py` detected
  v7.5.10 < v7.5.20, force-killed it, started v7.5.20, `/ping` returns v7.5.20.
  No false "restart did not take" warning (numeric version comparison).
- Concurrency test (from v7.5.19): 12 queries in 5.4 s (4× speedup), fail-fast
  aborts in 0.6 s.
- Full E2E: 27/27 PASS.
