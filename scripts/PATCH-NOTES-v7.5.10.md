# AutoHire — v7.5.10 Corrective Source

## What this package is (read this first)

AutoHire v7.5.10 is the **Python 3 + single-file HTML** implementation of AutoHire.
It is functionally the same product as the v7.5.8 / v7.5.9 Next.js dashboard —
same 7-dimension evaluator, candidate profile, multi-portal search, JD fetch,
tailor, interview prep, and Genie — but implemented as a portable Python server
plus one `AutoHire.html` file for zero-build, run-anywhere use.

> **Stack note (important):** v7.5.9 was Next.js + TypeScript + Prisma + Tailwind.
> v7.5.10 is Python 3 + a single HTML file. Same features, different stack. This
> package is **not** a drop-in patch for the v7.5.9 Next.js source — you cannot
> overlay Python files onto a Next.js project. If you actually want to continue
> the Next.js / TypeScript line, say so and the equivalent fixes will be ported
> into the v7.5.9 dashboard source instead.

## Why the name changed and now continues

The prior Python release was informally named `AutoHire-app.zip`, which broke the
v7.5.x version sequence you were tracking. v7.5.10 restores that sequence for the
Python+HTML line. Each subsequent Python-line corrective release will increment
the patch number (v7.5.11, v7.5.12, …).

## What changed in v7.5.10

1. **z-ai CLI PATH hardening — the evaluation blocker fix.** `_zai_base()` in
   `candidate_profile.py` now resolves z-ai even when it is installed but NOT on
   the server process's PATH. It searches `%AppData%\npm`, `%LocalAppData%\npm`,
   `%ProgramFiles%\nodejs`, asks `npm config get prefix` for the exact global bin,
   and falls back to `npx --yes z-ai`. The clear "install + PATH + restart"
   RuntimeError is raised only as a last resort, with the exact fix steps inline.
2. **Smart / transferable-skills tailoring.** Evaluator rule 9 plus
   `transferable[]` (jdSkill ↔ candidateSkill + bridge) and `tailoring[]`
   suggestions, an `adjustedFitScore` (fitment if tailored, capped by hard gates),
   and a front-end "Smart fit & tailoring" panel. Verified: Srikant vs the
   Firstsource RCM role → raw 29, tailored 42 (+13).
3. **Deep Search uses the selected resume** — no forced re-upload. The front end
   reconstructs a `.txt` File from the active resume text and sends it to
   `/api/evaluate`.
4. **Stale-failure purge.** eval-v3 cache bump + a cached-failure self-heal in
   `evaluate()` + a SQLite startup purge in `server.py`, so old "Evaluation
   failed; treat as Skip." rows never re-display after a restart.

## Run it (3 steps)

1. `npm i -g z-ai-web-dev-sdk`
2. `z-ai --help` — confirm the terminal sees it. If not, run
   `npm config get prefix` and add that folder to PATH, then **reopen** the
   terminal (terminals cache PATH at open time).
3. Extract this zip, then from that same z-ai-visible terminal run
   `python scripts/server.py` → open `http://localhost:8000/AutoHire.html` →
   start a **new** Deep Match run (do not view an old, stale run).

Pre-check before launching the server:
`python -c "import sys;sys.path.insert(0,'scripts');import candidate_profile as c;print(c._zai_base())"`
— it should print a path ending in `z-ai`, not raise.
