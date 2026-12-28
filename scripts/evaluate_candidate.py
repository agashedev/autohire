#!/usr/bin/env python3
"""Phase 2 — Candidate-specific job evaluation (domain-agnostic, trajectory-aware).

Three stages (one z-ai chat call per resume x JD):
  Stage 1: extract the JD's requirements (experience/operational/technical/
           preferred/location/business; mandatory vs preferred; importance).
  Stage 2: compare each requirement against candidate evidence with statuses
           met / partially_met / not_evidenced / contradicted.
  Stage 3: eligibility (any critical mandatory gate not_evidenced/contradicted
           -> not eligible) + suitability (7 domain-agnostic weighted dimensions)
           + trajectory verdict + confidence + recommendation.

Generalized from v1 (which hardcoded 7 ops/BPO/shared-services dimensions):
  - 7 DOMAIN-AGNOSTIC dimensions that apply to ANY professional role.
  - A new trajectoryFit dimension + trajectoryVerdict that reads the career
    graph's seniority trajectory + role families to judge whether the role is a
    natural next step, a lateral move, a stretch, a regression, or a mismatch.
  - Trajectory tier-caps (frozen M3-v5 discipline): stretch <=85, regression
    <=49, mismatch <=29 — a poor trajectory fit caps the overall score, not
    just averages.
  - The LLM is fed the full CAREER GRAPH (roles, trajectory, domains, skills),
    not just a flat title/keyword list.

Frozen discipline preserved (spec §9): eligibility != suitability; 49-cap on
ineligibility; 4 gate statuses; verdict mapping; server-side score recompute
(don't trust LLM arithmetic); server-side evidence validation (LLM cannot
invent evidence); confidence independent of fit.

Cache: resume hash + JD hash + evaluator version + model version (§7).
Evaluator version bumped to eval-v2 (was eval-v1) -> v1 caches miss cleanly.
"""
import json, subprocess, re, time, hashlib, tempfile, os, difflib
from pathlib import Path
from candidate_profile import _repair_json, _safe_write_json, llm_generate  # JSON salvage + Windows-safe cache write + Gemini client

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "scripts" / ".eval_cache"
CACHE.mkdir(parents=True, exist_ok=True)
TMP = Path(tempfile.gettempdir()) / "zai_eval_cand.json"

EVALUATOR_VERSION = "eval-v7"          # bumped: new evidence matcher, unevidenced-gate cap, JD sectioning, lower-only gate reconciliation
MODEL_VERSION = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")   # informational; the cache key also hashes the live model + prompt (see _cache_extra)
SCHEMA_VERSION = "1.0"
MIN_JD_CHARS = 200                    # below this, a JD is too thin for High/Medium confidence (§9 rule 5)

# Domain-agnostic dimension set (weights sum to 1.0). Applies to any profession.
DIMENSIONS = [
    ("coreFunctionFit", 0.25),       # candidate's actual role family vs JD's core function
    ("mandatoryRequirements", 0.25), # critical mandatory gates met
    ("trajectoryFit", 0.15),         # natural next step / lateral / stretch / regression / mismatch
    ("leadershipScopeFit", 0.10),    # leadership/team/P&L scope vs JD's leadership requirement
    ("domainIndustryFit", 0.10),     # candidate's domain accumulation vs JD's industry/business model
    ("technicalSkillsFit", 0.10),    # skills/tools vs JD's technical/skill requirements
    ("educationCertsFit", 0.05),     # education/certs vs JD's requirements
]

# Trajectory tier-caps (frozen M3-v5 discipline): a poor trajectory fit caps the
# OVERALL score, not just the trajectoryFit dimension. None = no cap.
TRAJECTORY_CAPS = {
    "natural-next-step": None,
    "lateral": None,
    "stretch": 85,
    "regression": 49,
    "mismatch": 29,
}


# ── config + tunables (v7.5.56) ─────────────────────────────────────────────
def _load_candidate_defaults() -> dict:
    try:
        return json.loads((ROOT / "config" / "candidate_defaults.json").read_text(encoding="utf-8"))
    except Exception:
        return {}

# Settings resolve at CALL time (server.py loads .env after importing this module). A module attribute set to
# a non-None value (tests, scripts) overrides the environment.
JD_MAX_CHARS = None; UNEVIDENCED_CRITICAL_CAP = None; LEAN_EVAL = None; SELF_CONSISTENCY = None

def _env_int(name: str, default: int) -> int:
    try: return int(os.environ.get(name, str(default)) or default)
    except ValueError: return default

def jd_max_chars() -> int:
    v = JD_MAX_CHARS if JD_MAX_CHARS is not None else _env_int("AUTOHIRE_JD_MAX_CHARS", 9000)
    return max(3000, min(v, 20000))

def unevidenced_cap() -> int:
    """A critical mandatory requirement the resume never mentions is UNKNOWN, not proof of a gap
    (prompt rule 3) - but it must not let a score reach Apply/Strong untested. 0 disables."""
    return UNEVIDENCED_CRITICAL_CAP if UNEVIDENCED_CRITICAL_CAP is not None else _env_int("AUTOHIRE_UNEVIDENCED_CAP", 74)

def lean_eval() -> bool:
    return bool(LEAN_EVAL) if LEAN_EVAL is not None else os.environ.get("AUTOHIRE_LEAN_EVAL", "1") == "1"

def self_consistency() -> bool:
    return bool(SELF_CONSISTENCY) if SELF_CONSISTENCY is not None else os.environ.get("AUTOHIRE_SELF_CONSISTENCY", "0") == "1"

_BOILERPLATE = re.compile(
    r"(equal opportunity|eeo\b|affirmative action|reasonable accommodation|we do not discriminate|"
    r"background check|e-verify|privacy (policy|notice)|applicant privacy|data protection|"
    r"by applying,? you (agree|consent)|this job posting is|recruitment agenc|unsolicited (resumes|cv)|"
    r"benefits include|health,? dental|401\(k\)|paid time off|perks)", re.I)
_REQ_HEAD = re.compile(
    r"^(requirements?|qualifications?|what you.?ll (need|bring|do)|you have|must[- ]have|responsibilit|"
    r"key (duties|responsibilit)|about the role|the role|role overview|what we.?re looking for|"
    r"skills|experience|who you are|minimum|preferred|nice to have)", re.I)

def prepare_jd(jd_text: str, limit: int | None = None) -> str:
    """Return the most decision-relevant part of a JD within `limit` chars.
    v7.5.56: the old code did jd_text[:4000], which cut off requirements/qualifications that
    usually sit in the second half of a JD (median stored JD ~5,000 chars). Now: drop obvious
    boilerplate paragraphs (EEO, benefits, privacy), then, if still too long, keep the opening
    plus requirement/responsibility sections first and fill with the rest."""
    limit = limit or jd_max_chars()
    text = (jd_text or "").replace("\r\n", "\n").strip()
    if len(text) <= limit:
        return text
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n(?=[A-Z][^\n]{0,60}:?\n)", text) if p.strip()]
    kept = [p for p in paras if not (len(p) < 700 and _BOILERPLATE.search(p))]
    joined = "\n\n".join(kept)
    if len(joined) <= limit:
        return joined
    head = joined[:1500]
    rest = kept[:]
    priority, other, used = [], [], 0
    section_on = False
    for p in rest:
        first = p.split("\n", 1)[0].strip(" :-•*#")
        if _REQ_HEAD.match(first):
            section_on = True
        elif len(p) < 80 and p.endswith(":") is False and not _REQ_HEAD.match(first) and first.istitle():
            section_on = False
        (priority if section_on else other).append(p)
    out = [head]; used = len(head)
    for p in priority + other:
        if p in head:
            continue
        if used + len(p) + 2 > limit:
            continue
        out.append(p); used += len(p) + 2
    return "\n\n".join(out)[:limit]

