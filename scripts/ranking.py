"""Discovery ranking helpers (v7.5.56) - pure Python, no network, no extra dependencies.

Why: the old pre-LLM ranking scored only the job TITLE against a hard-coded ops/BPO word list,
so strong jobs with unusual titles were pushed below the evaluation shortlist and never scored.
Here we add (1) a landing-page filter, (2) cross-source de-duplication and (3) a BM25 relevance
score of each posting's title + description snippet against terms derived from the candidate's
own profile. BM25 is a lexical stand-in for embeddings: if you later add an embedding model,
replace `bm25_scores()` with cosine similarity and keep the rest unchanged."""
import math, re
from collections import Counter

_STOP = set("""a an and are as at be but by for from has have in into is it its of on or our that the their this to
we will with you your they them who what when where which how not can may all any more most other some such than
then these those also about across after before over under per via within without work working role roles team
teams job jobs position company companies experience years year ability strong including include etc responsible
responsibilities requirements required preferred skills skill candidate candidates apply new join opportunity""".split())

_NON_POSTING = re.compile(
    r"^(jobs? at\b|careers?\b|join (the|our|us)\b|work (at|with) \b|open (roles|positions|jobs)\b|"
    r"all (jobs|openings|positions)\b|search (jobs|results)\b|explore (jobs|careers|roles)\b|"
    r"life at\b|about (us|the team)\b|\d+\s+jobs? (at|in)\b)|"
    r"(\bcareers?\s*(page|site|home)?\s*$)|(^[^|–—-]{0,40}\s[-–—|]\s*(careers?|jobs)\s*$)",
    re.I)

def is_non_posting_title(title: str) -> bool:
    """True for company career-hub / landing pages mis-detected as single postings
    (e.g. 'Jobs at New Era Technology', 'Robinhood Careers', 'Join the Charge - ChargePoint')."""
    t = (title or "").strip()
    return (not t) or bool(_NON_POSTING.search(t))

def _tokens(text: str) -> list:
    return [w for w in re.findall(r"[a-z][a-z0-9+#&]{2,}", (text or "").lower()) if w not in _STOP]

def profile_query_terms(profile: dict, extra_phrases=(), limit: int = 40) -> Counter:
    """Weighted term bag from the candidate profile (inferred role families, skills, domains, targets)."""
    bag = Counter()
    def walk(x, w=1):
        if isinstance(x, str):
            for tok in _tokens(x): bag[tok] += w
        elif isinstance(x, dict):
            for v in x.values(): walk(v, w)
        elif isinstance(x, (list, tuple)):
            for v in x: walk(v, w)
    walk(profile.get("inferences", {}))
    walk(profile.get("preferences", {}), 2)
    for ph in extra_phrases: walk(ph, 3)
    return Counter(dict(bag.most_common(limit)))

def bm25_scores(docs: list, query: Counter, k1: float = 1.4, b: float = 0.75, title_boost: int = 3) -> list:
    """docs: list of (title, body). Title tokens are repeated `title_boost` times (cheap field weighting).
    Returns a list of BM25 scores normalised to 0..1 (max = 1)."""
    toks = [(_tokens(t) * title_boost) + _tokens(bd) for t, bd in docs]
    N = len(toks)
    if N == 0 or not query:
        return [0.0] * N
    df = Counter()
    for d in toks:
        for w in set(d): df[w] += 1
    avgdl = (sum(len(d) for d in toks) / N) or 1.0
    out = []
    for d in toks:
        tf = Counter(d); dl = len(d) or 1; s = 0.0
        for term, qw in query.items():
            if term not in tf: continue
            idf = math.log(1 + (N - df[term] + 0.5) / (df[term] + 0.5))
            f = tf[term]
            s += qw * idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / avgdl))
        out.append(s)
    m = max(out) or 1.0
    return [x / m for x in out]

def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()

