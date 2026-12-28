# QA results — v7.5.56

## Verified here (offline)
* `python scripts/run_all_tests.py` → **22 / 22 test files pass** (baseline on v7.5.55: 11 / 27).
* `scripts/test_v7556_accuracy_patches.py` — 13 tests: failures not cached; cache key reacts to model/prefs; unevidenced-critical cap; lower-only gate reconciliation; partial evidence kept; ordered fuzzy matcher; JD sectioning keeps late requirements; lean prompt; self-consistency; `.env` settings at call time; key-in-header + JSON mode; 429 retry; 8 MB gzip feed; boards from config.
* `scripts/full_autohire_qa.py` → 11 PASS / 0 FAIL / 2 INFO-WARN. It now reports **69 scored / 8 unscored** (previously "77 scored, 0 failed"), and warns that the stored evaluations are a legacy schema.
* Server starts; `/ping` reports 7.5.56; `/AutoHire.html` serves (385 KB).
* BM25 and landing-page filter spot-checked on real stored titles.

## NOT verified (no network / no API key in the review sandbox)
* Live Gemini calls (JSON mode, retry timing, real token usage) and live ATS feeds (the 8 MB gzip path is tested with a mock).
* Real-world accuracy. **No number in this release proves better accuracy** — you need the gold set to measure it. The unevidenced-gate cap (74) and the 6× BM25 blend weight are reasoned defaults, not tuned values.
* The 8 stored "failed" evaluations and the legacy-schema snapshot were not re-run.

## Behaviour changes you will notice
* Jobs with an un-evidenced **critical** requirement now top out at 74 (Consider) instead of reaching Apply/Strong.
* Some mandatory-requirement scores drop when the model's own gates disagree with its number.
* Fewer jobs evaluated per search (100) but ranked better; cross-source duplicates disappear.
* Re-evaluation happens once after upgrade (new cache key) — expect one full-cost run.

## Recommended next steps (in order)
1. Label 60–100 jobs → `data/gold/gold_labels.csv` → `python scripts/gold_eval.py`. Record the baseline.
2. Run a real search with this build; compare against the baseline. Try `AUTOHIRE_LEAN_EVAL=1`, then `AUTOHIRE_SELF_CONSISTENCY=1`, one at a time.
3. Add an embedding prefilter (swap `ranking.bm25_scores`) and a cheap triage model pass if cost/latency still matter.
4. Add boards in `config/ats_boards.json`; integrate the remaining portals through authorised APIs.
5. Split `08_build_v2.py` into a real `static/` front end + modules; keep `run_all_tests.py` green as the safety net.