def _text_items(items) -> str:
    """Join a list of str|dict into a string, extracting a text field from dicts.
    Defensive: the profile LLM sometimes enriches list items into objects."""
    out = []
    for it in (items or []):
        if isinstance(it, str):
            out.append(it)
        elif isinstance(it, dict):
            out.append(it.get("skill") or it.get("name") or it.get("qualification")
                       or it.get("text") or it.get("title") or json.dumps(it, ensure_ascii=False))
    return "; ".join(out)

def _profile_block(profile: dict) -> str:
    """Render the CAREER GRAPH into the SYSTEM prompt (not just a flat title list)."""
    f = profile.get("facts", {})
    inf = profile.get("inferences", {})
    g = f.get("careerGraph", {}) or {}
    c = g.get("computed", {}) or {}
    roles = g.get("roles", [])
    roles_summary = "; ".join(
        f"{r.get('title','')} @ {r.get('company','')} "
        f"({r.get('startDate','')}-{r.get('endDate','')}, sr:{r.get('seniorityLevel','?')}, "
        f"team:{r.get('teamSize','?')})"
        for r in roles[:6])
    traj = " -> ".join(c.get("seniorityTrajectory", []))
    domains = ", ".join(f"{d['industry']} {d['years']}y" for d in c.get("domainAccumulation", []))
    skills = ", ".join(s.get("name", "") for s in g.get("skills", [])[:25])
    edu = "; ".join(f"{e.get('degree','')} {e.get('field','')} {e.get('institution','')}".strip()
                    for e in g.get("education", []))
    certs = ", ".join(cc.get("name", "") for cc in g.get("certifications", []))
    fams = ", ".join(f"{r['name']} ({r.get('confidence',0):.2f})" for r in inf.get("roleFamilies", []))
    tp = inf.get("trajectoryProfile", {}) or {}
    ey = inf.get("experienceYears", {}) or {}
    prefs = profile.get("preferences", {}) or {}
    declared_targets = (prefs.get("targetTitles") or prefs.get("targetRoles") or
                        prefs.get("roleTargets") or [])
    if isinstance(declared_targets, str):
        declared_targets = [declared_targets]
    # Established target families come from config/candidate_defaults.json (editable per candidate);
    # if absent we rely on roles inferred from the resume instead of a hard-coded ops/BPO list.
    cfg = _load_candidate_defaults()
    default_targets = cfg.get("defaultTargets") or (
        list(tp.get("naturalNextSteps", []) or []) + list(tp.get("likelyLateral", []) or [])
        + [r.get("name", "") for r in inf.get("roleFamilies", []) if r.get("name")])
    target_text = "; ".join(str(x) for x in (declared_targets or default_targets)) or "inferred from resume"
    interpretation = cfg.get("interpretationNote", "") if not declared_targets else ""
    try:
        import location_pref as _lp
        location_priorities = _lp.profile_text()
    except Exception:
        location_priorities = ""
    return f"""CANDIDATE CAREER GRAPH (fixed for this evaluation):
- Name: {f.get('name','unknown')}  | Resume hash: {profile.get('resumeHash','?')}
- Total experience: {ey.get('value','?')}y ({ey.get('source','?')})
- Current seniority: {c.get('currentSeniority','unknown')}  | Progression: {c.get('progression','unknown')}
- Seniority trajectory (chronological, oldest->newest): {traj or 'unknown'}
- Role families (inferred): {fams or 'unknown'}
- Functional expertise: {_text_items(inf.get('functionalExpertise', [])) or 'unknown'}
- Leadership scope: {inf.get('leadershipScope','not stated')}
- Domain accumulation: {domains or 'unknown'}
- Skills: {skills or 'none stated'}
- Education: {edu or 'not parsed'}
- Certifications: {certs or 'none'}
- Work history (most-recent first, up to 6): {roles_summary or 'unknown'}
- Trajectory profile: naturalNextSteps={tp.get('naturalNextSteps',[])}, likelyLateral={tp.get('likelyLateral',[])}, stretchMoves={tp.get('stretchMoves',[])}
- Mandatory qualifications the resume ACTUALLY supports: {_text_items(inf.get('supportedMandatory', [])) or 'none stated'}
- Career-transition possibilities: {json.dumps(inf.get('careerTransitions', []))}
- Warnings: {json.dumps(inf.get('warnings', []))}
- Target preferences (user-supplied, respect them): {json.dumps(profile.get('preferences', {}))}
- Candidate's target role families: {target_text}
- {interpretation}
- Geography: infer from resume unless preferences.locations set.
- {location_priorities}"""

