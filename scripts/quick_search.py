"""Keyword search and Role/Industry search (v7.5.62) - NO AI calls.

Both modes rank the *whole* pool of jobs AutoHire discovered (thousands), not just the ~100 that the Deep AI search evaluates, using
plain term matching. They exist so you can measure how many relevant jobs the free modes find compared with Deep AI search.
Terms are suggested automatically from your resume (no AI needed) and you can add / remove any of them."""
import gzip, json, math, re, threading, time, uuid
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POOL_FILE = ROOT / "data" / "last_pool.json.gz"
_KEEP = ("url", "title", "company", "location", "snippet", "host", "portal", "postedAt", "discoveredAt", "sourceAttribution", "locationTier", "locationFit", "source", "sourceQuality", "salary", "applyOptions")

# ── pool persistence ────────────────────────────────────────────────────────
def save_pool(jobs: list) -> None:
    try:
        rows = [{k: (str(j.get(k, ""))[:900] if k == "snippet" else j.get(k, "")) for k in _KEEP} for j in jobs]
        POOL_FILE.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(POOL_FILE, "wt", encoding="utf-8") as f: json.dump({"savedAt": time.time(), "jobs": rows}, f)
    except Exception:
        pass

def load_pool() -> tuple:
    try:
        with gzip.open(POOL_FILE, "rt", encoding="utf-8") as f: d = json.load(f)
        return d.get("jobs", []), float(d.get("savedAt", 0))
    except Exception:
        return [], 0.0

# ── lexicons (plain Python, editable) ───────────────────────────────────────
SYNONYMS = {"bpo": ["bpm", "business process outsourcing", "business process management"], "contact center": ["contact centre", "call center", "call centre", "customer service operations"],
            "p&l": ["profit and loss", "profit & loss", "p and l"], "csat": ["customer satisfaction"], "nps": ["net promoter"], "sla": ["service level agreement", "service levels"],
            "workforce management": ["wfm", "workforce planning", "capacity planning"], "six sigma": ["lean six sigma", "lss"], "customer experience": ["cx", "customer journey"],
            "customer success": ["client success", "csm", "customer retention", "client retention"], "revenue operations": ["revops", "rev ops"], "sales operations": ["sales ops"],
            "process excellence": ["process improvement", "continuous improvement", "operational excellence"], "transformation": ["business transformation", "digital transformation", "change management"],
            "stakeholder management": ["client governance", "client management"], "kpi": ["kpis", "key performance indicators"], "service delivery": ["delivery management", "client delivery"],
            "vendor management": ["vendor governance", "third party management"], "ai": ["artificial intelligence", "genai", "generative ai"], "automation": ["rpa", "process automation"],
            "head of": ["head -", "vp", "vice president"], "crm": ["customer relationship management"], "quality assurance": ["qa", "quality management"]}
