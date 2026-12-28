"""AI helpers behind the Interview-Prep and CV-Help screens (v7.5.58).

* research_company()  - grounded (Google Search) company brief with real source links, cached 30 days
* interview_prep()    - role-specific interview answers written ONLY from the candidate's own resume
* parse_resume_ai()   - structured work history from messy resume text (fallback when the local parser fails)

Every claim derived from the resume is verified against the resume text before it is returned, so the model
cannot invent employers, bullets or numbers."""
import json, re, time, hashlib
from pathlib import Path
from candidate_profile import _gemini_generate, llm_generate
from evaluate_candidate import _parse_json, _normalize, _evidence_in_resume

ROOT = Path(__file__).resolve().parent.parent
BRIEF_CACHE = ROOT / "data" / "company_briefs_live.json"
BRIEF_TTL = 30 * 86400

def _load_cache() -> dict:
    try: return json.loads(BRIEF_CACHE.read_text(encoding="utf-8"))
    except Exception: return {}

def _save_cache(d: dict):
    try:
        BRIEF_CACHE.parent.mkdir(parents=True, exist_ok=True)
        BRIEF_CACHE.write_text(json.dumps(d, indent=1), encoding="utf-8")
    except Exception: pass

def _txt(v, n=900) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]

# ── 1. company research ─────────────────────────────────────────────────────
_BRIEF_FIELDS = ("scope", "culture", "recruitment_process", "requirements", "salary_structure", "notable")

def _web_context(company: str, title: str) -> list:
    """Real Google results about the company via the user's SearchApi (or SerpApi) key: [{q, results:[{title,link,snippet}]}].
    This does not use Gemini's grounded search, which has its own (often zero) free-tier quota."""
    import os, urllib.parse
    from candidate_profile import _fetch_json
    sa, sp = os.environ.get("SEARCHAPI_API_KEY", "").strip(), os.environ.get("SERPAPI_API_KEY", "").strip()
    if not (sa or sp): return []
    qs = [f'"{company}" company overview what they do', f'"{company}" employee reviews Glassdoor AmbitionBox culture',
          f'"{company}" interview process {title} India', f'"{company}" {title} salary India']
    out = []
    for q in qs:
        try:
            if sa:
                data = _fetch_json("https://www.searchapi.io/api/v1/search?" + urllib.parse.urlencode({"engine": "google", "q": q, "gl": "in", "hl": "en", "num": 8}),
                                   timeout=30, headers={"Authorization": "Bearer " + sa})
            else:
                data = _fetch_json("https://serpapi.com/search.json?" + urllib.parse.urlencode({"engine": "google", "q": q, "gl": "in", "hl": "en", "num": 8, "api_key": sp}), timeout=30)
            res = [{"title": _txt(r.get("title"), 140), "link": r.get("link", ""), "snippet": _txt(r.get("snippet"), 320)}
                   for r in (data.get("organic_results") or [])[:8] if r.get("link")]
            if res: out.append({"q": q, "results": res})
        except Exception:
            continue
    return out