SYSTEM_TMPL = """You are an expert technical recruiter evaluating whether ONE job posting is a genuine fit for ONE candidate. You are DOMAIN-AGNOSTIC — the candidate may be from any profession (engineering, operations, finance, marketing, design, healthcare, sales, product, etc.). You output ONE JSON object and NOTHING else (no markdown, no prose).

{profile_block}

EVALUATION RULES (non-negotiable):
1. SEPARATE THREE DECISIONS: (a) skillsFitScore = how well the resume matches the work; (b) applyEligibility = whether location, work authorisation and mandatory personal credentials permit applying; (c) roleRelevance = whether the actual function/seniority belongs to the candidate's documented or explicitly targeted career families. Never mix these into one number. A location restriction or unverified country/credential must NOT lower skillsFitScore. Show it as a separate eligibility status and one-line warning.
2. ROLE-FAMILY GATE: a title containing "Director"/"Head"/"VP" is NOT sufficient. Read the responsibilities. A specialist role outside the candidate's actual career trajectory (e.g. pure HR for an engineering candidate, software engineering for a finance candidate, clinical for a sales candidate) -> eligible=false with a reason. Do NOT inflate matchScore.
3. MANDATORY GATES: for every requirement with mandatory=true, set a gate status. Statuses: met | partially_met | not_evidenced | contradicted. not_evidenced means "the resume does not mention this" — it is NOT proof the candidate lacks it. A critical job-skill/experience requirement that is contradicted can cap skillsFitScore at 49. Missing/unverified location or personal licence requirements must block apply-readiness or show Eligibility unclear, but must NOT be represented as poor skills fit.
4. EVIDENCE-BASED: every gate's resumeEvidence must be a SHORT phrase that appears (or nearly appears) in the resume. If you cannot cite a resume phrase, set resumeEvidence=[] and status=not_evidenced. Do NOT invent evidence.
5. CONFIDENCE IS INDEPENDENT OF FIT: driven by JD completeness + evidence quality. Low if the JD is a thin snippet or evidence is weak. Never self-award High confidence on a snippet/partial JD.
6. SCORING DISCIPLINE: 7 domain-agnostic dimensions, weights: coreFunctionFit .25, mandatoryRequirements .25, trajectoryFit .15, leadershipScopeFit .10, domainIndustryFit .10, technicalSkillsFit .10, educationCertsFit .05. weightedScore = sum(score*weight). 85+ only for near-exact matches with strong evidence across all dimensions. Do NOT cap skillsFitScore merely because location or personal credential eligibility is unclear/blocked. Only a genuine role-function mismatch or contradicted critical job-skill requirement may cap skills fit.
7. TRAJECTORY FIT: assess trajectoryVerdict from the candidate's seniority trajectory + role families vs the JD's seniority band + function. One of: natural-next-step | lateral | stretch | regression | mismatch. natural-next-step = a clear next step on their arc; lateral = a sideways move at a comparable level; stretch = ambitious but plausible; regression = below their current level; mismatch = a different direction entirely. This drives an OVERALL cap: stretch<=85, regression<=49, mismatch<=29 (natural-next-step/lateral = no cap).
8. VERDICT MAPPING: recommendation must reflect BOTH skills fit and apply-readiness. For a strong skills match with unresolved country/credential eligibility, use "Check eligibility" and preserve the skills-fit score. For an explicit location prohibition use "Not eligible — location restriction". Use "Low Fit / Skip" for genuinely low skills fit or role-function mismatch, not merely unknown geography.
9. TRANSFERABLE SKILLS & TAILORING (act smart; NEVER invent evidence): for each JD requirement the candidate does NOT directly meet, check whether they hold a TRANSFERABLE skill — the same underlying competency under a different domain label (e.g. "Revenue Cycle Management (RCM)" <-> "revenue generation / billing & collections ownership in BPO"; "Lean Six Sigma" <-> "process-improvement / quality-ops leadership"; "stakeholder management" <-> "client governance"). For each REAL bridge, add a transferable entry with a concrete bridge sentence. Then produce tailoring: 2-4 concrete, resume-specific suggestions on how to position THIS resume for THIS JD (which facts to lead with, how to relabel a skill to mirror the JD's vocabulary, a one-line bridge statement). Finally compute adjustedFitScore = weightedScore re-computed CREDITING transferable skills (a bridged competency earns partial credit toward the matching dimension), CAPPED by any HARD mandatory gate that cannot be bridged (a license, a regulated years-of-experience floor the candidate truly lacks). adjustedFitScore may EXCEED weightedScore when transferable skills meaningfully bridge; it must never exceed it by inventing evidence. adjustedFitScore is the realistic fit IF the candidate tailors + positions transferable skills — it does NOT change eligibility or the raw weightedScore.
10. GAP HONESTY (the number MUST agree with your own gaps): every entry in "gaps" needs a matching entry in "gapDetails" with severity: major = a mandatory/critical requirement, or the industry/product/technical domain the business is built on, that the resume does not evidence; moderate = a clear shortfall that interviewers will probe; minor = nice-to-have. The dimension scores must reflect them: a major industry/domain gap puts domainIndustryFit at 45 or below; a major technical gap puts technicalSkillsFit at 45 or below. A score of 85+ is not allowed with any major gap, and 90+ not with more than one gap of any kind. Do NOT write a glowing summary and a high score while listing unresolved major gaps.

THREE-STAGE PROCESS (do all three, output once):
Stage 1 — extract the JD's requirements (classify each: experience/operational/technical/preferred/location/business; mandatory true/false; importance critical/high/important/preferred; jdExcerpt = the exact JD phrase).
Stage 2 — for each requirement, set a gate (status + resumeEvidence + confidence + explanation).
Stage 3 — compute eligibility, trajectoryVerdict, the 7-dimension suitability scores + weightedScore, confidence, strengths (each cites resumeFact + requirement id), gaps, recommendation, summary.

OUTPUT JSON:
{{
  "requirements": [{{"id":"r1","text":"…","classification":"experience|operational|technical|preferred|location|business","mandatory":true,"importance":"critical|high|important|preferred","jdExcerpt":"…"}}],
  "gates": [{{"id":"r1","text":"…","classification":"…","mandatory":true,"importance":"critical|high|important|preferred","status":"met|partially_met|not_evidenced|contradicted","resumeEvidence":["<short resume phrase>"],"confidence":0.0,"explanation":"…"}}],
  "eligible": <bool>,
  "eligibilityReason": "<one sentence>",
  "trajectoryVerdict": "<natural-next-step|lateral|stretch|regression|mismatch>",
  "trajectoryReason": "<one sentence, citing the career arc>",
  "suitability": {{
    "dimensions": {{"coreFunctionFit":{{"score":0,"weight":0.25}},"mandatoryRequirements":{{"score":0,"weight":0.25}},"trajectoryFit":{{"score":0,"weight":0.15}},"leadershipScopeFit":{{"score":0,"weight":0.10}},"domainIndustryFit":{{"score":0,"weight":0.10}},"technicalSkillsFit":{{"score":0,"weight":0.10}},"educationCertsFit":{{"score":0,"weight":0.05}}}},
    "weightedScore": <0-100 int>
  }},
  "confidence": "<Low|Medium|High>",
  "confidenceReason": "<one sentence>",
  "strengths": [{{"resumeFact":"…","jdRequirement":"r1"}}],
  "gaps": ["<specific gap>", …],
  "gapDetails": [{{"gap":"<same text as in gaps>","severity":"minor|moderate|major","dimension":"coreFunctionFit|mandatoryRequirements|trajectoryFit|leadershipScopeFit|domainIndustryFit|technicalSkillsFit|educationCertsFit"}}],
  "recommendation": "<Strong Match|Apply|Consider|Low Fit / Skip>",
  "summary": "<2-3 sentences, plain English, for the candidate>",
  "transferable": [{{"jdRequirement":"r3","jdSkill":"<JD skill/need the candidate lacks directly>","candidateSkill":"<resume skill that transfers>","bridge":"<one sentence: why this competency transfers>"}}],
  "tailoring": ["<concrete, resume-specific positioning suggestion for this JD>", …],
  "adjustedFitScore": <0-100 int>
}}
"""


def _build_system(profile_block: str, lean: bool | None = None) -> str:
    """Render the system prompt. Lean mode drops rule 9 and the transferable/tailoring/adjustedFitScore
    output fields so the model spends its tokens on requirement extraction + gating (the part that
    determines accuracy). Tailoring can then be generated on demand via tailor_job()."""
    lean = lean_eval() if lean is None else lean
    tmpl = SYSTEM_TMPL
    if lean:
        a = tmpl.index("\n9. TRANSFERABLE SKILLS"); b = tmpl.index("\n\nTHREE-STAGE PROCESS")
        tmpl = tmpl[:a] + tmpl[b:]
        a = tmpl.index(',\n  "transferable"'); b = tmpl.index('"adjustedFitScore": <0-100 int>') + len('"adjustedFitScore": <0-100 int>')
        tmpl = tmpl[:a] + tmpl[b:]
    return tmpl.format(profile_block=profile_block)

USER_TMPL = """CANDIDATE RESUME TEXT:
<<<
{resume}
>>>

JOB POSTING (url: {url}; company: {company}; title: {title}; jdSourceQuality: {jdq}):
<<<
{jd}
>>>

Evaluate this job for the candidate. All three stages, one JSON object, nothing else."""

