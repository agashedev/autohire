#!/usr/bin/env python3
"""One-click, read-only health check for AutoHire discovery sources.
Runs on the user's Windows PC so endpoint reachability is measured from that network.
Does not log into portals, bypass access controls, or submit applications.
"""
import os,sys,json,time,csv,urllib.request,urllib.parse,urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate_profile as cp

TIMEOUT=8
UA="AutoHireSourceHealthCheck/1.0 (read-only public job feed diagnostics)"
def get_json(url,method="GET",body=None):
    data=json.dumps(body).encode() if body is not None else None
    req=urllib.request.Request(url,data=data,method=method,headers={
        "User-Agent":UA,"Accept":"application/json",
        **({"Content-Type":"application/json"} if data else {})
    })
    with urllib.request.urlopen(req,timeout=TIMEOUT) as r:
        raw=r.read(8_000_000)
        return r.status,json.loads(raw.decode("utf-8","replace"))
def record(name,kind,url,status,code=None,count=None,detail=""):
    return {"source":name,"type":kind,"url":url,"status":status,
            "http_status":code,"jobs_returned":count,"detail":detail,
            "checked_at":time.strftime("%Y-%m-%d %H:%M:%S")}
def main():
    tasks=[]; portals=[]
    for vendor,slugs in cp._ATS_BOARDS.items():
        for slug in slugs:
            if vendor=="greenhouse": url=f"https://boards-api.greenhouse.io/v1/boards/{urllib.parse.quote(slug)}/jobs?content=true"
            elif vendor=="lever": url=f"https://api.lever.co/v0/postings/{urllib.parse.quote(slug)}?mode=json"
            else: url=f"https://api.ashbyhq.com/posting-api/job-board/{urllib.parse.quote(slug)}?includeCompensation=true"
            tasks.append((vendor.title()+":"+slug,"Employer ATS",url,vendor))
    aggs=[("RemoteOK","https://remoteok.com/api","remoteok"),("Jobicy","https://jobicy.com/api/v2/remote-jobs?count=200","jobicy"),("Remotive","https://remotive.com/api/remote-jobs?limit=200","remotive"),("Arbeitnow Germany","https://www.arbeitnow.com/api/job-board-api","arbeitnow"),("Arbeitnow UK","https://www.arbeitnow.co.uk/api/job-board-api","arbeitnow")]
    for offset in range(0,200,20): aggs.append((f"Himalayas page {offset//20+1}",f"https://himalayas.app/jobs/api?limit=20&offset={offset}","himalayas"))
    app_id=os.getenv("ADZUNA_APP_ID","").strip(); app_key=os.getenv("ADZUNA_APP_KEY","").strip()
    if app_id and app_key:
        q=urllib.parse.urlencode({"app_id":app_id,"app_key":app_key,"results_per_page":1,"what":"director operations","where":"India","content-type":"application/json"})
        aggs.append(("Adzuna","https://api.adzuna.com/v1/api/jobs/in/search/1?"+q,"adzuna"))
    jooble_key=os.getenv("JOOBLE_API_KEY","").strip()
    if jooble_key:
        domain=os.getenv("JOOBLE_API_DOMAIN","in.jooble.org").strip() or "in.jooble.org"
        aggs.append(("Jooble",f"https://{domain}/api/{urllib.parse.quote(jooble_key)}","jooble"))
    for name,url,kind in aggs: tasks.append((name,"Aggregator",url,kind))
    portals=["Naukri","LinkedIn","Indeed","IIMJobs","foundit","Shine","TimesJobs","Instahyre","Cutshort","Hirist","Wellfound","Glassdoor","ZipRecruiter","Monster","CareerBuilder","Dice","Built In","Welcome to the Jungle / Otta","Jora","JobStreet","SEEK","GulfTalent","Bayt","NaukriGulf","eFinancialCareers","JobsDB","Careers24","Workable hosted career sites"]
    def probe(task):
        name,kind,url,source=task
        try:
            if source=="jooble": code,data=get_json(url,"POST",{"keywords":"director operations","location":"India","page":1,"ResultOnPage":10})
            else: code,data=get_json(url)
            if source=="greenhouse" or source=="ashby": items=data.get("jobs",[]) if isinstance(data,dict) else []
            elif source=="lever": items=data if isinstance(data,list) else []
            elif source=="remoteok": items=data[1:] if isinstance(data,list) and data and isinstance(data[0],dict) and "legal" in data[0] else data
            elif source in ("jobicy","remotive","himalayas"): items=data.get("jobs",[]) if isinstance(data,dict) else data if isinstance(data,list) else []
            elif source=="arbeitnow": items=data.get("data",[]) if isinstance(data,dict) else []
            elif source=="adzuna": items=data.get("results",[]) if isinstance(data,dict) else []
            else: items=data.get("jobs",[]) if isinstance(data,dict) else []
            return record(name,kind,url,"Reachable — jobs returned" if items else "Reachable — zero jobs",code,len(items))
        except urllib.error.HTTPError as e: return record(name,kind,url,"HTTP blocked/error",e.code,None,str(e)[:240])
        except Exception as e: return record(name,kind,url,"Connection/parse error",None,None,f"{type(e).__name__}: {e}"[:240])
    print(f"AutoHire source health check: {len(tasks)} public endpoints; 12 parallel checks; {TIMEOUT}s timeout each.",flush=True)
    rows=[]
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures=[pool.submit(probe,t) for t in tasks]
        for n,f in enumerate(as_completed(futures),1):
            row=f.result(); rows.append(row)
            print(f"[{n}/{len(tasks)}] {row['status']}: {row['source']} ({row.get('jobs_returned','—')} jobs)",flush=True)
    for name in portals: rows.append(record(name,"Portal","","Not integrated — authorised search connector required"))
    if not app_id or not app_key: rows.append(record("Adzuna","Aggregator","","API key required"))
    if not jooble_key: rows.append(record("Jooble","Aggregator","","API key required"))
    out=ROOT/"reports"; out.mkdir(exist_ok=True); stamp=time.strftime("%Y%m%d-%H%M%S")
    jp=out/f"source-health-{stamp}.json"; cpth=out/f"source-health-{stamp}.csv"
    rows.sort(key=lambda r:(r["type"],r["source"]))
    jp.write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding="utf-8")
    with cpth.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(f"\nChecked {len(tasks)} public endpoints. Portal destinations are listed as not integrated; no login/scraping attempted.",flush=True)
    print(f"Reports saved:\n{jp}\n{cpth}",flush=True)
if __name__=="__main__": main()
