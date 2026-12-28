#!/usr/bin/env python3
"""Phase 1 — Profile-driven job discovery.

Generates THREE independent query groups from the candidate profile (not one
flat list), queries public employer ATS feeds through a single bounded pass, dedups by canonical URL, and
tags each posting with JD source quality (full / partial / none) per §6.

Query groups:
  1. Primary titles      — exact + seniority variants from searchTitleSynonyms.
  2. Functional equivalents — role-family synonyms (Head of Service Delivery, etc.).
  3. Industry-specific   — derived from industryExperience (Insurance Ops Head, etc.).

Multi-location: preferences.locations or geography inferred from the resume.
Remote/hybrid/onsite captured separately. Original posting date + discovery date
recorded. Duplicates detected across portals (canonical URL).
"""
import json, os, re, time, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ATS/board hosts whose JD pages are fetchable as a full JD vs snippet-only
FULL_JD_HOSTS = {"lever.co", "greenhouse.io", "greenhouse.com", "ashbyhq.com",
                 "smartrecruiters.com", "myworkdayjobs.com", "taleo.net",
                 "icims.com", "jobvite.com", "successfactors.com", "brassring.com",
                 "clearcompany.com"}
SNIPPET_HOSTS = {"linkedin.com", "naukri.com", "indeed.com", "iimjobs.com",
                 "glassdoor.com", "glassdoor.co.in", "foundit.in", "monster.com",
                 "monsterindia.com", "shine.com", "timesjobs.com", "adzuna.",
                 "jooble.", "instahyre.com"}

