# AutoHire — Automated Candidate-Specific Job Search & Evaluation

**Frozen specification (Phase 0).** Approved 8.5/10 with modifications. This is the
architecture of record for making AutoHire search + evaluate jobs autonomously
against any uploaded resume. Source of truth for all Phase 1+ implementation.

---

## 1. Goal & the problem this fixes

AutoHire today is a static page with 50 jobs precomputed at build time against
Srikant's hardcoded resume (`03_evaluate.py` reads `data/resume_srikant.txt`).
The browser cannot run `z-ai chat` (evaluator) or `z-ai function -n web_search`
(job search) — they are local CLIs. So uploading Shruti's resume triggered only
the (now-suppressed) keyword-ratio `yourFit`, which produced a misleading 100%
for the Entrata Head of Service Operations India role.

This spec defines a **backend evaluation service** (extending `scripts/server.py`)
that takes an uploaded resume, derives a candidate profile, searches fresh jobs
in the candidate's role family, fetches JDs, and evaluates each against that
resume — returning honest, candidate-specific results (eligibility, suitability,
mandatory gates with evidence, gaps, confidence). No score is ever produced from
keyword overlap.

**Permanent principle:** *Job relevance is not keyword matching. Resume tailoring
is not candidate suitability. AutoHire must tell the truth about both.*

---

## 2. Data flow

```
Browser: drop resume (PDF/DOCX/TXT) + optional preferences JSON
  → POST /api/evaluate  (multipart/form-data) → returns evaluation_id + status_url
Server (async worker):
  1. extract resume text (pdfplumber / python-docx / UTF-8; OCR fallback for scanned PDF)
  2. derive candidate PROFILE  (Layer 1 deterministic facts + Layer 2 one z-ai chat call)
  3. search jobs               (z-ai web_search; queries generated FROM the profile)
  4. fetch JDs                 (SSRF-safe fetcher; ATS boards full, LinkedIn/Naukri snippet)
  5. evaluate each JD          (z-ai chat; SYSTEM prompt templated from PROFILE; 3-stage)
  6. rank + persist            (SQLite task store; partial results streamed)
Browser: poll GET /api/evaluate/status/:id → render candidate-specific results
```

---

## 3. Schemas

### 3.1 Candidate profile (`scripts/candidate_profile.py` output)
Two-layer. **Facts** are extracted deterministically; **inferences** come from
one LLM call. Preferences are user-supplied, never guessed from the resume.

```jsonc
{
  "schemaVersion": "1.0",
  "resumeHash": "sha256:…",            // HMAC-keyed (privacy) — see §7
  "extractedAt": "2026-11-24T…",
  "facts": {                           // Layer 1 — deterministic
    "name": "Shruti Kollu",
    "contacts": {"email": "…", "phone": "…"},
    "companies": ["HDFC Life", "Max Life", "Pramerica Life"],
    "roles": [{"title":"…","company":"…","start":"…","end":"…"}],
    "education": [{"degree":"…","field":"…","inst":"…","year":…}],
    "certifications": ["Six Sigma Yellow Belt"],
    "technologies": ["Ingenium","Life Asia","CRM"],
    "statedYears": 14
  },
  "inferences": {                      // Layer 2 — LLM, confidence-tagged
    "experienceYears": {"value": 14, "confidence": 0.9, "source": "resume"},
    "roleFamilies": [
      {"name":"Insurance Operations","confidence":0.95,"evidence":["Renewal collections","Persistency"]},
      {"name":"Customer Operations","confidence":0.85,"evidence":["Customer retention"]}
    ],
    "seniority": "mid-senior (Manager / Zonal Manager)",
    "leadershipScope": "26/15/12-member cross-regional teams",
    "functionalExpertise": ["agency development","persistency","retention","collections"],
    "industryExperience": [{"industry":"life insurance","years":14}],
    "searchTitleSynonyms": ["Agency Development Manager","Persistency Manager","Retention Manager"],
    "supportedMandatory": ["14+ yrs insurance ops","team management","agency/persistency/retention"],
    "careerTransitions": [],
    "warnings": []
  },
  "preferences": {                     // user-supplied, editable, separate from resume
    "targetTitles": [], "locations": [], "workModes": [],
    "excludeRoles": [], "salaryFloor": null
  },
  "profileVersion": "1.0",
  "modelVersion": "glm-5.2",
  "promptVersion": "profile-v1"
}
```

