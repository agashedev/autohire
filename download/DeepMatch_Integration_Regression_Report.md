# AutoHire — Deep Match Integration Regression Report

**Date:** 2026-11-26
**Approach:** Option B — coexist and integrate (single `AutoHire.html`, Quick Match preserved, Deep Match added inside the Jobs tab).
**Verdict:** ✅ PASS — integration complete, all existing features verified intact, Deep Match pipeline verified end-to-end, score separation confirmed.

---

## 1. What changed

The Phase 1 candidate-specific evaluation engine was integrated **into the existing main application** (`AutoHire.html`) as a coexisting "Deep Match" capability. The throwaway test client (`AutoHire_auto.html`) was **not** copied in; its working JavaScript functions were extracted and wired into the main app's existing architecture, reusing the main app's resume state, `esc()` helper, and design tokens.

| File | Status | Notes |
|---|---|---|
| `download/AutoHire.html` | **Updated** (3432 → 3697 lines, +265) | Single main app; Deep Match added in Jobs tab. Regenerated from builder. |
| `scripts/08_build_v2.py` | **Updated** (source of truth) | Builder modified; regenerates the integrated HTML verbatim. |
| `scripts/server.py` | **Updated** | Root route `/` → `/AutoHire.html`. Old + new APIs both served. |
| `download/dev/AutoHire_auto.html` | **Moved** (not deleted) | Demoted to dev harness at `/dev/AutoHire_auto.html`. |
| `candidate_profile.py`, `evaluate_candidate.py`, `job_search.py`, `candidate_profile_manager.py`, `run_evaluation.py` | **Retained, untouched** | Engine modules unchanged. |
| `backup/pre_deepmatch_20261126_085133/` | **New** | Pre-integration snapshot of `AutoHire.html`, `AutoHire_auto.html`, `server.py`. |

---

## 2. Integration method (engines, not pages)

Per the plan's non-negotiables, the integration did **not**:
- copy all 245 lines of `AutoHire_auto.html` into the main file,
- embed anything in an iframe,
- create a second dashboard,
- duplicate the resume upload / candidate-profile system,
- alter the Genie orb, chat, navigation, or any tab.

Instead it **extracted three pieces** and wired them into the existing JS:

1. **State** — two `let` bindings (`resumeFileObj`, `resumeFileName`) added next to the existing `resumeText`/`resumeExtras`, and stashed inside the existing `handleResumeFile()` so the active resume's original `File` object is available for the multipart upload. Cleared in `clearResume()`. Synced to the Deep Match UI through the existing `updateActiveResume()` hook (one added call: `dmUpdateResumeState()`).
2. **Markup** — one `dm-bar` control (mode select + Run + Cancel + resume-state indicator + re-upload picker) plus hidden `#dm-progress` and `#dm-results` panels, inserted at the top of `#tab-jobs`, **above** the existing `#stats` / filters / `#job-list`. The Quick Match markup below is untouched.
3. **JS** — a single self-contained block (`dmRun`, `dmPoll`, `dmCancel`, `dmReset`, `dmRenderProgress`, `dmRenderResults`, `dmRenderJob`, `dmUpdateResumeState`, `dmClear`, `dmPrefs`) added right before `init()`. Every identifier is `dm`-prefixed; all CSS classes are `dm-`-prefixed. It reuses the existing `esc()` helper. State is independent (`dmTimer`, `dmEvalId`, `dmRunning`) — no collision with the app's existing `/refresh-status` `pollTimer`.

---

## 3. Guardrail compliance

### The five feature protections

| Protection | Required | Verified |
|---|---|---|
| Genie orb and chat | No redesign or removal | ✅ `genie-orb` + `genie-card` present, visible, fixed bottom-right (rect 1198,818) |
| Resume upload and preview | Reuse existing resume state | ✅ Deep Match uses the same `handleResumeFile` + `resumeFileObj`; no second upload UI |
| CV Help and downloads | Keep working independently | ✅ CV tab + all CV/cover-letter/PDF functions intact (`esc`, `jobCard`, etc.) |
| Interview Q&A and answer bank | Preserve data and functions | ✅ Prep tab untouched; `qaBank` / `loadExtras` / `renderQaList` intact |
| Quick Match and filters | Retain existing behaviour | ✅ 50 job cards render, filters/stats/sort intact, `jobsBadge` = 11 |

