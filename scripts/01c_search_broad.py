#!/usr/bin/env python3
"""AutoHire v1 — Step 1c: BROAD live search across all platforms.

Covers BPO outsourcing firms (where Srikant's roles actually live) + Indeed +
Glassdoor + LinkedIn + Naukri + direct ATS boards. Broader URL patterns so we
catch postings on more hosts.
"""
import json, subprocess, re, time, urllib.parse
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

QUERIES = [
    # ── BPO outsourcing firms, India senior ops ─────────────────────────────
    "Concentrix Director Operations India site:linkedin.com/jobs/view",
    "Teleperformance Director Operations India site:linkedin.com/jobs/view",
    "Sutherland Director Operations India site:linkedin.com/jobs/view",
    "Genpact Director Operations India site:linkedin.com/jobs/view",
    "WNS Director Operations India site:linkedin.com/jobs/view",
    "EXL Director Operations India site:linkedin.com/jobs/view",
    "Firstsource Director Operations India site:linkedin.com/jobs/view",
    "Sitel Director Operations India site:linkedin.com/jobs/view",
    "HGS Hinduja Director Operations India site:linkedin.com/jobs/view",
    "IBM Director BPO Operations India site:linkedin.com/jobs/view",
    "Accenture Director Operations India site:linkedin.com/jobs/view",
    "Cognizant Director Operations India site:linkedin.com/jobs/view",
    "Wipro Director BPO Operations India site:linkedin.com/jobs/view",
    "TCS Director BPO Operations India site:linkedin.com/jobs/view",
    "Infosys BPM Director Operations India site:linkedin.com/jobs/view",
    "Mphasis Director Operations India site:linkedin.com/jobs/view",
    "CSS Corp Director Operations India site:linkedin.com/jobs/view",
    "NTT Data Director Operations India site:linkedin.com/jobs/view",
    # ── Function + India markets, LinkedIn view URLs ────────────────────────
    "Director Contact Center Operations India site:linkedin.com/jobs/view",
    "VP BPO Operations India site:linkedin.com/jobs/view",
    "Head Customer Experience Operations India site:linkedin.com/jobs/view",
    "Director Business Transformation BPO India site:linkedin.com/jobs/view",
    "Director Customer Service Operations India site:linkedin.com/jobs/view",
    "Director Service Delivery BPO India site:linkedin.com/jobs/view",
    # ── Indeed India ────────────────────────────────────────────────────────
    "Director Operations BPO India site:in.indeed.com",
    "Director Contact Center India site:in.indeed.com",
    "Director Customer Experience India site:in.indeed.com",
    "VP Operations BPO India site:in.indeed.com",
    # ── Glassdoor India ─────────────────────────────────────────────────────
    "Director Operations BPO India site:glassdoor.co.in",
    "Director Contact Center India site:glassdoor.co.in",
    # ── Direct ATS boards, BPO/CX ops titles ────────────────────────────────
    "Director BPO Operations India site:lever.co",
    "Director Contact Center India site:lever.co",
    "Director Customer Experience India site:lever.co",
    "Director BPO Operations India site:greenhouse.io",
    "Director Contact Center India site:greenhouse.io",
    "Director Customer Experience India site:greenhouse.io",
    "Director BPO Operations India site:ashbyhq.com",
    "Director Contact Center India site:ashbyhq.com",
    "Director Customer Experience Operations India site:ashbyhq.com",
    "VP Customer Experience Operations India site:lever.co",
    "Head BPO Operations India site:greenhouse.io",
    # ── Naukri individual postings (try harder) ─────────────────────────────
    "Director Operations BPO India site:naukri.com/job-listings",
    "Director Contact Center India site:naukri.com/job-listings",
    "Director Customer Experience India site:naukri.com/job-listings",
    "VP Operations BPO India site:naukri.com/job-listings",
    # ── Remote-from-India senior ops ────────────────────────────────────────
    "Director Customer Experience remote India site:lever.co",
    "Director Customer Experience remote India site:greenhouse.io",
    "Director BPO Operations remote India site:lever.co",
    "VP Contact Center remote India site:greenhouse.io",
]

# Broader posting-URL patterns (added indeed, glassdoor, workday variants)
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
    re.compile(r'in\.indeed\.com/(viewjob|jobs\?).*jk=', re.I),
    re.compile(r'indeed\.com/viewjob\?jk=', re.I),
    re.compile(r'glassdoor\.co\.in/job-listing/', re.I),
    re.compile(r'glassdoor\.com/job-listing/', re.I),
    re.compile(r'jobs\.jobs2careers\.com/', re.I),
    re.compile(r'\.taleo\.net/careersection/.*jobdetail', re.I),
    re.compile(r'successfactors\.com/careerjobrequisition', re.I),
]
REJECT = [
    re.compile(r'google\.com/goto', re.I),
    re.compile(r'google\.com/search', re.I),
    re.compile(r'linkedin\.com/jobs/?$', re.I),
    re.compile(r'linkedin\.com/jobs/search', re.I),
    re.compile(r'linkedin\.com/jobs/bpo', re.I),
    re.compile(r'linkedin\.com/jobs/[^v]', re.I),
    re.compile(r'naukri\.com/[^j].*jobs', re.I),
    re.compile(r'naukri\.com/job-listings/?$', re.I),
    re.compile(r'in\.indeed\.com/jobs\?q=', re.I),  # search results page
    re.compile(r'in\.indeed\.com/cmp/', re.I),       # company page
    re.compile(r'glassdoor\.co\.in/(Job|job|Jobs)', re.I),  # search/list pages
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
    new_added = 0
    print(f"starting with {len(prev)} existing URLs")
    for i,q in enumerate(QUERIES,1):
        print(f"[{i}/{len(QUERIES)}] {q[:70]}", flush=True)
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
            kept+=1; new_added+=1
        if kept: print(f"   raw={len(res)} new={kept}", flush=True)
        time.sleep(0.3)
    out = list(seen.values())
    out.sort(key=lambda x: x["host"])
    (DATA/"search_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"\nDONE. total_unique={len(out)} new_added={new_added}")
    for h,c in Counter(x["host"] for x in out).most_common():
        print(f"  {c:>3}  {h}")

if __name__=="__main__": main()