# Direct-posting URL patterns (individual listings, NOT index/search pages).
POSTING_PATTERNS = [
    # big boards — individual-listing paths only
    re.compile(r'linkedin\.com/jobs/view/', re.I),
    re.compile(r'naukri\.com/job-listings/', re.I),
    re.compile(r'\bindeed\.com/(viewjob|rc/clk)', re.I),
    re.compile(r'glassdoor\.[\w.]+/(job-listing|JobListing)/', re.I),
    re.compile(r'\biimjobs\.com/jobs?/', re.I),
    re.compile(r'\bapplytoes\.com/job/', re.I),
    re.compile(r'\bfoundit\.in/job-listings/', re.I),
    re.compile(r'\bmonster(india)?\.com/job-detail/', re.I),
    re.compile(r'\bshine\.com/jobs/', re.I),
    re.compile(r'\btimesjobs\.com/job-detail/', re.I),
    re.compile(r'\badzuna\.[\w.]+/(j/[A-Za-z0-9]|jobs/details/)', re.I),
    re.compile(r'\bjooble\.[\w.]+/job/[-A-Za-z0-9]', re.I),
    re.compile(r'\binstahyre\.com/(jobs|job)/[A-Za-z0-9]', re.I),
    # ATS / career-site hosts with a full JD page
    re.compile(r'jobs\.lever\.co/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'(boards\.|job-boards\.)?greenhouse\.(com|io)/[^/]+/jobs/\d+', re.I),
    re.compile(r'jobs\.ashbyhq\.com/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'remoteok\.com/remote-jobs/', re.I),
    re.compile(r'jobicy\.com/jobs/', re.I),
    re.compile(r'careers\.smartrecruiters\.com/[^/]+/[0-9a-f-]{8,}', re.I),
    re.compile(r'myworkdayjobs\.com/.+/job/', re.I),
    re.compile(r'\b(taleo\.net|icims\.com|jobvite\.com|successfactors\.com|brassring\.com|clearcompany\.com)/', re.I),
    # generic direct-posting slug on a careers/jobs subdomain:
    #   jobs.<co>.com/job/<slug>, careers.<co>.com/.../job/<slug>  (catches company
    #   career sites like jobs.boehringer-ingelheim.com/job/Mumbai-Head-...)
    re.compile(r'/job/[A-Za-z0-9][A-Za-z0-9_-]{5,}', re.I),
    re.compile(r'/careers/[^?]*?/job/[A-Za-z0-9_-]{4,}', re.I),
    re.compile(r'/(jobs|job-openings|vacancies)/[A-Za-z0-9][A-Za-z0-9_-]{5,}', re.I),
    re.compile(r'/job-details?/[A-Za-z0-9][A-Za-z0-9_-]{4,}', re.I),
]
# Index / search-aggregation / non-posting pages to drop even if an accept
# pattern above would otherwise match.
REJECT_PATTERNS = [
    re.compile(r'google\.com/(goto|search)', re.I),
    re.compile(r'linkedin\.com/jobs/[^v]', re.I),          # /jobs/<kw>-jobs index
    re.compile(r'linkedin\.com/in/', re.I),                # profile pages, not postings
    re.compile(r'naukri\.com/[^j].*jobs', re.I),           # /<kw>-jobs index
    re.compile(r'naukri\.com/job-listings/?$', re.I),
    re.compile(r'glassdoor\.\w+/(Reviews|Company|Profile|Interview|forum)', re.I),
    re.compile(r'glassdoor\.[\w.]+/Job/', re.I),            # /Job/<kw>-jobs-SRCH index pages
    re.compile(r'\bindeed\.com/(companies|cmp/|career-guide|career-advice)', re.I),
    re.compile(r'\bindeed\.\w+/(q-|jobs/)', re.I),         # /q-...-jobs index, /jobs/ index
    re.compile(r'\bfoundit\.in/search/', re.I),
    re.compile(r'\b(ambitionbox|careerjet)\.', re.I),  # aggregators (index pages)
    re.compile(r'/jobs/[^v].*-jobs(?:[/?]|$)', re.I),      # /jobs/<kw>-jobs index pages
]

DEFAULT_LOCATIONS = ["India", "Delhi NCR", "Mumbai", "Bangalore", "Hyderabad", "Pune", "Chennai", "Kolkata", "Ahmedabad", "remote"]

def _is_posting(url: str) -> bool:
    if not url: return False
    if any(p.search(url) for p in REJECT_PATTERNS): return False
    return any(p.search(url) for p in POSTING_PATTERNS)

def _source_quality(url: str, host: str) -> str:
    h = (host or "").lower()
    u = (url or "").lower()
    if any(f in h or f in u for f in FULL_JD_HOSTS): return "full"
    if any(s in h or s in u for s in SNIPPET_HOSTS): return "partial"
    return "partial"

def _canonical(url: str) -> str:
    """Strip tracking query params for dedup."""
    p = urllib.parse.urlparse(url)
    return f"{p.netloc}{p.path}".lower().rstrip("/")

def web_search(query: str, num: int = 500) -> list:
    from candidate_profile import zai_function
    arr = zai_function("web_search", {"query": query, "num": max(num,2000)})
    return arr if isinstance(arr, list) else []

def build_query_groups(profile: dict) -> dict:
    """Derive the three query groups + locations from the CAREER GRAPH (domain-agnostic).

    Replaces the v1 hardcoded family expansion (insurance->'Head of Insurance
    Operations', bpo->'BPO Operations Director', ...) with graph-derived titles:
    equivalents come from trajectoryProfile.naturalNextSteps + likelyLateral, and
    industry queries are generic combos of domainAccumulation x role family.
    """
    inf = profile.get("inferences", {})
    prefs = profile.get("preferences", {})
    facts = profile.get("facts", {})
    graph = facts.get("careerGraph", {}) or {}
    computed = graph.get("computed", {}) or {}

    syns = inf.get("searchTitleSynonyms", []) or []
    fams = [r["name"] for r in inf.get("roleFamilies", [])] or []
    inds = ([d["industry"] for d in computed.get("domainAccumulation", [])]
            or [i["industry"] for i in inf.get("industryExperience", [])] or [])
    sen = (inf.get("seniority") or "").lower()
    traj = inf.get("trajectoryProfile", {}) or {}

    # Group 1 — primary titles (from searchTitleSynonyms; add seniority variants for mid-level)
    primary = list(dict.fromkeys(syns + ([f"Senior {s}" for s in syns] if "mid" in sen else [])))

    # Group 2 — functional equivalents / natural next steps (graph-derived, NOT hardcoded)
    equivalents = list(dict.fromkeys(
        (traj.get("naturalNextSteps", []) or []) + (traj.get("likelyLateral", []) or []) + fams))

    # Group 3 — industry-specific (generic combos from domain accumulation x role family)
    industry = []
    top_fam = fams[0] if fams else ""
    for ind in inds[:4]:
        if top_fam:
            industry.append(f"{ind} {top_fam}")
            industry.append(f"{ind} Head of {top_fam}")
        else:
            industry.append(f"{ind} Head")
    industry = list(dict.fromkeys(industry))

    # fallbacks if profile was thin (domain-agnostic — no BPO assumptions)
    if not primary: primary = syns or fams or ["Manager"]
    if not equivalents: equivalents = fams or ["Senior Manager", "Lead"]
    if not industry: industry = [f"{ind} Manager" for ind in inds] or ["Manager"]

    locations = prefs.get("locations") or DEFAULT_LOCATIONS
    return {"primary": primary, "equivalents": equivalents, "industry": industry, "locations": locations}

def _candidate_title_gate(job: dict, profile: dict) -> bool:
    """Avoid spending JD-fetch/evaluation calls on obviously unrelated or junior roles."""
    title=(job.get("title") or "").lower()
    inf=profile.get("inferences",{}) or {}
    groups=build_query_groups(profile)
    role_titles=(groups.get("primary",[])+groups.get("equivalents",[])+groups.get("industry",[]))
    stop={"director","senior","associate","assistant","vice","president","head","chief","officer","manager","global","india","operations","operation","jobs","job","of","and","the"}
    role_tokens={w.lower() for phrase in role_titles for w in re.findall(r"[a-zA-Z]{3,}",phrase) if w.lower() not in stop}
    # Preserve core operational-family tokens as a fallback where LLM title synonyms are sparse.
    role_tokens.update({
        "operations","operation","operational","delivery","customer","experience","success",
        "transformation","bpo","bpm","contact","center","centre","sales","revenue","service",
        "support","care","client","clients","account","accounts","commercial","business",
        "process","processes","excellence","continuous","improvement","workforce","vendor",
        "partner","partners","fulfillment","fulfilment","distribution","supply","chain",
        "strategy","enablement","growth","inside","telesales","call","contact","shared",
        "services","service","customer","journey","retention","engagement","onboarding",
        "experience","cx","success","recovery","collections","quality","governance",
        "transition","transformation","automation","outsourcing","managed"
    })
    # Expand common title equivalents that are not lexical matches for the
    # candidate's exact resume titles (e.g. Client Services vs Customer Ops).
    synonym_groups = [
        {"customer","client","clients","account","accounts","consumer"},
        {"experience","cx","success","support","service","services","care","engagement"},
        {"operations","operation","operational","delivery","fulfillment","fulfilment","process","processes"},
        {"sales","revenue","commercial","growth","telesales","inside","business"},
        {"transformation","excellence","improvement","automation","enablement","strategy"},
        {"contact","center","centre","call","workforce","vendor","partner","outsourcing","managed"}
    ]
    for group in synonym_groups:
        if role_tokens & group:
            role_tokens.update(group)
    title_tokens={w.lower() for w in re.findall(r"[a-zA-Z]{3,}",title)}
    family_match=bool(title_tokens & role_tokens)
    if not family_match:return False
    # Exclude specialist technical titles when the candidate's profile is not
    # primarily in engineering/architecture; generic "operations" must not pull
    # in unrelated solution-architect and software roles.
    role_blob=" ".join(role_titles).lower()
    technical_exclusions={"architect","software","developer","programmer","devops","data scientist","machine learning","cybersecurity","network engineer","solutions architect"}
    candidate_is_technical=any(x in role_blob for x in ("software engineer","solutions architect","engineering director","technology architect","devops"))
    if not candidate_is_technical and any(x in title for x in technical_exclusions):
        return False
    seniority=str(inf.get("seniority") or "").lower()
    senior_words={"director","head","vp","vice","president","chief","coo","officer","executive","general","gm","managing","avp","svp","regional","country","global","lead"}
    if any(x in seniority for x in ("director","vp","head","executive","c-level","chief")):
        return bool(title_tokens & senior_words)
    return True

def search_jobs(profile: dict, per_group: int = 3, locations: list | None = None,
                on_progress=None, return_stats: bool = False, pool_out: list | None = None, resume_text: str = ""):
    """Run one bounded pass over public employer ATS feeds.

    The provider scans the configured Greenhouse, Lever and Ashby boards once,
    then returns candidate-query-relevant postings. This avoids repeating the
    entire employer-feed scan for every title synonym.
    """
    from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
    CONCURRENCY = 1
    groups = build_query_groups(profile)
    locs = locations or groups["locations"]
    gorder = {"primary": 0, "equivalents": 1, "industry": 2}
    all_titles = list(dict.fromkeys(groups["primary"] + groups["equivalents"] + groups["industry"]))
    # One full feed scan, with all inferred title families represented in the query.
    broad_query = " | ".join(all_titles[:60]) + " jobs " + " ".join(locs[:8])
    queries = [("combined", broad_query)] if broad_query.strip() else [("combined", "senior operations jobs India")]
    total=len(queries); seen={}; done=0; fails=0; successful_calls=0; raw_results=0; rejected_urls=0
    errors=[]; quota_stop=False; next_index=0
    def _run(item):
        gname,q=item
        try:return gname,q,web_search(q,num=500),None
        except Exception as e:return gname,q,[],str(e)
    ex=ThreadPoolExecutor(max_workers=CONCURRENCY)
    pending={}
    try:
        while next_index < total and len(pending)<CONCURRENCY:
            f=ex.submit(_run,queries[next_index]);pending[f]=queries[next_index];next_index+=1
        while pending:
            finished,_=wait(tuple(pending),return_when=FIRST_COMPLETED)
            for fut in finished:
                pending.pop(fut,None)
                gname,q,results,err=fut.result();done+=1
                if err:
                    fails+=1
                    if len(errors)<3:errors.append(err[:300])
                    if "429" in err or "quota" in err.lower() or "rate limit" in err.lower():
                        quota_stop=True
                else:
                    successful_calls+=1;raw_results+=len(results)
                    for r in results:
                        url=r.get("url") or ""
                        # Licensed job-search APIs (Google Jobs/JSearch) return specific postings whose URLs
                        # (e.g. indeed.com/viewjob?jk=..., naukri.com/job-listings-...) the scraped-search URL
                        # patterns would wrongly reject, so trust their provenance.
                        trusted_api=str(r.get("source","")).startswith(("serpapi","jsearch","searchapi","rapidapi","apify")) and str(url).startswith("http")
                        if not trusted_api and not _is_posting(url):rejected_urls+=1;continue
                        canon=_canonical(url)
                        if canon in seen:continue
                        host=r.get("host_name") or urllib.parse.urlparse(url).netloc
                        raw=(r.get("name") or "").strip();parts=re.split(r'\s+[-·|]\s+',raw)
                        ttl=(r.get("title") or parts[0] or raw or "Job posting").strip()
                        co=(r.get("company") or (parts[1] if len(parts)>1 else "") or r.get("source") or host).strip()
                        seen[canon]={"url":url,"title":ttl,"company":co,"snippet":(r.get("snippet") or "").strip(),
                            "host":host,"sourceQuality":_source_quality(url,host),"sourceAttribution":r.get("sourceAttribution") or r.get("source") or host,"group":gname,"query":q,
                            "postedAt":r.get("published_date") or r.get("posted_date") or "",
                            "location":r.get("location") or "","portal":r.get("portal") or "",
                            "applyOptions":r.get("applyOptions") or None,"prefetchedJD":r.get("prefetchedJD") or "","salary":r.get("salary") or "",
                            "discoveredAt":time.strftime("%Y-%m-%dT%H:%M:%S%z")}
                if on_progress:
                    try:on_progress(done,total,err is None,fails)
                    except Exception:pass
            if quota_stop:break
            while next_index<total and len(pending)<CONCURRENCY:
                f=ex.submit(_run,queries[next_index]);pending[f]=queries[next_index];next_index+=1
    finally:
        # Cancel anything not yet started; never block the UI waiting on a full queue.
        for f in pending:f.cancel()
        ex.shutdown(wait=False,cancel_futures=True)
    # v7.5.58: jobs imported from the user's own portal alert e-mails / pasted links join the same pipeline
    try:
        from alert_import import load_imported
        for r in load_imported():
            c=_canonical(r["url"])
            if c in seen: continue
            seen[c]={"url":r["url"],"title":r["title"],"company":r.get("company",""),"snippet":r.get("snippet",""),"host":r.get("host",""),
                     "sourceQuality":"partial","sourceAttribution":("Portal capture (" if r.get("source")=="portal_capture" else "Portal alert (")+(r.get("portal") or "email")+")","group":"imported","query":"",
                     "prefetchedJD":r.get("prefetchedJD",""),"postedAt":r.get("postedAt",""),"discoveredAt":time.strftime("%Y-%m-%dT%H:%M:%S"),"location":r.get("location",""),"portal":r.get("portal","")}
    except Exception: pass
    jobs=list(seen.values())
    # v7.5.56: drop career-hub / landing pages that slipped through URL detection (they scored 0 and
    # wasted an LLM call each), before ranking.
    from ranking import is_non_posting_title, profile_query_terms, bm25_scores, dedupe_cross_source
    landing=[j for j in jobs if is_non_posting_title(j.get("title"))]
    if landing:
        jobs=[j for j in jobs if not is_non_posting_title(j.get("title"))]
    landing_filtered=len(landing)
    # v7.5.59: location PRIORITIES (remote-from-India / hybrid / preferred cities first). Abroad on-site roles are dropped
    # before evaluation (saves quota); abroad REMOTE roles are kept but flagged "confirm with recruiter" and capped in share.
    loc_dropped=[]
    if os.environ.get("AUTOHIRE_LOCATION_PREFILTER","1")!="0":
        import location_pref as _lp
        _prefs=_lp.load_prefs(); _kept=[]
        for _j in jobs:
            _c=_lp.classify(_j.get("location",""),_j.get("title",""),_j.get("snippet",""),_prefs)
            _j["locationTier"]=_c["tier"]; _j["locationFit"]=_c["fit"]
            (_kept if _lp.keep_by_policy(_c,_prefs) else loc_dropped).append(_j)
        jobs=_kept
    discovered_before_role_gate=len(jobs)
    # Never discard a posting solely because its title uses a different
    # leadership vocabulary. Rank the entire discovered pool and let the JD
    # evaluator plus eligibility gates make the final decision.
    role_gate_rejected=0
    groups_for_rank=build_query_groups(profile)
    target_phrases=groups_for_rank["primary"]+groups_for_rank["equivalents"]+groups_for_rank["industry"]
    target_tokens={w.lower() for phrase in target_phrases for w in re.findall(r"[a-zA-Z]{3,}",phrase)}
    leadership_tokens={"director","head","chief","officer","vp","vice","president","avp","svp","regional","country","global","general","manager","lead"}
    function_tokens={"operations","operational","delivery","customer","client","service","services","experience","success","support","care","sales","revenue","commercial","business","transformation","process","bpo","bpm","contact","center","workforce","quality","governance","enablement","collections","distribution","retail","telecom","insurance","healthcare"}
    def _candidate_relevance(row):
        title=(row.get("title") or "").lower()
        snippet=(row.get("snippet") or "").lower()
        toks=set(re.findall(r"[a-zA-Z]{3,}",title))
        exact=sum(1 for phrase in target_phrases if phrase.lower() in title)
        target_overlap=len(toks & target_tokens)/max(1,len(toks))
        function_overlap=len(toks & function_tokens)
        seniority=sum(1 for t in leadership_tokens if t in toks)
        # Seniority is a preference, not a hard exclusion; transferable
        # functional roles remain in the candidate pool for JD evaluation.
        return (exact*4 + target_overlap*3 + min(function_overlap,5)*0.7 +
                min(seniority,3)*0.35 + (1 if row.get("sourceQuality")=="full" else 0) +
                min(sum(1 for t in target_tokens if t in snippet),8)*0.08)
    # Hard-coded ops/BPO vocabulary only applies when this candidate actually targets those functions.
    if not (target_tokens & function_tokens):
        function_tokens=set()
    for row in jobs:
        row["_discoveryRank"]=round(_candidate_relevance(row),4)
    # v7.5.56: BM25 of title+description snippet vs terms derived from the candidate profile. Blended
    # in so strong jobs with unusual titles are no longer ranked out before the LLM sees them.
    try:
        bm=bm25_scores([(r.get("title",""),r.get("snippet","")) for r in jobs],
                       profile_query_terms(profile,extra_phrases=target_phrases))
        for row,s in zip(jobs,bm):
            row["_bm25"]=round(s,4); row["_discoveryRank"]=round(row["_discoveryRank"]+6*s,4)
    except Exception:
        pass
    jobs,dup_dropped=dedupe_cross_source(jobs)
    if os.environ.get("AUTOHIRE_LOCATION_PREFILTER","1")!="0":
        import location_pref as _lp2
        for _j in jobs: _j["_discoveryRank"]=round(_j.get("_discoveryRank",0)+_lp2.TIER_BONUS.get(_j.get("locationTier",2),0),4)
    provider_stats={}
    try:
        import candidate_profile
        provider_stats=getattr(candidate_profile.zai_function,"last_stats",{}) or {}
    except Exception:
        provider_stats={}
    stats={"queriesAttempted":total,"queriesCompleted":done,"queriesSucceeded":successful_calls,
        "queriesFailed":fails,"rawResults":raw_results,"directPostingsAccepted":len(jobs),
        "nonPostingLinksFiltered":rejected_urls,"landingPagesFiltered":landing_filtered,"outsideCountryPrefiltered":len(loc_dropped),"crossSourceDuplicatesDropped":dup_dropped,"roleGateRejected":role_gate_rejected,"discoveredBeforeRoleGate":discovered_before_role_gate,"quotaStoppedEarly":quota_stop,
        "queriesNotRun":max(0,total-done),"sampleErrors":errors,"providerStats":provider_stats}
    search_jobs.last_stats=stats
    jobs.sort(key=lambda row: row.get("_discoveryRank",0),reverse=True)
    discovered=len(jobs)
    try:                                    # v7.5.62: keep the whole discovered pool for the free Keyword / Role searches
        from quick_search import save_pool
        if pool_out is not None: pool_out.extend(jobs)
        save_pool(jobs)
    except Exception: pass
    # Evaluate a materially wider pool. The former hard cap of 30 caused
    # discovery to be mistaken for market coverage and hid relevant vacancies.
    # Eligibility and the 60-point apply threshold remain unchanged.
    evaluation_limit=max(50,min(int(os.environ.get("AUTOHIRE_EVALUATION_SHORTLIST","100")),500))
    prefiltered=0
    if resume_text and os.environ.get("AUTOHIRE_SMART_PREFILTER","1")!="0":
        # v7.5.64: skip jobs that are clearly unrelated (no title similarity to anything you have done AND almost no shared keywords)
        # so the AI's time goes to plausible jobs. Conservative on purpose; set AUTOHIRE_SMART_PREFILTER=0 to disable.
        try:
            import quick_search as _qs
            _cand=_qs.cand_profile(resume_text,[])
            def _plausible(r):
                res=_qs.ats_score(r,r.get("snippet",""),_cand,min_terms=1)
                t_ok=_qs._best_title(str(r.get("title","")),_cand["designations"])[0]>=30 if _cand["designations"] else True
                return t_ok or (res is not None and len(res["matched"])>=2)
            from fit_gates import Gate as _Gate
            _g=_Gate(resume_text,os.environ.get("AUTOHIRE_SENIORITY","match"))
            kept=[r for r in jobs if not _g.reject(r.get("title",""),r.get("snippet","")) and _plausible(r)]
            stats["belowLevelSkipped"]=_g.counts["below your level"]; stats["otherFieldSkipped"]=_g.counts["different field of work"]
            if len(kept)>=max(60,int(0.15*len(jobs))):          # never let the filter empty the list
                prefiltered=len(jobs)-len(kept); jobs=kept
        except Exception: pass
    stats["unrelatedSkippedBeforeAI"]=prefiltered
    if os.environ.get("AUTOHIRE_LOCATION_PREFILTER","1")!="0":
        import location_pref as _lp3
        jobs=_lp3.shortlist(jobs,evaluation_limit)      # abroad roles capped at ~25% of slots
    else: jobs=jobs[:evaluation_limit]
    stats["evaluationShortlist"]=len(jobs)
    stats["evaluationLimit"]=evaluation_limit
    stats["shortlistedOut"]=discovered-len(jobs)
    return (jobs,stats) if return_stats else jobs

search_jobs.last_stats = {}

# ── CLI ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    from candidate_profile import derive_profile
    rp = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "data" / "resume_shruti.txt")
    text = Path(rp).read_text(errors="replace")
    prof = derive_profile(text)
    jobs = search_jobs(prof, per_group=3, locations=["India", "Delhi NCR", "Mumbai"])
    print(json.dumps({"queries_groups": build_query_groups(prof), "jobs_found": len(jobs), "jobs": jobs[:10]}, indent=2, ensure_ascii=False))