### 3.2 JD requirements (Stage 1 of evaluation)
Extracted from the JD text; each requirement keeps its exact source text +
classification + mandatory/preferred status + importance + source paragraph.

```jsonc
{
  "requirements": [
    {"id":"r1","text":"15+ years in operations/shared services/BPO",
     "classification":"experience","mandatory":true,"importance":"critical","jdExcerpt":"…"},
    {"id":"r2","text":"Managing 24x7 operations",
     "classification":"operational","mandatory":true,"importance":"critical","jdExcerpt":"…"},
    {"id":"r3","text":"Production AI/RPA implementation with measurable gains",
     "classification":"technical","mandatory":true,"importance":"critical","jdExcerpt":"…"},
    {"id":"r4","text":"Experience with UiPath",
     "classification":"technical","mandatory":false,"importance":"preferred","jdExcerpt":"…"},
    {"id":"r5","text":"Pune operating environment",
     "classification":"location","mandatory":true,"importance":"important","jdExcerpt":"…"}
  ]
}
```
Classifications: `experience | operational | technical | preferred | location | business`.

### 3.3 Evaluation response (Stage 2 + 3)
Per (resume, JD). Eligibility is separate from suitability. A failed mandatory
gate caps suitability and forces `Low Fit / Skip` regardless of the average.

```jsonc
{
  "schemaVersion":"1.0",
  "candidate":{"resumeHash":"…","name":"…"},
  "job":{"url":"…","company":"…","title":"…","jdHash":"…","jdSourceQuality":"full|partial|none"},
  "gates": [                          // Stage 2 — every requirement vs evidence
    {"id":"r1","text":"15+ years…","classification":"experience","mandatory":true,
     "status":"partially_met","resumeEvidence":["14+ yrs stated in insurance"],"confidence":0.7,
     "explanation":"14 of 15 years; adjacency not exact."},
    {"id":"r2","text":"Managing 24x7 operations","classification":"operational","mandatory":true,
     "status":"not_evidenced","resumeEvidence":[],"confidence":0.95,
     "explanation":"No documented 24x7 operations leadership."}
  ],
  "eligible": false,                  // false if ANY mandatory gate is not_evidenced/contradicted
  "eligibilityReason": "2 critical mandatory gates not evidenced (24x7, production AI/RPA).",
  "suitability": {                    // Stage 3 — weighted, independent of eligibility
    "dimensions": {
      "functionalRoleFit": {"score":72,"weight":0.20},
      "mandatoryOpsExperience": {"score":35,"weight":0.25},
      "leadershipScope": {"score":80,"weight":0.15},
      "aiAutomationTech": {"score":20,"weight":0.15},
      "industryBusinessModel": {"score":60,"weight":0.10},
      "strategicTransformationSharedServices": {"score":25,"weight":0.10},
      "educationCerts": {"score":85,"weight":0.05}
    },
    "weightedScore": 47               // sum(score*weight); capped at 49 if !eligible
  },
  "confidence": "Low",                // independent of fit; driven by JD completeness + evidence quality
  "confidenceReason": "Partial JD snippet; 2 critical gates not evidenced.",
  "strengths": [{"resumeFact":"…","jdRequirement":"r1"}],
  "gaps": ["24x7 operations not evidenced","production AI/RPA not evidenced"],
  "recommendation": "Low Fit / Skip", // verdict mapping §5
  "summary": "…",
  "evaluatorVersion":"eval-v1","modelVersion":"glm-5.2","evaluatedAt":"…"
}
```

Gate **statuses**: `met | partially_met | not_evidenced | contradicted`.
(`not_evidenced` ≠ `failed` — absence of evidence is not always evidence of absence.)

