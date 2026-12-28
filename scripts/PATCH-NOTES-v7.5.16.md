# AutoHire — v7.5.16 (launcher + self-test window)

No engine change — v7.5.15's launcher, v7.5.14's diagnostics, and v7.5.13's
E2E-verified evaluation path are untouched (still 27/27 PASS). This release
removes the last manual step that tripped a Windows user: typing `curl` to check
the server.

## What changed

**`start-windows.bat`** now spawns a second window that auto-tests the server
right after starting it. You double-click once; you get two windows:

1. **Server window** — runs `python scripts\server.py` (keep it open).
2. **Self-test window** — pops up automatically, polls `http://localhost:8000`
   for up to ~12 s, then prints either:
   - `[OK] Server is running` + the `/api/config` output (`"set (N chars)"` or
     `"NOT SET"`), with a one-line reading of each; or
   - `[FAIL] Server is NOT running` + exactly how to start it.

So you never type `curl` or open a second `cmd` window yourself — the launcher
does it and shows you the result.

**`diagnose.bat`** (new) — the same self-test as a standalone double-click file.
Use it anytime the server is already running and you want to re-check it, or to
confirm whether the server is up before starting it.

## Why `curl: (7) Failed to connect` happened

`curl: (7)` means *nothing is listening on port 8000* — i.e. the server process
is not running. `curl` tests a server that's already up; it cannot start one.
The three causes are: you didn't start it; you ran `python scripts\server.py`
from the wrong folder (e.g. your home folder instead of inside `AutoHire\`); or
it started but crashed immediately (port conflict, missing dependency). The
self-test window now distinguishes "not running" from "running but key missing"
and tells you the exact next step in either case.

## Carried forward

All of v7.5.15 (start-windows.bat, .env/Notepad flow) + v7.5.14 (startup
key-status log, /api/config, precise failed-eval errors) + v7.5.13 (evaluate()
early-return fix, worker except fix, web_search via HTTP, 27/27 E2E) + v7.5.12
+ v7.5.11.
