#!/usr/bin/env python3
"""Smoke-test every job API you have a key for - ONE small request each (v7.5.57).

    python scripts/check_portal_apis.py            # status per provider
    python scripts/check_portal_apis.py --raw      # also print the first raw job from each provider
    python scripts/check_portal_apis.py --skip-legacy   # skip Adzuna/Jooble/SerpApi/JSearch combined check

Keys are read from .env and are NEVER printed. If a provider shows 0 jobs or a mapping gap, send the --raw output
(it contains no keys) to whoever maintains AutoHire, or edit config/portal_apis.json."""
import os, sys, json, argparse
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

KEYS = ["GEMINI_API_KEY", "SEARCHAPI_API_KEY", "RAPIDAPI_KEY", "SERPAPI_API_KEY", "ADZUNA_APP_ID", "ADZUNA_APP_KEY", "JOOBLE_API_KEY", "APIFY_API_TOKEN", "JSEARCH_API_KEY"]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--raw", action="store_true"); ap.add_argument("--skip-legacy", action="store_true")
    a = ap.parse_args(); load_env()
    print("Keys found in .env / environment (values hidden):")
    for k in KEYS: print(f"  {k:<18} {'set' if os.environ.get(k, '').strip() else '-'}")
    import candidate_profile as cp, portal_apis as pa
    print("\n[Gemini]")
    if os.environ.get("GEMINI_API_KEY", "").strip():
        try:
            out = cp._gemini_generate("Reply with the single word OK.", "ping", max_output_tokens=16, timeout=30)
            print("  PASS  model", os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"), "->", out["text"].strip()[:20])
        except Exception as e: print("  FAIL ", str(e)[:200])
    else: print("  skipped (no key)")
    print("\n[SearchApi / RapidAPI / Apify]  one request per provider, query 'operations manager', India")
    os.environ["AUTOHIRE_FEED_CACHE_TTL"] = "0"
    plan, seen = pa.plan_requests(["operations manager"], ["India"], 60), set()
    if not plan: print("  no SEARCHAPI_API_KEY / RAPIDAPI_KEY / APIFY_API_TOKEN set")
    for spec in plan:
        if spec["source"] in seen: continue
        seen.add(spec["source"])
        try:
            data = pa._http_json(spec["method"], spec["url"], spec["headers"], spec.get("body"), timeout=spec.get("timeout", 60))
            items = pa._items(data, spec["list"])
            rows = [r for r in (pa._row(spec["source"], spec["label"], i, spec["mode"], spec.get("hint", "")) for i in items) if r]
            ok = "PASS" if rows else "WARN"
            print(f"  {ok}  {spec['label']:<34} raw={len(items):<3} usable={len(rows):<3} fullJD={sum(1 for r in rows if r.get('prefetchedJD'))}")
            if rows: print(f"        e.g. {rows[0]['title'][:50]} | {rows[0]['company'][:25]} | {rows[0].get('portal','?')} | {rows[0]['url'][:60]}")
            if items and (a.raw or not rows):
                print("        first item keys:", sorted(items[0].keys())[:30])
                if a.raw: print("        raw:", json.dumps({k: (str(v)[:160]) for k, v in items[0].items()}, ensure_ascii=False)[:1400])
            elif not items and isinstance(data, dict): print("        response keys:", sorted(data.keys())[:20])
        except Exception as e:
            msg = str(e)
            for v in (spec["headers"] or {}).values(): msg = msg.replace(str(v).replace("Bearer ", ""), "***")
            print(f"  FAIL  {spec['label']:<34} {type(e).__name__}: {msg[:160]}")
    if not a.skip_legacy:
        print("\n[Adzuna / Jooble / SerpApi / JSearch / free feeds]  combined aggregator call")
        try:
            rows, st = cp._fetch_aggregator_sources("operations manager | customer operations director")
            for k, v in sorted(st["aggregatorSourceCounts"].items()): print(f"  {k:<28} {v} raw jobs")
            for e in st["aggregatorErrors"][:10]: print("  ERROR", e[:180])
            print(f"  total normalized: {st['aggregatorNormalizedJobs']}   portals seen: {sorted({r.get('portal') for r in rows if r.get('portal')})}")
        except Exception as e: print("  FAIL ", str(e)[:200])

if __name__ == "__main__":
    main()