SKILL_LEX = """p&l|budgeting|forecasting|workforce management|capacity planning|workforce planning|bpo|bpm|contact center|call center|customer experience|customer success|customer service|
customer support|customer retention|customer lifecycle|client success|client management|client governance|account management|account growth|csat|nps|sla|kpi|kpi governance|
escalation management|service delivery|operations management|operational excellence|process excellence|process improvement|continuous improvement|six sigma|lean|business transformation|
digital transformation|change management|program management|project management|transformation|stakeholder management|vendor management|contract management|revenue growth|
revenue operations|sales operations|sales enablement|business development|pre-sales|pricing|cost optimization|cost reduction|margin|profitability|people management|team leadership|
leadership|talent management|recruitment|staffing|training|coaching|attrition|employee engagement|quality assurance|compliance|risk management|audit|governance|analytics|
data analytics|dashboards|reporting|mis|automation|rpa|ai|genai|generative ai|chatbot|conversational ai|crm|salesforce|zendesk|freshdesk|servicenow|sap|erp|power bi|tableau|sql|excel|
omnichannel|voice|email|chat|outbound|inbound|collections|retention|upsell|cross-sell|renewals|onboarding|implementation|saas|b2b|b2c|international operations|us operations|uk operations|
shared services|back office|transition|process migration|rfp|solutioning|digital marketing|lead generation|e-commerce|fintech|insurance|banking|bfsi|nbfc|travel|hospitality""".replace("\n", "").split("|")
INDUSTRY_LEX = {"BPO / BPM / Contact centre": ["bpo", "bpm", "business process", "contact cent", "call cent", "outsourc"], "BFSI": ["bfsi", "banking", "bank ", "financial services", "lending", "credit card"],
                "Insurance": ["insurance", "insurer", "policyholder", "claims"], "NBFC / Lending": ["nbfc", "loans", "lending", "microfinance"], "Fintech / Payments": ["fintech", "payments", "wallet", "upi"],
                "Travel & Hospitality": ["travel", "hospitality", "airline", "hotel", "tourism"], "E-commerce / Retail": ["e-commerce", "ecommerce", "retail", "d2c", "marketplace"],
                "Healthcare": ["healthcare", "health care", "hospital", "pharma", "medical", "rcm"], "Telecom": ["telecom", "telco", "broadband"], "IT / SaaS": ["saas", "software", "it services", "technology services", "cloud"],
                "Manufacturing / EMS": ["manufactur", "ems ", "electronics", "automotive", "industrial"], "Logistics / Supply chain": ["logistics", "supply chain", "warehouse", "freight"],
                "Education / EdTech": ["edtech", "education", "e-learning", "university"], "Recruitment & Staffing": ["recruitment", "staffing", "talent acquisition", "hr services"],
                "Digital marketing / Media": ["digital marketing", "advertising", "media", "performance marketing"], "Real estate": ["real estate", "property", "proptech"], "Energy / Utilities": ["energy", "utilities", "oil and gas"]}
_SENIOR = {"director": 4, "head": 4, "vp": 4, "vice": 4, "president": 4, "avp": 3, "gm": 4, "general": 4, "chief": 5, "cxo": 5, "coo": 5, "ceo": 5, "svp": 5, "evp": 5, "lead": 2, "manager": 2, "senior": 1}
_STOP = {"of", "the", "and", "for", "in", "at", "to", "a", "an", "india", "global", "senior", "associate", "assistant", "-", "–", "&", "jobs", "job", "remote", "hybrid"}

def _norm(s) -> str: return re.sub(r"\s+", " ", str(s or "").lower())
def _pat(term: str) -> re.Pattern:
    t = re.escape(term.strip().lower()).replace(r"\ ", r"\s+").replace(r"\&", r"&")
    return re.compile(r"(?<![a-z0-9])" + t + r"(?:s|es)?(?![a-z0-9])", re.I)

# ── term extraction from the resume (no AI) ─────────────────────────────────
_TITLE = re.compile(r"\b((?:Senior |Associate |Assistant |Regional |Group )?(?:Vice President|VP|AVP|SVP|EVP|President|Director|Head|General Manager|Deputy General Manager|Senior Manager|"
                    r"Manager|Business Head|Practice Head|Country Manager|Chief [A-Z][a-z]+ Officer)(?:[ \t]*(?:of|[-–|,:/])[ \t]*|[ \t]+)(?:[A-Z][A-Za-z&/]+(?:[ \t]+(?:&[ \t]+|and[ \t]+|of[ \t]+)?[A-Z][A-Za-z&/]+){0,3}))")

