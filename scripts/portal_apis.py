"""Licensed job-API connectors for Indian portals (v7.5.57).

SearchApi (google_jobs / naukri_jobs / linkedin_jobs / indeed_jobs), RapidAPI products (Fantastic.Jobs
LinkedIn Job Search + any you describe in config/portal_apis.json) and Apify actors. No portal scraping or
portal logins happen inside AutoHire: these providers sell the data.

Keys are read from the environment only (.env): SEARCHAPI_API_KEY, RAPIDAPI_KEY, APIFY_API_TOKEN.
Every request has a hard budget (AUTOHIRE_PORTAL_API_MAX_REQUESTS) and keys never appear in error text.
Field names differ per provider, so mapping is tolerant; run `python scripts/check_portal_apis.py --raw`
to see what each API really returns and adjust config/portal_apis.json if needed."""
import json, os, re, time, gzip, urllib.request, urllib.error, urllib.parse
from pathlib import Path
from itertools import zip_longest
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parent.parent

def _cfg() -> dict:
    try: return json.loads((ROOT / "config" / "portal_apis.json").read_text(encoding="utf-8"))
    except Exception: return {}

# ── tolerant field access ───────────────────────────────────────────────────
def _get(d, path):
    cur = d
    for part in str(path).split("."):
        if isinstance(cur, dict) and part in cur: cur = cur[part]
        else: return None
    return cur

def _pick(item: dict, *paths):
    for p in paths:
        v = _get(item, p)
        if v not in (None, "", [], {}): return v
    return None

def _as_text(v) -> str:
    if v is None: return ""
    if isinstance(v, dict): return str(v.get("text") or v.get("name") or v.get("label") or "")
    if isinstance(v, (list, tuple)): return ", ".join(_as_text(x) for x in v if x)
    return str(v)

def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", str(text or ""))
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n\n", text)).strip()

# ── HTTP (GET/POST, gzip, bounded retry, key-safe errors) ───────────────────
def _http_json(method: str, url: str, headers: dict, body=None, timeout: int = 40):
    from candidate_profile import _fetch_json   # shares gzip/retry/cache behaviour for GET
    if method == "GET":
        return _fetch_json(url, timeout=timeout, headers=headers)
    data = json.dumps(body or {}).encode()
    last = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, data=data, method="POST", headers={
                "Content-Type": "application/json", "Accept": "application/json", "Accept-Encoding": "gzip",
                "User-Agent": "AutoHire/1.0", **headers})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read(60_000_000)
                if (r.headers.get("Content-Encoding", "") or "").lower() == "gzip": raw = gzip.decompress(raw)
            return json.loads(raw.decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504): raise
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            last = e
        time.sleep(2.0)
    raise last

# ── row mapping ─────────────────────────────────────────────────────────────
def _portal(url: str, hint: str = "") -> str:
    from candidate_profile import _portal_from_url, _portal_from_label
    return _portal_from_url(url) or _portal_from_label(hint) or (hint if hint in ("Naukri", "LinkedIn", "Indeed") else "")

def _row(source: str, label: str, item: dict, mode: str, portal_hint: str = "") -> dict | None:
    from candidate_profile import _best_apply_link
    title = _clean(_as_text(_pick(item, "title", "job_title", "jobTitle", "position_title", "name", "role")))
    company = _clean(_as_text(_pick(item, "company_name", "company", "companyName", "organization", "employer_name", "employer", "organisation")))
    location = _clean(_as_text(_pick(item, "location", "locations_derived", "job_location", "jobLocation", "locations", "city", "place")))
    desc = _clean(_as_text(_pick(item, "description", "description_text", "job_description", "jobDescription", "descriptionText", "snippet", "summary", "details")))
    posted = _as_text(_pick(item, "posted_at", "detected_extensions.posted_at", "date_posted", "datePosted", "postedDate", "posted", "date", "postedAt", "created"))
    url = _as_text(_pick(item, "apply_link", "applyUrl", "apply_url", "job_url", "jobUrl", "url", "link", "jobLink", "naukriUrl", "share_link", "sharing_link"))
    options = None; portal = ""
    if mode == "google":
        url2, portal, options = _best_apply_link(
            [{"link": o.get("link"), "title": o.get("source") or ""} for o in (item.get("apply_links") or []) if isinstance(o, dict)], "link", "title")
        url = url2 or url
        portal = portal or _portal(url, _as_text(item.get("via")))
    extras = []
    exp = _as_text(_pick(item, "experience", "experienceText", "experience_required", "exp"))
    sal = _as_text(_pick(item, "salary", "salaryText", "salary_range", "ctc"))
    skills = _as_text(_pick(item, "skills", "keySkills", "tagsAndSkills", "key_skills"))
    if exp: extras.append(f"Experience required: {exp}")
    if sal and "not disclosed" not in sal.lower(): extras.append(f"Salary: {sal}")
    if skills: extras.append(f"Key skills: {skills}")
    if item.get("is_remote"): extras.append("Work mode: remote")
    elif item.get("is_hybrid"): extras.append("Work mode: hybrid")
    if not title or not str(url).startswith("http"): return None
    portal = portal or _portal(url, portal_hint) or portal_hint
    body = desc if len(desc) >= 200 else "\n".join(x for x in [desc] + extras if x)   # structured facts when no JD text
    row = {"title": title, "url": url, "company": company, "location": location,
           "snippet": (location + " | " + body)[:3500], "source": source, "host_name": urllib.parse.urlparse(url).netloc,
           "published_date": posted, "sourceAttribution": f"{label}" + (f" · {portal}" if portal else ""),
           "jdSourceQuality": "partial"}
    if portal: row["portal"] = portal
    try:
        from job_facts import salary_from_item
        sal = salary_from_item(item)
        if sal: row["salary"] = sal
    except Exception: pass
    if options: row["applyOptions"] = options
    if len(desc) >= 400: row["prefetchedJD"] = desc[:20000]
    return row

