#!/usr/bin/env python3
"""
AutoHire v1 — Step 2: fetch full JD text for each candidate URL.

Safety:
  - Resolve hostname; reject private/loopback/reserved/link-local IPs.
  - Pin the resolved IP at connect time (SSRF DNS-rebinding defense).
  - HTTPS SNI + Host header use the original hostname so TLS still validates.
  - 15s timeout per request, follow up to 3 redirects (each re-validated).

Extraction:
  - For Greenhouse / Lever / Ashby we know the JD container; for everything
    else, strip tags and keep the longest visible text region.
  - Save raw HTML to data/html/ and extracted text to data/jd/.
"""
import json, socket, ssl, subprocess, re, time, html, urllib.parse
from pathlib import Path
from http.client import HTTPConnection, HTTPSConnection

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
HTML_DIR = DATA / "html"
JD_DIR = DATA / "jd"
HTML_DIR.mkdir(exist_ok=True)
JD_DIR.mkdir(exist_ok=True)

# ---- SSRF-safe connect -----------------------------------------------------
PRIVATE = re.compile(r"^127\.|^10\.|^192\.168\.|^169\.254\.|^0\.|^100\.6[4-9]\.|^100\.[7-9]\d\.|^100\.1[01]\d\.|^100\.12[0-7]\.|^172\.(1[6-9]|2\d|3[01])\.|^::1$|^fe80:|^fc00:", re.I)

def resolve_public_ip(hostname: str) -> str:
    """Return first public IPv4, or raise."""
    infos = socket.getaddrinfo(hostname, None, socket.AF_INET)
    for fam, _, _, _, sockaddr in infos:
        ip = sockaddr[0]
        if not PRIVATE.search(ip):
            return ip
    raise ValueError(f"no public IP for {hostname}")

class PinnedHTTPSConnection(HTTPSConnection):
    """HTTPS connection that connects to a fixed IP but uses original hostname
    for SNI/Host. Closes the DNS-rebinding TOCTOU gap."""
    def __init__(self, host, pinned_ip, port=443, timeout=15):
        super().__init__(host, port, timeout=timeout)
        self._pinned_ip = pinned_ip
    def connect(self):
        sock = socket.create_connection((self._pinned_ip, self.port), self.timeout)
        ctx = ssl.create_default_context()
        self.sock = ctx.wrap_socket(sock, server_hostname=self.host)

class PinnedHTTPConnection(HTTPConnection):
    def __init__(self, host, pinned_ip, port=80, timeout=15):
        super().__init__(host, port, timeout=timeout)
        self._pinned_ip = pinned_ip
    def connect(self):
        self.sock = socket.create_connection((self._pinned_ip, self.port), self.timeout)

def safe_fetch(url: str, max_redirects: int = 3) -> tuple[int, str, str]:
    """Return (status, final_url, body_text). Raises on SSRF / network error."""
    for _ in range(max_redirects + 1):
        p = urllib.parse.urlparse(url)
        if p.scheme not in ("http", "https"):
            raise ValueError(f"scheme rejected: {p.scheme}")
        host = p.hostname
        path = p.path or "/"
        if p.query:
            path += "?" + p.query
        ip = resolve_public_ip(host)
        port = p.port or (443 if p.scheme == "https" else 80)
        conn = (PinnedHTTPSConnection(host, ip, port, timeout=8)
                if p.scheme == "https"
                else PinnedHTTPConnection(host, ip, port, timeout=8))
        try:
            conn.request("GET", path, headers={
                "Host": host,
                "User-Agent": "Mozilla/5.0 (compatible; AutoHireBot/1.0)",
                "Accept": "text/html,application/json,*/*;q=0.8",
                "Accept-Language": "en-IN,en;q=0.9",
            })
            resp = conn.getresponse()
            body = resp.read(2_000_000).decode("utf-8", errors="replace")
            status = resp.status
            loc = resp.getheader("Location") or ""
        finally:
            conn.close()
        if status in (301, 302, 303, 307, 308) and loc:
            url = urllib.parse.urljoin(url, loc)
            continue
        return status, url, body
    raise ValueError("too many redirects")

# ---- JD extraction ---------------------------------------------------------
TAGS = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1\s*>", re.S | re.I)
TAGRE = re.compile(r"<[^>]+>")
WS = re.compile(r"[ \t]+")
BLANK = re.compile(r"\n\s*\n+")

def strip_html(html_text: str) -> str:
    t = TAGS.sub(" ", html_text)
    t = TAGRE.sub(" ", t)
    t = html.unescape(t)
    t = WS.sub(" ", t)
    t = re.sub(r"\s*\n\s*", "\n", t)
    t = BLANK.sub("\n", t)
    return t.strip()

