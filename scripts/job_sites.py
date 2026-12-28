"""Job openings grouped by job site (v7.5.67). No scraping, no AI, no keys needed.

For each site: the openings AutoHire's last search found there, plus a link that opens that site's own
search (or a Google search of the site) in the user's browser."""
import re, time, urllib.parse

# (name, domain, search-URL template or None = Google search limited to the domain)
SITES = [
    ("Naukri", "naukri.com", "https://www.naukri.com/{rs}-jobs-in-{ls}"),
    ("LinkedIn", "linkedin.com/jobs", "https://www.linkedin.com/jobs/search/?keywords={r}&location={l}"),
    ("Foundit", "foundit.in", "https://www.foundit.in/srp/results?query={r}&locations={l}"),   # formerly Monster India
    ("Monster", "monster.com", "https://www.monster.com/jobs/search?q={r}&where={l}"),
    ("Indeed", "in.indeed.com", "https://in.indeed.com/jobs?q={r}&l={l}"),
    ("Shine", "shine.com", "https://www.shine.com/job-search/{rs}-jobs-in-{ls}"),
    ("Glassdoor", "glassdoor.co.in", None), ("TimesJobs", "timesjobs.com", None),
    ("IIMJobs", "iimjobs.com", None), ("Hirist", "hirist.tech", None),
    ("Instahyre", "instahyre.com", None), ("Cutshort", "cutshort.io", None),
    ("Wellfound", "wellfound.com", None), ("Apna", "apna.co", None),
    ("Internshala", "internshala.com", None), ("Freshersworld", "freshersworld.com", None),
    ("NaukriGulf", "naukrigulf.com", None), ("Bayt", "bayt.com", None),
]

def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def search_link(name: str, role: str, location: str) -> tuple:
    """(url, kind) where kind is 'site' or 'google'."""
    role = " ".join(role.split())[:90]; location = " ".join(location.split())[:60] or "India"
    _, domain, tpl = next(s for s in SITES if s[0] == name)
    if tpl and _slug(role) and _slug(location):
        q = urllib.parse.quote_plus
        return tpl.format(r=q(role), l=q(location), rs=_slug(role), ls=_slug(location)), "site"
    where = "" if name in ("NaukriGulf", "Bayt") and location.lower() == "india" else location
    query = " ".join(x for x in (f"site:{domain}", role, "jobs", where) if x)
    return "https://www.google.com/search?" + urllib.parse.urlencode({"q": query}), "google"

def _links(job: dict) -> dict:
    """{site: url} for every listed site this job can be applied on."""
    from candidate_profile import _portal_from_url
    names = {s[0] for s in SITES}; out = {}
    for o in [{"portal": job.get("portal"), "url": job.get("url")}] + list(job.get("applyOptions") or []):
        url = str(o.get("url") or "")
        if not url.startswith(("http://", "https://")): continue
        site = _portal_from_url(url) or o.get("portal")
        if site in names: out.setdefault(site, url)
    return out

def report(role: str = "", location: str = "", pool: list | None = None) -> dict:
    saved = 0.0
    if pool is None:
        from quick_search import load_pool
        pool, saved = load_pool()
    found = {s[0]: [] for s in SITES}; other = 0
    for job in pool:
        links = _links(job)
        if not links: other += 1
        for site, url in links.items():
            found[site].append({"title": job.get("title", ""), "company": job.get("company", ""),
                                "location": job.get("location", ""), "url": url})
    sites = []
    for name, _, _ in SITES:
        url, kind = search_link(name, role, location)
        sites.append({"name": name, "searchUrl": url, "searchKind": kind, "count": len(found[name]), "jobs": found[name][:200]})
    return {"sites": sites, "poolSize": len(pool), "otherSources": other,
            "savedAt": time.strftime("%d %b %Y %H:%M", time.localtime(saved)) if saved else ""}
