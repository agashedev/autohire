#!/usr/bin/env python3
"""AutoHire — SSRF-safe full-JD fetcher (reusable library).

Extracted from 02_fetch_jds.py so the live server can import it (module names
starting with a digit can't be imported). 02_fetch_jds.py now imports from here
and keeps its batch main(), so refresh.sh is unchanged.

Safety (spec §6 / §15):
  - Resolve hostname; reject private/loopback/reserved/link-local IPs.
  - Pin the resolved IP at connect time (SSRF DNS-rebinding defense).
  - HTTPS SNI + Host header use the original hostname so TLS still validates.
  - Bounded timeout, follow up to 3 redirects (each re-validated).

Extraction:
  - JSON-LD JobPosting description first (LinkedIn, Workday), then ATS containers
    (Greenhouse / Lever / Ashby / SmartRecruiters), then a keyword-windowed fallback.
"""
import json, socket, ssl, re, html, urllib.parse
from http.client import HTTPConnection, HTTPSConnection

# ATS hosts whose JD pages are fetchable (full JD) vs snippet-only.
# Kept in sync with job_search.py; imported to avoid divergence.
from job_search import FULL_JD_HOSTS, SNIPPET_HOSTS

PRIVATE = re.compile(
    r"^127\.|^10\.|^192\.168\.|^169\.254\.|^0\.|^100\.6[4-9]\.|^100\.[7-9]\d\.|"
    r"^100\.1[01]\d\.|^100\.12[0-7]\.|^172\.(1[6-9]|2\d|3[01])\.|^::1$|^fe80:|^fc00:",
    re.I)


def resolve_public_ip(hostname: str) -> str:
    """Return first public IPv4, or raise (SSRF defense)."""
    infos = socket.getaddrinfo(hostname, None, socket.AF_INET)
    for _fam, _, _, _, sockaddr in infos:
        ip = sockaddr[0]
        if not PRIVATE.search(ip):
            return ip
    raise ValueError(f"no public IP for {hostname}")


class PinnedHTTPSConnection(HTTPSConnection):
    """HTTPS connection that connects to a fixed IP but uses the original
    hostname for SNI/Host — closes the DNS-rebinding TOCTOU gap."""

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
    """Pull the JD text out. JSON-LD first (LinkedIn, Workday), then ATS
    containers, then a keyword-windowed fallback. Capped at 8000 chars."""
    for m in re.finditer(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                         raw_html, re.S | re.I):
        blob = m.group(1).strip()
        try:
            obj = json.loads(blob)
        except Exception:
            continue
        candidates = obj if isinstance(obj, list) else [obj]
        for o in candidates:
            if not isinstance(o, dict):
                continue
            if o.get("@type") == "JobPosting" or "description" in o:
                desc = o.get("description") or ""
                if desc and len(desc) > 200:
                    return strip_html(html.unescape(desc))[:8000]
    m = re.search(r'<div[^>]*id="content"[^>]*>(.*?)</div>\s*<div', raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    m = re.search(r'<div[^>]*class="[^"]*posting-description[^"]*"[^>]*>(.*?)</div>\s*</div',
                  raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    m = re.search(r'<div[^>]*class="[^"]*job-description[^"]*"[^>]*>(.*?)</div>\s*</div',
                  raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    m = re.search(r'<div[^>]*class="[^"]*description[^"]*"[^>]*>(.*?)</div>\s*</section',
                  raw_html, re.S | re.I)
    if m:
        return strip_html(m.group(1))
    text = strip_html(raw_html)
    if len(text) > 6000:
        kw = re.compile(
            r"(responsibilit|requirement|qualification|experience|skill|about the role|what you|job description)",
            re.I)
        best_start, best_score = 0, 0
        for m in kw.finditer(text):
            s = max(0, m.start() - 200)
            window = text[s:s + 6000]
            score = len(kw.findall(window))
            if score > best_score:
                best_score, best_start = score, s
        text = text[best_start:best_start + 6000]
    return text[:8000]


_JD_KW = re.compile(
    r"(responsibilit|requirement|qualification|experience|skill|about the role|"
    r"what you|job description|who you are|nice to have|must have|key responsib|"
    r"we are looking|ideal candidate|minimum requirement)",
    re.I)


def _looks_like_jd(text: str) -> bool:
    """A real JD mentions requirements/responsibilities/qualifications. A jobs-index
    shell or nav page won't — used to gate 'full' quality so we never score against
    a non-JD page."""
    return bool(_JD_KW.search(text or ""))


def _classify(url: str, host: str) -> str:
    h = (host or "").lower()
    u = (url or "").lower()
    if any(f in h or f in u for f in FULL_JD_HOSTS):
        return "full"
    if any(s in h or s in u for s in SNIPPET_HOSTS):
        return "partial"
    return "partial"


def fetch_jd_for_job(job: dict, min_chars: int = 200) -> tuple[str, str]:
    """Fetch the full JD for one job if its host is fetchable.

    Returns (jd_text, quality) where quality in {'full','partial','none'}.
    Never raises — on any failure, falls back to the snippet/title with
    honest quality='partial' (so a snippet is never scored as a full JD)."""
    url = job.get("url", "")
    snippet = job.get("snippet", "") or job.get("title", "")
    # v7.5.56: licensed aggregators (Google Jobs/JSearch/Adzuna) return the portal's own description.
    # Naukri/LinkedIn/Indeed pages are login-walled or JS-rendered, so use that text instead of fetching.
    pre = (job.get("prefetchedJD") or "").strip()
    if len(pre) >= 400 and _looks_like_jd(pre):
        return pre, "full"
    sq = job.get("sourceQuality") or _classify(url, job.get("host", ""))
    if sq != "full":
        # snippet-only host (linkedin/naukri/indeed) or unclassified -> honest partial
        return snippet, ("partial" if snippet else "none")
    try:
        status, _final_url, body = safe_fetch(url)
    except Exception:
        return snippet, ("partial" if snippet else "none")
    if status != 200:
        return snippet, ("partial" if snippet else "none")
    jd = extract_jd(body, url)
    if len(jd) >= min_chars and _looks_like_jd(jd):
        return jd, "full"
    # fetched but doesn't look like a real JD (e.g. a jobs-index shell / JS-rendered
    # page) -> honest partial; prefer the longer of jd vs snippet so the evaluator
    # still has something, but confidence will be capped.
    return (jd if len(jd) > len(snippet) else snippet), "partial"