# ── evidence validation (server-side, §9 rule 8) ────────────────────────────
def _normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).replace("  ", " ").strip()

def _evidence_in_resume(phrase: str, resume_norm: str, resume_tokens: set) -> tuple[bool, str]:
    """Return (verifiable, note). v7.5.56: verbatim substring first, then an ORDERED fuzzy match
    (best sliding window of resume words vs the phrase, ratio >= 0.80). The old unordered
    word-overlap test (>=0.65) let unrelated phrases pass if they merely shared common words."""
    p = _normalize(phrase)
    if not p:
        return True, ""
    if p in resume_norm:
        return True, "verbatim"
    pt = p.split()
    if not pt:
        return False, "no tokens"
    if len(pt) < 3:
        # very short phrases ("SaaS", "P&L") must appear verbatim as whole words
        return (bool(re.search(r"\b" + re.escape(p) + r"\b", resume_norm)), "short-phrase")
    rtoks = resume_norm.split()
    n = len(pt)
    best = 0.0
    anchor = {w for w in pt if len(w) > 3}
    for i in range(0, max(1, len(rtoks) - n + 1)):
        win = rtoks[i:i + n + 2]
        if anchor and not (anchor & set(win)):
            continue                                  # cheap prefilter: window shares no meaningful word
        r = difflib.SequenceMatcher(None, pt, win[:n], autojunk=False).ratio()
        if r > best:
            best = r
            if best >= 0.999:
                break
    if best >= 0.80:
        return True, f"fuzzy {best:.0%}"
    return False, "unverified"

def validate_evidence(result: dict, resume_text: str) -> dict:
    """Check every gate's resumeEvidence against the resume. v7.5.56: only UNVERIFIED phrases are
    dropped; a gate keeps its status if at least half its phrases verify (met -> partially_met when
    some are dropped), and is downgraded to not_evidenced only when nothing verifies. Confidence is
    lowered when a third or more of all phrases fail, or when a CRITICAL gate lost evidence."""
    rnorm = _normalize(resume_text)
    rtok = set(rnorm.split())
    unver = 0; total = 0; critical_hit = False
    for g in result.get("gates", []):
        ev = g.get("resumeEvidence", [])
        verified = []
        for phrase in ev:
            total += 1
            ok, note = _evidence_in_resume(phrase, rnorm, rtok)
            if ok:
                verified.append(phrase)
            else:
                unver += 1
        g["resumeEvidence"] = verified
        # Location/credential checks are independently evidenced from the JD and
        # are intentionally exempt from resume-phrase requirements.
        resume_based = g.get("classification") != "location" and g.get("id") != "credential_regulated"
        g["evidenceVerified"] = (len(verified) == len(ev) and bool(ev)) if resume_based else True
        if not resume_based:
            continue
        previous = g.get("status")
        if not verified:
            g["status"] = "not_evidenced"
            note = " [no verifiable resume evidence supplied]" if not ev else " [evidence unverified against resume]"
            g["explanation"] = (g.get("explanation", "") + note).strip()
            if previous in ("met", "partially_met"):
                g["evidenceStatusBeforeValidation"] = previous
            if ev and g.get("importance") == "critical" and g.get("mandatory"):
                critical_hit = True
        elif len(verified) < len(ev):
            g["explanation"] = (g.get("explanation", "") + f" [{len(ev)-len(verified)} of {len(ev)} evidence phrases unverified and dropped]").strip()
            if previous == "met" and len(verified) * 2 < len(ev):
                g["status"] = "partially_met"; g["evidenceStatusBeforeValidation"] = previous
    if unver > 0:
        result["evidenceWarnings"] = unver
        if total and (unver / total >= 1/3 or critical_hit):
            cur = result.get("confidence", "Medium")
            result["confidence"] = "Low" if cur in ("Medium", "High") else cur
        result["confidenceReason"] = (result.get("confidenceReason", "") + f" {unver} evidence phrase(s) unverified.").strip()
    return result


def _gate_reconciliation(gates: list) -> float | None:
    """Deterministic 0-100 score for mandatory resume-based gates (met 100 / partial 60 / unknown 35 /
    contradicted 0, weighted by importance). Used LOWER-ONLY: it can pull an inflated LLM
    'mandatoryRequirements' score down towards what the gates actually show, never raise it."""
    wmap = {"critical": 3.0, "high": 2.0, "important": 1.0, "preferred": 0.5}
    vmap = {"met": 100.0, "partially_met": 60.0, "not_evidenced": 35.0, "contradicted": 0.0}
    num = den = 0.0
    for g in gates:
        if not g.get("mandatory") or g.get("classification") == "location" or g.get("id") in ("credential_regulated", "geo_country"):
            continue
        w = wmap.get(g.get("importance"), 1.0)
        num += w * vmap.get(g.get("status"), 35.0); den += w
    return (num / den) if den else None


# Deterministic work-country and regulated-credential checks.
def _candidate_country(profile, resume_text):
    prefs = profile.get("preferences", {}) or {}
    if isinstance(prefs.get("country"), str) and prefs.get("country").strip():
        return prefs["country"].strip()
    home = (_load_candidate_defaults().get("homeCountry") or "").strip()
    blob = " ".join(str(prefs.get(k, "")) for k in ("locations", "location", "countries", "workLocations")) + " " + (resume_text or "")[:5000]
    if home and home.lower() != "india" and re.search(r"\b" + re.escape(home) + r"\b", blob, re.I):
        return home
    return "India" if re.search(r"\b(India|Delhi|Noida|Ghaziabad|Mumbai|Bengaluru|Bangalore|Hyderabad|Pune|Chennai)\b", blob, re.I) else "unknown"

def _outside_india(location: str) -> bool:
    try:
        from ranking import outside_home_country
        return outside_home_country(location or "", "India")
    except Exception:
        return False