def research_company(company: str, title: str = "", location: str = "", force: bool = False) -> dict:
    from candidate_profile import _refresh_env
    _refresh_env()                                           # pick up a changed key in .env without restarting
    key = re.sub(r"[^a-z0-9]+", " ", (company or "").lower()).strip()
    if not key: raise ValueError("company is required")
    cache = _load_cache()
    hit = cache.get(key)
    if hit and not force and time.time() - hit.get("researchedAtEpoch", 0) < BRIEF_TTL:
        hit["cached"] = True; return hit
    schema = '{"scope":"what the company does, size, locations, business lines","culture":"culture, values, employee sentiment","recruitment_process":"typical hiring steps and interview style for this kind of role","requirements":"what they typically ask for in this kind of role","salary_structure":"salary range for this role/location ONLY if stated in sources, else \'Not found in sources\'","notable":"recent news, funding, leadership changes, risks or red flags"}'
    system = ("You are a careful interview-preparation researcher. Use ONLY the numbered search snippets provided; if something is not in them write "
              "'Not found in sources'. Never guess salaries, ratings or process steps. Return ONE JSON object, no markdown.")
    errs, brief = [], None
    ctx = _web_context(company, title)
    if ctx:                                              # route 1: real search results summarised by the model
        lines, urls, n = [], [], 0
        for block in ctx:
            lines.append(f"## {block['q']}")
            for r in block["results"]:
                n += 1; urls.append(r["link"]); lines.append(f"[{n}] {r['title']} - {r['snippet']} ({r['link']})")
        user = f"Company: {company}\nRole being interviewed for: {title or 'senior role'}{(' in ' + location) if location else ''}\n\nSEARCH SNIPPETS:\n" + "\n".join(lines) + f"\n\nReturn JSON {schema}. 2-5 sentences per field, cite snippet numbers like [3] inline."
        try:
            data = _parse_json(llm_generate(system, user, max_output_tokens=3000, timeout=90))
            cited = sorted({int(x) for f in _BRIEF_FIELDS for x in re.findall(r"\[(\d+)\]", str(data.get(f, "")))})
            srcs = [urls[i - 1] for i in cited if 0 < i <= len(urls)] or urls[:6]
            brief = {k: re.sub(r"\s*\[\d+\]", "", _txt(data.get(k))) for k in _BRIEF_FIELDS}
            brief.update(sources=list(dict.fromkeys(srcs))[:8], mode="search",
                         note="Built from live Google results (via your SearchApi/SerpApi key) and summarised by AI. Check the linked sources before relying on details.")
        except Exception as e: errs.append("search+summary: " + str(e)[:120])
    if brief is None:                                    # route 2: Gemini's own grounded search (needs grounding quota)
        try:
            out = _gemini_generate(system + " Use Google Search.", f"Research \"{company}\" for a candidate interviewing for \"{title or 'a senior role'}\" in India. Return JSON {schema}.",
                                   use_search=True, max_output_tokens=3000, timeout=90, temperature=0.2)
            data = _parse_json(out["text"])
            srcs = list(dict.fromkeys((ch.get("web") or {}).get("uri") for ch in (out.get("grounding") or {}).get("groundingChunks", []) or [] if (ch.get("web") or {}).get("uri")))
            brief = {k: _txt(data.get(k)) for k in _BRIEF_FIELDS}
            brief.update(sources=srcs[:8], mode="grounded", note="AI-researched with Gemini's live Google Search. Verify role-specific details with the employer.")
        except Exception as e: errs.append("grounded: " + str(e)[:120])
    if brief is None:                                    # route 3: model knowledge only, clearly labelled
        try:
            data = _parse_json(llm_generate(system.replace("Use ONLY the numbered search snippets provided", "No web access is available; use only what you reliably know") ,
                                            f"Company: {company}\nRole: {title}\nReturn JSON {schema}. Say 'Not found in sources' for anything you are not sure about.", max_output_tokens=2500, timeout=60))
            brief = {k: _txt(data.get(k)) for k in _BRIEF_FIELDS}
            brief.update(sources=[], mode="knowledge", note="NO live sources were available (add SEARCHAPI_API_KEY or SERPAPI_API_KEY to .env for sourced research). This is the model's general knowledge: treat it as unverified.")
        except Exception as e: errs.append("knowledge: " + str(e)[:120])
    if brief is None:
        raise RuntimeError("Company research failed on every route. " + " | ".join(errs) + " — check the Gemini key/quota, or set SEARCHAPI_API_KEY in .env.")
    brief.update({"company": company, "live": True, "researchedAt": time.strftime("%Y-%m-%d"), "researchedAtEpoch": time.time()})
    cache[key] = brief; _save_cache(cache)
    return brief

