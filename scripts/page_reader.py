"""Read ONE job page you give AutoHire a link to (v7.5.64) - like opening it in a browser, no login, no crawling.
Most job pages (LinkedIn, Naukri, company sites, Greenhouse/Lever...) embed a schema.org JobPosting block; we use that first and fall back to visible text.
If a portal blocks the request or shows a login wall, we say so instead of guessing, and the user can paste the description instead."""
import gzip, html as _html, json, re, urllib.request, urllib.error
from urllib.parse import urlparse

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

def _text(h: str) -> str:
    h = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav).*?</\1>", " ", h or "")
    h = re.sub(r"(?i)</(p|div|li|h\d|tr|section|br)>|<br\s*/?>", "\n", h)
    t = _html.unescape(re.sub(r"<[^>]+>", " ", h))
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", t)).strip()

def _jobposting(doc: str):
    for m in re.finditer(r'(?is)<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', doc):
        try: data = json.loads(m.group(1).strip())
        except Exception: continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            d = stack.pop()
            if isinstance(d, dict):
                if "@graph" in d: stack.extend(d["@graph"] if isinstance(d["@graph"], list) else [d["@graph"]])
                t = d.get("@type"); t = t if isinstance(t, list) else [t]
                if "JobPosting" in t: return d
            elif isinstance(d, list): stack.extend(d)
    return None

def _loc(jp: dict) -> str:
    loc = jp.get("jobLocation"); loc = loc[0] if isinstance(loc, list) and loc else loc
    a = (loc or {}).get("address", {}) if isinstance(loc, dict) else {}
    if isinstance(a, dict):
        parts = [a.get("addressLocality"), a.get("addressRegion"), a.get("addressCountry") if isinstance(a.get("addressCountry"), str) else (a.get("addressCountry") or {}).get("name")]
        s = ", ".join(str(x) for x in parts if x)
    else: s = str(a)
    if str(jp.get("jobLocationType", "")).upper() == "TELECOMMUTE": s = (s + " | Remote").strip(" |")
    return s

def _salary(jp: dict) -> str:
    bs = jp.get("baseSalary")
    if not isinstance(bs, dict): return ""
    v = bs.get("value") if isinstance(bs.get("value"), dict) else {}
    lo, hi, cur = v.get("minValue"), v.get("maxValue"), str(bs.get("currency") or "")
    try:
        from job_facts import salary_from_item
        return salary_from_item({"salary_min": float(lo or 0) or None, "salary_max": float(hi or 0) or None, "currency": cur}) if (lo or hi) else ""
    except Exception: return ""

def read_job_page(url: str, timeout: int = 25) -> dict:
    out = {"ok": False, "url": url, "title": "", "company": "", "location": "", "description": "", "salary": "", "postedAt": "", "reason": ""}
    if not re.match(r"^https?://", url or "", re.I): out["reason"] = "That does not look like a web link."; return out
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-IN,en;q=0.9", "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read(4_000_000)
            if (r.headers.get("Content-Encoding") or "").lower() == "gzip": raw = gzip.decompress(raw)
            final = r.geturl()
        doc = raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        out["reason"] = ("This portal blocked an automatic read of that page (HTTP %d)." % e.code) + " Paste the job description text instead."; return out
    except Exception as e:
        out["reason"] = f"Could not open the page ({type(e).__name__}). Check the link, or paste the job description text instead."; return out
    jp = _jobposting(doc)
    if jp:
        org = jp.get("hiringOrganization"); org = org.get("name") if isinstance(org, dict) else org
        desc = _text(str(jp.get("description", "")))
        out.update(title=_html.unescape(str(jp.get("title", ""))).strip(), company=str(org or "").strip(), location=_loc(jp), description=desc, salary=_salary(jp), postedAt=str(jp.get("datePosted", ""))[:10])
    if len(out["description"]) < 300:                                   # no structured data: fall back to the visible page text
        m = re.search(r'(?is)<meta[^>]+property=["\']og:title["\'][^>]+content=["\'](.*?)["\']', doc); t = (m.group(1) if m else (re.search(r"(?is)<title>(.*?)</title>", doc) or [None, ""])[1])
        body = _text(doc)
        out["title"] = out["title"] or _html.unescape(str(t)).strip()[:160]; out["description"] = body[:18000] if len(body) > len(out["description"]) else out["description"]
    low = out["description"].lower()
    if len(out["description"]) < 400 or (len(out["description"]) < 1500 and re.search(r"sign in|log in|join now|authwall|captcha|verify you are human", low)):
        out["reason"] = "The page did not show the job description without logging in. Paste the job description text instead, or use 'Capture this page' from your signed-in portal window."
        return out
    out["ok"] = True; out["finalUrl"] = final; out["host"] = urlparse(final).netloc
    return out
