# AutoHire — v7.5.19 (job search no longer hangs: concurrent + fail-fast + progress)

This is a **functional fix**, not a launcher change. The engine is still E2E-clean
(27/27 PASS). It fixes "Deep Match has been 'searching jobs' for 15+ minutes with
no jobs".

## Root cause

The live job search ran **30 web_search calls sequentially**, each with a
**120-second timeout** (`zai_function` → `urlopen(timeout=120)`). With no
concurrency, no progress feedback, and no fail-fast:

- 30 calls × up to 120 s = **up to 60 minutes** of "Search: running".
- The status only advanced past "searching" after *all* calls finished.
- If `web_search` was slow or rate-limited for your account, the whole search
  stalled; if it was failing, you waited for every call to time out.

`web_search` itself is fine — the CLI returns real LinkedIn/Naukri/Indeed results
in ~2 s — but a few slow/stuck calls (or rate-limiting after the first batch)
were enough to drag 30 sequential calls out to 15+ minutes.

## The fix (4 parts)

1. **`zai_function` timeout cut 120 s → 25 s** (candidate_profile.py). web_search
   normally returns in ~2 s; 25 s is a generous cap so one stuck call no longer
   blocks for two minutes.
2. **`search_jobs` is now concurrent** (job_search.py): up to 5 `web_search`
   calls run in parallel via `ThreadPoolExecutor`. 30 queries that took ~45 s+
   sequentially now finish in **~5–10 s** typically (verified: 12 queries in
   5.2 s, a 4× speedup). Worst case (every call hits the 25 s timeout) is
   ~30/5 × 25 s ≈ 2.5 min instead of ~12 min.
3. **Fail-fast**: if the first 5 completed calls ALL fail and 0 jobs are found,
   the remaining calls are cancelled — the search returns quickly (verified:
   0.6 s) instead of trying all 30. The pipeline then advances to fetch/evaluate
   with 0 jobs rather than hanging.
4. **Live progress feedback**: `search_jobs` calls an `on_progress(done, total,
   ok, fails)` callback as each query completes; `server.py` writes it
   thread-safely into the status as `progress.searchDetail` (e.g. "searching
   7/30 · 1 failed"), and the HTML (`dmRenderProgress`, patched in both
   `AutoHire.html` and the `08_build_v2.py` source) now shows it next to the
   status. So the "Search: running" line now reads "searching 7/30…" — you can
   see it working.

## What you'll see now

- Deep Match → "Search: running · searching 5/30…" updating every second or two.
- Jobs start appearing within ~10–60 s (the search finishes, then fetch/evaluate
  run). If your account/key can't do `web_search`, the search aborts in ~1 s and
  you see "0 jobs" + a clear state, instead of a 15-minute hang.

## Carried forward

All of v7.5.18 (Python launcher + 4-line .bat) + v7.5.17/v7.5.16 (self-test) +
v7.5.14 (diagnostics) + v7.5.13 (evaluate() early-return fix, worker except fix,
web_search via HTTP, 27/27 E2E) + v7.5.12 + v7.5.11.
