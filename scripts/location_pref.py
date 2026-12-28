"""Location priorities (v7.5.59): remote-from-India and hybrid first, then your preferred cities, then NCR neighbours,
other Indian cities (relocation), and roles abroad only when remote and the recruiter confirms you can work from India.

classify() turns a posting's location/title/start-of-description into a tier + a plain-English label that the page shows
and the ranking uses. It never rejects an Indian job; abroad on-site roles are dropped by default (foreignPolicy)."""
import json, os, re
from pathlib import Path
from ranking import _INDIA, _FOREIGN, _US_STATE, _REMOTE_REGION

ROOT = Path(__file__).resolve().parent.parent
_ALIASES = {"delhi": r"(?:new\s+delhi|delhi)", "noida": r"noida", "hyderabad": r"(?:hyderabad|hitech\s+city|hi-tech\s+city|gachibowli|madhapur)",
            "visakhapatnam": r"(?:visakhapatnam|vishakhapatnam|visakapatnam|vizag)", "nagpur": r"nagpur", "ahmedabad": r"(?:ahmedabad|ahemedabad|ahmadabad)",
            "gurugram": r"(?:gurugram|gurgaon)", "gurgaon": r"(?:gurugram|gurgaon)", "delhi ncr": r"(?:delhi\s*[- ]?ncr|ncr)", "ncr": r"\bncr"}
_REMOTE = re.compile(r"\b(remote|work\s+from\s+home|wfh|work\s+from\s+anywhere|anywhere|telecommut\w*|virtual|distributed)\b", re.I)
_HYBRID = re.compile(r"\bhybrid\b", re.I)
TIER_BONUS = {1: 6.0, 2: 3.0, 3: -2.0, 4: -4.0, 5: -6.0}
SORT_BONUS = {1: 8, 2: 4, 3: -3, 4: -5, 5: -8}

def load_prefs() -> dict:
    try: cfg = json.loads((ROOT / "config" / "candidate_defaults.json").read_text(encoding="utf-8")).get("locationPreferences", {})
    except Exception: cfg = {}
    env = os.environ.get("AUTOHIRE_LOCATION_PRIORITY", "").strip()
    if env: cfg = dict(cfg, preferredCities=[x.strip() for x in env.split(",") if x.strip()])
    if os.environ.get("AUTOHIRE_FOREIGN_POLICY"): cfg = dict(cfg, foreignPolicy=os.environ["AUTOHIRE_FOREIGN_POLICY"].strip())
    return cfg

def _rx(name: str) -> re.Pattern:
    pat = _ALIASES.get(name.lower().strip(), re.escape(name.strip().lower()).replace(r"\ ", r"\s+"))
    return re.compile(r"\b" + pat + r"\b" if not pat.startswith(r"\b") else pat, re.I)

def classify(location: str = "", title: str = "", snippet: str = "", prefs: dict | None = None) -> dict:
    prefs = prefs if prefs is not None else load_prefs()
    loc = (location or "").strip()
    head = " ".join([loc, title or "", (snippet or "")[:140]])
    remote = bool(_REMOTE.search(loc) or _REMOTE.search(title or "") or _REMOTE.search((snippet or "")[:140]))
    hybrid = bool(_HYBRID.search(head))
    india = bool(_INDIA.search(loc)); foreign = bool(_FOREIGN.search(loc) or _US_STATE.search(loc) or _REMOTE_REGION.search(loc)) and not india
    city = next((c for c in prefs.get("preferredCities", []) if _rx(c).search(loc + " " + (title or ""))), "")
    near = next((c for c in prefs.get("nearbyCities", []) if _rx(c).search(loc + " " + (title or ""))), "")
    out = {"tier": 2, "fit": "Location not stated", "foreign": foreign, "remote": remote}
    if remote and not foreign:
        out.update(tier=1, fit="Remote — can be managed from India" if india or not loc or loc.lower() in ("remote", "anywhere") else "Remote")
    elif remote and foreign:
        out.update(tier=4, fit="Abroad · remote — confirm with recruiter you can work from India")
    elif hybrid and city:
        out.update(tier=1, fit=f"Hybrid · {city.title()}")
    elif hybrid and near:
        out.update(tier=2, fit="Hybrid · near Delhi NCR")
    elif hybrid and india:
        out.update(tier=3, fit="Hybrid · other Indian city (relocation)")
    elif city:
        out.update(tier=1, fit=f"Preferred city · {city.title()}")
    elif near:
        out.update(tier=2, fit="Near Delhi NCR")
    elif india:
        out.update(tier=3, fit="Other Indian city (relocation)")
    elif foreign:
        out.update(tier=5, fit="Abroad · on-site")
    return out