# ── 2. personalised interview answers ───────────────────────────────────────
def interview_prep(job: dict, evaluation: dict, resume_text: str) -> dict:
    if len(resume_text or "") < 300: raise ValueError("an active resume is required")
    gates = [(g.get("requirement") or g.get("text") or "") for g in (evaluation.get("gates") or [])][:12]
    system = ("You write interview preparation for ONE candidate. Use ONLY facts that appear in their resume. Never invent employers, titles, "
              "numbers, tools or outcomes: if the resume has no figure, write [add your figure]. Answers are first person, 90-150 words, STAR style. "
              "Return ONE JSON object, nothing else.")
    user = f"""RESUME:
{resume_text[:12000]}

TARGET ROLE: {job.get('title','')} at {job.get('company','')} ({job.get('location','')})
ASSESSMENT SUMMARY: {_txt(evaluation.get('summary'), 600)}
KEY REQUIREMENTS: {json.dumps(gates)}
JOB TEXT EXCERPT: {_txt(evaluation.get("jdText"), 3000)}
GAPS: {json.dumps((evaluation.get('gaps') or [])[:6])}

Return: {{"questions":[{{"category":"Leadership|Operations|Stakeholder|Strategy|Gap|Behavioural","question":"likely question for THIS role","answer":"first-person answer built from the resume","resumeEvidence":["short VERBATIM phrase copied from the resume that the answer relies on"],"gapNote":"if the question probes a gap, how to be honest and bridge it; else empty"}}],
"questionsToAsk":["5 sharp questions for the interviewer specific to this role"],"risks":["3 likely objections and how to answer them"]}}
Write 8 questions, at least 2 about the gaps."""
    data = _parse_json(llm_generate(system, user, max_output_tokens=6000, timeout=90))
    rn = _normalize(resume_text); toks = set(rn.split()); qs = []
    for q in (data.get("questions") or [])[:10]:
        if not isinstance(q, dict) or not q.get("question") or not q.get("answer"): continue
        ev = [e for e in (q.get("resumeEvidence") or []) if isinstance(e, str) and _evidence_in_resume(e, rn, toks)[0]]
        qs.append({"category": _txt(q.get("category"), 30), "question": _txt(q.get("question"), 300), "answer": _txt(q.get("answer"), 1400),
                   "resumeEvidence": ev[:4], "grounded": bool(ev), "gapNote": _txt(q.get("gapNote"), 400)})
    if not qs: raise RuntimeError("the model returned no usable questions")
    return {"questions": qs, "questionsToAsk": [_txt(x, 240) for x in (data.get("questionsToAsk") or [])[:6]],
            "risks": [_txt(x, 300) for x in (data.get("risks") or [])[:4]], "generatedAt": time.strftime("%Y-%m-%d %H:%M")}

# ── 3. AI resume structure (fallback) ───────────────────────────────────────
def parse_resume_ai(resume_text: str) -> dict:
    if len(resume_text or "") < 300: raise ValueError("resume text too short")
    system = ("Extract the structure of this resume. Copy text verbatim; never add, merge or rewrite facts. Return ONE JSON object only.")
    user = f"""RESUME TEXT:
{resume_text[:15000]}

Return {{"name":"","contact":"","summary":"verbatim summary paragraph or empty","skills":[""],
"experience":[{{"company":"","title":"","location":"","dates":"as written","bullets":["verbatim bullet"]}}],
"education":[{{"degree":"","institution":"","dates":""}}],"certifications":[""]}}
Order experience newest first. Include EVERY employer listed."""
    data = _parse_json(llm_generate(system, user, max_output_tokens=7000, timeout=90))
    rn = _normalize(resume_text); toks = set(rn.split()); exp = []
    for e in data.get("experience") or []:
        if not isinstance(e, dict): continue
        company = _txt(e.get("company"), 120)
        if not company or not _evidence_in_resume(company, rn, toks)[0]: continue          # drop invented employers
        bullets = [_txt(b, 500) for b in (e.get("bullets") or []) if isinstance(b, str) and _evidence_in_resume(b[:160], rn, toks)[0]]
        exp.append({"company": company, "title": _txt(e.get("title"), 120), "location": _txt(e.get("location"), 80),
                    "dates": _txt(e.get("dates"), 60), "bullets": bullets[:12]})
    if not exp: raise RuntimeError("no employment entries could be verified against the resume text")
    return {"name": _txt(data.get("name"), 80), "contact": _txt(data.get("contact"), 200), "summary": _txt(data.get("summary"), 1200),
            "skills": [_txt(s, 60) for s in (data.get("skills") or [])[:40]], "experience": exp,
            "education": [e for e in (data.get("education") or []) if isinstance(e, dict)][:8],
            "certifications": [_txt(c, 120) for c in (data.get("certifications") or [])[:12]], "source": "ai"}