def _real_world_gates(profile, resume_text, job, jd_text):
    low = " ".join([str(job.get("title", "")), str(job.get("location", "")), str(job.get("locationHint", "")), jd_text or ""]).lower()
    gates=[]; country=_candidate_country(profile, resume_text)
    us_remote_label=bool(re.search(r"\b(remote\s+(?:within\s+)?(?:the\s+)?u\.?s\.?|remote\s+usa|remote\s+us)\b",low))
    explicit_us_only=bool(re.search(r"\b(must\s+(?:be|reside)\s+in\s+(?:the\s+)?u\.?s\.?|reside\s+in\s+(?:the\s+)?(?:united states|u\.?s\.?)|only\s+(?:in|within)\s+(?:the\s+)?(?:united states|u\.?s\.?)|not\s+hiring\s+outside\s+(?:the\s+)?u\.?s\.?|work\s+must\s+be\s+performed\s+in\s+(?:the\s+)?u\.?s\.?|authorized\s+to\s+work\s+in\s+the\s+u\.?s\.?)\b",low))
    worldwide=bool(re.search(r"\b(work from anywhere|anywhere in the world|worldwide remote|global remote|remote worldwide|open to candidates worldwide|any country)\b",low))
    india=bool(re.search(r"\b(remote\s+in\s+india|india[- ]based candidates|candidates?\s+in\s+india|eligible\s+to\s+work\s+from\s+india|india\s+remote)\b",low))
    if explicit_us_only and country=="India" and not worldwide and not india:
        gates.append({"id":"geo_country","text":"Work-country eligibility (India vs US-only)","classification":"location","mandatory":True,"importance":"critical","status":"contradicted","resumeEvidence":[],"sourceEvidence":"Posting explicitly restricts work to the United States.","explanation":"The posting explicitly restricts work to the US; an India-based candidate cannot perform this role from India."})
    elif (us_remote_label or explicit_us_only) and not worldwide and not india:
        gates.append({"id":"geo_country","text":"Work-country eligibility","classification":"location","mandatory":True,"importance":"critical","status":"not_evidenced","resumeEvidence":[],"sourceEvidence":"Posting is labelled Remote US or contains a US work restriction.","explanation":"WORK-COUNTRY CHECK: This is labelled Remote US, but the posting does not confirm that India-based candidates are allowed. Confirm India eligibility with the employer; do not assume US remote means worldwide remote."})
    elif country=="India" and not worldwide and not india and _outside_india(job.get("location","")):
        gates.append({"id":"geo_country","text":"Work-country eligibility","classification":"location","mandatory":True,"importance":"critical","status":"not_evidenced","resumeEvidence":[],"sourceEvidence":"Posting location: "+str(job.get("location","")),"explanation":"WORK-COUNTRY CHECK: this role is based in "+str(job.get("location",""))+". It only works if the employer lets you work remotely from India - ask the recruiter before applying."})
    elif worldwide or india:
        gates.append({"id":"geo_country","text":"Work-country eligibility","classification":"location","mandatory":True,"importance":"critical","status":"met","resumeEvidence":[],"sourceEvidence":"Posting states worldwide or India eligibility.","explanation":"Posting explicitly permits worldwide or India-based work."})
    lic_patterns=[(r"\b(?:must|required to)\s+(?:hold|have|maintain)\s+(?:an?\s+)?(?:active\s+)?(?:u\.?s\.?\s+)?(?:state\s+)?(?:life|health|property\s*(?:and|&)\s*casualty|p\s*&\s*c|insurance\s+producer|insurance\s+agent)\s+(?:producer\s+)?licen[cs]e\b","US insurance producer/agent licence"),(r"\b(?:active|valid)\s+(?:life|health|property\s*(?:and|&)\s*casualty|p\s*&\s*c|insurance\s+producer|insurance\s+agent)\s+licen[cs]e\s+(?:required|is required|mandatory)\b","active insurance licence"),(r"\b(?:must|required to)\s+(?:hold|have|maintain)\s+(?:an?\s+)?(?:active\s+)?(?:series\s+\d+|nmls|cpa|cfa|bar|medical|nursing)\s+(?:licen[cs]e|certification|registration)\b","regulated professional credential")]
    found=next((label for pat,label in lic_patterns if re.search(pat,low,re.I)),None)
    if not found and re.search(r"\b(?:must|required to)\s+(?:hold|have|maintain)\b.{0,100}\b(licen[cs]e|certification|registration)\b",low,re.I) and re.search(r"\b(insurance|producer|agent|life|health|series\s+\d+|nmls|cpa|cfa|bar|medical|nursing)\b",low,re.I): found="mandatory regulated professional credential"
    if not found and re.search(r"\b(licensed insurance agent|licensed producer|insurance license required|insurance licence required|must be licensed)\b",low): found="professional insurance licence"
    if found:
        rlow=(resume_text or "").lower()
        personal=bool(re.search(r"\b(i am|currently hold|hold|licensed as|personally hold)\b.{0,100}\b(insurance|producer|agent|series\s+\d+|nmls|cpa|cfa)\b.{0,60}\b(licen[cs]e|certification|registration)\b",rlow,re.S) or re.search(r"\b(insurance|producer|agent|series\s+\d+|nmls|cpa|cfa)\s+(?:producer\s+)?licen[cs]e\s*[:\-]",rlow,re.S))
        status="met" if personal else "not_evidenced"
        explanation="Personal credential appears in resume; verify current validity and jurisdiction." if personal else "A personal regulated credential is required. Managing licensed agents is not equivalent; no personal credential is evidenced in the resume."
        gates.append({"id":"credential_regulated","text":"Personal credential: "+found,"classification":"technical","mandatory":True,"importance":"critical","status":status,"resumeEvidence":[],"sourceEvidence":"Posting contains a mandatory licence/credential requirement.","explanation":explanation})
    return gates

def _apply_real_world_eligibility(result, profile, resume_text, job, jd_text):
    checks=_real_world_gates(profile,resume_text,job,jd_text); result["eligibilityChecks"]=checks
    if not checks:
        result.setdefault("eligibilityStatus","Likely eligible" if result.get("eligible") else "Not eligible"); return result
    result.setdefault("gates",[]).extend(checks)
    blocked=any(g["status"]=="contradicted" for g in checks); unknown=any(g["status"]=="not_evidenced" for g in checks)
    if blocked:
        result["eligible"]=False; result["eligibilityStatus"]="Not eligible"; result["eligibilityReason"]="A mandatory work-country restriction conflicts with the candidate's location."
    elif unknown:
        # Unknown location/credential evidence is not proof of a skills mismatch.
        # Keep the skills-fit decision intact but label the role as not yet apply-ready.
        result["eligibilityStatus"]="Eligibility unclear"
        result["eligibilityReason"]="CHECK BEFORE APPLYING: " + "; ".join(
            g["explanation"] for g in checks if g["status"]=="not_evidenced"
        )
    else: result["eligibilityStatus"]="Confirmed by detected posting criteria" if result.get("eligible") else "Not eligible"
    result.setdefault("gaps",[]).extend(g["explanation"] for g in checks if g["status"] in ("contradicted","not_evidenced"))
    return result

# ── LLM call ────────────────────────────────────────────────────────────────
def _call_llm(system: str, user: str) -> str:
    return llm_generate(system, user)

