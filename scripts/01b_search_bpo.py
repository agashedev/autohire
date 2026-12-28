#!/usr/bin/env python3
"""AutoHire v1 — Step 1b: supplementary search targeting BPO/outsourcing firms
and India job boards where Director-level ops roles actually live."""
import json, subprocess, re, time, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# BPO/outsourcing firms + India senior ops queries
QUERIES = [
    # Per-company career / posting searches
    "Concentrix Director Operations India linkedin",
    "Teleperformance Director Operations India linkedin",
    "Sutherland Director Operations India linkedin",
    "Sitel Director Customer Experience India linkedin",
    "Genpact Director Operations India linkedin",
    "WNS Director Operations India linkedin",
    "EXL Director Operations India linkedin",
    "Firstsource Director Operations India linkedin",
    "HGS Hinduja Director Operations India linkedin",
    "HCL Director BPO Operations India linkedin",
    "Wipro Director BPO Operations India linkedin",
    "TCS Director BPO Operations India linkedin",
    # Function + market, broader
    "Director Contact Center Operations India remote apply",
    "VP BPO Operations India remote apply",
    "Head Customer Experience Operations India site:lever.co",
    "Director Business Transformation BPO India site:greenhouse.io",
    "Director Operations BPO site:naukri.com job-listings",
    "Director Customer Experience BPO India site:naukri.com job-listings",
]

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
REJECT = [
    re.compile(r'google\.com/goto', re.I),
    re.compile(r'google\.com/search', re.I),
    re.compile(r'linkedin\.com/jobs/[^v]', re.I),
    re.compile(r'linkedin\.com/jobs/bpo', re.I),
    re.compile(r'naukri\.com/[^j].*jobs', re.I),
    re.compile(r'naukri\.com/job-listings/?$', re.I),
]
def is_posting(u):
    if not u or any(p.search(u) for p in REJECT): return False
    return any(p.search(u) for p in POSTING_PATTERNS)

def search(q, num=10):
    proc = subprocess.run(["z-ai","function","-n","web_search","-a",json.dumps({"query":q,"num":num})],
                          capture_output=True, text=True, timeout=90)
    m = re.search(r"\[\s*\{.*\}\s*\]", proc.stdout, re.S)
    if not m: return []
    try: return json.loads(m.group(0)) or []
    except: return []

def main():
    prev = {}
    if (DATA/"search_results.json").exists():
        for x in json.loads((DATA/"search_results.json").read_text()):
            prev[x["url"]] = x
    seen = dict(prev)
    new_count = 0
    for i,q in enumerate(QUERIES,1):
        print(f"[{i}/{len(QUERIES)}] {q}", flush=True)
        try: res = search(q, 10)
        except subprocess.TimeoutExpired:
            print("   timeout"); continue
        kept=0
        for r in res:
            u = r.get("url") or ""
            if not is_posting(u) or u in seen: continue
            seen[u] = {"url":u,"title":(r.get("name") or "").strip(),
                       "snippet":(r.get("snippet") or "").strip(),
                       "host": r.get("host_name") or urllib.parse.urlparse(u).netloc,
                       "query": q}
            kept+=1; new_count+=1
        print(f"   raw={len(res)} new={kept} total_unique={len(seen)}", flush=True)
        time.sleep(0.4)
    out = list(seen.values())
    out.sort(key=lambda x: x["host"])
    (DATA/"search_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"\nDONE. total_unique={len(out)} new_added={new_count}")
    from collections import Counter
    for h,c in Counter(x["host"] for x in out).most_common():
        print(f"  {c:>3}  {h}")

if __name__=="__main__": main()
