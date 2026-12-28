"""Fit gates (v7.5.65): seniority level, field of work, and requirement-line coverage - the checks a recruiter does before keyword scoring.

* seniority: a job whose title is clearly below the candidate's level (Manager vs Director) is not a match, however many keywords it shares.
* field of work: "HR Operations", "Clinical Operations", "Security Operations Engineer" share the word 'operations' with the candidate but belong to other professions.
* requirement lines: the bullet lines of a JD ("8+ years leading contact-centre operations") are checked against the resume, not just single keywords."""
import functools, re

# ── seniority ───────────────────────────────────────────────────────────────
def title_level(title: str) -> float:
    t = " " + re.sub(r"[^a-z0-9&/ ]+", " ", str(title or "").lower()) + " "
    if re.search(r"\b(chief|ceo|coo|cxo|cfo|cto|cmo|cio|president|managing director|md)\b", t) and not re.search(r"vice president|vp\b", t): return 5
    if re.search(r"\b(vice president|vp|svp|evp|director|head|general manager|gm|business head|country manager|practice head|group head)\b", t):
        return 3.5 if re.search(r"\b(associate director|assistant director|deputy|avp|assistant vice)\b", t) else 4
    if re.search(r"\b(avp|associate vice president|associate director|assistant director|deputy general manager|dgm|deputy director)\b", t): return 3.5
    if re.search(r"\b(senior manager|sr manager|sr\.? manager|principal|associate manager)\b", t): return 3
    if re.search(r"\b(manager|lead|team lead|supervisor|key account|kam)\b", t): return 2
    if re.search(r"\b(executive|specialist|analyst|engineer|officer|associate|coordinator|representative|agent|assistant|trainee|intern|consultant|developer|administrator)\b", t): return 1
    return 0

_DESIG = re.compile(r"\b((?:Senior |Associate |Assistant |Regional |Group )?(?:Vice President|VP|AVP|SVP|EVP|President|Director|Head|General Manager|Deputy General Manager|Senior Manager|Manager|Business Head|Practice Head|Country Manager|Chief [A-Z][a-z]+ Officer)\b[^\n|]{0,60})")

@functools.lru_cache(maxsize=16)
def candidate_level(resume_text: str) -> float:
    """Highest level the candidate has held (from titles in the resume)."""
    lv = [title_level(m.group(1)) for m in _DESIG.finditer(resume_text or "")]
    return max(lv + [0])

def seniority_threshold(cand_level: float, mode: str = "match") -> float:
    if mode == "any" or not cand_level: return 0
    if mode == "lower1": return max(0, cand_level - 1)
    return max(0, cand_level - 0.5)            # "match": Director / Head / VP and AVP-level titles when the candidate is Director-level

# ── field of work ───────────────────────────────────────────────────────────
_HEADS = r"(?:operations|ops|success|support|service|services|delivery|transformation|excellence|experience|management|strategy|governance|quality|programs?|projects?|solutions)"
_QUAL = re.compile(r"\b([a-z][a-z&/]+(?:\s[a-z][a-z&/]+)?)\s+" + _HEADS + r"\b")
_NEUTRAL = {"global", "regional", "india", "group", "central", "enterprise", "business", "corporate", "senior", "associate", "head", "vp", "director", "of", "the", "and", "&", "for", "chief", "country",
            "senior", "executive", "deputy", "general", "vice", "president", "assistant", "region", "apac", "emea", "us", "uk", "national", "operations", "digital", "strategic", "end", "to", "service", "services"}
_FOREIGN_NOUN = re.compile(r"\b(engineer|developer|architect|scientist|nurse|physician|pharmacist|accountant|lawyer|counsel|designer|technician|mechanic|electrician|researcher|surgeon|therapist|teacher|professor|pilot|chef|driver)\b", re.I)
FOREIGN_QUALIFIERS = {"hr", "human resources", "people", "talent", "clinical", "clinic", "medical", "pharma", "pharmaceutical", "hospital", "patient", "security", "cyber", "cybersecurity", "soc", "network", "cloud", "it", "software", "devops",
                      "data", "ml", "ai", "manufacturing", "plant", "production", "warehouse", "facilities", "field", "construction", "civil", "mechanical", "electrical", "legal", "compliance", "regulatory", "tax", "audit", "treasury",
                      "finance", "financial", "accounting", "procurement", "sourcing", "supply chain", "logistics", "fleet", "retail store", "store", "branch", "restaurant", "hotel", "airline", "aviation", "marketing", "brand", "creative", "content", "r&d", "quality control"}
_DOMAIN_TERMS = {"hr": r"\b(hr|human resources|payroll|employee relations|talent acquisition|hrbp|compensation and benefits)\b", "clinical": r"\b(clinical|patient|trial|pharma|gcp|hospital|physician)\b",
                 "security": r"\b(cyber|infosec|siem|soc analyst|penetration|vulnerabilit|firewall|incident response|threat)\b", "software": r"\b(kubernetes|devops|microservices|python|java|react|api|sdk|backend|frontend|aws|azure)\b",
                 "finance": r"\b(general ledger|accounts payable|treasury|ifrs|gaap|statutory audit|tax compliance)\b", "supply": r"\b(procurement|warehouse|inventory|freight|fleet|plant|manufacturing line)\b"}