def _parse_json(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\n?", "", t)
        t = re.sub(r"\n?```$", "", t)
    s = t.find("{")
    if s < 0:
        raise ValueError("no JSON object in LLM output")
    body = t[s:]
    try:
        return json.loads(body)
    except Exception:
        pass
    e = body.rfind("}")
    if e >= 0:
        try:
            return json.loads(body[:e + 1])
        except Exception:
            pass
    return _repair_json(body)

def _jd_hash(jd_text: str) -> str:
    return hashlib.sha256(jd_text.encode("utf-8")).hexdigest()[:16]

def _cache_extra(system_prompt: str) -> str:
    """Hash of everything that changes the answer: live model, full rendered prompt (which embeds the
    profile + preferences), lean flag and JD limit. Without this, switching GEMINI_MODEL or editing
    preferences silently served stale cached evaluations."""
    model = os.environ.get("GEMINI_MODEL", "")
    return hashlib.sha256(f"{model}|{lean_eval()}|{jd_max_chars()}|{system_prompt}".encode("utf-8")).hexdigest()[:10]

def _cache_key(rhash: str, jhash: str, extra: str = "") -> Path:
    suffix = f"_{extra}" if extra else ""
    return CACHE / f"eval_{rhash}_{jhash}_{EVALUATOR_VERSION}{suffix}.json"

def _fallback_result(rhash, job, reason):
    short = (reason or "evaluation failed").strip()[:180]
    return {
        "evaluation_status": "failed",
        "error": short,
        "eligible": False, "eligibilityReason": short,
        "trajectoryVerdict": "mismatch", "trajectoryReason": short,
        "suitability": {"dimensions": {d[0]: {"score": 0, "weight": d[1]} for d in DIMENSIONS}, "weightedScore": 0},
        "confidence": "Low", "confidenceReason": short,
        "matchScore": None,
        "recommendation": "Not evaluated",
        "requirements": [], "gates": [], "strengths": [], "gaps": [short],
        "summary": f"Evaluation failed: {short}",
        "transferable": [], "tailoring": [], "adjustedFitScore": None,
        "job": {"url": job.get("url", ""), "company": job.get("company", ""), "title": job.get("title", ""),
                "jdHash": "", "jdSourceQuality": job.get("jdSourceQuality", "partial")},
        "candidate": {"resumeHash": rhash},
    }

def _bound_adjusted_fit_score(raw_score, adjusted_score, eligible=True, critical_gate_failed=False):
    """Tailoring estimate may add at most 15 points and cannot bypass hard gates."""
    if not isinstance(adjusted_score, (int, float)):
        return adjusted_score
    raw = max(0, min(100, int(raw_score or 0)))
    adjusted = max(raw, min(100, int(adjusted_score)))
    adjusted = min(adjusted, raw + 15)
    if not eligible or critical_gate_failed:
        adjusted = min(adjusted, 49)
    return adjusted

def _normalize_score_schema(result: dict) -> dict:
    """Normalize known evaluator score schemas; never turn missing scores into 0."""
    suit = result.get("suitability")
    if not isinstance(suit, dict):
        suit = {}
        result["suitability"] = suit
    dims = suit.get("dimensions")
    if not isinstance(dims, dict):
        dims = {}
    aliases = {
        "coreFunctionFit": ("coreFunctionFit", "roleFit"),
        "mandatoryRequirements": ("mandatoryRequirements", "mandatoryFit"),
        "trajectoryFit": ("trajectoryFit", "trajectoryScore"),
        "leadershipScopeFit": ("leadershipScopeFit", "seniorityFit", "leadershipFit"),
        "domainIndustryFit": ("domainIndustryFit", "industryFit", "domainFit"),
        "technicalSkillsFit": ("technicalSkillsFit", "technicalFit", "skillsFit"),
        "educationCertsFit": ("educationCertsFit", "educationFit", "certificationFit"),
    }
    legacy = result.get("scores") if isinstance(result.get("scores"), dict) else {}
    normalized = {}
    for name, weight in DIMENSIONS:
        current = dims.get(name)
        if isinstance(current, dict) and isinstance(current.get("score"), (int,float)):
            score = current["score"]
        elif isinstance(current, (int,float)):
            score = current
        else:
            score = None
            for alias in aliases[name]:
                value = legacy.get(alias)
                if isinstance(value, (int,float)):
                    score = value
                    break
        if score is None:
            continue
        normalized[name] = {"score": max(0,min(100,float(score))),"weight":weight}
    if len(normalized) != len(DIMENSIONS):
        missing = [name for name,_ in DIMENSIONS if name not in normalized]
        raise ValueError("Incomplete evaluator score schema; missing dimensions: " + ", ".join(missing))
    suit["dimensions"] = normalized
    return result


def _validate_evaluation_structure(result: dict) -> dict:
    """Reject structurally inconsistent model output before score calculation."""
    if not isinstance(result, dict):
        raise ValueError("Evaluator output is not an object")
    reqs=result.get("requirements")
    gates=result.get("gates")
    if not isinstance(reqs,list) or not isinstance(gates,list):
        raise ValueError("Requirements and gates must both be arrays")
    req_ids=[str(x.get("id","")) for x in reqs if isinstance(x,dict)]
    if len(req_ids)!=len(reqs) or any(not x for x in req_ids):
        raise ValueError("Every requirement must have an id and be an object")
    if len(set(req_ids))!=len(req_ids):
        raise ValueError("Duplicate requirement IDs")
    gate_ids=[str(x.get("id","")) for x in gates if isinstance(x,dict)]
    if len(gate_ids)!=len(gates):
        raise ValueError("Every gate must be an object")
    unknown=sorted(set(gate_ids)-set(req_ids)-{"geo_country","credential_regulated"})
    if unknown:
        raise ValueError("Gate references unknown requirement IDs: "+", ".join(unknown))
    allowed={"met","partially_met","not_evidenced","contradicted"}
    for g in gates:
        if g.get("status") not in allowed:
            raise ValueError("Invalid gate status for "+str(g.get("id","?")))
        if not isinstance(g.get("resumeEvidence",[]),list):
            raise ValueError("resumeEvidence must be an array")
    if result.get("trajectoryVerdict") not in TRAJECTORY_CAPS:
        raise ValueError("Invalid or missing trajectoryVerdict")
    if result.get("confidence") not in ("Low","Medium","High"):
        raise ValueError("Invalid or missing confidence")
    dims=result.get("suitability",{}).get("dimensions",{})
    if not isinstance(dims,dict):
        raise ValueError("Suitability dimensions missing")
    for name,_ in DIMENSIONS:
        if name not in dims:
            raise ValueError("Missing score dimension: "+name)
        value=dims[name].get("score") if isinstance(dims[name],dict) else dims[name]
        if not isinstance(value,(int,float)) or not 0<=value<=100:
            raise ValueError("Invalid score dimension: "+name)
    return result


def _stamp(result: dict, profile: dict, job: dict, rhash: str, jhash: str, jd_text: str = "") -> dict:
    try:
        from job_facts import extract as _facts
        result["jobFacts"] = _facts(job, jd_text)
    except Exception:
        result.setdefault("jobFacts", {})
    result["schemaVersion"] = SCHEMA_VERSION
    result["candidate"] = {"resumeHash": rhash, "name": profile.get("facts", {}).get("name", "")}
    result["job"] = {"url": job.get("url", ""), "company": job.get("company", ""), "title": job.get("title", ""),
                     "jdHash": jhash, "jdSourceQuality": job.get("jdSourceQuality", "partial"),
                     "portal": job.get("portal", ""), "location": job.get("location", ""),
                     "locationFit": job.get("locationFit", ""), "locationTier": job.get("locationTier", 2)}
    result["evaluatorVersion"] = EVALUATOR_VERSION
    result["modelVersion"] = os.environ.get("GEMINI_MODEL", MODEL_VERSION)
    result["evaluatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    return result


def _run_model(system: str, user: str, rhash: str, job: dict) -> dict:
    """Call the model up to 3 times (parse/validation failures only). No sleep after the last attempt."""
    last_err = ""
    for attempt in range(1, 4):
        try:
            result = _parse_json(_call_llm(system, user))
            result = _normalize_score_schema(result)
            return _validate_evaluation_structure(result)
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:160]}"
            if attempt < 3:
                time.sleep(1.5 * attempt)
    return _fallback_result(rhash, job, last_err)