# ── request planning ────────────────────────────────────────────────────────
def _fill(obj, **vals):
    if isinstance(obj, str):
        for k, v in vals.items(): obj = obj.replace("{" + k + "}", str(v))
        return obj
    if isinstance(obj, dict): return {k: _fill(v, **vals) for k, v in obj.items()}
    if isinstance(obj, list): return [_fill(v, **vals) for v in obj]
    return obj

def plan_requests(role_queries: list, locations: list, budget: int) -> list:
    """Return up to `budget` request specs for every provider whose key is configured."""
    env = os.environ.get; plan = []
    q4 = role_queries[:4]; loc1 = locations[:2] or ["India"]
    sa = env("SEARCHAPI_API_KEY", "").strip()
    if sa:
        engines = [e.strip() for e in env("AUTOHIRE_SEARCHAPI_ENGINES", "naukri_jobs,linkedin_jobs,google_jobs").split(",") if e.strip()]
        for eng in engines:
            for q in q4:
                for loc in loc1:
                    p = {"engine": eng, "q": q}
                    if eng == "google_jobs": p.update({"location": loc, "gl": "in", "hl": "en"})
                    elif eng == "naukri_jobs":
                        if loc.lower() != "india": p["location"] = loc
                        p.update({"sort_by": "date", "time_period": env("AUTOHIRE_NAUKRI_TIME_PERIOD", "last_month")})
                    else: p["location"] = loc
                    plan.append({"source": f"searchapi_{eng}", "label": {"google_jobs": "SearchApi Google Jobs", "naukri_jobs": "SearchApi Naukri",
                                 "linkedin_jobs": "SearchApi LinkedIn", "indeed_jobs": "SearchApi Indeed"}.get(eng, "SearchApi " + eng),
                                 "method": "GET", "url": "https://www.searchapi.io/api/v1/search?" + urllib.parse.urlencode(p),
                                 "headers": {"Authorization": "Bearer " + sa}, "list": "jobs",
                                 "mode": "google" if eng == "google_jobs" else "generic",
                                 "hint": {"naukri_jobs": "Naukri", "linkedin_jobs": "LinkedIn", "indeed_jobs": "Indeed"}.get(eng, "")})
    rk = env("RAPIDAPI_KEY", "").strip() or env("X_RAPIDAPI_KEY", "").strip()
    if rk:
        apis = [a.strip() for a in env("AUTOHIRE_RAPIDAPI_APIS", "linkedin_fantastic").split(",") if a.strip()]
        if "linkedin_fantastic" in apis:
            host = "linkedin-job-search-api.p.rapidapi.com"
            for q in q4:
                for loc in loc1:
                    p = {"title_filter": q, "location_filter": loc, "limit": 20, "offset": 0, "description_type": "text"}
                    plan.append({"source": "rapidapi_linkedin", "label": "RapidAPI LinkedIn Job Search", "method": "GET",
                                 "url": f"https://{host}/active-jb-7d?" + urllib.parse.urlencode(p),
                                 "headers": {"X-RapidAPI-Key": rk, "X-RapidAPI-Host": host}, "list": "", "mode": "generic", "hint": "LinkedIn"})
        for c in _cfg().get("rapidapi", []):
            if not c.get("enabled") or not c.get("host") or not c.get("path"): continue
            for q in q4:
                for loc in loc1:
                    params = _fill(c.get("params", {}), query=q, location=loc, country="in")
                    meth = (c.get("method") or "GET").upper()
                    url = f"https://{c['host']}{c['path']}" + (("?" + urllib.parse.urlencode(params)) if meth == "GET" else "")
                    plan.append({"source": "rapidapi_" + c["name"], "label": c.get("label") or "RapidAPI " + c["name"], "method": meth, "url": url,
                                 "body": params if meth != "GET" else None,
                                 "headers": {"X-RapidAPI-Key": rk, "X-RapidAPI-Host": c["host"]}, "list": c.get("list_path", ""),
                                 "mode": "generic", "hint": c.get("portal", "")})
    at = env("APIFY_API_TOKEN", "").strip()
    if at and env("AUTOHIRE_APIFY_ENABLED", "1") != "0":
        ap = _cfg().get("apify", {}); actor = (env("AUTOHIRE_APIFY_ACTOR", "") or ap.get("actor", "")).strip()
        if actor:
            runs = max(0, min(int(env("AUTOHIRE_APIFY_MAX_RUNS", "1") or 1), 4))
            for q in q4[:runs]:
                plan.append({"source": "apify", "label": "Apify " + actor, "method": "POST",
                             "url": f"https://api.apify.com/v2/acts/{actor.replace('/', '~')}/run-sync-get-dataset-items?timeout=120",
                             "body": _fill(ap.get("input", {}), query=q, location=loc1[0] if loc1[0].lower() != "india" else "India"),
                             "headers": {"Authorization": "Bearer " + at}, "list": "", "mode": "generic", "hint": ap.get("portal", ""), "timeout": 150})
    # v7.5.67: take turns between sources. Cutting the list in build order let Naukri + LinkedIn use the whole
    # budget, so Google Jobs (which covers most other sites), RapidAPI and Apify were never called.
    groups = {}
    for spec in plan: groups.setdefault(spec["source"], []).append(spec)
    mixed = [s for turn in zip_longest(*groups.values()) for s in turn if s is not None]
    return mixed[:max(0, budget)]

