"""Import jobs from the job-alert e-mails / links YOU receive from Naukri, LinkedIn, Foundit, Shine, TimesJobs,
Indeed, IIMJobs, Hirist and others (v7.5.58).

No portal is scraped and no portal login is used: the portals send these e-mails to you; AutoHire only reads
the links in them. Three ways in:
  1. paste the e-mail text / a list of job links      -> parse_alert_text()
  2. upload a saved .eml / .html / .txt                -> parse_eml() / parse_alert_text()
  3. (optional) read your own mailbox over IMAP        -> import_from_imap()   (needs IMAP_HOST/IMAP_USER/IMAP_APP_PASSWORD)
Parsed jobs are stored in data/imported_jobs.json and merged into the next search, so they get the same
description fetch and AI evaluation as every other job."""
import re, json, time, email, imaplib, html as _html
from email import policy
from pathlib import Path
from urllib.parse import urlparse, urljoin

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "imported_jobs.json"

_PORTAL_DOMAINS = {"naukri.com": "Naukri", "linkedin.com": "LinkedIn", "foundit.in": "Foundit", "monsterindia.com": "Foundit",
                   "shine.com": "Shine", "timesjobs.com": "TimesJobs", "indeed.com": "Indeed", "indeed.co.in": "Indeed",
                   "iimjobs.com": "IIMJobs", "hirist.tech": "Hirist", "hirist.com": "Hirist", "instahyre.com": "Instahyre",
                   "cutshort.io": "Cutshort", "apna.co": "Apna", "glassdoor.co.in": "Glassdoor", "glassdoor.com": "Glassdoor",
                   "internshala.com": "Internshala", "wellfound.com": "Wellfound"}
_JOB_URL = re.compile(r"(naukri\.com/(job-listings|jobs?-|mailers)|linkedin\.com/(comm/)?jobs/view|foundit\.in/(job|seeker|search)|monsterindia\.com/.*job|"
                      r"shine\.com/(jobs|job-search)|timesjobs\.com/(job-detail|candidate)|indeed\.(com|co\.in)/(viewjob|rc/clk|pagead|m/viewjob)|"
                      r"iimjobs\.com/j/|hirist\.(tech|com)/j/|instahyre\.com/job|cutshort\.io/job|apna\.co/job|glassdoor\.[a-z.]+/job-listing)", re.I)
_URL = re.compile(r"https?://[^\s<>\"')\]]+", re.I)
_SKIP_TEXT = re.compile(r"^(apply( now)?|view( job| all)?|see (more|all)|unsubscribe|manage|settings|click here|read more|more jobs|"
                        r"login|log in|sign in|download|privacy|help|update|jobs?)$", re.I)

def portal_of(url: str) -> str:
    host = (urlparse(url).netloc or "").lower()
    for d, n in _PORTAL_DOMAINS.items():
        if host == d or host.endswith("." + d): return n
    return ""

def _clean_url(u: str) -> str:
    u = _html.unescape(u).rstrip(".,;")
    return u