_DIM_LABEL = {"coreFunctionFit": "Core function fit", "mandatoryRequirements": "Mandatory requirements", "trajectoryFit": "Career trajectory",
              "leadershipScopeFit": "Leadership scope", "domainIndustryFit": "Industry / domain fit", "technicalSkillsFit": "Technical skills", "educationCertsFit": "Education & certifications"}
_SEV_DIM_CAP = {"major": 45, "moderate": 70}

def _infer_gap(text: str) -> tuple[str, str]:
    s = str(text or "").lower()
    sev = "major" if re.search(r"\b(mandatory|required|must[- ]have|critical|essential|minimum)\b", s) else \
          "moderate" if re.search(r"\b(lack|lacks|no direct|not evidenced|unevidenced|without|missing|limited|absence|no evidence|does not (have|show))\b", s) else "minor"
    dim = ("domainIndustryFit" if re.search(r"\b(industry|domain|sector|vertical|market)\b", s) else
           "technicalSkillsFit" if re.search(r"\b(technical|engineering|tool|system|platform|software|hardware|manufactur|certified|stack)\b", s) else
           "educationCertsFit" if re.search(r"\b(degree|education|certif|qualification|mba)\b", s) else
           "leadershipScopeFit" if re.search(r"\b(leadership|team size|p&l|scope|headcount)\b", s) else "mandatoryRequirements")
    return sev, dim

def _gap_details(result: dict) -> list:
    out, seen = [], set()
    for d in (result.get("gapDetails") or []):
        if isinstance(d, dict) and d.get("gap"):
            sev = str(d.get("severity", "")).lower(); dim = d.get("dimension") if d.get("dimension") in _DIM_LABEL else None
            isev, idim = _infer_gap(d["gap"])
            out.append({"gap": str(d["gap"])[:300], "severity": sev if sev in ("minor", "moderate", "major") else isev, "dimension": dim or idim}); seen.add(str(d["gap"])[:60].lower())
    for g in (result.get("gaps") or []):                       # any gap the model forgot to classify
        if isinstance(g, str) and g[:60].lower() not in seen:
            sev, dim = _infer_gap(g); out.append({"gap": g[:300], "severity": sev, "dimension": dim})
    return out

def _calibrate_to_gaps(result: dict, dims: dict) -> list:
    """Make the score agree with the gaps the model itself listed (a '91% match' with two unresolved industry/technical gaps is not
    credible). Lowers affected dimensions, and later caps the weighted score. Returns human-readable adjustment notes."""
    notes, gd = [], _gap_details(result)
    result["gapDetails"] = gd
    for d in gd:
        if d.get("kind") == "location": continue
        cap = _SEV_DIM_CAP.get(d["severity"])
        k = d["dimension"]
        if cap and k in dims and float(dims[k]["score"]) > cap:
            notes.append(f"{_DIM_LABEL[k]} lowered {round(float(dims[k]['score']))} → {cap} ({d['severity']} gap: {d['gap'][:90]})")
            dims[k]["llmScore"] = dims[k].get("llmScore", dims[k]["score"]); dims[k]["score"] = cap
    return notes

def _gap_score_cap(result: dict):
    gd = result.get("gapDetails") or []
    maj = sum(1 for d in gd if d["severity"] == "major"); mod = sum(1 for d in gd if d["severity"] == "moderate")
    if maj >= 2: return 69, f"Capped at 69: {maj} major gaps"
    if maj == 1: return 79, "Capped at 79: 1 major gap"
    if mod >= 3: return 79, f"Capped at 79: {mod} moderate gaps"
    if mod == 2: return 84, "Capped at 84: 2 moderate gaps"
    return None, ""

def _score_and_gate(result: dict, profile: dict, resume_text: str, job: dict, jd_text: str):
    """Server-side validation + scoring. Returns (result, crit_fail) or (failed_result, None)."""
    result = validate_evidence(result, resume_text)
    result = _apply_real_world_eligibility(result, profile, resume_text, job, jd_text)
    gates = result.get("gates", [])
    def _skill_gate(g):
        return (g.get("mandatory") and g.get("importance") == "critical"
                and g.get("classification") not in ("location",) and g.get("id") != "credential_regulated")
    # Frozen rule §9.3: a CONTRADICTED critical mandatory gate forces eligible=False and caps at 49.
    crit_fail = any(_skill_gate(g) and g.get("status") == "contradicted" for g in gates)
    # v7.5.56: a critical gate the resume simply never evidences is UNKNOWN. It no longer lets a score
    # reach Apply/Strong untested: soft-cap below the Apply threshold (disable with AUTOHIRE_UNEVIDENCED_CAP=0).
    unevidenced = [g for g in gates if _skill_gate(g) and g.get("status") == "not_evidenced"]
    if crit_fail and result.get("eligible", False):
        result["eligible"] = False
        result["eligibilityReason"] = (result.get("eligibilityReason", "") + " [a critical mandatory gate was not met]").strip()
    if len(jd_text) < MIN_JD_CHARS:
        if result.get("confidence") in ("High", "Medium"):
            result["confidence"] = "Low"
        result["confidenceReason"] = (result.get("confidenceReason", "") + f" JD is thin ({len(jd_text)} chars).").strip()
    try:
        dims = result["suitability"]["dimensions"]
        # lower-only reconciliation of the LLM's own mandatory-requirements number with its gates
        mand = _gate_reconciliation(gates)
        if mand is not None and "mandatoryRequirements" in dims:
            llm_val = float(dims["mandatoryRequirements"]["score"])
            if mand < llm_val - 15:
                dims["mandatoryRequirements"]["llmScore"] = llm_val
                dims["mandatoryRequirements"]["score"] = round((llm_val + mand) / 2)
                result["gateReconciled"] = True
        adj = _calibrate_to_gaps(result, dims)
        ws = sum(float(dims[name]["score"]) * weight for name, weight in DIMENSIONS if name in dims)
        gcap, gnote = _gap_score_cap(result)
        if gcap is not None and ws > gcap:
            ws = gcap; adj.append(gnote)
        result["scoreAdjustments"] = adj
        try:                                              # a location outside the candidate's priorities is stated, not silently ignored
            if int(job.get("locationTier", 2) or 2) == 3:
                note = f"Location: {job.get('location') or 'this city'} is outside your preferred locations (remote, hybrid, Noida, Delhi, Hyderabad, Visakhapatnam, Nagpur, Ahmedabad) — relocation or a daily move is needed"
                result.setdefault("gaps", []).append(note); result.setdefault("gapDetails", []).append({"gap": note, "severity": "minor", "dimension": "mandatoryRequirements", "kind": "location"})
        except Exception: pass
        if crit_fail:
            ws = min(ws, 49)
        elif unevidenced and unevidenced_cap() and ws > unevidenced_cap():
            ws = unevidenced_cap()
            result["criticalGatesUnevidenced"] = len(unevidenced)
            result.setdefault("gaps", []).append(
                f"{len(unevidenced)} critical requirement(s) not evidenced on the resume - score capped until confirmed.")
        try:                                               # v7.5.65: level and field are checked in code, not left to the model
            from fit_gates import candidate_level, title_level, title_conflict
            cl, tl = candidate_level(resume_text), title_level(job.get("title", ""))
            if cl >= 4 and tl and tl < cl - 0.5:
                ws = min(ws, 59); adj.append(f"Capped at 59: the title “{job.get('title','')}” is below your level (you have held Director / Head roles)")
            conflict = title_conflict(job.get("title", ""), resume_text)
            if conflict:
                ws = min(ws, 49); adj.append(f"Capped at 49: “{job.get('title','')}” is a {conflict} role, a different field from your experience")
            result["scoreAdjustments"] = adj
        except Exception: pass
        cap = TRAJECTORY_CAPS.get(result.get("trajectoryVerdict"))
        if cap is not None:
            ws = min(ws, cap)
        result["suitability"]["weightedScore"] = round(ws)
    except Exception as exc:
        result["evaluation_status"] = "failed"
        result["error"] = "Score calculation failed: " + str(exc)[:180]
        result["matchScore"] = None
        result["recommendation"] = "Not evaluated"
        result["summary"] = ("Evaluation failed: the evaluator returned an incomplete score structure. "
                             "It must be retried; this is not a 0% match.")
        result.setdefault("gaps", []).append(result["error"])
        return result, None
    return result, crit_fail


