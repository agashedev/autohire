#!/usr/bin/env python3
"""Phase 2 — Candidate profile extraction (domain-agnostic career graph).

A commercial-grade, domain-agnostic parser for ANY professional resume
(engineering, operations, finance, marketing, design, healthcare, sales,
product, ...). Replaces the v1 BPO/insurance-locked regex parser.

DESIGN (honors the frozen contracts in docs/AutoHire_Automated_Search_Spec.md):
- Two-layer profile: `facts` (directly stated) vs `inferences` (interpretation),
  each field evidence-tagged and classified explicit|inferred|unknown.
  Preferences stay user-supplied, never guessed.
- Staged LLM extraction (2 z-ai chat calls) for reliability on long/varied
  resumes — the v1 "one call" rule was error-prone for an ordered career graph.
  profileVersion bumped to 2.0; the version-aware cache invalidates v1 cleanly.
- Server-side computation of tenure, total years, seniority trajectory and
  domain accumulation (never trust LLM arithmetic — spec §9 rule 10).
- HMAC resume hash + version-aware cache (§7). Atomic writes. SQLite store
  lives in candidate_profile_manager.

FACTS now carry a rich `careerGraph`:
  roles[ordered]   : title, company, normalized dates, computed tenureMonths,
                     location, employmentType, seniorityLevel, scope, 
                     responsibilities[], achievements[], skillsUsed[], industry,
                     evidence (verbatim span), classification
  education[]      : degree, field, institution, year, evidence
  certifications[] : name, issuer, year, evidence
  skills[]         : name, level, context, evidence, classification
  computed         : totalYears, totalTenureMonths, seniorityTrajectory[],
                     currentSeniority, domainAccumulation[{industry,years}],
                     rolesCount, progression

INFERENCES add a trajectoryProfile: progression + naturalNextSteps +
stretchMoves + likelyLateral — the signal for trajectory-aware scoring.

Legacy flat fields (companies, roles, technologies, statedYears, education,
certifications) are still populated from the graph so existing downstream
readers (evaluate_candidate, job_search, server) keep working until they are
migrated to read careerGraph directly.
"""
import json, subprocess, re, time, hashlib, hmac, pathlib, tempfile, shutil, sys, os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "scripts" / ".eval_cache"
CACHE.mkdir(parents=True, exist_ok=True)
_TMPDIR = Path(tempfile.gettempdir())
TMP_G = _TMPDIR / "zai_profile_graph.json"
TMP_I = _TMPDIR / "zai_profile_inf.json"

PROFILE_PROMPT_VERSION = "profile-v2"        # bumped: career-graph parser (was profile-v1)
MODEL_VERSION = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
SCHEMA_VERSION = "1.0"
_HMAC_KEY = b"autohire-candidate-id-v1"      # stable within a deploy, not exposed

# ── Layer 1: deterministic, domain-agnostic facts (no guessing) ──────────────
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{9}")

def _first_line_name(text: str) -> str:
    for ln in text.splitlines():
        ln = ln.strip()
        if ln and not EMAIL_RE.search(ln) and not PHONE_RE.search(ln) and len(ln) < 60:
            if re.fullmatch(r"[A-Z][A-Za-z.'\- ]{2,40}", ln) and 1 <= len(ln.split()) <= 4:
                return ln
    return ""

def _stated_years(text: str):
    m = re.search(r"\b(\d{1,2})\+?\s*years?\b", text)
    return int(m.group(1)) if m else None

def layer1_facts(text: str) -> dict:
    """Thin deterministic layer: only what regex reliably extracts on ANY resume."""
    emails = EMAIL_RE.findall(text)
    phones = PHONE_RE.findall(text)
    return {
        "name": _first_line_name(text),
        "contacts": {"email": emails[0] if emails else "", "phone": phones[0] if phones else ""},
        "statedYears": _stated_years(text),
    }

# ── Server-side date / tenure / seniority / domain computation ───────────────
_MONTHS = {m.lower(): i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
_MONTHS.update({m.lower() + "uary": i + 1 for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]) if m in "JanFeb"})
_MONTHS.update({"september": 9, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7, "august": 8,
                "october": 10, "november": 11, "december": 12})

def _parse_month(s: str):
    """Normalize a date string to 'YYYY-MM' or '' (Present/Current -> 'Present')."""
    if not s:
        return ""
    s = s.strip()
    if s.lower() in ("present", "current", "till date", "till-date", "now", "ongoing"):
        return "Present"
    # YYYY-MM already
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    # Mon YYYY  /  Month YYYY
    m = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{4})", s)
    if m and m.group(1).lower() in _MONTHS:
        return f"{m.group(2)}-{_MONTHS[m.group(1).lower()]:02d}"
    # YYYY/MM or YYYY
    m = re.fullmatch(r"(\d{4})[/.\-](\d{1,2})", s)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}"
    m = re.fullmatch(r"(\d{4})", s)
    if m:
        return f"{m.group(1)}-01"
    return ""

def _tenure_months(start: str, end: str):
    """Months between two YYYY-MM strings (end 'Present' -> today). None if unparseable."""
    s = _parse_month(start); e = _parse_month(end)
    if not s or s == "Present":
        return None
    sy, sm = (int(x) for x in s.split("-"))
    if e == "Present" or not e:
        ey, em = date.today().year, date.today().month
    elif e:
        ey, em = (int(x) for x in e.split("-"))
    else:
        return None
    months = (ey - sy) * 12 + (em - sm)
    return months if months >= 0 else None

# Domain-agnostic seniority map (level words, NOT industry regex).
_SR_ORDER = ["c-level", "vp", "senior-director", "director", "head",
             "senior-manager", "manager", "lead", "senior-individual", "individual"]

def _infer_seniority(title: str) -> str:
    """Domain-agnostic fallback: infer a seniority level from the title."""
    t = (title or "").lower()
    if not t:
        return "unknown"
    if re.search(r"\b(chief|ceo|cto|coo|cfo|cio|cro|founder|co-founder)\b", t):
        return "c-level"
    if re.search(r"\b(vp|vice president|svp|evp)\b", t):
        return "vp"
    if re.search(r"\b(senior director|sr\.?\s*director)\b", t):
        return "senior-director"
    if re.search(r"\b(director)\b", t):
        return "director"
    if re.search(r"\b(head|principal)\b", t):
        return "head"
    if re.search(r"\b(senior manager|sr\.?\s*manager)\b", t):
        return "senior-manager"
    if re.search(r"\b(manager)\b", t):
        return "manager"
    if re.search(r"\b(lead)\b", t):
        return "lead"
    if re.search(r"\b(senior|sr\.?)\b", t):
        return "senior-individual"
    return "individual"

def _progression(trajectory):
    """Classify the seniority trajectory: ascending / lateral / non-monotonic / early-career."""
    levels = [t for t in trajectory if t and t != "unknown"]
    if len(levels) < 2:
        return "early-career" if len(levels) == 1 else "unknown"
    idx = [_SR_ORDER.index(l) for l in levels if l in _SR_ORDER]
    if len(idx) < 2:
        return "unknown"
    # ascending = each step moves toward c-level (idx descending in our list where 0=c-level)
    asc = sum(1 for i in range(1, len(idx)) if idx[i] <= idx[i - 1])
    desc = sum(1 for i in range(1, len(idx)) if idx[i] > idx[i - 1])
    if asc and not desc:
        return "ascending"
    if desc and not asc:
        return "descending"
    if asc >= desc:
        return "ascending"
    return "non-monotonic"

def _aggregate_domains(roles):
    """Sum years per industry from role tenures."""
    agg = {}
    for r in roles:
        ind = (r.get("industry") or "").strip()
        if not ind:
            continue
        tm = r.get("tenureMonths")
        yrs = (tm / 12.0) if tm else None
        if ind not in agg:
            agg[ind] = {"years": 0.0, "roles": 0}
        if yrs:
            agg[ind]["years"] += yrs
        agg[ind]["roles"] += 1
    return [{"industry": k, "years": round(v["years"], 1), "roles": v["roles"]}
            for k, v in agg.items()]