def dedupe_cross_source(jobs: list) -> tuple:
    """Collapse the SAME company+title that appears on DIFFERENT hosts (aggregator reposts such as
    jobgether). Same host + same title is kept (could be separate openings in different cities)."""
    best = {}; dropped = 0; out = []
    for j in jobs:
        key = (_norm(j.get("company")), _norm(j.get("title")))
        if not key[0] or not key[1]:
            out.append(j); continue
        prev = best.get(key)
        if prev is None:
            best[key] = [j]; out.append(j); continue
        if any(p.get("host") == j.get("host") for p in prev):
            prev.append(j); out.append(j); continue
        # cross-host duplicate: keep the higher-quality / better-ranked one
        cur = prev[0]
        score = lambda r: (bool(r.get("prefetchedJD")), r.get("sourceQuality") == "full", r.get("_discoveryRank", 0))
        keep, lose = (j, cur) if score(j) > score(cur) else (cur, j)
        # remember where else this vacancy lives (e.g. the Naukri link when a Google Jobs row with the full text wins)
        opts = list(keep.get("applyOptions") or [])
        for x in (lose.get("applyOptions") or [{"portal": lose.get("portal") or lose.get("host", ""), "url": lose.get("url", "")}]):
            if x.get("url") and x["url"] not in {o.get("url") for o in opts}: opts.append(x)
        if opts: keep["applyOptions"] = opts
        if keep is j:
            out[out.index(cur)] = j; prev[0] = j
        dropped += 1
    return out, dropped


# ── location pre-filter (v7.5.58) ───────────────────────────────────────────
_INDIA = re.compile(r"\b(india|delhi|ncr|gurgaon|gurugram|noida|ghaziabad|faridabad|greater noida|mumbai|navi mumbai|thane|pune|bengaluru|bangalore|"
                    r"hyderabad|secunderabad|chennai|kolkata|ahmedabad|jaipur|lucknow|chandigarh|mohali|kochi|cochin|coimbatore|indore|nagpur|bhopal|"
                    r"vadodara|surat|visakhapatnam|vizag|thiruvananthapuram|mysuru|mysore|bhubaneswar|patna|ranchi|dehradun|haryana|uttar pradesh|"
                    r"maharashtra|karnataka|telangana|tamil nadu|west bengal|gujarat|rajasthan|kerala|punjab|madhya pradesh|odisha|andhra pradesh)\b", re.I)
_FOREIGN = re.compile(r"\b(united states|usa|u\.s\.a?\.?|us only|united kingdom|u\.k\.|uk|england|scotland|wales|canada|australia|new zealand|germany|france|spain|"
                      r"netherlands|ireland|belgium|italy|portugal|switzerland|austria|poland|romania|ukraine|sweden|norway|denmark|finland|israel|turkey|"
                      r"singapore|malaysia|indonesia|philippines|manila|cebu|thailand|vietnam|japan|china|hong kong|korea|taiwan|uae|dubai|abu dhabi|"
                      r"saudi|riyadh|qatar|doha|kuwait|bahrain|oman|egypt|nigeria|kenya|south africa|brazil|mexico|argentina|colombia|chile|peru|"
                      r"london|manchester|new york|san francisco|seattle|austin|boston|chicago|los angeles|denver|atlanta|dallas|houston|miami|toronto|"
                      r"vancouver|sydney|melbourne|berlin|munich|paris|amsterdam|dublin|madrid|barcelona|lisbon|warsaw|bucharest|tel aviv)\b", re.I)
_US_STATE = re.compile(r",\s*(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b")
_REMOTE_REGION = re.compile(r"\b(remote|anywhere|hybrid)\s*[-–—(,/:]\s*(us|usa|u\.s\.|uk|eu|emea|europe|canada|latam|apac|anz|australia|north america)\b", re.I)
_REMOTE_OPEN = re.compile(r"\b(anywhere|worldwide|global|work from anywhere|remote)\b", re.I)

def outside_home_country(location: str, home: str = "India") -> bool:
    """True only when the posting's location clearly sits outside `home` (currently India). Unknown/empty -> False
    so nothing is dropped on doubt; the evaluator still makes the final eligibility call for everything kept."""
    loc = (location or "").strip()
    if not loc or home.lower() != "india":
        return False
    if _INDIA.search(loc):
        return False
    foreign = bool(_FOREIGN.search(loc) or _US_STATE.search(loc) or _REMOTE_REGION.search(loc))
    if _REMOTE_OPEN.search(loc) and not foreign:
        return False                      # remote / anywhere: let the evaluator decide
    return foreign

def location_prefilter(jobs: list, profile: dict, home: str = "India") -> tuple:
    """Drop postings located clearly outside the candidate's country BEFORE spending LLM calls on them
    (e.g. 'Sydney', 'Austin, TX'). Skipped when the candidate is open to relocation. Returns (kept, dropped)."""
    prefs = (profile or {}).get("preferences", {}) or {}
    blob = " ".join(str(v) for v in prefs.values()).lower()
    if re.search(r"relocat|abroad|overseas|international", blob) or str(prefs.get("openToRelocation", "")).lower() in ("true", "yes", "1"):
        return jobs, []
    kept, dropped = [], []
    for j in jobs:
        (dropped if outside_home_country(j.get("location", ""), home) else kept).append(j)
    return kept, dropped