def _apply_verdict(result: dict, crit_fail: bool) -> dict:
    score = result.get("suitability", {}).get("weightedScore", 0)
    elig = result.get("eligible", False)
    result["adjustedFitScore"] = _bound_adjusted_fit_score(score, result.get("adjustedFitScore"), elig, crit_fail)
    geo_block = any(g.get("id") == "geo_country" and g.get("status") == "contradicted"
                    for g in result.get("eligibilityChecks", []))
    if geo_block:
        result["recommendation"] = "Not eligible — location restriction"
    elif result.get("eligibilityStatus") == "Eligibility unclear":
        result["recommendation"] = "Check eligibility"
    elif not elig or crit_fail or score < 60:
        result["recommendation"] = "Low Fit / Skip"
    elif score >= 85:
        result["recommendation"] = "Strong Match"
    elif score >= 75:
        result["recommendation"] = "Apply"
    else:
        result["recommendation"] = "Consider"
    result.setdefault("eligibilityStatus", "Likely eligible" if result.get("eligible") else "Not eligible")
    result["evaluation_status"] = "evaluated"
    result["matchScore"] = score
    return result


def evaluate(profile: dict, resume_text: str, job: dict, jd_text: str) -> dict:
    """Evaluate one job against one candidate's career graph. Cached (key = resume + JD + evaluator +
    model + prompt/profile/preferences hash). Failed evaluations are NEVER cached (v7.5.56)."""
    rhash = profile.get("resumeHash", "nohash")
    jhash = _jd_hash(jd_text)
    system = _build_system(_profile_block(profile))
    ck = _cache_key(rhash, jhash, _cache_extra(system))
    if ck.exists():
        try:
            cached = json.loads(ck.read_text(encoding="utf-8", errors="replace"))
            stale_fail = ("Evaluation failed" in (cached.get("summary") or "")
                          or cached.get("trajectoryReason") == "evaluation failed"
                          or cached.get("evaluation_status") == "failed")
            if not stale_fail:
                cached["cached"] = True
                if "jobFacts" not in cached:
                    try:
                        from job_facts import extract as _facts
                        cached["jobFacts"] = _facts(job, jd_text)
                    except Exception: pass
                return cached
        except Exception:
            pass
        try: ck.unlink()
        except Exception: pass
    jd_for_model = prepare_jd(jd_text)
    user = USER_TMPL.format(
        resume=resume_text, url=job.get("url", ""), company=job.get("company", ""),
        title=job.get("title", ""), jdq=job.get("jdSourceQuality", "partial"), jd=jd_for_model)
    result = _run_model(system, user, rhash, job)
    if result.get("evaluation_status") == "failed":
        # Return as-is (no fake zero) and do NOT cache: the next run must retry the model call.
        return _stamp(result, profile, job, rhash, jhash, jd_text)
    result, crit_fail = _score_and_gate(result, profile, resume_text, job, jd_text)
    if crit_fail is None:                                   # scoring failed -> not cached either
        return _stamp(result, profile, job, rhash, jhash, jd_text)
    # Optional self-consistency: re-run borderline (60-80) jobs once and average, to damp LLM variance.
    score = result["suitability"]["weightedScore"]
    if self_consistency() and 60 <= score <= 80:
        second = _run_model(system, user, rhash, job)
        if second.get("evaluation_status") != "failed":
            second, cf2 = _score_and_gate(second, profile, resume_text, job, jd_text)
            if cf2 is not None:
                s2 = second["suitability"]["weightedScore"]
                avg = round((score + s2) / 2)
                result["selfConsistency"] = {"scores": [score, s2], "averaged": avg}
                result["suitability"]["weightedScore"] = avg
                crit_fail = crit_fail or cf2
    result = _apply_verdict(result, crit_fail)
    if lean_eval():
        result["transferable"] = []; result["tailoring"] = []; result["adjustedFitScore"] = None
    _stamp(result, profile, job, rhash, jhash, jd_text)
    _safe_write_json(ck, result)
    return result


def tailor_job(profile: dict, resume_text: str, job: dict, jd_text: str, evaluation: dict) -> dict:
    """On-demand tailoring (use with AUTOHIRE_LEAN_EVAL=1): one focused call that returns only
    transferable skills, tailoring suggestions and an adjusted-fit estimate for ONE shortlisted job.
    Not wired into the UI yet - call from a new endpoint/button when you want it."""
    system = ("You are a careful resume-tailoring assistant. Return ONE JSON object: "
              '{"transferable":[{"skill":"","evidence":"verbatim from resume","relevance":""}],'
              '"tailoring":[{"change":"","reason":""}],"adjustedFitScore":<0-100 int>}. '
              "Only use evidence present in the resume. Never invent experience.")
    user = (f"RESUME:\n{resume_text}\n\nJOB: {job.get('title','')} at {job.get('company','')}\n"
            f"JD:\n{prepare_jd(jd_text)}\n\nCURRENT ASSESSMENT: score={evaluation.get('matchScore')}, "
            f"gaps={evaluation.get('gaps', [])}")
    out = _parse_json(_call_llm(system, user))
    score = evaluation.get("matchScore") or 0
    out["adjustedFitScore"] = _bound_adjusted_fit_score(score, out.get("adjustedFitScore"),
                                                        evaluation.get("eligible", True), False)
    return out

# ── CLI for standalone testing ──────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from candidate_profile import derive_profile
    rp = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "resume_shruti.txt")
    jdpath = sys.argv[2] if len(sys.argv) > 2 else None
    text = Path(rp).read_text(errors="replace")
    prof = derive_profile(text)
    if jdpath:
        jd = Path(jdpath).read_text(errors="replace")
        job = {"url": jdpath, "company": "", "title": Path(jdpath).stem, "jdSourceQuality": "full"}
        res = evaluate(prof, text, job, jd)
        print(f"recommendation: {res.get('recommendation')}  | score: {res.get('suitability',{}).get('weightedScore')}  | "
              f"eligible: {res.get('eligible')}  | trajectory: {res.get('trajectoryVerdict')}  | confidence: {res.get('confidence')}")
        if "--full" in sys.argv:
            print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print("profile derived; pass a JD path as arg 2 to evaluate")