### The five technical protections

| Protection | Required | Verified |
|---|---|---|
| **A. Single active resume state** | Send the real uploaded `File`; if only text restored from storage, request re-upload | ✅ `handleResumeFile` stashes the `File`; on a fresh load (text restored from `localStorage`, no `File`) `dm-resume-state` shows *"Resume text loaded, but the original file isn't available. Re-upload file"* and `dmRun` triggers the re-upload picker instead of evaluating stale content. Confirmed live: after uploading `resume_shruti.txt`, state showed *"● Active resume: resume_shruti.txt ✓"*. |
| **B. Independent evaluation state** | Own eval id / progress / cancel | ✅ `dmTimer` / `dmEvalId` / `dmRunning`; Cancel POSTs `/api/evaluate/cancel/:id`. |
| **C. Backend compatibility** | Keep `/ping`, `/refresh`, `/refresh-status` **and** `/api/evaluate` | ✅ All four served by `server.py`; `curl /ping` → `{"ok":true,...}`; `/api/evaluate` route alive. |
| **D. Server routing** | Root serves `AutoHire.html` | ✅ `GET /` → 302 → `/AutoHire.html`. |
| **E. Regression testing** | Test original + new | ✅ See §4. |

### Score separation (the hardest requirement)

> *"A Deep Match result should never silently overwrite the original job's reference-profile score."*

Deep Match renders exclusively into `#dm-list` (inside `#dm-results`). Quick Match renders exclusively into `#job-list`. They share no DOM, no state, no score variables. **Verified live:** after a Deep Match run that produced result cards, `document.getElementById("job-list").innerHTML` contained **zero** `dm-job` elements, and `#job-list` still held all 50 Quick Match cards (first card: *"Vice President, Operations #1 ★ tailored resume"*). The two score systems are physically incapable of overwriting each other.

---

## 4. Test results

### 4.1 Static / build

| Check | Result |
|---|---|
| Builder regenerates without error | ✅ `python3 scripts/08_build_v2.py` → writes `AutoHire.html`, 426 KB |
| `node --check` on the main `<script>` (3140 lines) | ✅ rc=0, no syntax errors |
| `server.py` compiles | ✅ `py_compile` OK |
| Builder is source of truth (regenerate reproduces HTML) | ✅ confirmed via diff (only the daily date stamp differs) |

### 4.2 Runtime — existing features (regression)

Loaded `http://localhost:8765/AutoHire.html` in a headless Chromium (agent-browser 0.43.0).

| Probe | Result |
|---|---|
| Page errors (`agent-browser errors`) | ✅ none |
| Console warnings | ✅ none |
| Title | ✅ "AutoHire — AI Job Search Tool" |
| Tabs | ✅ 4 (Jobs / My Resume / CV Help / Interview Prep) |
| Genie orb + Genie card | ✅ present, visible |
| Existing functions present | ✅ `esc`, `switchTab`, `handleResumeFile`, `jobCard`, `renderJobs`, `analyzeResume`, `updateActiveResume`, `init`, `clearResume` — all `function` |
| Quick Match renders | ✅ 50 job cards, 5 stat tiles, `jobsBadge` = 11 eligible |

### 4.3 Runtime — Deep Match (new)

