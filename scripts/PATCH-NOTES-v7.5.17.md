# AutoHire — v7.5.17 (self-test runs in the launcher window itself)

No engine change — v7.5.16's diagnose.bat, v7.5.14's diagnostics, and v7.5.13's
E2E-verified evaluation path are untouched (still 27/27 PASS). This release fixes
the "no self-test window appeared" problem by removing the second window entirely.

## What changed and why

In v7.5.16, `start-windows.bat` spawned a *separate* self-test window via
`start "..." diagnose.bat` before running the server. That second window could
fail to appear (you were on v7.5.15, which had no spawn line) or close instantly
before you saw it. Chasing a two-window race isn't worth it.

In v7.5.17 the launcher does everything **in the window you double-clicked**:

1. Sets up `.env` + checks the key (opens Notepad if empty — same as before).
2. Checks if a server is already running on port 8000; if not, **starts the server
   in a background window** (`start "AutoHire server" cmd /c "python … & pause"`),
   so the server keeps running independently and its window stays open even if it
   crashes (the `& pause` holds it so you can read any error).
3. **Polls `http://localhost:8000/api/config` in the launcher window itself** for
   up to ~16 s and prints the result right there:
   - `[OK] Server is running` + the config (`"set (N chars)"` / `"NOT SET"`), then
     opens `AutoHire.html` in your browser.
   - `[FAIL] Server did not come up` + exactly what to check (the background
     server window's error).

So the verdict always appears in the same window you launched from — it can't
vanish. `diagnose.bat` is kept as a standalone double-click for re-checking a
running server anytime.

## Carried forward

All of v7.5.16 (diagnose.bat) + v7.5.15 (launcher + .env/Notepad flow) + v7.5.14
(startup key-status log, /api/config, precise failed-eval errors) + v7.5.13
(evaluate() early-return fix, worker except fix, web_search via HTTP, 27/27 E2E)
+ v7.5.12 + v7.5.11.
