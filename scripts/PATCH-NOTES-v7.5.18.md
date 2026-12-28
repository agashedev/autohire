# AutoHire — v7.5.18 (Python launcher; the .bat can no longer flash-and-die)

No engine change — v7.5.17's inline self-test goal, v7.5.14's diagnostics, and
v7.5.13's E2E-verified evaluation path are untouched (still 27/27 PASS). This
release fixes "start-windows.bat opens a black window for a second then
disappears, no HTML opens."

## Why the window flashed and died

The v7.5.17 launcher was a 130-line batch file with `:poll` / `:up` labels and
`goto` loops. Labels + `goto` are *exactly* the construct that breaks when a
`.bat` has anything other than pristine CRLF line endings — and an extractor or
a copy step can quietly mangle endings. A single mis-parsed label makes `cmd`
jump off the end of the file and exit before any `pause`, so the window flashes
and vanishes. Debugging batch quirks is not worth it.

## The v7.5.18 redesign — all logic in Python

Three files, each minimal:

- **`start-windows.bat`** — now just 4 lines: `cd`, `python start.py`, and an
  **unconditional `pause`**. There are no labels, no `goto`, no `findstr`, no
  nested `if`, no `start "..." cmd /c "..." & pause` — nothing for `cmd` to
  mis-parse. Even if `python start.py` crashes instantly, the `pause` holds the
  window open so you see the error.
- **`start.py`** — the Python launcher. It does everything the old `.bat` tried
  to do, but reliably: ensures `.env` exists + `ZAI_API_KEY` is set (opens
  Notepad if not), starts the server in its own window if one isn't already
  running, polls `/api/config` for ~20 s, and prints `[OK]` + the config or
  `[FAIL]` + what to check.
- **`run-server.bat`** — 4 lines (`cd`, `python scripts\server.py`, `pause`).
  `start.py` opens this in a new console window titled "AutoHire server". The
  server runs there visibly; if it crashes, the `pause` holds that window too.

So: double-click `start-windows.bat` → the launcher window runs `start.py` →
`start.py` pops up the "AutoHire server" window → polls → prints `[OK]`/`[FAIL]`
in the launcher window → the server (now confirmed up) opens `AutoHire.html`.
The browser opens only after the poll confirms the server is answering.

## Note on dependencies

The server starts with Python **standard library only** — `pdfplumber`,
`python-docx`, `requests`, and PyMuPDF (`fitz`) are imported lazily and are only
needed for resume (PDF/DOCX) parsing, not for startup or Deep Match. So a missing
`pip install` does not stop the server from coming up. If you later upload
resumes and see a parse error, run `pip install -r requirements.txt`.

## Carried forward

All of v7.5.17 (inline self-test intent) + v7.5.16 (diagnose.bat — kept for
standalone re-checks) + v7.5.15 (launcher + .env/Notepad flow) + v7.5.14
(startup key-status log, /api/config, precise failed-eval errors) + v7.5.13
(evaluate() early-return fix, worker except fix, web_search via HTTP, 27/27 E2E)
+ v7.5.12 + v7.5.11.