| Probe | Result |
|---|---|
| Deep Match functions present | ✅ `dmRun`, `dmPoll`, `dmCancel`, `dmRenderProgress`, `dmRenderResults`, `dmRenderJob`, `dmUpdateResumeState`, `dmClear`, `dmPrefs` — all `function` |
| `dm-bar` visible at top of Jobs tab | ✅ rect (114, 269), above `#stats` (439) |
| `dm-progress` / `dm-results` initially hidden | ✅ both `hidden=true` until run |
| Mode select options | ✅ `pool:Test pool (fast)`, `live:Live search (~5-8 min)` |
| Guardrail-A state on fresh load | ✅ "No resume yet — upload one in My Resume" |
| Guardrail-A state after upload | ✅ "● Active resume: resume_shruti.txt ✓" |
| End-to-end run (pool, resume `shruti`) | ✅ `dmRun` → POST `/api/evaluate` → poll → stages advanced `building_profile` → `fetching_jds` → `evaluating_jobs` (0/10 → 1/10 → 2/10 …) → `#dm-results` unhidden → `dmRenderJob` streamed cards (score, eligibility/recommendation/confidence badges, gates table, summary) |
| First Deep Match card content | ✅ score `36`, badges `not eligible` / `Low Fit / Skip` / `conf: Medium`, mandatory-gates table present |
| Run button hidden / Cancel shown while running | ✅ `dm-run.hidden=true` during run |
| **Score separation** | ✅ `#job-list` contains **0** `dm-job` cards; Quick Match's 50 cards untouched |

### 4.4 Layout / responsiveness

| Viewport | Horizontal overflow | dm-bar | Genie orb |
|---|---|---|---|
| 1280×900 (desktop) | ✅ none (scrollW = clientW = 1280) | full-width, above stats | fixed bottom-right (1198, 818) |
| 375×812 (mobile) | ✅ none (scrollW = clientW = 375) | wraps to 351 px, fits viewport; `dm-intro` goes full-width via the `@media(max-width:560px)` rule | — |

> Note on the visual check: a full-page screenshot was captured (`download/DeepMatch_screenshot.png`, 1280×7113, non-blank). The page-render image could not be inspected directly because the active model has no image input; rendering was instead verified programmatically via computed `getBoundingClientRect()` values and horizontal-overflow checks at both viewports (above). All layout assertions pass.

---

## 5. How the two methods stay distinguished (in the UI)

The Jobs tab now opens with the Deep Match bar, followed by the existing Quick Match stats/filters/list. The two are visually and functionally separate:

| | Quick Match | Deep Match |
|---|---|---|
| Source | Pre-fetched cached job pool (`data/ranked_jobs.json`) | Fresh per-resume discovery + per-JD evaluation |
| Scoring | Reference-profile keyword/dimension ranking | Evidence-based mandatory gates + weighted suitability |
| Speed | Instant | Seconds (Test pool) / ~5-8 min (Live) |
| Reliability | Preliminary | More reliable |
| Result location | `#job-list` | `#dm-list` (separate panel, labelled "🧬 Deep Match results") |
| Overwrites the other? | No | No |

The main app already reinforces this: when a non-Srikant resume is active, Quick Match shows a transparency notice that its scores belong to the built-in reference profile — Deep Match is the candidate-specific path.

---

## 6. How to run

```bash
# 1. start the companion server (serves AutoHire.html + both API contracts)
python3 scripts/server.py 8000

# 2. open the app (root '/' redirects to /AutoHire.html)
#    http://localhost:8000/AutoHire.html

# 3. Quick Match works instantly (as before).
# 4. Deep Match: My Resume tab → upload a resume → Jobs tab → pick mode → "Run Deep Match".
#    Progress streams; results appear in the 🧬 Deep Match panel above Quick Match.

# dev harness still available at:
#    http://localhost:8000/dev/AutoHire_auto.html

# regenerate AutoHire.html from the builder after any builder edit:
python3 scripts/08_build_v2.py
```

---

## 7. Rollback

Pre-integration originals are in `backup/pre_deepmatch_20261126_085133/`. To roll back:

```bash
cp backup/pre_deepmatch_20261126_085133/AutoHire.html   download/AutoHire.html
cp backup/pre_deepmatch_20261126_085133/server.py       scripts/server.py
mv download/dev/AutoHire_auto.html                      download/AutoHire_auto.html   # optional
```

The builder edits are isolated to four small regions (resume-state declarations, `handleResumeFile`/`clearResume`, the `updateActiveResume` hook, and the appended `dm` CSS/markup/JS block), so a targeted revert is also straightforward.