def extract_terms(resume_text: str, profile: dict | None = None) -> dict:
    text = resume_text or ""; low = _norm(text)
    # designations
    cnt = Counter()
    for m in _TITLE.finditer(text):
        t = re.sub(r"[ \t]*[-–|,:/][ \t]*", " ", m.group(1)).strip(); t = re.sub(r"\s+(Pvt|Ltd|Limited|India|Noida|Delhi|Gurugram|Mumbai|Bengaluru|Process(?:es)?)\b.*$", "", t)
        t = " ".join(t.split()[:5]).rstrip(" &")
        if 4 < len(t) < 60: cnt[t] += 1
    for r in ((profile or {}).get("inferences", {}) or {}).get("roleFamilies", []) or []:
        if isinstance(r, dict) and r.get("name"): cnt[str(r["name"])] += 1
    desig = [t for t, _ in cnt.most_common(12)]
    try:
        from fit_gates import title_level
        top = max([title_level(d) for d in desig] + [0])
        if top >= 4: desig = [d for d in desig if title_level(d) >= top - 0.5]        # your current band: Director / Head / VP (not the Manager roles you held earlier)
    except Exception: pass
    desig = desig[:8]
    variants = []
    for d in [x for x in desig if x.split()[0].lower() in ("director", "head", "vp", "vice", "avp", "svp", "senior", "general", "president")][:3]:
        fn = " ".join(w for w in d.split() if w.lower() not in _SENIOR and w.lower() not in _STOP)
        if fn:
            for lvl in ("Director", "Head of", "VP", "Vice President", "Senior Director"):
                v = f"{lvl} {fn}".strip()
                if v.lower() not in {x.lower() for x in desig}: variants.append(v)
    # keywords
    kw = Counter()
    for term in SKILL_LEX:
        term = term.strip()
        if term and len(term) > 1:
            n = len(_pat(term).findall(low))
            if n: kw[term] = n
    for m in re.finditer(r"(?im)^(?:key skills|skills|core competencies|competencies|expertise|areas of expertise)\s*[:\-]?\s*(.+)$", text):
        for item in re.split(r"[|,;•·]", m.group(1)):
            item = item.strip(" -–")
            if 2 < len(item) <= 40: kw[item.lower()] += 2
    keywords = [k for k, _ in kw.most_common(30)]
    # industries
    ind = Counter()
    for name, syns in INDUSTRY_LEX.items():
        n = sum(len(re.findall(r"(?<![a-z])" + re.escape(s), low)) for s in syns)
        if n: ind[name] = n
    industries = [k for k, v in ind.most_common(8) if v >= 2] or [k for k, _ in ind.most_common(3)]
    try:
        from fit_gates import candidate_level
        clevel = candidate_level(text)
    except Exception: clevel = 0
    return {"candidateLevel": clevel, "keywords": keywords, "designations": desig, "designationVariants": variants[:10], "industries": industries, "allIndustries": list(INDUSTRY_LEX)}

# ── scoring ─────────────────────────────────────────────────────────────────
def _kw_patterns(keywords: list) -> list:
    out = []
    for k in keywords:
        k = str(k).strip()
        if not k: continue
        syn = [k] + SYNONYMS.get(k.lower(), [])
        out.append((k, [_pat(s) for s in syn]))
    return out

def score_keywords(job: dict, pats: list, min_hits: int):
    title = _norm(job.get("title")); body = _norm(" ".join([str(job.get("company", "")), str(job.get("snippet", ""))]))
    matched, tmatched = [], 0
    for k, ps in pats:
        in_t = any(p.search(title) for p in ps); in_b = in_t or any(p.search(body) for p in ps)
        if in_b: matched.append(k); tmatched += 1 if in_t else 0
    if len(matched) < min_hits or not pats: return None
    score = round(100 * (0.7 * len(matched) / len(pats) + 0.3 * min(1.0, tmatched / max(1, len(pats) / 3))))
    return score, matched

def _title_tokens(t: str) -> tuple:
    toks = re.findall(r"[a-z][a-z&]+", _norm(t))
    lvl = max([_SENIOR.get(w, 0) for w in toks] + [0])
    return {w for w in toks if w not in _SENIOR and w not in _STOP}, lvl

def score_roles(job: dict, desig: list, inds: list, mode: str, min_title: int):
    title = job.get("title", ""); jt, jl = _title_tokens(title); best, bestd = 0, ""
    for d in desig:
        dt, dl = _title_tokens(d)
        if not dt: continue
        fn = len(dt & jt) / len(dt)
        if fn <= 0: continue
        if dl >= 3 and jl < 2: continue                      # a 'Director' search must not return executives / associates
        sen = 1.0 if (jl >= 3 and jl >= dl - 1) else 0.4
        sc = round(100 * (0.65 * fn + 0.35 * sen))
        if sc > best: best, bestd = sc, d
    if best < min_title: return None
    body = _norm(" ".join([title, str(job.get("company", "")), str(job.get("snippet", ""))])); im = []
    for name in inds:
        syns = INDUSTRY_LEX.get(name) or [name.lower()]
        if any(s in body for s in syns + [name.lower()]): im.append(name)
    if inds and mode == "filter" and not im: return None
    sc = round(best * 0.8 + (20 if im else 0)) if inds else best
    return min(100, sc), bestd, im

