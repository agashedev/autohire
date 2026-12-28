# AutoHire — v7.5.15 (Windows double-click launcher)

No engine change — v7.5.14's diagnostics + v7.5.13's E2E-verified evaluation path
are untouched (still 27/27 PASS). This release adds one new file so Windows users
don't have to fight with `cmd` paths, `#` comments (which cmd doesn't recognize),
or `.env` creation by hand.

## New: `start-windows.bat`

A double-click launcher that lives in the `AutoHire\` folder (next to `scripts\`).
When you double-click it, it:

1. **Checks Python** is installed + on PATH (clear error if not, with the install URL).
2. **Checks it's in the right folder** (`scripts\server.py` must exist alongside it).
3. **Creates `.env`** from `.env.example` if you haven't already.
4. **Detects an empty `ZAI_API_KEY`** and opens Notepad on `.env` for you to paste
   your key, with the exact line to edit shown on screen. You save + close Notepad,
   press a key, and it continues.
5. **Starts the server** with `python scripts\server.py` from the correct folder.

You never type a path or a `#` comment. If you already set the key, double-clicking
just starts the server.

## The fix for the "can't open file" / `#` not recognized errors

Those errors mean you ran `python scripts\server.py` from `C:\Users\Shruti Sharma`
(your home folder) instead of from inside the `AutoHire\` folder. Windows `cmd`
also doesn't understand `#` comments (that's Linux/bash syntax — Windows uses `REM`).
The launcher sidesteps both: it `cd`s to its own folder automatically and uses no
`#`-style comments in the instructions you'd paste.

## Manual (no launcher) — if you prefer cmd

```
cd "\path\to\AutoHire"
notepad .env
python scripts\server.py
```
Then in a NEW cmd window: `curl http://localhost:8000/api/config` (or just open
`http://localhost:8000/AutoHire.html` in your browser).

## Carried forward

All of v7.5.14 (startup key-status log, /api/config, precise failed-eval errors) +
v7.5.13 (evaluate() early-return fix, worker except fix, web_search via HTTP, 27/27
E2E) + v7.5.12 + v7.5.11.
