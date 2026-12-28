#!/usr/bin/env python3
"""
AutoHire v1 — Step 1: search for REAL senior ops leadership roles.

Strategy:
  - Fire N targeted web_search queries (z-ai function -n web_search) covering
    Srikant's role family: BPO/Contact Center/CX/Business Transformation,
    Director/VP/Head level, India + remote.
  - Keep ONLY URLs that look like individual job postings (not listing pages).
  - Deduplicate by URL.
  - Write data/search_results.json with one record per candidate URL.
"""
import json, subprocess, sys, time, re, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

# ---- queries ---------------------------------------------------------------
QUERIES = [
    # Direct title + India markets
    '"Director Operations" BPO India site:linkedin.com',
    '"Director Operations" contact center India site:linkedin.com',
    '"VP Operations" BPO India site:linkedin.com',
    '"Head Operations" BPO Bangalore site:linkedin.com',
    '"Director Customer Experience" India site:linkedin.com',
    '"Director Contact Center" India site:linkedin.com',
    '"Director Business Transformation" India site:linkedin.com',
    '"Head BPO" operations India site:linkedin.com',
    '"VP Customer Success" India site:linkedin.com',
    '"Director Operations" BFSI India site:linkedin.com',
    # ATS boards (public JD pages, easy to fetch)
    '"Director Operations" BPO India site:lever.co',
    '"Director Operations" BPO India site:greenhouse.io',
    '"Director Operations" BPO India site:ashbyhq.com',
    '"Director Customer Experience" India site:lever.co',
    '"Director Contact Center" India site:greenhouse.io',
    '"VP Operations" BPO remote site:lever.co',
    '"Head Operations" BPO remote site:ashbyhq.com',
    # Naukri individual postings
    '"Director Operations" BPO site:naukri.com',
    '"Director Contact Center" site:naukri.com',
    '"VP Operations" BPO site:naukri.com',
]

# ---- URL filtering ---------------------------------------------------------
# Hosts/patterns that are INDIVIDUAL job postings (fetchable JD pages).
POSTING_PATTERNS = [
    re.compile(r'linkedin\.com/jobs/view/', re.I),
    re.compile(r'jobs\.lever\.co/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'boards\.greenhouse\.com/[^/]+/jobs/\d+', re.I),
    re.compile(r'job-boards\.greenhouse\.io/[^/]+/jobs/\d+', re.I),
    re.compile(r'jobs\.ashbyhq\.com/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'careers\.smartrecruiters\.com/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'naukri\.com/job-listings/', re.I),
    re.compile(r'\.wd3\.myworkdayjobs\.com/.*/job/', re.I),
    re.compile(r'myworkdayjobs\.com/.*/job/', re.I),
]
# Reject these (listing pages, search pages, google goto redirects)
REJECT_PATTERNS = [
    re.compile(r'google\.com/goto', re.I),
    re.compile(r'google\.com/search', re.I),
    re.compile(r'linkedin\.com/jobs/[^v]', re.I),     # /jobs/search, /jobs/bpo-...
    re.compile(r'linkedin\.com/jobs/bpo', re.I),
    re.compile(r'naukri\.com/[^j].*jobs', re.I),       # /director-operations-jobs-in-...
    re.compile(r'naukri\.com/job-listings/?$', re.I),
]

def is_posting(url: str) -> bool:
    if not url:
        return False
    if any(p.search(url) for p in REJECT_PATTERNS):
        return False
    return any(p.search(url) for p in POSTING_PATTERNS)

def search(query: str, num: int = 10):
    payload = json.dumps({"query": query, "num": num})
    proc = subprocess.run(
        ["z-ai", "function", "-n", "web_search", "-a", payload],
        capture_output=True, text=True, timeout=90,
    )
    out = proc.stdout
    # The CLI prints banner lines + a JSON array; extract the JSON array.
    m = re.search(r"\[\s*\{.*\}\s*\]", out, re.S)
    if not m:
        return []
    try:
        arr = json.loads(m.group(0))
    except Exception:
        return []
    return arr if isinstance(arr, list) else []

def main():
    seen = {}
    total_raw = 0
    for i, q in enumerate(QUERIES, 1):
        print(f"[{i}/{len(QUERIES)}] {q}", flush=True)
        try:
            results = search(q, num=10)
        except subprocess.TimeoutExpired:
            print("   timeout, skip", flush=True)
            continue
        total_raw += len(results)
        kept = 0
        for r in results:
            url = r.get("url") or r.get("host_name") or ""
            if not is_posting(url):
                continue
            if url in seen:
                continue
            seen[url] = {
                "url": url,
                "title": (r.get("name") or "").strip(),
                "snippet": (r.get("snippet") or "").strip(),
                "host": r.get("host_name") or urllib.parse.urlparse(url).netloc,
                "query": q,
            }
            kept += 1
        print(f"   raw={len(results)} kept_new={kept} total_unique={len(seen)}", flush=True)
        time.sleep(0.4)

    out = list(seen.values())
    out.sort(key=lambda x: x["host"])
    (DATA / "search_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"\nDONE. raw={total_raw} unique_postings={len(out)}")
    print(f"saved -> {DATA/'search_results.json'}")
    # host breakdown
    from collections import Counter
    hosts = Counter(x["host"] for x in out)
    for h, c in hosts.most_common():
        print(f"  {c:>3}  {h}")

if __name__ == "__main__":
    main()