# ── ATS-style scoring: the keywords a JOB asks for vs. what YOUR resume contains ─────────────────────────────────────
GENERIC = {"leadership", "training", "travel", "voice", "email", "chat", "lean", "mis", "margin", "audit", "reporting", "implementation", "onboarding", "retention", "analytics"}
CANON: dict = {}
_TERM_PATS: list = []
def _build_canon():
    for k in sorted({x.strip().lower() for x in SKILL_LEX if len(x.strip()) > 1} | set(SYNONYMS)):
        CANON[k] = k
        for s in SYNONYMS.get(k, []): CANON[s] = k
        _TERM_PATS.append((k, [_pat(x) for x in [k] + SYNONYMS.get(k, [])]))
_build_canon()

def jd_terms(text: str) -> set:
    low = _norm(text)
    return {k for k, pats in _TERM_PATS if any(p.search(low) for p in pats)}

def cand_profile(resume_text: str, chips: list) -> dict:
    low = _norm(resume_text); terms = {CANON.get(str(c).lower().strip(), str(c).lower().strip()) for c in chips if str(c).strip()}
    if resume_text: terms |= jd_terms(resume_text)
    years = max([int(x) for x in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", low)] + [0])
    desig = extract_terms(resume_text)["designations"] if resume_text else []
    level = max([_title_tokens(d)[1] for d in desig] + [0])
    edu = {"mba": bool(re.search(r"\b(mba|pgdm|post[- ]?graduate)\b", low)), "degree": bool(re.search(r"bachelor|b\.?tech|b\.?com|b\.?sc|\bba\b|graduat|master|m\.?tech|\bmca\b", low)),
           "cert": bool(re.search(r"certif|six sigma|\bpmp\b|itil|prince2", low))}
    return {"terms": terms, "years": years, "level": level, "edu": edu, "designations": desig, "resume": resume_text or ""}

def _best_title(title: str, desig: list) -> tuple:
    jt, jl = _title_tokens(title); best, bd = 0, ""
    for d in desig:
        dt, dl = _title_tokens(d)
        if not dt: continue
        fn = len(dt & jt) / len(dt)
        sc = round(100 * (0.65 * fn + 0.35 * (1.0 if jl >= max(1, dl - 1) else 0.4))) if fn > 0 else 0
        if sc > best: best, bd = sc, d
    return best, bd

def ats_score(job: dict, text: str, cand: dict, min_terms: int = 2):
    """ATS-style match: keyword coverage 55% · title 20% · seniority 10% · years of experience 10% · education/certification 5%."""
    title = str(job.get("title", "")); body = " ".join([title, str(job.get("company", "")), text or ""])
    jt = jd_terms(body)
    try:
        from fit_gates import requirement_lines, requirement_coverage
        reqs = requirement_lines(text)
    except Exception: reqs = []
    if len(jt) < min_terms and len(reqs) < 3: return None
    w = lambda k: 0.5 if k in GENERIC else 1.0
    matched = sorted([k for k in jt if k in cand["terms"]], key=lambda k: -w(k)); missing = sorted([k for k in jt if k not in cand["terms"]], key=lambda k: -w(k))
    coverage = sum(w(k) for k in matched) / max(1e-9, sum(w(k) for k in jt)) if jt else 0.0
    req_cov, req_miss = [], []
    if len(reqs) >= 3 and cand.get("resume"):
        req_cov, req_miss = requirement_coverage(reqs, cand["resume"])
        if req_cov or req_miss: coverage = 0.5 * coverage + 0.5 * (len(req_cov) / max(1, len(req_cov) + len(req_miss)))
    tscore, tdes = _best_title(title, cand["designations"]) if cand["designations"] else (50, "")
    jl = _title_tokens(title)[1]; sen = 1.0 if (not cand["level"] or jl >= cand["level"] - 1) else 0.4
    low = _norm(body); req = [int(x) for x in re.findall(r"(\d{1,2})\s*\+?\s*(?:years|yrs)", low)]
    need = min(req) if req else 0; exp = 1.0 if (not need or cand["years"] >= need) else max(0.0, cand["years"] / need)
    needs_edu = {"mba": bool(re.search(r"\bmba|pgdm\b", low)), "degree": bool(re.search(r"bachelor|graduate|degree|master", low)), "cert": bool(re.search(r"certif|six sigma|\bpmp\b", low))}
    edu = 1.0 if not any(needs_edu.values()) else (1.0 if all(cand["edu"][k] for k, v in needs_edu.items() if v) else 0.4)
    dims = {"skillsCoverage": (round(100 * coverage), 0.55), "titleMatch": (tscore, 0.20), "seniorityFit": (round(100 * sen), 0.10), "experienceFit": (round(100 * exp), 0.10), "educationFit": (round(100 * edu), 0.05)}
    score = round(sum(v * wt for v, wt in dims.values()))
    capped = len(str(text or "")) < 500 and len(reqs) < 3 and score > 69
    if capped: score = 69                                       # only a short snippet was available: indicative, never a "Strong match"
    return {"capped": capped, "score": score, "matched": matched, "missing": missing, "dims": dims, "title": tdes, "reqYears": need, "candYears": cand["years"], "terms": len(jt), "needsEdu": needs_edu, "reqCovered": req_cov, "reqMissing": req_miss}

def _rec(score: int) -> str:
    return "Strong Match" if score >= 80 else "Apply" if score >= 65 else "Consider" if score >= 45 else "Low Fit / Skip"

def _resume_evidence(resume_text: str, industry: str) -> str:
    syns = INDUSTRY_LEX.get(industry) or [industry.lower()]
    for sent in re.split(r"(?<=[.!?])\s+|\n+", resume_text or ""):
        if any(re.search(r"(?<![a-z])" + re.escape(s), sent.lower()) for s in syns): return re.sub(r"\s+", " ", sent).strip()[:140]
    return ""

def _base_eval(kind: str, j: dict, score: int, summary: str, text_quality: str) -> dict:
    tier = j.get("locationTier", 2); fit = j.get("locationFit", "")
    try:
        from job_facts import extract as _facts
        facts = _facts(j, j.get("snippet", ""))
    except Exception: facts = {}
    return {"evaluation_status": "evaluated", "engine": kind, "matchScore": score, "recommendation": _rec(score), "eligible": True,
            "eligibilityStatus": "Eligibility unclear" if tier == 4 else "Likely eligible",
            "eligibilityReason": (fit or "Location not stated") + (" — confirm with the recruiter that you can work from India." if tier == 4 else ""),
            "confidence": "Medium" if text_quality == "full" else "Low",
            "confidenceReason": "Matched against the full job description." if text_quality == "full" else "Matched against the job snippet only (the portal text was not available) — treat as indicative.",
            "summary": summary, "strengths": [], "gaps": [], "gapDetails": [], "gates": [], "scoreAdjustments": [], "evaluatedAt": time.strftime("%Y-%m-%dT%H:%M:%S"), "jobFacts": facts,
            "job": {"url": j.get("url"), "company": j.get("company"), "title": j.get("title"), "location": j.get("location"), "portal": j.get("portal") or j.get("host"),
                    "postedAt": j.get("postedAt"), "discoveredAt": j.get("discoveredAt"), "source": j.get("sourceAttribution"), "locationFit": fit, "locationTier": tier,
                    "jdSourceQuality": text_quality}}

def ats_eval(j: dict, r: dict, text_quality: str) -> dict:
    n, k = r["terms"], len(r["matched"])
    nreq = len(r["reqCovered"]) + len(r["reqMissing"])
    ev = _base_eval("ats", j, r["score"], f"ATS-style match {r['score']}%: " + (f"your resume covers {len(r['reqCovered'])} of the job's {nreq} requirement lines and " if nreq else "") + f"{k} of its {n} keywords"
                    + (f"; title similarity {r['dims']['titleMatch'][0]}% to “{r['title']}”" if r["title"] else "") + ". No AI read this job — it is a keyword comparison, the way an applicant-tracking system screens.", text_quality)
    ev["strengths"] = ([", ".join(r["matched"][:12])] if r["matched"] else []) + ([f"Title is close to your past role “{r['title']}”"] if r["dims"]["titleMatch"][0] >= 60 else [])
    ev["gaps"] = ([f"{', '.join(r['missing'][:10])} — add these only where you genuinely have the experience"] if r["missing"] else []) \
        + ([f"Asks for {r['reqYears']}+ years; your resume shows about {r['candYears']}"] if r["reqYears"] and r["candYears"] < r["reqYears"] else [])
    ev["gapDetails"] = [{"gap": g, "severity": "moderate" if i == 0 and len(r["missing"]) >= 4 else "minor", "dimension": "skillsCoverage"} for i, g in enumerate(ev["gaps"])]
    for line, evid in r["reqCovered"][:6]: ev["gates"].append({"id": "rq_" + line[:20], "text": line, "classification": "requirement", "mandatory": True, "importance": "high", "status": "met", "statusLabel": "In your resume", "resumeEvidence": [evid] if evid else [], "sourceEvidence": line, "explanation": ""})
    for line in r["reqMissing"][:6]: ev["gates"].append({"id": "rq_" + line[:20], "text": line, "classification": "requirement", "mandatory": True, "importance": "high", "status": "not_evidenced", "statusLabel": "Not shown on your resume", "resumeEvidence": [], "sourceEvidence": line, "explanation": ""})
    if r["reqMissing"]: ev["gaps"] = [("Requirement not shown on your resume: " + x[:150]) for x in r["reqMissing"][:3]] + ev["gaps"]
    for kw in r["matched"][:8]: ev["gates"].append({"id": "kw_" + kw, "text": f"Keyword: {kw}", "classification": "keyword", "mandatory": False, "importance": "preferred" if kw in GENERIC else "high", "status": "met", "statusLabel": "In your resume", "resumeEvidence": [kw], "sourceEvidence": "appears in the job text", "explanation": ""})
    for kw in r["missing"][:6]: ev["gates"].append({"id": "kw_" + kw, "text": f"Keyword: {kw}", "classification": "keyword", "mandatory": False, "importance": "preferred" if kw in GENERIC else "high", "status": "not_evidenced", "statusLabel": "Not in your resume", "resumeEvidence": [], "sourceEvidence": "appears in the job text", "explanation": ""})
    ev["suitability"] = {"dimensions": {d: {"score": v, "weight": wt} for d, (v, wt) in r["dims"].items()}, "weightedScore": r["score"]}
    ev["roleFamilyActual"] = r["title"] or ""
    if r.get("capped"): ev["scoreAdjustments"] = ["Capped at 69: only a short snippet of this job was available, so the keyword score is indicative. Use “Assess with Deep AI” for a reliable score."]
    return ev

def roles_eval(j: dict, sc: int, des: str, inds: list, want_inds: list, mode: str, text_quality: str, resume_text: str = "") -> dict:
    ev = _base_eval("roles", j, sc, f"Role match {sc}%: the title “{j.get('title','')}” matches your target “{des}”"
                    + (f" and the posting mentions {', '.join(inds)}" if inds else (" (your selected industries are not mentioned in the posting text)" if want_inds else "")) + ". No AI read this job — it is a designation/industry comparison.", text_quality)
    ev["strengths"] = [f"Title matches your target designation “{des}”"] + ([f"Industry match: {', '.join(inds)}"] if inds else [])
    if want_inds and not inds: ev["gaps"] = [f"None of your selected industries ({', '.join(want_inds[:4])}) is mentioned in the posting text"]; ev["gapDetails"] = [{"gap": ev["gaps"][0], "severity": "minor", "dimension": "industryFit"}]
    ev["gates"] = [{"id": "role", "text": f"Designation: {des}", "classification": "title", "mandatory": True, "importance": "high", "status": "met", "statusLabel": "Title matches", "resumeEvidence": [des], "sourceEvidence": j.get("title", ""), "explanation": ""}] + \
                  [{"id": "ind_" + i, "text": f"Industry: {i}", "classification": "industry", "mandatory": False, "importance": "preferred", "status": "met" if i in inds else "not_evidenced",
                    "statusLabel": "Mentioned in the job" if i in inds else "Not mentioned in the job text", "resumeEvidence": [e] if (e := _resume_evidence(resume_text, i)) else [],
                    "sourceEvidence": "", "explanation": "Your resume covers this industry; the job text just does not say which industry it is in." if (i not in inds and _resume_evidence(resume_text, i)) else ""} for i in want_inds[:5]]
    ev["suitability"] = {"dimensions": {"titleMatch": {"score": min(100, sc if not want_inds else round(min(100, (sc - (20 if inds else 0)) / 0.8))), "weight": 0.8 if want_inds else 1.0}, "industryFit": {"score": 100 if inds else 0, "weight": 0.2}} if want_inds else {"titleMatch": {"score": min(100, sc), "weight": 1.0}}, "weightedScore": sc}
    ev["roleFamilyActual"] = des
    return ev

# ── runs (background thread, polled by the page) ────────────────────────────
RUNS: dict = {}
POOL_MAX_AGE = 6 * 3600

def _synthetic_profile(designations: list, keywords: list, industries: list, locations: list) -> dict:
    titles = list(dict.fromkeys([d for d in designations if d] + [k.title() for k in keywords[:4]]))
    return {"facts": {}, "preferences": {"locations": locations or ["India"]},
            "inferences": {"searchTitleSynonyms": titles[:12], "roleFamilies": [{"name": t} for t in titles[:6]],
                           "industryExperience": [{"industry": i} for i in industries[:4]], "seniority": "senior"}}

def _discover(p: dict, status) -> list:
    import job_search
    pool: list = []
    cand = extract_terms(p.get("resumeText", "")) if p.get("resumeText") else {"designations": [], "keywords": []}
    prof = _synthetic_profile(p.get("designations", []) + cand["designations"][:3], p.get("keywords", []) or cand["keywords"][:6], p.get("industries", []), p.get("locations", []))
    status("Finding jobs from all sources — about 1–3 minutes")
    job_search.search_jobs(prof, pool_out=pool)
    return pool

def _fetch_texts(items: list, status) -> dict:
    """Plain HTTP read of the full job description for the best matches (no AI). Returns {url: text} for pages that returned real text."""
    from concurrent.futures import ThreadPoolExecutor, wait
    import jd_fetch
    out, done = {}, [0]
    def one(j):
        try:
            text, quality = jd_fetch.fetch_jd_for_job({"url": j.get("url"), "title": j.get("title"), "snippet": j.get("snippet", ""), "host": j.get("host", "")})
            if quality == "full" and text and len(text) > len(j.get("snippet", "")) + 200: out[j["url"]] = text
        except Exception: pass
        done[0] += 1; status(f"Reading full job descriptions… {done[0]}/{len(items)}")
    ex = ThreadPoolExecutor(max_workers=12)
    try: wait([ex.submit(one, j) for j in items], timeout=95)
    finally: ex.shutdown(wait=False, cancel_futures=True)
    return out

def _rank(kind: str, p: dict, pool: list, status=lambda m: None) -> dict:
    try: from location_pref import SORT_BONUS
    except Exception: SORT_BONUS = {}
    from fit_gates import Gate, title_level
    cap = max(20, min(int(p.get("maxResults", 150) or 150), 400)); out = []; gate = None
    if kind == "ats":
        cand = cand_profile(p.get("resumeText", ""), p.get("keywords", [])); mins = max(0, int(p.get("minScore", 35) or 0))
        gate = Gate(p.get("resumeText", ""), p.get("seniority", "match"))
        for j in pool:
            if gate.reject(j.get("title", ""), j.get("snippet", "")): continue
            r = ats_score(j, j.get("snippet", ""), cand)
            if r and r["score"] >= mins: out.append([r["score"], j, r, "snippet"])
        out.sort(key=lambda x: x[0] + SORT_BONUS.get(x[1].get("locationTier", 2), 0), reverse=True)
        top = int(p.get("readTop", 120) or 0); full = {}
        if top and out:
            status(f"Reading full job descriptions for the top {min(top, len(out))} matches…")
            full = _fetch_texts([x[1] for x in out[:top]], status)
            for x in out:
                if x[1]["url"] in full:
                    if gate.reject(x[1].get("title", ""), full[x[1]["url"]]): x[0] = -1; continue         # the full text shows a different profession
                    r2 = ats_score(x[1], full[x[1]["url"]], cand)
                    if r2: x[0], x[2], x[3] = r2["score"], r2, "full"; x[1] = dict(x[1], snippet=full[x[1]["url"]][:3000])
            out.sort(key=lambda x: x[0] + SORT_BONUS.get(x[1].get("locationTier", 2), 0), reverse=True)
            out = [x for x in out if x[0] >= mins]
        extra = {"fullTextRead": len(full)}; mk = lambda x: ats_eval(x[1], x[2], x[3])
    else:
        desig = [d for d in p.get("designations", []) if d]; inds = p.get("industries", []); mode = p.get("industryMode", "prefer")
        lv = [title_level(d) for d in desig if title_level(d)]; sen = p.get("seniority", "match")
        gate = Gate(p.get("resumeText", ""), sen, min_level=(0 if sen == "any" else (min(lv) - 0.5 if lv else None)))
        for j in pool:
            if gate.reject(j.get("title", ""), j.get("snippet", "")): continue
            r = score_roles(j, desig, inds, mode, int(p.get("minTitleScore", 50) or 50))
            if r: out.append([r[0], j, r, "snippet"])
        out.sort(key=lambda x: x[0] + SORT_BONUS.get(x[1].get("locationTier", 2), 0), reverse=True); extra = {}
        mk = lambda x: roles_eval(x[1], x[2][0], x[2][1], x[2][2], inds, mode, x[3], p.get("resumeText", ""))
    rows = []
    for x in out[:cap]:
        ev = mk(x); j = x[1]
        rows.append({"url": j.get("url"), "title": j.get("title"), "company": j.get("company"), "location": j.get("location"), "portal": j.get("portal") or j.get("host"),
                     "postedAt": j.get("postedAt"), "discoveredAt": j.get("discoveredAt"), "locationTier": j.get("locationTier", 2), "score": x[0],
                     "jdText": str(j.get("snippet", ""))[:3000], "evaluation": ev})
    byp = Counter((r["portal"] or "other") for r in rows)
    extra["hidden"] = dict(gate.counts) if gate else {}
    return {"results": rows, "stats": dict({"poolSize": len(pool), "matched": len(out), "shown": len(rows), "byPortal": dict(byp.most_common(10))}, **extra)}

def start_run(kind: str, p: dict) -> str:
    kind = "ats" if kind in ("ats", "keywords") else "roles"
    rid = uuid.uuid4().hex[:12]; RUNS[rid] = {"state": "running", "message": "Starting…", "kind": kind, "startedAt": time.time()}
    status = lambda m: RUNS[rid].update(message=m)
    def work():
        try:
            pool, saved = load_pool(); fresh = bool(pool) and (time.time() - saved) < POOL_MAX_AGE
            if p.get("refresh") or not fresh:
                pool = _discover(p, status)
                if not pool: pool, saved = load_pool()
            status(f"Ranking {len(pool)} jobs…")
            res = _rank(kind, p, pool, status); res["stats"]["poolAgeMinutes"] = round((time.time() - (load_pool()[1] or time.time())) / 60)
            RUNS[rid].update(state="done", message="Done", **res)
        except Exception as e:
            RUNS[rid].update(state="error", message=re.sub(r"https?://\S+", "<url>", f"{type(e).__name__}: {e}")[:300])
    threading.Thread(target=work, daemon=True).start()
    for k in [k for k, v in RUNS.items() if time.time() - v.get("startedAt", 0) > 7200]: RUNS.pop(k, None)
    return rid