def _items(data, list_path: str) -> list:
    cur = data
    if list_path:
        for part in list_path.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
    if isinstance(cur, dict):                         # tolerant: find the first list of dicts
        for k in ("jobs", "data", "results", "items", "hits"):
            if isinstance(cur.get(k), list): cur = cur[k]; break
    return [x for x in cur if isinstance(x, dict)] if isinstance(cur, list) else []

def fetch_portal_apis(role_queries: list, locations: list, budget: int) -> tuple:
    """Returns (rows, stats). stats = {requests, succeeded, rawJobs, counts{source:n}, errors[], sources[]}"""
    plan = plan_requests(role_queries, locations, budget)
    stats = {"requests": len(plan), "succeeded": 0, "rawJobs": 0, "counts": {}, "errors": [], "sources": []}
    rows = []
    if not plan: return rows, stats
    def run(spec):
        try:
            data = _http_json(spec["method"], spec["url"], spec["headers"], spec.get("body"), timeout=spec.get("timeout", 40))
            if isinstance(data, dict) and data.get("error") and not _items(data, spec["list"]):
                if "no results" in str(data["error"]).lower() or "hasn't returned" in str(data["error"]).lower(): return spec, [], None
                raise RuntimeError(str(data["error"])[:140])
            return spec, _items(data, spec["list"]), None
        except Exception as e:
            msg = re.sub(r"https?://\S+", "<url>", str(e))
            for secret in (spec["headers"] or {}).values(): msg = msg.replace(str(secret).replace("Bearer ", ""), "***")
            return spec, [], f"{type(e).__name__}: {msg[:150]}"
    with ThreadPoolExecutor(max_workers=6) as pool:
        for fut in as_completed([pool.submit(run, s) for s in plan]):
            spec, items, err = fut.result()
            if err:
                if len(stats["errors"]) < 12: stats["errors"].append(f"{spec['label']}: {err}")
                continue
            stats["succeeded"] += 1; stats["rawJobs"] += len(items)
            stats["counts"][spec["source"]] = stats["counts"].get(spec["source"], 0) + len(items)
            if spec["label"] not in stats["sources"]: stats["sources"].append(spec["label"])
            for it in items:
                r = _row(spec["source"], spec["label"], it, spec["mode"], spec.get("hint", ""))
                if r: rows.append(r)
    return rows, stats