def keep_by_policy(cls: dict, prefs: dict | None = None) -> bool:
    prefs = prefs if prefs is not None else load_prefs()
    pol = (prefs.get("foreignPolicy") or "remote_only").lower()
    if cls["tier"] == 5: return pol == "include"
    if cls["tier"] == 4: return pol in ("remote_only", "include")
    return True

def shortlist(jobs: list, limit: int, prefs: dict | None = None) -> list:
    """Top `limit` jobs by rank, but jobs abroad (tier 4/5) may fill at most `foreignShareOfShortlist` of the slots,
    so a flood of foreign remote listings cannot crowd out Indian ones. Unused foreign slots go back to Indian jobs."""
    prefs = prefs if prefs is not None else load_prefs()
    cap = int(limit * float(prefs.get("foreignShareOfShortlist", 0.25)))
    portal_share = float(os.environ.get("AUTOHIRE_PORTAL_SHARE", "0.35"))
    PORTAL = {"Naukri", "LinkedIn", "Indeed", "Foundit", "Shine", "TimesJobs", "IIMJobs", "Hirist", "Instahyre", "Cutshort", "Glassdoor", "Apna", "Wellfound"}
    reserve = int(limit * portal_share)
    # Employer boards ship long descriptions and out-rank the short snippets of Naukri/LinkedIn/etc. Keep a guaranteed share of slots for the
    # Indian portals' jobs (best-ranked first) so they are actually evaluated instead of being crowded out.
    forced = [j for j in jobs if (j.get("portal") in PORTAL or any(d in str(j.get("host", "")) for d in ("naukri", "linkedin", "foundit", "shine.com", "timesjobs", "indeed", "iimjobs", "instahyre", "hirist"))) and j.get("locationTier", 2) < 4][:reserve]
    forced_ids = {id(j) for j in forced}
    jobs = forced + [j for j in jobs if id(j) not in forced_ids]
    out, foreign_n, rest = [], 0, []
    for j in jobs:
        if len(out) >= limit: break
        if j.get("locationTier", 2) >= 4:
            if foreign_n < cap: out.append(j); foreign_n += 1
            else: rest.append(j)
        else: out.append(j)
    for j in rest:
        if len(out) >= limit: break
        out.append(j)
    return out

def profile_text(prefs: dict | None = None) -> str:
    prefs = prefs if prefs is not None else load_prefs()
    if not prefs: return ""
    cities = ", ".join(prefs.get("preferredCities", [])); near = ", ".join(prefs.get("nearbyCities", [])[:6])
    return (f"LOCATION PRIORITIES: candidate lives in {prefs.get('homeBase', 'India')}. In order: (1) remote work performed from India, (2) hybrid, "
            f"(3) on-site in {cities}; NCR neighbours ({near}) are acceptable. Other Indian cities mean relocation: note it as a gap, do NOT disqualify. "
            "Roles based abroad are acceptable ONLY if the employer lets the candidate work remotely from India: if the posting does not say so, mark "
            "eligibility unclear (confirm with the recruiter before applying) - neither reject it nor assume it is allowed.")