def _enrich_graph(graph: dict):
    """Server-side: normalize dates, compute tenure, fill seniority, totals, trajectory."""
    roles = graph.get("roles", []) or []
    for r in roles:
        r["startDate"] = _parse_month(r.get("startDate", ""))
        r["endDate"] = _parse_month(r.get("endDate", ""))
        r["tenureMonths"] = _tenure_months(r.get("startDate", ""), r.get("endDate", ""))
        if not r.get("seniorityLevel") or r["seniorityLevel"] == "unknown":
            r["seniorityLevel"] = _infer_seniority(r.get("title", ""))
    traj_resume = [r.get("seniorityLevel", "unknown") for r in roles]
    trajectory = list(reversed(traj_resume))  # chronological: oldest -> newest (resumes are most-recent-first)
    total_months = sum(r.get("tenureMonths") or 0 for r in roles)
    total_years = round(total_months / 12.0, 1) if total_months else None
    graph["computed"] = {
        "totalYears": total_years,
        "totalTenureMonths": total_months,
        "seniorityTrajectory": trajectory,
        "currentSeniority": (roles[0].get("seniorityLevel", "unknown") if roles else "unknown"),
        "domainAccumulation": _aggregate_domains(roles),
        "rolesCount": len(roles),
        "progression": _progression(trajectory),
    }
    return graph

# ── Layer 2: staged LLM extraction ───────────────────────────────────────────
SYSTEM_GRAPH = """You are a resume parser that extracts a structured CAREER GRAPH from one resume. You output ONE JSON object and NOTHING else (no markdown fence, no prose).

You are DOMAIN-AGNOSTIC: the resume may be from ANY profession (engineering, operations, finance, marketing, design, healthcare, sales, product, HR, etc.). Parse what is actually there; do not assume any industry.

OUTPUT DISCIPLINE (critical): keep the output COMPACT so the full role list fits within your output limit. Emit ONLY the schema fields below. Do NOT include responsibilities[] or achievements[] arrays — the evaluator reads those from the raw resume later. Include EVERY role you can identify, even for long resumes (10+ roles); the compact schema is designed so the full list fits.

RULES:
- Extract an ORDERED work history in the order the resume presents it (most resumes are most-recent-first; preserve that order). For each role emit: title, company, startDate, endDate, location, employmentType, seniorityLevel, industry, teamSize, skillsUsed, evidence, classification.
- seniorityLevel must be one of: individual, senior-individual, lead, manager, senior-manager, director, senior-director, head, vp, c-level, unknown. Assign per role from the title + teamSize, NOT from the industry.
- skillsUsed: a SHORT list (<=8) of specific tool/method/domain names mentioned in that role (e.g. ["Salesforce","SQL","Lean"]). Omit if none named.
- industry: the company's/role's industry. State it directly if the resume says so; otherwise INFER it from the company name or role if reasonably unambiguous (e.g. an insurer -> Insurance, a bank -> Banking, a SaaS vendor -> Software/SaaS, a hospital -> Healthcare, a BPO -> Business Process Outsourcing). If truly unclear, use "".
- teamSize: integer number of reports if stated, else null.
- evidence: ONE short phrase (<=80 chars) copied VERBATIM from the resume that anchors this role (e.g. the role/company line). If a role is not actually in the resume, do NOT invent it.
- classification per role: "explicit" (role block clearly present) | "inferred" (pieced from clues) | "unknown" (uncertain).
- Dates: YYYY-MM. "Present"/"Current"/"Till date" -> endDate "Present". Year only -> YYYY-01. Unparseable -> "".
- Extract education (degree, field, institution, year), certifications (name, issuer, year), and a skills list (name, level only if stated else "unknown", context = where used).
- Do NOT guess target titles, locations, or work modes — those come from user preferences, not the resume.
- If the resume is thin/ambiguous, set classification="unknown" and add a warning. Do not inflate.

JSON schema (emit EXACTLY this shape, compact):
{
  "roles": [
    {"title":"","company":"","startDate":"YYYY-MM","endDate":"YYYY-MM|Present","location":"","employmentType":"full-time|contract|part-time|internship|unknown","seniorityLevel":"individual|senior-individual|lead|manager|senior-manager|director|senior-director|head|vp|c-level|unknown","industry":"","teamSize":null,"skillsUsed":[],"evidence":"","classification":"explicit|inferred|unknown"}
  ],
  "education": [{"degree":"","field":"","institution":"","year":null}],
  "certifications": [{"name":"","issuer":"","year":null}],
  "skills": [{"name":"","level":"beginner|intermediate|advanced|expert|unknown","context":""}],
  "warnings": []
}
"""

USER_GRAPH = """RESUME TEXT:
<<<
{resume}
>>>

Extract the career graph as JSON only."""

SYSTEM_GRAPH_MINIMAL = """You are a resume parser. Extract ONLY the ordered work history from one resume as a COMPACT JSON object (no markdown fence, no prose). DOMAIN-AGNOSTIC (any profession). This is the TITLES-ONLY fallback used when a richer extraction truncates on a long resume — keep output minimal so it always fits.

Output EXACTLY this shape:
{"roles":[{"title":"","company":"","startDate":"YYYY-MM","endDate":"YYYY-MM|Present","seniorityLevel":"individual|senior-individual|lead|manager|senior-manager|director|senior-director|head|vp|c-level|unknown","industry":""}],"warnings":[]}

Rules: preserve resume order (most-recent-first). Dates YYYY-MM ("Present"/"Current"->"Present", year-only->YYYY-01, unparseable->""). seniorityLevel from title+scope, NOT industry. industry inferred from company/role if unambiguous else "". Include EVERY role you can identify. If thin/ambiguous, set seniorityLevel="unknown". Do NOT invent roles."""

SYSTEM_INF = """You derive candidate INFERENCES from a parsed career graph plus the raw resume. DOMAIN-AGNOSTIC. Output ONE JSON object and NOTHING else (no markdown, no prose).

These are INFERENCES (your interpretation). RULES:
- Every inference carries a confidence (0-1) and cites resume evidence (short quoted phrases).
- roleFamilies: the candidate's ACTUAL functional families (e.g. "Site Reliability Engineering", "B2B SaaS Marketing", "Financial Planning & Analysis") — specific, never generic ("Operations").
- seniority: current seniority band + short descriptor, from the most recent role's level + the trajectory.
- leadershipScope: team sizes / span / P&L if stated, else "not stated".
- functionalExpertise: concrete areas of depth.
- industryExperience: aggregated from the career graph roles (industry + years).
- searchTitleSynonyms: titles equivalent to the candidate's actual current role family (for search). Derived ONLY from the actual role family, NOT from preferences.
- supportedMandatory: mandatory qualifications the resume ACTUALLY supports (with evidence) — never credit experience the candidate does not have.
- careerTransitions: from the ACTUAL role sequence, family-to-family transitions the candidate has made or could plausibly make (from/to/plausibility).
- trajectoryProfile: {progression: ascending|lateral|non-monotonic|early-career, naturalNextSteps: [titles that are a natural next step given the arc], stretchMoves: [titles that would be a stretch], likelyLateral: [titles at a similar level]}. Base this on the seniority trajectory + role families, NOT on preferences.
- experienceYears: prefer the computed total from the graph; confidence high if computed from dated roles, lower if estimated.
- warnings: concerns (thin resume, date gaps, short tenures, contradictions).
- Do NOT guess target titles/locations/work modes. Do not inflate.

JSON schema (emit exactly this shape):
{
  "experienceYears": {"value": 0, "confidence": 0.0, "source": "computed-from-roles|stated|estimated"},
  "roleFamilies": [{"name": "", "confidence": 0.0, "evidence": []}],
  "seniority": "",
  "leadershipScope": "",
  "functionalExpertise": [],
  "industryExperience": [{"industry": "", "years": 0.0}],
  "searchTitleSynonyms": [],
  "supportedMandatory": [{"skill": "", "evidence": "", "confidence": 0.0}],
  "careerTransitions": [{"from": "", "to": "", "plausibility": "low|med|high"}],
  "trajectoryProfile": {"progression": "", "naturalNextSteps": [], "stretchMoves": [], "likelyLateral": []},
  "warnings": []
}
"""

USER_INF = """RAW RESUME TEXT:
<<<
{resume}
>>>

PARSED CAREER GRAPH (computed totals may be added server-side; trust the roles):
<<<
{graph}
>>>

Derive the candidate inferences as JSON only."""