def extract_jd(raw_html: str, url: str) -> str:
    """Pull the JD text out. JSON-LD first (LinkedIn, Workday), then ATS containers, then fallback."""
    # JSON-LD: many job pages embed the full JD in a <script type="application/ld+json">
    # with "@type":"JobPosting" and a "description" field. Works for LinkedIn.
    for m in re.finditer(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', raw_html, re.S | re.I):
        blob = m.group(1).strip()
        try:
            obj = json.loads(blob)
        except Exception:
            continue
        # could be a dict or list
        candidates = obj if isinstance(obj, list) else [obj]
        for o in candidates:
            if not isinstance(o, dict):
                continue
            if o.get("@type") == "JobPosting" or "description" in o:
                desc = o.get("description") or ""
                if desc and len(desc) > 200:
                    # description is often HTML-escaped; strip tags
                    return strip_html(html.unescape(desc))[:8000]
    # Greenhouse job-boards: <div id="content">...</div>
    m = re.search(r'<div[^>]*id="content"[^>]*>(.*?)</div>\s*<div', raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    # Lever: <div class="posting"> ... </div> or section with description
    m = re.search(r'<div[^>]*class="[^"]*posting-description[^"]*"[^>]*>(.*?)</div>\s*</div', raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    # Ashby: job description usually in main content
    m = re.search(r'<div[^>]*class="[^"]*job-description[^"]*"[^>]*>(.*?)</div>\s*</div', raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    # LinkedIn
    m = re.search(r'<div[^>]*class="[^"]*description[^"]*"[^>]*>(.*?)</div>\s*</section', raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    # Fallback: strip everything, then take the longest line-rich block
    text = strip_html(raw_html)
    # Cut obvious nav/footer noise by finding a window with the most sentences
    if len(text) > 6000:
        # try to find a window containing typical JD keywords
        kw = re.compile(r"(responsibilit|requirement|qualification|experience|skill|about the role|what you|job description)", re.I)
        best_start = 0
        best_score = 0
        for m in kw.finditer(text):
            s = max(0, m.start() - 200)
            window = text[s:s+6000]
            score = len(kw.findall(window))
            if score > best_score:
                best_score, best_start = score, s
        text = text[best_start:best_start+6000]
    return text[:8000]

# ---- keyword pre-filter (cheap relevance gate before fetching) ------------
OPS_KW = re.compile(r"\b(operations|ops|BPO|BPM|contact\s+cent(er|re)|customer\s+experience|CX\b|customer\s+success|service\s+delivery|delivery\s+head|business\s+transformation|P&L|workforce|capacity\s+planning|outsourc)\b", re.I)
SR_KW = re.compile(r"\b(director|VP\b|vice\s+president|\bhead\b|chief|GM\b|general\s+manager|senior\s+director|associate\s+director|president)\b", re.I)
def looks_relevant(title: str, snippet: str) -> bool:
    blob = f"{title} {snippet}"
    return bool(OPS_KW.search(blob)) and bool(SR_KW.search(blob))

# ---- main ------------------------------------------------------------------
def slug(url: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", url.lower())[:90]

def main():
    results = json.loads((DATA / "search_results.json").read_text())
    # Load previously fetched so we skip re-fetching them
    prev = {}
    if (DATA / "fetched_jobs.json").exists():
        for x in json.loads((DATA / "fetched_jobs.json").read_text()):
            prev[x["url"]] = x
    # Pre-filter: only fetch URLs whose title/snippet look relevant (ops + seniority)
    todo = [r for r in results if r["url"] not in prev and looks_relevant(r.get("title",""), r.get("snippet",""))]
    print(f"candidates: {len(results)} (already fetched: {len(prev)}, relevant-to-fetch: {len(todo)})")
    fetched = list(prev.values())  # carry forward previously fetched
    for i, r in enumerate(todo, 1):
        url = r["url"]
        print(f"[{i}/{len(todo)}] {url[:90]}", flush=True)
        slug_v = slug(url)
        try:
            status, final_url, body = safe_fetch(url)
        except Exception as e:
            print(f"   FAIL: {type(e).__name__}: {e}", flush=True)
            continue
        if status != 200:
            print(f"   HTTP {status}", flush=True)
            continue
        jd = extract_jd(body, url)
        (HTML_DIR / f"{slug_v}.html").write_text(body, errors="replace")
        (JD_DIR / f"{slug_v}.txt").write_text(jd, errors="replace")
        # Try to derive company/title from URL for ATS hosts
        company, title = "", r.get("title", "")
        p = urllib.parse.urlparse(url)
        if "lever.co" in p.netloc:
            parts = p.path.strip("/").split("/")
            company = parts[0] if parts else ""
        elif "greenhouse" in p.netloc:
            parts = p.path.strip("/").split("/")
            company = parts[0] if parts else ""
        elif "ashbyhq" in p.netloc:
            parts = p.path.strip("/").split("/")
            company = parts[0] if parts else ""
        fetched.append({
            "url": url,
            "final_url": final_url,
            "host": r["host"],
            "company_hint": company,
            "title_hint": title,
            "snippet": r["snippet"],
            "jd_chars": len(jd),
            "jd_file": f"{slug_v}.txt",
        })
        print(f"   OK jd_chars={len(jd)} company~={company!r}", flush=True)
        time.sleep(0.3)
    (DATA / "fetched_jobs.json").write_text(json.dumps(fetched, indent=2, ensure_ascii=False))
    print(f"\nDONE. fetched={len(fetched)} / {len(results)}")
    print(f"saved -> {DATA/'fetched_jobs.json'}")
    # quick quality check
    good = [f for f in fetched if f["jd_chars"] >= 400]
    print(f"  with >=400 chars JD text: {len(good)}")

if __name__ == "__main__":
    main()
