# AutoHire v7.5.56 — accuracy, recall, speed and test-integrity release

Based on the v7.5.55 handoff QA. Every change below is covered by an offline test
(`scripts/test_v7556_accuracy_patches.py`) unless marked *untested live*.

## Fixed (bugs)
| # | Problem in v7.5.55 | Fix |
|---|---|---|
| 1 | Big public feeds (Cloudflare Greenhouse ≈ 8 MB, Lever jobgether) were cut at 5 MB → JSON error → employer silently lost; 8 s timeout dropped other boards | gzip transfer, 40 MB cap, 20–25 s timeout, 2 retries with backoff, optional 6 h on-disk feed cache |
| 2 | Cache key ignored the live model, prompt and preferences (`MODEL_VERSION` was hard-coded `"glm-5.4"`) | key now hashes model + full rendered prompt (profile + preferences) + lean flag + JD limit; profile cache also follows `GEMINI_MODEL` |
| 3 | Failed evaluations / score-calc failures could be cached | failures are never cached; retried next run |
| 4 | Critical *not-evidenced* gates inflated scores (docstring said "ineligible", code only handled "contradicted") | soft cap at 74 (`AUTOHIRE_UNEVIDENCED_CAP`, 0 disables) + visible gap line |
| 5 | JD cut to 4,000 chars (median JD ≈ 5,000) so late requirements were never seen | `prepare_jd()`: drops EEO/benefits boilerplate, keeps requirements sections first, limit 9,000 (`AUTOHIRE_JD_MAX_CHARS`) |
| 6 | Evidence check used unordered word overlap (≥65 %); one bad phrase wiped a whole gate | ordered fuzzy window match (≥80 %); only unverified phrases dropped; confidence lowered only if ≥⅓ of phrases fail or a critical gate lost evidence |
| 7 | LLM "mandatoryRequirements" number could contradict its own gates | lower-only reconciliation with a deterministic gate score |
| 8 | Gemini key sent in URL query; no 429 handling; 4096 output tokens; free-text JSON | key in `x-goog-api-key` header; retries with Retry-After; 8192 tokens; `responseMimeType: application/json` (auto-falls back if a model rejects it) |
| 9 | `.env.example` ended in literal `\n` text so `AUTOHIRE_JD_FETCH_WORKERS` never parsed | rewritten, all knobs documented |
| 10 | Settings read at import time ignored `.env` (server loads it later) | resolved at call time |
| 11 | Career-hub pages ("Jobs at X", "Robinhood Careers") were evaluated as jobs | `ranking.is_non_posting_title()` filter |
| 12 | QA report counted `evaluator failed` records scored 0 as valid scores and said "0 failed"; ran only 2 of 32 test files | QA treats them as failed/unscored, warns on legacy-schema snapshots, runs the whole suite |
| 13 | 10+ tests pinned to old version strings / old UI text / the author's machine paths (11 of 27 files passing) | pins relaxed to patterns, superseded assertions updated, 6 machine-specific/legacy tests moved to `scripts/legacy_tests/`; **22/22 files pass** |

## Improved (accuracy / speed)
* **Discovery ranking**: BM25 over title + description against terms derived from the candidate profile is blended into the old title ranking (`scripts/ranking.py`). Hard-coded ops/BPO vocabulary now applies only when the candidate actually targets it. Cross-source duplicate reposts (same company+title on different hosts) are collapsed.
* **Default shortlist 150 → 100, workers 8 → 4** (free-tier friendly). Override in `.env`.
* **Config, not code**: employer boards in `config/ats_boards.json`; candidate-specific target families and the Customer-Success interpretation note in `config/candidate_defaults.json` (previously hard-coded in the prompt).
* **Provider-neutral name** `llm_generate()` (`zai_chat` kept as alias).

## Indian job-portal coverage (added in this build)
AutoHire reads Naukri / LinkedIn / Indeed / Foundit / Shine / TimesJobs listings through **licensed aggregator APIs** (no scraping, no portal login):
Google Jobs via SerpApi and JSearch (RapidAPI), plus Adzuna India (now India-only by default, `AUTOHIRE_ADZUNA_COUNTRIES`) and Jooble India.
Results are tagged with their portal, keep every apply link, use the API's full job text instead of fetching login-walled pages, and cross-portal
duplicates are collapsed. Request volume is hard-capped (`AUTOHIRE_PORTAL_API_MAX_REQUESTS`). Also fixed: the scraped-URL filter would have
rejected valid Indeed/Naukri apply links. Details and limits: `INDIAN-PORTALS.md`. Tests: `test_v7556_indian_portals.py` (offline, mocked — **not run against the live APIs**).

## New, opt-in
* `AUTOHIRE_LEAN_EVAL=1` — scoring call without transferable/tailoring/adjusted score; `evaluate_candidate.tailor_job()` generates those on demand (**not wired to the UI**).
* `AUTOHIRE_SELF_CONSISTENCY=1` — re-run borderline (60–80) jobs once and average.
* `scripts/gold_eval.py` — precision@K / recall / confusion matrix against **your** labels (`data/gold/`).
* `scripts/run_all_tests.py` — runs every test file, non-zero exit on any failure.
* `scripts/scrub_for_sharing.py` — redacts e-mails, phones, LinkedIn handles before you share a package.

## Package hygiene
Contact details (e-mail, phone, LinkedIn, one home address) were redacted from text files; the 23 MB scraped HTML cache, candidate PDFs/DOCX, tailored-resume previews, a resume image and a contact screenshot were removed. Candidate **names** remain in file names/contents. Keep your original (un-scrubbed) copy for your own use.

## NOT done (needs you, a network, or a larger change) — see QA-RESULTS-v7.5.56.md
Gold-set labelling, embedding prefilter, model cascade, more sources, splitting `08_build_v2.py`, live validation.