@functools.lru_cache(maxsize=16)
def function_profile(resume_text: str) -> frozenset:
    """Qualifiers the candidate has actually worked under ('customer', 'bpo', 'sales' ... 'operations/success/delivery')."""
    low = (resume_text or "").lower(); out = set()
    for m in _QUAL.finditer(low):
        for w in re.split(r"\s+", m.group(1)): out.add(w)
        out.add(m.group(1))
    return frozenset(out)

def title_conflict(title: str, resume_text: str) -> str:
    """Name of the other profession the title belongs to ('' if compatible)."""
    low = " " + re.sub(r"[^a-z0-9&/ ]+", " ", str(title or "").lower()) + " "
    allowed = function_profile(resume_text); rl = (resume_text or "").lower()
    for m in _QUAL.finditer(low.strip()):
        q = m.group(1).strip()
        words = [w for w in q.split() if w not in _NEUTRAL]
        for w in words:
            if (w in FOREIGN_QUALIFIERS or q in FOREIGN_QUALIFIERS) and w not in allowed and q not in allowed: return w
    n = _FOREIGN_NOUN.search(low)
    if n and not re.search(r"\b" + re.escape(n.group(1)) + r"\b", rl): return n.group(1)
    for q in FOREIGN_QUALIFIERS:
        if re.search(r"\b" + re.escape(q) + r"\b", low) and q not in allowed and not re.search(r"\b" + re.escape(q) + r"\b", rl) and q in ("clinical", "cyber", "security", "pharma", "hr", "legal", "tax", "software"): return q
    return ""

def text_conflict(text: str, resume_text: str) -> str:
    """A JD that is overwhelmingly about another profession the resume barely mentions."""
    t, rl = str(text or "").lower(), (resume_text or "").lower()
    for dom, pat in _DOMAIN_TERMS.items():
        if len(re.findall(pat, t)) >= 6 and len(re.findall(pat, rl)) < 4: return dom
    return ""

class Gate:
    """reject(title, text) -> '' (ok) or a short human reason. Counts why jobs were hidden."""
    def __init__(self, resume_text: str, seniority: str = "match", min_level: float | None = None):
        self.resume = resume_text or ""; self.cand = candidate_level(self.resume)
        self.min_level = min_level if min_level is not None else seniority_threshold(self.cand, seniority)
        self.counts = {"below your level": 0, "different field of work": 0}
    def reject(self, title: str, text: str = "") -> str:
        lv = title_level(title)
        if self.min_level and lv < self.min_level:
            self.counts["below your level"] += 1; return "below your level"
        if self.resume and (title_conflict(title, self.resume) or text_conflict(text, self.resume)):
            self.counts["different field of work"] += 1; return "different field of work"
        return ""

# ── requirement lines ───────────────────────────────────────────────────────
_SECTION = re.compile(r"(?im)^\s*(requirements?|qualifications?|what you.?ll (?:need|bring)|what we.?re looking for|must[- ]have|you have|skills(?: and experience)?|key (?:requirements|skills)|who you are|minimum qualifications|desired (?:skills|profile)|candidate profile)\s*:?\s*$")
_ENDSEC = re.compile(r"(?im)^\s*(benefits|what we offer|about us|about the company|perks|how to apply|responsibilities|equal opportunity|why join)\b")
_REQ_HINT = re.compile(r"\b(\d+\+?\s*(?:years|yrs)|experience (?:in|with|of)|proven|proficien|knowledge of|expertise|ability to|track record|managing|leading|degree|mba|certified|familiarity)\b", re.I)
_STOPW = set("the and for with that this from have has are was will you your our their into over under within across also such including include etc strong good excellent ability able work working team teams years year experience skills knowledge proven required requirements preferred plus must should can may more most other any all each per via using use used".split())

def requirement_lines(text: str, limit: int = 14) -> list:
    lines = [re.sub(r"^[\s•\-–*·\d.)]+", "", l).strip() for l in str(text or "").splitlines()]
    out, on = [], False
    for l in lines:
        if not l: continue
        if _SECTION.match(l): on = True; continue
        if _ENDSEC.match(l): on = False; continue
        if 22 <= len(l) <= 240 and (on or _REQ_HINT.search(l)) and len(l.split()) >= 4: out.append(l)
    seen, res = set(), []
    for l in out:
        k = re.sub(r"\W+", " ", l.lower())[:60]
        if k not in seen: seen.add(k); res.append(l)
    return res[:limit]

def _cw(s: str) -> set:
    return {w.rstrip("s") for w in re.findall(r"[a-z][a-z&]{3,}", str(s or "").lower()) if w not in _STOPW}

def requirement_coverage(lines: list, resume_text: str) -> tuple:
    """For each requirement line: covered if >=55% of its content words appear in the resume (and >=2 words match). Returns (covered, missing)."""
    rw = _cw(resume_text); sents = [s for s in re.split(r"(?<=[.!?])\s+|\n+", resume_text or "") if len(s) > 20]
    cov, miss = [], []
    for l in lines:
        w = _cw(l)
        if not w: continue
        hit = w & rw
        if len(hit) >= 2 and len(hit) / len(w) >= 0.55:
            best = max(sents, key=lambda s: len(_cw(s) & w), default="")
            cov.append((l, re.sub(r"\s+", " ", best).strip()[:140]))
        else: miss.append(l)
    return cov, miss