def _zai_base() -> list:
    """Compatibility stub. AutoHire now uses Gemini API; no CLI is required."""
    raise RuntimeError("The legacy Z.ai CLI is not used. Configure GEMINI_API_KEY in .env.")



# ── Gemini pacing + quota protection (v7.5.58) ──────────────────────────────
import threading
_LLM_LOCK = threading.Lock(); _LLM_NEXT = [0.0]; _RPM_STATE = {"rpm": 0.0, "ok": 0}; _QUOTA_BLOCK = {"until": 0.0, "msg": ""}


_ENV_MTIME = [0.0]
def _refresh_env():
    """Re-read .env when it changes so a NEW API key/model applies immediately (no restart), and forget a stale quota block."""
    try:
        f = ROOT / ".env"
        m = f.stat().st_mtime if f.exists() else 0.0
        if m and m != _ENV_MTIME[0]:
            first = _ENV_MTIME[0] == 0.0; _ENV_MTIME[0] = m
            old = os.environ.get("GEMINI_API_KEY", "")
            for line in f.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, _, v = line.partition("="); k = k.strip(); v = v.strip().strip('"').strip("'")
                    if k and v: os.environ[k] = v
            if not first and os.environ.get("GEMINI_API_KEY", "") != old: _QUOTA_BLOCK.update(until=0.0, msg="")
    except Exception:
        pass

def _llm_pace():
    """Space calls out to AUTOHIRE_LLM_RPM requests/minute (default 12; 0 disables) so parallel evaluation workers
    don't trip the free tier's per-minute limit; fail fast while a DAILY quota is known to be exhausted."""
    _refresh_env()
    now = time.time()
    if _QUOTA_BLOCK["until"] > now:
        raise RuntimeError(_QUOTA_BLOCK["msg"])
    cap = float(os.environ.get("AUTOHIRE_LLM_RPM", "30") or 0)
    if cap <= 0: return
    rpm = min(_RPM_STATE["rpm"] or cap, cap)
    gap = 60.0 / rpm
    with _LLM_LOCK:
        wait = max(0.0, _LLM_NEXT[0] - time.time())
        _LLM_NEXT[0] = max(time.time(), _LLM_NEXT[0]) + gap
    if wait: time.sleep(wait)

def _quota_info(body: str) -> tuple[bool, float]:
    """(is_daily_exhausted, retry_delay_seconds) parsed from a Gemini 429 body."""
    daily = bool(re.search(r"PerDay|per day|daily", body or "", re.I))
    m = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body or "")
    return daily, float(m.group(1)) if m else 0.0