def _anchors(html_text: str) -> list:
    out = []
    for m in re.finditer(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", html_text or "", re.I | re.S):
        txt = re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
        out.append((_clean_url(m.group(1)), txt, m.end()))
    return out

def _html_to_lines(html_text: str) -> str:
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", html_text or "")
    t = re.sub(r"(?i)</(p|div|tr|li|h\d|table|td)>|<br\s*/?>", "\n", t)
    return _html.unescape(re.sub(r"<[^>]+>", " ", t))

def _after_lines(text: str, pos: int, n: int = 3) -> list:
    seg = text[pos:pos + 600].split("\n")
    return [re.sub(r"\s+", " ", x).strip() for x in seg if x.strip()][:n]

def parse_alert_text(text: str = "", html_text: str = "", default_portal: str = "") -> list:
    """Extract job postings (url, title, company, location, portal) from pasted/saved alert content."""
    rows, seen = [], set()
    def add(url, title, company="", location="", extra=""):
        url = _clean_url(url)
        if not _JOB_URL.search(url): return
        key = urlparse(url).netloc + urlparse(url).path + ("?" + urlparse(url).query if "indeed" in url and "jk=" in url else "")
        if key in seen: return
        title = re.sub(r"\s+", " ", title or "").strip(" -–|:")
        if not title or _SKIP_TEXT.match(title) or len(title) > 160 or len(title) < 4: return
        seen.add(key)
        portal = portal_of(url) or default_portal
        rows.append({"url": url, "title": title, "company": company[:120], "location": location[:120], "portal": portal,
                     "source": "email_alert", "host": urlparse(url).netloc, "snippet": " | ".join(x for x in (location, extra) if x)[:600],
                     "importedAt": time.strftime("%Y-%m-%d %H:%M")})
    if html_text:
        plain = _html_to_lines(html_text)
        for url, txt, end in _anchors(html_text):
            if txt and not _SKIP_TEXT.match(txt):
                # company/location tend to follow the title link in alert layouts
                idx = plain.find(txt)
                tail = _after_lines(plain, idx + len(txt)) if idx >= 0 else []
                company = tail[0] if tail else ""; location = tail[1] if len(tail) > 1 else ""
                if re.search(r"\b(yrs?|years|lpa|lacs?|₹|salary|apply)\b", company, re.I): company, location = "", ""
                add(url, txt, company, location, " ".join(tail[2:3]))
    lines = [l.strip() for l in (text or "").splitlines()]
    for i, line in enumerate(lines):
        for u in _URL.findall(line):
            title = re.sub(_URL, "", line).strip(" -–|:") or next((lines[j] for j in range(i - 1, max(-1, i - 4), -1) if lines[j] and not _URL.search(lines[j])), "")
            ctx = [x for x in lines[i + 1:i + 4] if x and not _URL.search(x)]
            add(u, title, ctx[0] if ctx else "", ctx[1] if len(ctx) > 1 else "")
    return rows

def parse_eml(raw: bytes) -> list:
    msg = email.message_from_bytes(raw, policy=policy.default)
    portal = portal_of("https://" + (re.sub(r".*@", "", str(msg.get("From", ""))).strip("> ") or ""))
    body_html = body_text = ""
    for part in msg.walk():
        ct = part.get_content_type()
        try:
            if ct == "text/html": body_html += part.get_content()
            elif ct == "text/plain": body_text += part.get_content()
        except Exception: continue
    return parse_alert_text(body_text, body_html, default_portal=portal)

# ── storage ─────────────────────────────────────────────────────────────────
def load_imported() -> list:
    try: return json.loads(STORE.read_text(encoding="utf-8"))
    except Exception: return []

def save_imported(rows: list) -> dict:
    cur = load_imported(); have = {r["url"]: r for r in cur}
    for r in rows:                                   # a later capture of the same job may add the full description
        old = have.get(r["url"])
        if old is not None and r.get("prefetchedJD") and not old.get("prefetchedJD"): old["prefetchedJD"] = r["prefetchedJD"]
    new = [r for r in rows if r["url"] not in have]
    cutoff = time.time() - 45 * 86400
    cur = [r for r in cur if time.mktime(time.strptime(r.get("importedAt", "2000-01-01 00:00"), "%Y-%m-%d %H:%M")) > cutoff] + new
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(cur, indent=1), encoding="utf-8")
    by = {}
    for r in new: by[r["portal"] or "other"] = by.get(r["portal"] or "other", 0) + 1
    return {"added": len(new), "alreadyKnown": len(rows) - len(new), "total": len(cur), "byPortal": by}

def clear_imported() -> int:
    n = len(load_imported())
    try: STORE.unlink()
    except Exception: pass
    return n

# ── optional mailbox read (IMAP) ────────────────────────────────────────────
def import_from_imap(host: str, user: str, password: str, folder: str = "INBOX", days: int = 7, limit: int = 40) -> list:
    """Read portal alert e-mails from YOUR mailbox (use an app password, never your main password)."""
    if not (host and user and password): raise ValueError("IMAP_HOST, IMAP_USER and IMAP_APP_PASSWORD must be set in .env")
    M = imaplib.IMAP4_SSL(host, timeout=30)
    try:
        M.login(user, password); M.select(folder, readonly=True)
        since = time.strftime("%d-%b-%Y", time.gmtime(time.time() - days * 86400))
        ids = set()
        for dom in ("naukri.com", "linkedin.com", "foundit.in", "monsterindia.com", "shine.com", "timesjobs.com", "indeed.com", "iimjobs.com", "hirist.tech", "instahyre.com", "cutshort.io", "glassdoor"):
            typ, data = M.search(None, f'(SINCE {since} FROM "{dom}")')
            if typ == "OK" and data and data[0]: ids.update(data[0].split())
        rows = []
        for mid in sorted(ids, reverse=True)[:limit]:
            typ, d = M.fetch(mid, "(RFC822)")
            if typ == "OK" and d and d[0]: rows.extend(parse_eml(d[0][1]))
        return rows
    finally:
        try: M.logout()
        except Exception: pass


