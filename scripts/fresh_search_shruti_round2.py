#!/usr/bin/env python3
"""Round 2: broaden the fresh search for Shruti (persistency / retention /
bancassurance / agency-ops-head roles — her Max Life + Pramerica experience),
fix company extraction, merge with round-1 results."""
import json, subprocess, re, time, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT_JSON = ROOT / "download" / "shruti_fresh_job_search.json"
TMP_EVAL = Path("/tmp/zai_shruti_eval.json")

RESUME = (DATA / "resume_shruti.txt").read_text(errors="replace")
if len(RESUME) > 7000:
    RESUME = RESUME[:5000] + "\n\n[...middle truncated...]\n\n" + RESUME[-2000:]

# import SYSTEM + USER_TMPL + helpers from round 1
import importlib.util
spec = importlib.util.spec_from_file_location("r1", ROOT / "scripts/fresh_search_shruti.py")
r1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r1)
SYSTEM = r1.SYSTEM; USER_TMPL = r1.USER_TMPL
web_search = r1.web_search; is_posting = r1.is_posting
call_llm = r1.call_llm; parse_json_obj = r1.parse_json_obj

QUERIES = [
    '"Persistency Manager" life insurance India',
    '"Renewal Collection Manager" insurance India',
    '"Bancassurance Manager" life insurance India',
    '"Agency Development Head" life insurance India',
    '"Customer Retention Manager" insurance India',
    '"Insurance Operations Manager" life insurance India',
    '"Agency Manager" life insurance India site:linkedin.com',
    '"Distribution Manager" life insurance India',
]

def fix_company(title, url, host):
    # 1) title "... at <Company>"
    m = re.search(r'\bat\s+(.+)$', title or "", re.I)
    if m and len(m.group(1)) > 2 and not m.group(1).lower().startswith("life insurance"):
        c = m.group(1).strip()
        # drop trailing " - LinkedIn" / " | LinkedIn"
        c = re.sub(r'\s+[-|]\s+LinkedIn.*$', '', c, flags=re.I).strip()
        if c: return c
    # 2) URL "...at-<company-slug>-<id>"
    m = re.search(r'at-([a-z0-9-]+)-\d{6,}(?:$|/)', url or "", re.I)
    if m:
        c = m.group(1).replace("-", " ").strip().title()
        if c and c.lower() not in ("life insurance",): return c
    return host or ""

def main():
    # load existing round-1 results
    existing = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {"candidate":"Shruti Kollu","results":[]}
    prev = {r["url"]: r for r in existing.get("results", [])}
    seen_urls = set(prev.keys())
    new_jobs = []
    for i, q in enumerate(QUERIES, 1):
        print(f"[round-2 search {i}/{len(QUERIES)}] {q}", flush=True)
        try: results = web_search(q, num=10)
        except subprocess.TimeoutExpired: print("   timeout, skip"); continue
        kept = 0
        for r in results:
            url = r.get("url") or ""
            if not is_posting(url) or url in seen_urls: continue
            seen_urls.add(url)
            raw_name = (r.get("name") or "").strip()
            title, _ = r1.parse_name(raw_name)
            host = r.get("host_name") or urllib.parse.urlparse(url).netloc
            company = fix_company(title, url, host)
            new_jobs.append({"url": url, "title": title, "company": company,
                             "snippet": (r.get("snippet") or "").strip(), "host": host, "query": q})
            kept += 1
        print(f"   raw={len(results)} kept_new={kept} total_unique={len(seen_urls)}", flush=True)
        time.sleep(0.4)
    print(f"\nround-2 search done: {len(new_jobs)} new postings. Evaluating...", flush=True)
    cap = 8
    new_results = []
    for i, j in enumerate(new_jobs[:cap], 1):
        jd = (j["title"] + "\n" + j["snippet"]) if j["snippet"] else j["title"]
        if len(jd) < 80:
            print(f"[{i}] skip (thin): {j['title'][:50]}"); continue
        user = USER_TMPL.format(resume=RESUME[:7000], url=j["url"], company=j["company"], title=j["title"], jd=jd[:3000])
        print(f"[{i}/{min(len(new_jobs),cap)}] {j['company'][:25]:25} — {j['title'][:45]}", flush=True)
        obj = None
        for attempt in range(1, 4):
            try:
                raw = call_llm(user); obj = parse_json_obj(raw); break
            except Exception as e:
                print(f"   attempt {attempt} fail: {type(e).__name__}: {str(e)[:80]}", flush=True)
                time.sleep(1.5 * attempt)
        if not obj:
            obj = {"roleFamilyActual":"eval-error","eligible":False,"eligibilityReason":"evaluator failed",
                   "scores":{k:0 for k in ["roleFit","seniorityFit","responsibilityFit","industryFit","experienceFit"]},
                   "matchScore":0,"confidence":"Low","confidenceReason":"evaluator call failed",
                   "strengths":[],"gaps":[],"recommendation":"Skip","summary":"Evaluation failed."}
        obj["url"]=j["url"]; obj["company"]=j["company"]; obj["title"]=j["title"]; obj["snippet"]=j["snippet"]; obj["host"]=j["host"]; obj["query"]=j["query"]
        new_results.append(obj)
        print(f"   eligible={obj.get('eligible')} matchScore={obj.get('matchScore')} rec={obj.get('recommendation')} conf={obj.get('confidence')}", flush=True)
        time.sleep(0.5)
    # re-fix company on round-1 results too
    for r in prev.values():
        if r.get("company") in (None, "", r.get("host")) or "linkedin" in str(r.get("company","")).lower():
            r["company"] = fix_company(r.get("title",""), r.get("url",""), r.get("host",""))
    merged = list(prev.values()) + new_results
    merged.sort(key=lambda x: (not x.get("eligible"), -(x.get("matchScore") or 0)))
    existing["results"] = merged
    existing["searched_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    existing["queries"] = (existing.get("queries", []) or []) + QUERIES
    OUT_JSON.write_text(json.dumps(existing, indent=2, ensure_ascii=False))
    elig = [r for r in merged if r.get("eligible")]
    apply_like = [r for r in elig if r.get("matchScore",0) >= 50]
    print(f"\nDONE. total evaluated={len(merged)} (round-1 {len(prev)} + round-2 {len(new_results)}) -> {OUT_JSON}")
    print(f"  eligible: {len(elig)} / {len(merged)}; Apply-or-better: {len(apply_like)}")
    print("  ranked:")
    for r in merged:
        print(f"   [{r.get('matchScore'):>3}] {'elig' if r.get('eligible') else 'inel'} {str(r.get('recommendation')):>12}  {r.get('company','')[:28]:28} — {r.get('title','')[:42]}")

if __name__ == "__main__":
    main()