---

## 4. API contracts (async from day one)

### `POST /api/evaluate`
- `Content-Type: multipart/form-data`
- fields: `resume` (file, required), `preferences` (JSON, optional)
- 200 → `{"evaluation_id":"eval_20261125_001","status":"queued","status_url":"/api/evaluate/status/eval_20261125_001"}`
- 400 → file too large / wrong type / encrypted / malformed (clear message)

### `GET /api/evaluate/status/:id`
```jsonc
{
  "status": "queued|extracting_resume|building_profile|searching_jobs|fetching_jds|evaluating_jobs|ranking|completed|partial|failed|cancelled",
  "progress": {"profile":"completed|running|pending","search":"…","fetch":"…","evaluation":"…"},
  "jobsFound": 42, "jobsEvaluated": 18, "jobsPending": 24,
  "results": [ /* partial — appended as each job finishes */ ],
  "resultsAvailable": true,
  "startedAt":"…","updatedAt":"…","error": null
}
```
Client polls with exponential backoff (1s→2s→4s… capped 5s).

### `POST /api/evaluate/cancel/:id` → `{"cancelled": true}`

### Job/task persistence
SQLite (`scripts/.taskstore/autohire.db`) — survives server restart. Tables:
`evaluations(id, resume_hash, status, started_at, updated_at, error)`,
`eval_results(evaluation_id, job_url, result_json)`.

---

## 5. Scoring model (7 dimensions + independent mandatory gates)

| Dimension | Weight |
|---|---|
| Functional & role relevance | 20% |
| Mandatory operational experience | 25% |
| Leadership & operational scope | 15% |
| AI, automation & technology | 15% |
| Industry & business model | 10% |
| Strategic transformation & shared services | 10% |
| Education & certifications | 5% |

**Verdict mapping:**
| Score | Gates | Verdict |
|---|---|---|
| 85–100 | all critical mandatory met | Strong Match |
| 75–84 | all critical mandatory met | Apply |
| 60–74 | limited gaps | Consider |
| <60 OR any critical mandatory not_evidenced/contradicted | — | Low Fit / Skip |

A failed mandatory gate **cannot** be hidden by a high score elsewhere.
Confidence is checked against JD completeness + evidence quality — the LLM may
not self-award 100% confidence.

---

## 6. Job discovery (`scripts/job_search.py`)

Profile → **three independent query groups**, not one flat list:
1. **Primary titles** — exact + seniority variants ("Head of Operations", "Director Operations").
2. **Functional equivalents** — role-family synonyms ("Head of Service Delivery", "Head of Shared Services").
3. **Industry-specific** — derived from `inferences.industryExperience` ("Insurance Operations Head", "BPO Operations Director").

Multi-location (from `preferences.locations` or inferred geography), remote/hybrid/onsite captured separately, original posting date + discovery date recorded, duplicates detected across portals (canonical URL), closed/expired jobs flagged, source reliability tracked, full JD stored wherever accessible.

**JD source quality → evaluation tier** (no high-confidence score from a snippet):
| JD source quality | Evaluation |
|---|---|
| Complete JD fetched | Full evaluation (confidence up to High) |
| Partial JD / snippet | Provisional evaluation (confidence ≤ Medium) |
| No usable JD | Not evaluated |