# ── pages captured from the user's own logged-in portal browser (v7.5.60) ───
_AGO = re.compile(r"\b(\d+\s*(?:minute|hour|day|week|month)s?\s+ago|just now|today|yesterday|\d+\+?\s*days? ago|posted\s+\w+)\b", re.I)
_NOISE = re.compile(r"^(apply( now)?|easy apply|promoted|save|saved|be an early applicant|actively hiring|new|featured|hot|urgent|sponsored|"
                    r"\d+\s*applicants?|\d+\s*connections?|\d+ (school|alumni).*|viewed|share|hide|report)$", re.I)
_EXP_SAL = re.compile(r"(\d+\s*[-–]\s*\d+\s*(?:yrs?|years)|lacs?|lpa|₹|\bctc\b|\bsalary\b|not disclosed)", re.I)

def _card_fields(card: str, title: str) -> dict:
    lines = [re.sub(r"\s+", " ", l).strip() for l in (card or "").split("\n") if l.strip()]
    lines = [l for l in lines if l.lower() != title.lower() and title.lower() not in l.lower() and not _NOISE.match(l)]
    company = location = posted = extra = ""
    for l in lines:
        if _AGO.search(l) and not posted: posted = _AGO.search(l).group(0); continue
        if _EXP_SAL.search(l): extra += (" | " if extra else "") + l[:80]; continue
        if not company and len(l) <= 80: company = l; continue
        if company and not location and (len(l) <= 90): location = l
    return {"company": company, "location": location, "posted": posted, "extra": extra}

def parse_capture(payload: dict, portal_id: str = "", limit: int = 80) -> list:
    """Turn the JSON read from the page the user had open into job rows (same shape as alert imports)."""
    rows, seen = [], set()
    pname = {"naukri": "Naukri", "linkedin": "LinkedIn", "indeed": "Indeed", "foundit": "Foundit", "shine": "Shine", "timesjobs": "TimesJobs",
             "iimjobs": "IIMJobs", "instahyre": "Instahyre", "cutshort": "Cutshort", "hirist": "Hirist", "glassdoor": "Glassdoor"}.get(portal_id, "")
    det = payload.get("detail") or {}
    for it in payload.get("items", [])[:150]:
        url = _clean_url(it.get("href", "")); title = re.sub(r"\s+", " ", it.get("title", "")).strip()
        if not _JOB_URL.search(url) or not title or _SKIP_TEXT.match(title): continue
        key = urlparse(url).netloc + urlparse(url).path + (("?" + urlparse(url).query) if "indeed" in url else "")
        if key in seen: continue
        seen.add(key)
        f = _card_fields(it.get("card", ""), title)
        row = {"url": url, "title": title[:160], "company": f["company"], "location": f["location"], "portal": portal_of(url) or pname,
               "source": "portal_capture", "host": urlparse(url).netloc, "snippet": " | ".join(x for x in (f["location"], f["extra"], f["posted"]) if x)[:600],
               "postedAt": f["posted"], "importedAt": time.strftime("%Y-%m-%d %H:%M")}
        rows.append(row)
        if len(rows) >= limit: break
    # a single open job page: attach the full description the user's session is showing
    if det.get("text") and len(det["text"]) > 400 and _JOB_URL.search(det.get("url", "")):
        durl = _clean_url(det["url"]); title = (det.get("title") or "").strip()[:160] or "Job"
        lines = [l.strip() for l in det["text"].split("\n") if l.strip()]
        f = _card_fields("\n".join(lines[:12]), title)
        row = next((r for r in rows if urlparse(r["url"]).path == urlparse(durl).path), None)
        if row is None:
            row = {"url": durl, "title": title, "company": f["company"], "location": f["location"], "portal": portal_of(durl) or pname,
                   "source": "portal_capture", "host": urlparse(durl).netloc, "snippet": f["location"], "importedAt": time.strftime("%Y-%m-%d %H:%M")}
            rows.insert(0, row)
        row["prefetchedJD"] = det["text"][:18000]
    return rows