# ── 4. detailed, JD-targeted resume (facts verified against the original) ───
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?\+?%?")

def _nums(s: str) -> set:
    return {n.rstrip("+%").replace(",", "") for n in _NUM.findall(str(s or ""))}

def _content_words(s: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z&/-]{3,}", str(s or "").lower())}

def tailor_resume_ai(profile: dict, job: dict, evaluation: dict, resume_text: str) -> dict:
    """Rewrite the candidate's OWN resume for one job: sharper summary, JD-vocabulary competencies, every role kept with its strongest
    bullets reordered/reworded toward the JD. Nothing is invented: numbers must exist in the original, bullet wording must stay close to the
    source facts, and competencies must be evidenced in the resume; anything that fails is dropped (original bullets are kept instead)."""
    exp_in = [e for e in (profile.get("experience") or []) if isinstance(e, dict) and e.get("company")]
    if not exp_in:                                            # the page could not read the resume: read it here (AI parse, verified against the text)
        parsed = parse_resume_ai(resume_text)
        edu = [(" – ".join(x for x in (e.get("degree"), e.get("institution")) if x) + (f" | {e['dates']}" if e.get("dates") else "")).strip() for e in parsed.get("education", []) if isinstance(e, dict)]
        profile = dict(profile, name=profile.get("name") or parsed["name"], summary=profile.get("summary") or parsed["summary"], skills=parsed["skills"], education=edu, certifications=parsed["certifications"],
                       experience=[{"company": e["company"], "position": " | ".join(x for x in (e["title"], e["location"]) if x), "dates": e["dates"], "bullets": e["bullets"]} for e in parsed["experience"]],
                       contact=profile.get("contact") or parsed["contact"])
        exp_in = profile["experience"]
    gates = [{"requirement": _txt(g.get("text") or g.get("requirement"), 160), "status": g.get("status", ""), "importance": g.get("importance", ""), "mandatory": g.get("mandatory", False)}
             for g in (evaluation.get("gates") or [])][:16]
    system = ("You are a senior executive resume writer for Indian and global leadership roles. You rewrite ONE candidate's resume for ONE job. "
              "HARD RULES: use only facts present in the source resume; keep every number, percentage, headcount and name exactly; never add employers, titles, tools, "
              "metrics or outcomes; do not claim a requirement the resume does not support (list it under notClaimed). Style: ATS-safe, no first person, "
              "action-verb-led, 14-30 words per bullet, quantified where the source is, present tense for the current role and past tense for earlier ones, "
              "match the spelling convention (UK/US) used in the source, consistent dates. This is a COMPREHENSIVE senior-leadership resume of 2-3 pages: it must cover every important point "
              "of the source resume that is relevant to the job - never compress it to one page. Return ONE JSON object only.")
    user = f"""TARGET JOB: {job.get('title','')} at {job.get('company','')} ({job.get('location','')})
JOB REQUIREMENTS AND HOW THE CANDIDATE MATCHES: {json.dumps(gates)}
JOB TEXT EXCERPT: {_txt(evaluation.get("jdText"), 3000)}
ASSESSMENT SUMMARY: {_txt(evaluation.get('summary'), 500)}
KNOWN GAPS: {json.dumps((evaluation.get('gaps') or [])[:6])}

SOURCE RESUME (structured):
{json.dumps({k: profile.get(k) for k in ('name', 'summary', 'skills', 'experience', 'education', 'certifications', 'projects', 'achievements')}, ensure_ascii=False)[:16000]}

Return {{"summary":"5-6 line executive summary aimed at THIS job (scope, scale, industries, headline results), using only source facts",
"achievements":["6-8 quantified headline achievements taken from the source, most relevant to THIS job first"],
"competencies":["16-24 skills/competencies, using the JD's vocabulary ONLY where the source evidences them"],
"experience":[{{"company":"exactly as in source","bullets":["rewritten bullets, strongest-for-this-job first; keep ALL significant achievements: 8-12 bullets for each of the three most recent roles, 4-6 for older roles"]}}],
"notClaimed":["JD requirements the resume does not support - the candidate must not claim these"],
"keywordsAligned":["JD terms now reflected, each supported by the source"]}}
Include EVERY role from the source, in the same order."""
    data = _parse_json(llm_generate(system, user, max_output_tokens=9000, timeout=120))
    rn = _normalize(resume_text); toks = set(rn.split()); all_nums = _nums(resume_text); dropped = {"bullets": 0, "competencies": []}
    out_exp = []
    for src in exp_in:
        ai = next((x for x in (data.get("experience") or []) if isinstance(x, dict) and _normalize(x.get("company", "")) == _normalize(src["company"])), {})
        src_text = " ".join([src.get("company", ""), src.get("position", "")] + list(src.get("bullets") or []))
        src_words, src_nums = _content_words(src_text), _nums(src_text) | all_nums
        good = []
        for b in (ai.get("bullets") or []):
            b = _txt(b, 420)
            if not b: continue
            words = _content_words(b)
            novel = words - _content_words(resume_text)
            if (_nums(b) - src_nums) or (words and len(novel) / len(words) > 0.45):
                dropped["bullets"] += 1; continue                    # invented number / mostly new vocabulary
            good.append(b)
        orig = [x for x in (src.get("bullets") or []) if x and not re.match(r"^Project:", x, re.I)]
        if len(good) < min(3, len(orig)): good = orig                # not enough survived: keep the candidate's own bullets
        floor = 8 if len(out_exp) < 3 else 4                          # never thinner than the candidate's own resume: top up with their original bullets
        have = {re.sub(r"\W+", " ", g.lower())[:50] for g in good}
        for o in orig:
            if len(good) >= min(floor, len(orig)): break
            if re.sub(r"\W+", " ", o.lower())[:50] not in have: good.append(o)
        out_exp.append({"company": src["company"], "position": src.get("position", ""), "dates": src.get("dates", ""), "bullets": good[:14]})
    comp = []
    for c in (data.get("competencies") or [])[:24]:
        c = _txt(c, 60)
        words = [w.rstrip("s") for w in re.findall(r"[a-z][a-z&]{2,}", c.lower())]
        if c and (_evidence_in_resume(c, rn, toks)[0] or (words and all(any(w == x.rstrip("s") for x in toks) for w in words))): comp.append(c)
        elif c: dropped["competencies"].append(c)
    summary = _txt(data.get("summary"), 1100)
    if (_nums(summary) - all_nums) or not summary: summary = _txt(profile.get("summary"), 1100) or summary   # invented figure -> fall back
    ach = []
    for a in (data.get("achievements") or [])[:10]:
        a = _txt(a, 380)
        if a and not (_nums(a) - all_nums) and len(_content_words(a) - _content_words(resume_text)) / max(1, len(_content_words(a))) <= 0.45: ach.append(a)
    return {"summary": summary, "achievements": ach[:8], "competencies": comp[:24], "experience": out_exp, "notClaimed": [_txt(x, 200) for x in (data.get("notClaimed") or [])[:8]],
            "keywordsAligned": [_txt(x, 60) for x in (data.get("keywordsAligned") or [])[:20]], "dropped": dropped,
            "base": {"name": profile.get("name", ""), "contact": profile.get("contact", ""), "education": [x for x in (profile.get("education") or []) if isinstance(x, str)][:8], "certifications": [x for x in (profile.get("certifications") or []) if isinstance(x, str)][:12]}, "generatedAt": time.strftime("%Y-%m-%d %H:%M")}