Respect each portal's access restrictions + rate limits. Reuse the SSRF-safe
fetcher (`02_fetch_jds.py`'s `PinnedHTTPSConnection`).

---

## 7. Security, privacy, caching

**Server-side only:** the z-ai API key never reaches the browser. The client
calls only `/api/evaluate` + `/api/evaluate/status/:id`.

**Upload safeguards:** file-size limit (e.g. 5 MB), allowed MIME/extension
(pdf/docx/txt), reject encrypted/malformed with clear messages, detect scanned
PDF → OCR fallback, preserve headings/bullets/dates, **never log full resume
contents**, delete temp files after processing, candidate data isolated per user.

**Cache keys (version-aware — improving the prompt invalidates old evals):**
| Cache | Key |
|---|---|
| Resume extraction | resume hash + parser version |
| Candidate profile | resume hash + profile-prompt version + model version |
| JD extraction | canonical URL + JD content hash |
| Candidate evaluation | resume hash + JD hash + evaluator version + model version |
| Search results | query + location + filters + search date |

Atomic cache writes, no duplicate concurrent evaluation, TTL + cleanup, cache
outside `scripts/` executable dir. **Privacy:** HMAC-keyed resume hash for
candidate cache IDs — never expose stable raw resume hashes in logs/public IDs.

---

## 8. Components

| # | Component | Purpose | Reuses |
|---|---|---|---|
| 1 | `scripts/candidate_profile.py` | resume text → profile JSON (2-layer) | new; mirrors the Shruti SYSTEM prompt |
| 2 | `scripts/evaluate_candidate.py` | profile + JD → evaluation JSON (3-stage, templated SYSTEM, auditable gates) | generalizes `03_evaluate.py` |
| 3 | `scripts/job_search.py` | profile → 3 query groups → fresh postings | generalizes `01_search_jobs.py` |
| 4 | `scripts/candidate_profile_manager.py` | store/load profiles, multiple resume versions, preferences, invalidation | new |
| 5 | `scripts/server.py` (modify) | `POST /api/evaluate` + `GET /api/evaluate/status/:id` + cancel + SQLite + async worker | existing server scaffolding |
| 6 | `download/AutoHire_auto.html` (Phase 1 minimal client) | drop resume → poll → render evidence/gaps/gates/confidence | mammoth/pdf.js already in the page |
| 7 | `scripts/.eval_cache/` + `scripts/.taskstore/autohire.db` | version-aware cache + persistent task state | new |

---

## 9. Non-negotiables (carried from the safety fix)

1. Eligibility is separate from fitment.
2. Role-family gate — a "Director" title is not sufficient.
3. Mandatory gates checked; failed gate caps score + forces Low/Skip.
4. Every strength cites a resume fact AND a JD requirement.
5. Confidence is independent of fit; Low when JD thin.
6. Scoring discipline — 85+ only for near-exact matches with strong evidence.
7. Fixed recommendation mapping (§5).
8. **Evidence validation:** quoted evidence must be verifiable against the resume text (server-side substring/semantic check). No invented evidence.
9. No single misleading "fit %" — always show evidence + gaps + gates + confidence.

---

## 10. Phased plan

- **Phase 0 (this doc):** freeze schemas, contracts, security, scoring rules.
- **Phase 1:** working end-to-end engine — `candidate_profile.py`, `evaluate_candidate.py`, `job_search.py`, `candidate_profile_manager.py`, `server.py` async API, minimal upload+progress client. Test against 5–10 jobs.
- **Phase 2:** reliability — caching, duplicate detection, persistent jobs, retry/cancel, partial results, failure recovery, audit logs.
- **Phase 3:** multi-family raw job pool — scheduled broad discovery, multiple industry families, location/seniority filters, freshness/expiry, source tracking.
- **Phase 4:** full AutoHire integration — dashboard, candidate-specific cards, evidence/gap/gate panels, resume tailoring, cover letters, application tracking, Genie, DOCX/PDF downloads, full regression.

**Existing Srikant-precomputed HTML:** removed from normal candidate mode; an
optional clearly-labelled **Demo Mode** retained for testing.

The app now runs through the companion server (`http://localhost:8000`) —
`file://` cannot do upload/API workflow.

---

## 11. Non-negotiable regression test

Before scaling beyond 10 jobs, run the **same 10 JDs** against **3 resumes**
(Srikant, Shruti, Sakshi) and assert:
- each candidate gets a genuinely different profile;
- search queries reflect the appropriate role families;
- each candidate gets an independent evaluation;
- mandatory gates identify real gaps;
- no candidate-specific information leaks into another candidate's results;
- incomplete JDs never receive misleading high-confidence scores;
- changing a resume invalidates its previous evaluations.

Test JD set: `data/jd/` (10 files listed in `/tmp/test10.txt`).