def _gemini_generate(system: str, user: str, *, use_search: bool = False, max_output_tokens: int = 4096,
                     timeout: int = 25, json_mode: bool = False, temperature: float = 0.2,
                     model: str | None = None, fast: bool = False) -> dict:
    """Call the Gemini Developer API (v7.5.56): key sent in a header (not the URL, so it can't
    leak into logs/tracebacks), bounded retries with backoff on 429/5xx/timeouts honouring
    Retry-After, optional JSON mode, and a graceful fallback if the model rejects JSON mode."""
    import urllib.request, urllib.error
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(f"GEMINI_API_KEY is not set. Add it to {ROOT / '.env'} and restart AutoHire. Create a key at https://aistudio.google.com/apikey")
    model = (model or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")).strip()
    fallbacks = [m.strip() for m in os.environ.get("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip() and m.strip() != model]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    retries = 0 if fast else max(0, min(int(os.environ.get("AUTOHIRE_LLM_RETRIES", "2")), 5))
    use_json = bool(json_mode) and not use_search   # JSON mode cannot be combined with search grounding
    attempt = 0
    while True:
        if not fast: _llm_pace()
        gen_cfg = {"temperature": temperature, "maxOutputTokens": max_output_tokens}
        if use_json: gen_cfg["responseMimeType"] = "application/json"
        payload = {"system_instruction": {"parts": [{"text": system}]},
                   "contents": [{"role": "user", "parts": [{"text": user}]}], "generationConfig": gen_cfg}
        if use_search: payload["tools"] = [{"google_search": {}}]
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "x-goog-api-key": api_key})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode())
            _RPM_STATE["ok"] += 1
            if _RPM_STATE["ok"] >= 8 and _RPM_STATE["rpm"]:                       # recover speed after a quiet stretch
                _RPM_STATE["rpm"] = min(float(os.environ.get("AUTOHIRE_LLM_RPM", "30") or 30), _RPM_STATE["rpm"] * 1.25); _RPM_STATE["ok"] = 0
            break
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:1000]
            if e.code == 400 and use_json and re.search(r"mime|responseMimeType|json", body, re.I):
                use_json = False          # model does not support JSON mode: retry once as plain text
                continue
            if e.code == 429:
                _RPM_STATE["rpm"] = max(6.0, (_RPM_STATE["rpm"] or float(os.environ.get("AUTOHIRE_LLM_RPM", "30") or 30)) * 0.5); _RPM_STATE["ok"] = 0   # back off: halve the request rate
                daily, delay = _quota_info(body)
                if fallbacks:                                   # switch model instead of failing the job
                    model = fallbacks.pop(0)
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"; continue
                if daily:
                    msg = f"Gemini DAILY quota exhausted for this key/model (HTTP 429). Evaluations pause until it resets - add GEMINI_FALLBACK_MODELS or enable billing. {body[:160]}"
                    _QUOTA_BLOCK.update(until=time.time() + 1800, msg=msg); raise RuntimeError(msg)
                if attempt < retries:
                    time.sleep(min(max(delay, 5.0 * (attempt + 1)), 65)); attempt += 1; continue
            if e.code in (500, 502, 503, 504) and attempt < (0 if fast else max(retries, 3)):
                try: wait = float(e.headers.get("Retry-After", "") or 0)
                except Exception: wait = 0
                time.sleep(min(max(wait, 2.0 * (2 ** attempt)), 30)); attempt += 1; continue
            if e.code == 429: raise RuntimeError(f"Gemini free-tier quota/rate limit reached (HTTP 429): {body}")
            if e.code in (400, 401, 403, 404): raise RuntimeError(f"Gemini API rejected the key/model/request (HTTP {e.code}): {body}")
            raise RuntimeError(f"Gemini API HTTP {e.code}: {body}")
        except urllib.error.URLError as e:
            if attempt < retries:
                time.sleep(2.0 * (2 ** attempt)); attempt += 1; continue
            raise RuntimeError(f"Gemini API unreachable: {e.reason}")
        except TimeoutError:
            if attempt < retries:
                time.sleep(2.0 * (2 ** attempt)); attempt += 1; continue
            raise RuntimeError("Gemini API timed out")
    candidate = (data.get("candidates") or [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    text = "\n".join(x.get("text", "") for x in parts if isinstance(x, dict))
    if not text and data.get("promptFeedback", {}).get("blockReason"):
        raise RuntimeError("Gemini blocked this request: " + str(data["promptFeedback"]))
    return {"text": text, "raw": data, "grounding": candidate.get("groundingMetadata") or {},
            "finishReason": candidate.get("finishReason", "")}


def llm_generate(system: str, user: str, *, json_mode: bool = True, max_output_tokens: int = 8192,
                 timeout: int = 60, model: str | None = None) -> str:
    """Provider-neutral entry point (replaces the legacy 'zai' name). JSON mode on by default:
    every AutoHire engine prompt expects ONE JSON object back. 8192 output tokens avoids the
    mid-array truncation the old 4096 cap caused for the evaluation schema."""
    out = _gemini_generate(system, user, timeout=timeout, json_mode=json_mode,
                           max_output_tokens=max_output_tokens, model=model)
    if out.get("finishReason") == "MAX_TOKENS":
        # Count truncations so they are visible in diagnostics; _parse_json/_repair_json salvage the text.
        llm_generate.truncated_count = getattr(llm_generate, "truncated_count", 0) + 1
    return out["text"]

llm_generate.truncated_count = 0

def zai_chat(system: str, user: str) -> str:
    """Backward-compatible alias (legacy name) -> llm_generate()."""
    return llm_generate(system, user)


def validate_zai_key():
    """Validate configured Gemini key quickly; no search grounding is used."""
    try:
        _refresh_env()
        _gemini_generate("Reply with exactly OK.","ping",max_output_tokens=8,timeout=12,fast=True)
        model=os.environ.get("GEMINI_MODEL","gemini-3.5-flash-lite")
        return {"ok":True,"status":"valid","model":model,"detail":f"Gemini API key and model accepted ({model}). AutoHire AI is ready."}
    except Exception as e:
        msg=str(e); status="unset" if "GEMINI_API_KEY is not set" in msg else ("busy" if any(x in msg for x in ("503","500","502","504","high demand","timed out")) else "quota" if "quota" in msg.lower() or "429" in msg else ("invalid" if any(x in msg for x in ("HTTP 400","HTTP 401","HTTP 403","HTTP 404")) else "error"))
        return {"ok":False,"status":status,"detail":msg}


def _extract_search_items(result: dict, count: int) -> list:
    """Extract grounded links even when Gemini does not return strict JSON."""
    import html
    from urllib.parse import urlparse, parse_qs
    raw=result.get("raw") or {}; text=result.get("text") or ""
    cand=((raw.get("candidates") or [{}])[0]); grounding=result.get("grounding") or cand.get("groundingMetadata") or {}
    out=[]; seen=set()
    def add(title,url,snippet="",source=""):
        url=html.unescape(str(url or "")).strip().rstrip(").,;]"); title=html.unescape(str(title or "")).strip()
        if not url.startswith(("https://","http://")) or not title:return
        try:
            pu=urlparse(url)
            if pu.netloc.endswith("google.com") and pu.path=="/url":url=(parse_qs(pu.query).get("url") or parse_qs(pu.query).get("q") or [url])[0]
        except Exception:pass
        key=url.split("#",1)[0].rstrip("/").lower()
        if key in seen:return
        seen.add(key);out.append({"title":title[:240],"url":url,"snippet":str(snippet or "")[:2000],"source":str(source or "")[:160],"published_date":""})
    body=text.strip()
    if body.startswith("```"):
        body=re.sub(r"^```(?:json)?\s*","",body,flags=re.I);body=re.sub(r"\s*```$","",body)
    parsed=None
    try:parsed=json.loads(body)
    except Exception:
        a,b=body.find("["),body.rfind("]")
        if a>=0 and b>a:
            try:parsed=json.loads(body[a:b+1])
            except Exception:pass
    if isinstance(parsed,dict):parsed=parsed.get("results") or parsed.get("jobs") or parsed.get("items")
    if isinstance(parsed,list):
        for item in parsed:
            if isinstance(item,dict):add(item.get("title") or item.get("job_title"),item.get("url") or item.get("link"),item.get("snippet") or item.get("description"),item.get("source"))
    for chunk in grounding.get("groundingChunks",[]) or []:
        web=chunk.get("web") or {};u=web.get("uri") or "";add(web.get("title"),u,"",urlparse(u).netloc if u else "")
    if len(out)<count:
        for i,line in enumerate([x.strip(" -*•\t") for x in text.splitlines() if x.strip()]):
            for u in re.findall(r"https?://[^\s<>\"]+",line):add(re.sub(r"https?://\S+","",line).strip(" -:|") or "Job posting",u,line,"")
    return out[:count]



# Public ATS job-board feeds. These are the employers/boards already present in
# AutoHire's fetched-job corpus, so the feed search starts from real board IDs
# instead of trying to scrape a generic search-engine HTML page.
_ATS_BOARDS_DEFAULT = {
    "greenhouse": ['acurussolutions', 'americaresfoundationinc', 'cleoindia', 'cloudflare', 'coherehealth', 'ethoslife', 'gitlab', 'medallionakafirstlayerai', 'neweratech', 'pingidentity', 'smartrent', 'starrez', 'zenoti', 'bursonglobalcareers', 'monks', 'chargepoint', 'robinhood'],
    "lever": ['dutch', 'economicmodeling', 'jumpcloud', 'kobie', 'omnidian', 'pattern', 'paytm', 'valgenesis', 'jobgether'],
    "ashby": ['Rosabella', 'amperos', 'coderabbit', 'gainsight', 'hackerone', 'kognitos', 'riveron', 'second-nature', 'sentilink', 'upguard'],
}

def _load_ats_boards() -> dict:
    """Boards come from config/ats_boards.json (edit without touching code); fall back to built-ins."""
    try:
        cfg = json.loads((ROOT / "config" / "ats_boards.json").read_text(encoding="utf-8"))
        out = {v: [str(s).strip() for s in cfg.get(v, []) if str(s).strip()] for v in ("greenhouse", "lever", "ashby")}
        if any(out.values()):
            return out
    except Exception:
        pass
    return {k: list(v) for k, v in _ATS_BOARDS_DEFAULT.items()}

_ATS_BOARDS = _load_ats_boards()

_FEED_CACHE_DIR = ROOT / "scripts" / ".feed_cache"

def _feed_cache_path(url: str) -> Path:
    return _FEED_CACHE_DIR / (hashlib.sha256(url.encode("utf-8")).hexdigest()[:24] + ".json")

def _fetch_json(url: str, timeout: int = 20, headers: dict | None = None) -> dict | list:
    """GET a public JSON feed. v7.5.56: gzip transfer, bounded retries with backoff, a
    40 MB cap (the old 5 MB cap silently truncated big boards such as Cloudflare's ~8 MB
    feed -> JSONDecodeError -> that employer's jobs were lost) and an optional on-disk
    cache (AUTOHIRE_FEED_CACHE_TTL seconds, default 6 h; 0 disables)."""
    import urllib.request, urllib.error, gzip
    ttl = int(os.environ.get("AUTOHIRE_FEED_CACHE_TTL", "21600") or 0)
    cp = _feed_cache_path(url + "|" + ",".join(f"{k}={v}" for k, v in sorted((headers or {}).items())))
    if ttl > 0:
        try:
            if cp.exists() and (time.time() - cp.stat().st_mtime) < ttl:
                return json.loads(cp.read_text(encoding="utf-8"))
        except Exception:
            pass
    retries = max(0, min(int(os.environ.get("AUTOHIRE_FEED_RETRIES", "2")), 4))
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "AutoHireJobDiscovery/1.0 (public job-board feed reader)",
                "Accept": "application/json", "Accept-Encoding": "gzip", **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                if getattr(response, "status", 200) != 200:
                    raise RuntimeError(f"HTTP {getattr(response, 'status', '?')}")
                raw = response.read(40_000_000)
                if response.headers.get("Content-Encoding", "").lower() == "gzip":
                    raw = gzip.decompress(raw)
            data = json.loads(raw.decode("utf-8", "replace"))
            if ttl > 0:
                try:
                    _FEED_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    cp.write_text(json.dumps(data), encoding="utf-8")
                except Exception:
                    pass
            return data
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            last = e
        if attempt < retries:
            time.sleep(1.5 * (attempt + 1))
    raise last if last else RuntimeError("feed fetch failed")

def _plain_text(value) -> str:
    import html
    value=html.unescape(str(value or ""))
    value=re.sub(r"<script\b[^>]*>.*?</script>"," ",value,flags=re.I|re.S)
    value=re.sub(r"<style\b[^>]*>.*?</style>"," ",value,flags=re.I|re.S)
    value=re.sub(r"<[^>]+>"," ",value)
    return " ".join(value.split())

def _normalize_ats_job(vendor: str, board: str, item: dict) -> dict | None:
    from urllib.parse import urlparse
    title="";url="";company=board.replace("-"," ").title();location="";description="";posted=""
    if vendor=="greenhouse":
        title=item.get("title","");url=item.get("absolute_url","")
        loc=item.get("location") or {};location=loc.get("name","") if isinstance(loc,dict) else str(loc)
        description=_plain_text(item.get("content",""))
        posted=item.get("first_published") or item.get("updated_at") or ""
    elif vendor=="lever":
        title=item.get("text","");url=item.get("hostedUrl") or item.get("applyUrl","")
        cats=item.get("categories") or {};location=cats.get("location","") if isinstance(cats,dict) else ""
        description=" ".join([item.get("descriptionPlain",""),item.get("additionalPlain",""),
                              " ".join(x.get("text","") for x in item.get("lists",[]) if isinstance(x,dict))]).strip()
        posted=item.get("createdAt","")
        company=item.get("company") or company
    elif vendor=="ashby":
        title=item.get("title","");url=item.get("jobUrl") or item.get("applyUrl","")
        location=item.get("location","")
        description=item.get("descriptionPlain") or _plain_text(item.get("descriptionHtml",""))
        posted=item.get("publishedAt","")
        company=item.get("companyName") or company
        if item.get("isListed") is False:return None
    if not title or not url or not url.startswith("http"):return None
    host=urlparse(url).netloc
    return {"title":str(title).strip(),"url":url,"company":company,"location":str(location or "").strip(),
            "snippet":(str(location)+" | "+_plain_text(description))[:2500],
            "source":host,"host_name":host,"published_date":str(posted or "")}




# ── Indian / global job-portal attribution (v7.5.56) ────────────────────────
_PORTAL_HOSTS = {
    "naukrigulf.com": "NaukriGulf", "bayt.com": "Bayt",
    "naukri.com": "Naukri", "linkedin.com": "LinkedIn", "indeed.com": "Indeed", "indeed.co.in": "Indeed",
    "foundit.in": "Foundit", "monsterindia.com": "Foundit", "monster.com": "Monster", "shine.com": "Shine", "timesjobs.com": "TimesJobs",
    "iimjobs.com": "IIMJobs", "hirist.tech": "Hirist", "hirist.com": "Hirist", "instahyre.com": "Instahyre",
    "cutshort.io": "Cutshort", "glassdoor.co.in": "Glassdoor", "glassdoor.com": "Glassdoor", "apna.co": "Apna",
    "internshala.com": "Internshala", "wellfound.com": "Wellfound", "freshersworld.com": "Freshersworld",
    "jooble.org": "Jooble", "adzuna.in": "Adzuna", "adzuna.com": "Adzuna", "ziprecruiter.com": "ZipRecruiter",
}
_INDIAN_PORTALS = {"Naukri", "LinkedIn", "Indeed", "Foundit", "Shine", "TimesJobs", "IIMJobs", "Hirist",
                   "Instahyre", "Cutshort", "Glassdoor", "Apna", "Internshala", "Wellfound", "Freshersworld"}

def _portal_from_url(url: str) -> str:
    from urllib.parse import urlparse
    host = (urlparse(url or "").netloc or "").lower().split(":")[0]
    for dom, name in _PORTAL_HOSTS.items():
        if host == dom or host.endswith("." + dom):
            return name
    return ""

def _portal_from_label(label: str) -> str:
    """'via Naukri.com', 'LinkedIn', 'Indeed India' -> canonical portal name ('' if unknown)."""
    s = re.sub(r"^\s*via\s+", "", str(label or ""), flags=re.I).strip().lower()
    if "monster india" in s: return "Foundit"
    for dom, name in _PORTAL_HOSTS.items():
        if dom.split(".")[0] in s:
            return name
    return ""

def _best_apply_link(options: list, link_key: str, label_key: str) -> tuple[str, str, list]:
    """Pick the apply link the user most likely wants: an Indian portal first, then any other.
    Returns (url, portal, [{portal,url}, ...])."""
    opts = []
    for o in options or []:
        if not isinstance(o, dict): continue
        u = o.get(link_key) or ""
        if not str(u).startswith("http"): continue
        opts.append({"portal": _portal_from_url(u) or _portal_from_label(o.get(label_key, "")) or str(o.get(label_key, ""))[:40], "url": u})
    if not opts:
        return "", "", []
    pick = next((o for o in opts if o["portal"] in _INDIAN_PORTALS), opts[0])
    return pick["url"], pick["portal"], opts

def _normalize_aggregator_job(source: str, item: dict) -> dict | None:
    """Normalize permitted aggregator API rows into AutoHire's common job shape."""
    from urllib.parse import urlparse
    title=company=location=description=url=posted=""
    portal=""; apply_options=None; full_desc=""; attribution=""
    if source=="remoteok":
        title=item.get("position") or item.get("title") or ""
        company=item.get("company") or ""
        location=item.get("location") or item.get("region") or "Remote"
        description=_plain_text(item.get("description") or "")
        url=item.get("apply_url") or item.get("url") or ""
        posted=item.get("date") or item.get("epoch") or ""
    elif source=="jobicy":
        title=item.get("jobTitle") or item.get("title") or ""
        company=item.get("companyName") or item.get("company") or ""
        location=item.get("jobGeo") or item.get("location") or "Remote"
        description=_plain_text(item.get("jobDescription") or item.get("description") or "")
        url=item.get("url") or item.get("jobUrl") or ""
        posted=item.get("pubDate") or item.get("date") or ""
    elif source=="adzuna":
        title=item.get("title") or ""
        company=(item.get("company") or {}).get("display_name","") if isinstance(item.get("company"),dict) else str(item.get("company") or "")
        location=(item.get("location") or {}).get("display_name","") if isinstance(item.get("location"),dict) else str(item.get("location") or "")
        description=_plain_text(item.get("description") or "")
        url=item.get("redirect_url") or ""
        posted=item.get("created") or ""
    elif source=="jooble":
        title=item.get("title") or ""
        company=item.get("company") or ""
        location=item.get("location") or ""
        description=_plain_text(item.get("snippet") or item.get("description") or "")
        url=item.get("link") or ""
        posted=item.get("updated") or item.get("updatedAt") or ""
    elif source=="serpapi":
        # Google Jobs via SerpApi: the listing text is the portal's own description (usually full).
        title=item.get("title") or ""
        company=item.get("company_name") or ""
        location=item.get("location") or ""
        raw_desc=str(item.get("description") or "")
        description=_plain_text(raw_desc)
        url,portal,apply_options=_best_apply_link(item.get("apply_options"),"link","title")
        if not url:
            url=item.get("share_link") or item.get("apply_link") or ""
        portal=portal or _portal_from_label(item.get("via",""))
        posted=(item.get("detected_extensions") or {}).get("posted_at","") if isinstance(item.get("detected_extensions"),dict) else ""
        full_desc=description
        attribution="Google Jobs"+(f" via {portal}" if portal else "")
    elif source=="jsearch":
        # JSearch (RapidAPI) aggregates Google for Jobs, LinkedIn, Indeed, Naukri and others.
        title=item.get("job_title") or ""
        company=item.get("employer_name") or ""
        location=", ".join(x for x in (item.get("job_city"),item.get("job_state"),item.get("job_country")) if x)
        if item.get("job_is_remote"): location=(location+" | Remote").strip(" |")
        description=_plain_text(item.get("job_description") or "")
        url,portal,apply_options=_best_apply_link(item.get("apply_options"),"apply_link","publisher")
        if not url: url=item.get("job_apply_link") or item.get("job_google_link") or ""
        portal=portal or _portal_from_label(item.get("job_publisher","")) or _portal_from_url(url)
        posted=item.get("job_posted_at_datetime_utc") or ""
        full_desc=description
        attribution="JSearch"+(f" via {portal}" if portal else "")
    elif source=="himalayas":
        title=item.get("title") or ""
        company=item.get("companyName") or ""
        restrictions=item.get("locationRestrictions") or []
        location=", ".join(str(x) for x in restrictions) if restrictions else "Remote / worldwide eligibility varies"
        description=_plain_text(item.get("description") or item.get("excerpt") or "")
        url=item.get("applicationLink") or ""
        posted=item.get("pubDate") or ""
    elif source=="remotive":
        title=item.get("title") or ""
        company=item.get("company_name") or item.get("company") or ""
        location=item.get("candidate_required_location") or item.get("location") or "Remote / location restrictions vary"
        description=_plain_text(item.get("description") or "")
        url=item.get("url") or ""
        posted=item.get("publication_date") or item.get("created_at") or ""
    elif source=="arbeitnow":
        title=item.get("title") or ""
        company=item.get("company_name") or item.get("company") or ""
        location=item.get("location") or ""
        description=_plain_text(item.get("description") or "")
        url=item.get("url") or ""
        posted=item.get("created_at") or item.get("createdAt") or ""
    if not title or not url or not str(url).startswith("http"): return None
    host=urlparse(url).netloc
    portal=portal or _portal_from_url(url) or ("Adzuna" if source=="adzuna" else "Jooble" if source=="jooble" else "")
    row={"title":str(title).strip(),"url":str(url),"company":str(company).strip(),
            "location":str(location).strip(),"snippet":(str(location)+" | "+description)[:3500],
            "source":source,"host_name":host,"published_date":str(posted or ""),
            "sourceAttribution":attribution or source,"jdSourceQuality":"partial"}
    if portal: row["portal"]=portal
    try:
        from job_facts import salary_from_item
        sal=salary_from_item(item)
        if sal: row["salary"]=sal
    except Exception: pass
    if apply_options: row["applyOptions"]=apply_options
    if len(full_desc)>=400: row["prefetchedJD"]=full_desc[:20000]   # skip the page fetch (login-walled portals would fail)
    return row

def _fetch_aggregator_sources(query: str, count: int = 500) -> tuple[list,dict]:
    """Collect public job-board feeds and optional licensed aggregator APIs."""
    import urllib.parse, os
    from concurrent.futures import ThreadPoolExecutor, as_completed
    tasks=[
        ("remoteok","https://remoteok.com/api"),
        ("jobicy","https://jobicy.com/api/v2/remote-jobs?count=200"),
        ("remotive","https://remotive.com/api/remote-jobs?limit=200"),
        ("arbeitnow","https://www.arbeitnow.com/api/job-board-api"),
        ("arbeitnow","https://www.arbeitnow.co.uk/api/job-board-api"),
    ]
    # Himalayas exposes a public feed with 20 records per page; retrieve a
    # bounded recent window (10 pages) and preserve the original apply URL.
    for offset in range(0,200,20):
        tasks.append(("himalayas",f"https://himalayas.app/jobs/api?limit=20&offset={offset}"))
    app_id=os.environ.get("ADZUNA_APP_ID","").strip()
    app_key=os.environ.get("ADZUNA_APP_KEY","").strip()
    jooble_key=os.environ.get("JOOBLE_API_KEY","").strip()
    jooble_domain=os.environ.get("JOOBLE_API_DOMAIN","in.jooble.org").strip() or "in.jooble.org"
    role_queries=[]
    for piece in re.split(r"\s*[|]\s*",query):
        piece=" ".join(piece.split())
        if piece and piece.lower() not in {x.lower() for x in role_queries}: role_queries.append(piece[:90])
    role_queries=role_queries[:5] or [query[:90]]
    if app_id and app_key:
        _adz={"in":"India","us":"United States","gb":"United Kingdom","ae":"United Arab Emirates","au":"Australia","sg":"Singapore","ca":"Canada"}
        _adz_codes=[c.strip().lower() for c in os.environ.get("AUTOHIRE_ADZUNA_COUNTRIES","in").split(",") if c.strip().lower() in _adz] or ["in"]
        for country,loc in [(c,_adz[c]) for c in _adz_codes]:
            for role_q in role_queries[:3]:
                params=urllib.parse.urlencode({"app_id":app_id,"app_key":app_key,"results_per_page":50,"what":role_q,"where":loc,"content-type":"application/json"})
                tasks.append(("adzuna",f"https://api.adzuna.com/v1/api/jobs/{country}/search/1?{params}"))
    if jooble_key:
        for role_q in role_queries[:4]:
            body={"keywords":role_q[:120],"location":"India","page":1,"ResultOnPage":100}
            tasks.append(("jooble",f"https://{jooble_domain}/api/{urllib.parse.quote(jooble_key)}",body))
    # Licensed job-search APIs that index Naukri / LinkedIn / Indeed / Foundit / Shine etc. (v7.5.56).
    serp_key=os.environ.get("SERPAPI_API_KEY","").strip()
    jsearch_key=(os.environ.get("JSEARCH_API_KEY","").strip() or os.environ.get("RAPIDAPI_KEY","").strip())
    portal_locs=[x.strip() for x in os.environ.get("AUTOHIRE_PORTAL_LOCATIONS","India").split(",") if x.strip()][:4] or ["India"]
    portal_budget=max(1,min(int(os.environ.get("AUTOHIRE_PORTAL_API_MAX_REQUESTS","16") or 16),60))
    new_keys=bool(os.environ.get("SEARCHAPI_API_KEY","").strip() or os.environ.get("RAPIDAPI_KEY","").strip() or os.environ.get("APIFY_API_TOKEN","").strip())
    old_cap=portal_budget if not new_keys else max(2,(portal_budget*2)//5)   # leave most of the budget for SearchApi/RapidAPI/Apify
    portal_tasks=[]
    for role_q in role_queries[:4]:
        for loc in portal_locs:
            if serp_key:
                sp=urllib.parse.urlencode({"engine":"google_jobs","q":role_q,"location":loc,"gl":"in","hl":"en","google_domain":"google.co.in","api_key":serp_key})
                portal_tasks.append(("serpapi",f"https://serpapi.com/search.json?{sp}"))
            if jsearch_key:
                jp=urllib.parse.urlencode({"query":f"{role_q} in {loc}","page":1,"num_pages":int(os.environ.get("AUTOHIRE_JSEARCH_PAGES","2") or 2),"country":"in","language":"en"})
                portal_tasks.append(("jsearch",f"https://jsearch.p.rapidapi.com/search-v2?{jp}",
                                     {"X-RapidAPI-Key":jsearch_key,"X-RapidAPI-Host":"jsearch.p.rapidapi.com"}))
    tasks.extend(portal_tasks[:old_cap])      # hard cap: these APIs are quota/paid
    found=[];errors=[];success=0;raw_count=0;source_counts={};request_count=len(tasks)
    def fetch(task):
        source,url,*extra=task
        try:
            if source=="jooble":
                import urllib.request
                body=json.dumps(extra[0]).encode()
                last_err=None; data=None
                for _u in dict.fromkeys([url,url.replace("://in.jooble.org","://jooble.org")]):
                    try:
                        req=urllib.request.Request(_u,data=body,headers={"Content-Type":"application/json","Accept":"application/json","User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
                        with urllib.request.urlopen(req,timeout=18) as r: data=json.loads(r.read(40_000_000).decode("utf-8","replace"))
                        break
                    except Exception as _e: last_err=_e
                if data is None: raise last_err
            elif source=="jsearch":
                try: data=_fetch_json(url,timeout=40,headers=extra[0])
                except Exception as _e:          # JSearch renamed /search to /search-v2; try the other name before giving up
                    import urllib.error
                    if isinstance(_e,urllib.error.HTTPError) and _e.code==404: data=_fetch_json(url.replace("/search-v2","/search") if "/search-v2" in url else url.replace("/search?","/search-v2?"),timeout=40,headers=extra[0])
                    else: raise
            else: data=_fetch_json(url,timeout=25)
            if source=="serpapi" and isinstance(data,dict) and data.get("error") and not data.get("jobs_results"):
                # SerpApi reports "no results" as an error string with HTTP 200: that is empty, not a failure
                if "hasn't returned any results" in str(data.get("error")): return source,[],None
                raise RuntimeError(str(data.get("error"))[:160])
            if source=="remoteok": rows=data[1:] if isinstance(data,list) and data and isinstance(data[0],dict) and "legal" in data[0] else data
            elif source=="jobicy": rows=data.get("jobs",[]) if isinstance(data,dict) else []
            elif source=="remotive": rows=data.get("jobs",[]) if isinstance(data,dict) else []
            elif source=="himalayas": rows=data.get("jobs",[]) if isinstance(data,dict) else (data if isinstance(data,list) else [])
            elif source=="arbeitnow": rows=data.get("data",[]) if isinstance(data,dict) else []
            elif source=="adzuna": rows=data.get("results",[]) if isinstance(data,dict) else []
            elif source=="serpapi": rows=data.get("jobs_results",[]) if isinstance(data,dict) else []
            elif source=="jsearch": rows=data.get("data",[]) if isinstance(data,dict) else []
            else: rows=data.get("jobs",[]) if isinstance(data,dict) else []
            return source,rows,None
        except Exception as e:return source,[],str(e)
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures=[pool.submit(fetch,t) for t in tasks]
        for fut in as_completed(futures):
            source,rows,error=fut.result()
            if error:
                if len(errors)<15: errors.append(f"{source}: {error[:180]}")
                continue
            success+=1;raw_count+=len(rows);source_counts[source]=source_counts.get(source,0)+len(rows)
            for item in rows:
                if not isinstance(item,dict): continue
                row=_normalize_aggregator_job(source,item)
                if row:
                    row.setdefault("sourceAttribution",source)
                    row["jdSourceQuality"]="partial"
                    found.append(row)
    extra_sources=[]
    try:
        from portal_apis import fetch_portal_apis    # SearchApi / RapidAPI / Apify (v7.5.57)
        prow,pst=fetch_portal_apis(role_queries,portal_locs,max(0,portal_budget-len(portal_tasks[:old_cap])))
        found.extend(prow);request_count+=pst["requests"];success+=pst["succeeded"];raw_count+=pst["rawJobs"]
        for k,v in pst["counts"].items(): source_counts[k]=source_counts.get(k,0)+v
        errors.extend(pst["errors"][:12]);extra_sources=pst["sources"]
    except Exception as e:
        errors.append("portal_apis: "+re.sub(r"https?://\S+","<url>",str(e))[:150])
    seen={};unique=[]
    for row in found:
        key=row["url"].split("?",1)[0].rstrip("/").lower()
        if key in seen:
            # same URL from two providers (e.g. SearchApi Naukri + Google Jobs): keep the row with the full job text
            cur=unique[seen[key]]
            if row.get("prefetchedJD") and not cur.get("prefetchedJD"):
                row["applyOptions"]=row.get("applyOptions") or cur.get("applyOptions"); unique[seen[key]]=row
            continue
        seen[key]=len(unique);unique.append(row)
    terms=[x.lower() for x in re.findall(r"[a-zA-Z0-9+.#]{3,}",query)
           if x.lower() not in {"jobs","job","india","remote","hybrid","onsite","global","united","states"}]
    unique.sort(key=lambda r:sum(1 for t in terms if t in (r["title"]+" "+r["snippet"]).lower()),reverse=True)
    return unique[:max(count,1)],{"aggregatorRequests":request_count,"aggregatorSucceeded":success,
        "aggregatorFailed":request_count-success,"aggregatorRawJobs":raw_count,
        "aggregatorNormalizedJobs":len(unique),"aggregatorSourceCounts":source_counts,
        "aggregatorErrors":errors,
        "aggregatorSources":["RemoteOK","Jobicy","Remotive","Himalayas","Arbeitnow Germany","Arbeitnow UK"]+
        (["Adzuna"] if app_id and app_key else [])+(["Jooble"] if jooble_key else [])+
        (["Google Jobs (SerpApi)"] if serp_key else [])+(["JSearch (RapidAPI)"] if jsearch_key else [])+extra_sources}

def _ats_public_search(query: str, count: int = 2000) -> tuple[list,dict]:
    """Fetch public unauthenticated Greenhouse, Lever and Ashby job-board feeds."""
    import urllib.parse
    from concurrent.futures import ThreadPoolExecutor, as_completed
    terms=[x.lower() for x in re.findall(r"[a-zA-Z0-9+.#]{3,}",query)
           if x.lower() not in {"jobs","job","india","ncr","remote","hybrid","onsite","delhi","global"}]
    tasks=[]
    for vendor,slugs in _ATS_BOARDS.items():
        for slug in sorted(slugs):
            if vendor=="greenhouse":
                url=f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(slug)}/jobs?content=true"
            elif vendor=="lever":
                url=f"https://api.lever.co/v0/postings/{urllib.parse.quote(slug)}?mode=json"
            else:
                url=f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}?includeCompensation=true"
            tasks.append((vendor,slug,url))
    found=[];errors=[];success=0;raw_count=0
    def fetch(task):
        vendor,slug,url=task
        try:
            data=_fetch_json(url)
            if vendor=="greenhouse":items=data.get("jobs",[]) if isinstance(data,dict) else []
            elif vendor=="ashby":items=data.get("jobs",[]) if isinstance(data,dict) else []
            else:items=data if isinstance(data,list) else []
            return vendor,slug,items,None
        except Exception as e:return vendor,slug,[],str(e)
    # Bounded concurrency prevents hammering public feeds.
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures=[pool.submit(fetch,t) for t in tasks]
        for future in as_completed(futures):
            vendor,slug,items,error=future.result()
            if error:
                if len(errors)<5:errors.append(f"{vendor}/{slug}: {error[:180]}")
                continue
            success+=1;raw_count+=len(items)
            for item in items:
                if not isinstance(item,dict):continue
                row=_normalize_ats_job(vendor,slug,item)
                if not row:continue
                hay=(row["title"]+" "+row["company"]+" "+row["snippet"]).lower()
                # If query terms exist, require at least one meaningful role term.
                meaningful=[t for t in terms if len(t)>3]
                if meaningful and not any(t in hay for t in meaningful):continue
                found.append(row)
    # De-duplicate on canonical URL and rank title matches before description matches.
    seen=set();unique=[]
    for row in found:
        key=row["url"].split("?",1)[0].rstrip("/").lower()
        if key in seen:continue
        seen.add(key);unique.append(row)
    unique.sort(key=lambda r:sum(1 for t in terms if t in r["title"].lower()),reverse=True)
    stats={"boardsAttempted":len(tasks),"boardsSucceeded":success,"boardsFailed":len(tasks)-success,
           "feedJobsReceived":raw_count,"matchingJobs":len(unique),"sampleErrors":errors,
           "sources":["Greenhouse public job board API","Lever public postings API","Ashby public job posting API"]}
    # Add broad remote feeds and optional global aggregators to the employer ATS results.
    aggregator_rows, aggregator_stats = _fetch_aggregator_sources(query, count)
    combined=[];combined_seen=set()
    for row in unique + aggregator_rows:
        key=row["url"].split("?",1)[0].rstrip("/").lower()
        if key in combined_seen: continue
        combined_seen.add(key);combined.append(row)
    stats.update(aggregator_stats)
    stats["combinedUniqueJobs"]=len(combined)
    stats["sourceCoverage"]={"employerATS":{"boardsAttempted":len(tasks),"boardsSucceeded":success,
        "rawJobs":raw_count,"uniqueMatched":len(unique)},"aggregators":aggregator_stats}
    combined.sort(key=lambda r:sum(1 for t in terms if t in (r["title"]+" "+r.get("snippet","")).lower()),reverse=True)
    return combined[:max(count,1)],stats

def zai_function(name: str, args: dict):
    """Backward-compatible adapter: direct public ATS feeds, no search HTML scraping."""
    if name!="web_search":raise RuntimeError(f"Unsupported AutoHire search function: {name}")
    query=str((args or {}).get("query","")).strip()
    count=max(1,min(int((args or {}).get("num",2000)),2000))
    if not query:raise RuntimeError("Live job search received an empty query.")
    results,stats=_ats_public_search(query,count)
    zai_function.last_stats=stats
    if not results:
        raise RuntimeError("Public ATS feeds returned no matching job postings. "
            f"Boards {stats['boardsSucceeded']}/{stats['boardsAttempted']} succeeded; "
            f"{stats['feedJobsReceived']} jobs received; errors: {'; '.join(stats['sampleErrors']) or 'none'}.")
    return results

zai_function.last_stats={}

def _call_llm(system: str, user: str, out_path: Path) -> str:
    # out_path is retained for signature compatibility; the HTTP API returns text directly.
    return zai_chat(system, user)

def _repair_json(body: str) -> dict:
    """Salvage a truncated JSON object. Tries, in order: the last complete role/field
    boundary (dropping the incomplete trailing object), then a naive close of all open
    brackets (closing an unterminated string first). Safety net for outputs that hit
    the model's token limit mid-array."""
    stack = []; in_str = False; esc = False
    candidates = []  # (index_after_close, suffix_to_append)
    for i, ch in enumerate(body):
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
        else:
            if ch == '"': in_str = True
            elif ch in "{[": stack.append(ch)
            elif ch in "}]":
                if stack and ((ch == "}" and stack[-1] == "{") or (ch == "]" and stack[-1] == "[")):
                    stack.pop()
                    if stack == ["{", "["]:      # just closed a complete role inside the roles array
                        candidates.append((i, "]}"))
                    elif stack == ["{"]:          # just closed a complete top-level field
                        candidates.append((i, "}"))
    for idx, suffix in reversed(candidates):
        b = re.sub(r",\s*$", "", body[:idx + 1].rstrip())
        try:
            return json.loads(b + suffix)
        except Exception:
            continue
    # last resort: close any open string, then close all open brackets
    b = body.rstrip()
    while b.endswith(","): b = b[:-1].rstrip()
    if in_str: b += '"'
    closers = {"{": "}", "[": "]"}
    b += "".join(closers[c] for c in reversed(stack))
    return json.loads(b)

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

def resume_hash(text: str) -> str:
    """HMAC-keyed resume hash — privacy-safe, stable within a deploy."""
    digest = hmac.new(_HMAC_KEY, text.encode("utf-8"), hashlib.sha256).hexdigest()
    return "hmac:" + digest[:24]

def _safe_write_json(path: Path, obj) -> None:
    """Windows-safe JSON cache write.

    `Path.replace` (= os.replace) raises WinError 87 when antivirus (Windows
    Defender) briefly locks the just-written .tmp file. We retry the rename a
    few times, then fall back to a direct write so the cache still lands — a
    valid (non-atomic) file beats crashing the whole pipeline."""
    payload = json.dumps(obj, indent=2, ensure_ascii=False)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(payload, encoding="utf-8")
        for _ in range(6):
            try:
                tmp.replace(path); return
            except OSError:
                time.sleep(0.12)
        path.write_text(payload, encoding="utf-8")  # fallback: drop atomicity, keep the file
    finally:
        try: tmp.unlink(missing_ok=True)
        except Exception: pass

def _cache_key(rhash: str) -> Path:
    return CACHE / f"profile_{rhash}_{PROFILE_PROMPT_VERSION}_{os.environ.get('GEMINI_MODEL', MODEL_VERSION)}.json"

def _empty_graph():
    return {"roles": [], "education": [], "certifications": [], "skills": [], "warnings": []}

def _empty_inferences(stated=None):
    return {
        "experienceYears": {"value": stated or 0, "confidence": 0.3, "source": "estimated"},
        "roleFamilies": [], "seniority": "unknown", "leadershipScope": "not stated",
        "functionalExpertise": [], "industryExperience": [], "searchTitleSynonyms": [],
        "supportedMandatory": [], "careerTransitions": [],
        "trajectoryProfile": {"progression": "unknown", "naturalNextSteps": [],
                              "stretchMoves": [], "likelyLateral": []},
        "warnings": ["profile LLM extraction failed"],
    }

def derive_profile(resume_text: str, preferences: dict | None = None) -> dict:
    """Full two-layer profile with a domain-agnostic career graph. Cached."""
    rhash = resume_hash(resume_text)
    ck = _cache_key(rhash)
    if ck.exists():
        cached = json.loads(ck.read_text(encoding="utf-8", errors="replace"))
        if cached.get("preferences") == (preferences or {}):
            return cached

    l1 = layer1_facts(resume_text)

    # Stage 1 — career graph (LLM) + server-side enrichment
    graph = None
    for attempt in range(1, 4):
        try:
            graph = _parse_json(_call_llm(SYSTEM_GRAPH, USER_GRAPH.format(resume=resume_text), TMP_G))
            break
        except Exception as e:
            if attempt == 3:
                graph = _empty_graph()
                graph["warnings"].append(f"graph LLM failed: {type(e).__name__}")
            time.sleep(1.5 * attempt)
    # Reliability fallback for long resumes: the rich extraction can truncate
    # non-deterministically and yield 0 roles. Retry with a titles-only ultra-compact
    # prompt so the career trajectory (roles + dates + seniority) is never lost.
    if not (graph.get("roles") or []):
        for attempt in range(1, 3):
            try:
                mini = _parse_json(_call_llm(SYSTEM_GRAPH_MINIMAL,
                                             USER_GRAPH.format(resume=resume_text), TMP_G))
                if mini.get("roles"):
                    graph["roles"] = mini["roles"]
                    graph.setdefault("warnings", []).append(
                        "rich graph extraction failed; used titles-only fallback")
                    break
            except Exception:
                pass
            time.sleep(1.0 * attempt)
    graph = _enrich_graph(graph)

    # Stage 2 — trajectory-aware inferences (LLM), fed the graph
    inf = None
    for attempt in range(1, 4):
        try:
            inf = _parse_json(_call_llm(
                SYSTEM_INF,
                USER_INF.format(resume=resume_text, graph=json.dumps(graph, ensure_ascii=False)),
                TMP_I))
            break
        except Exception as e:
            if attempt == 3:
                inf = _empty_inferences(stated=l1.get("statedYears"))
                inf["warnings"].append(f"inference LLM failed: {type(e).__name__}")
            time.sleep(1.5 * attempt)

    # reconcile server-computed years vs the candidate's stated years
    computed_years = graph.get("computed", {}).get("totalYears")
    stated = l1.get("statedYears")
    if computed_years and stated and stated > computed_years + 1:
        # stated exceeds dated roles — likely date gaps in earlier roles; trust stated
        inf["experienceYears"] = {"value": stated, "confidence": 0.7, "source": "stated-over-computed"}
        inf.setdefault("warnings", []).append(
            f"stated {stated}y exceeds sum of dated roles ({computed_years}y); possible date gaps in earlier roles")
    elif computed_years:
        inf["experienceYears"] = {"value": computed_years, "confidence": 0.9, "source": "computed-from-roles"}
    elif stated:
        inf["experienceYears"] = {"value": stated, "confidence": 0.6, "source": "stated"}

    # ---- facts: rich careerGraph + legacy flat fields (backward compat) ----
    roles = graph.get("roles", [])
    facts = {
        "name": l1.get("name", ""),
        "contacts": l1.get("contacts", {}),
        "statedYears": computed_years or l1.get("statedYears"),
        "companies": [r.get("company", "") for r in roles if r.get("company")],
        "roles": [{"title": r.get("title", ""), "company": r.get("company", ""),
                   "start": r.get("startDate", ""), "end": r.get("endDate", "")} for r in roles],
        "technologies": sorted({s for r in roles for s in (r.get("skillsUsed") or [])}
                               | {sk.get("name", "") for sk in graph.get("skills", []) if sk.get("name")}),
        "education": [{"degree": e.get("degree", ""), "field": e.get("field", ""),
                       "inst": e.get("institution", ""), "year": e.get("year")} for e in graph.get("education", [])],
        "certifications": [c.get("name", "") for c in graph.get("certifications", []) if c.get("name")],
        "careerGraph": graph,
    }

    profile = {
        "schemaVersion": SCHEMA_VERSION,
        "resumeHash": rhash,
        "extractedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "facts": facts,
        "inferences": inf,
        "preferences": preferences or {"targetTitles": [], "locations": [], "workModes": [],
                                       "excludeRoles": [], "salaryFloor": None},
        "profileVersion": "2.0",
        "modelVersion": MODEL_VERSION,
        "promptVersion": PROFILE_PROMPT_VERSION,
    }
    _safe_write_json(ck, profile)
    return profile

# ── CLI for standalone testing ──────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    rp = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "resume_shruti.txt")
    text = Path(rp).read_text(errors="replace")
    prof = derive_profile(text)
    g = prof["facts"]["careerGraph"]
    c = g.get("computed", {})
    ey = prof["inferences"].get("experienceYears", {})
    print(f"Name: {prof['facts'].get('name')}  | roles: {c.get('rolesCount')}  | "
          f"years(computed): {c.get('totalYears')}  | years(reconciled): {ey.get('value')} [{ey.get('source')}]  | "
          f"progression: {c.get('progression')}")
    print("Trajectory:", " -> ".join(c.get("seniorityTrajectory", [])))
    print("Domains:", c.get("domainAccumulation"))
    print("Role families:", [f["name"] for f in prof["inferences"].get("roleFamilies", [])])
    print("Trajectory profile:", prof["inferences"].get("trajectoryProfile"))
    if "--full" in sys.argv:
        print(json.dumps(prof, indent=2, ensure_ascii=False))
