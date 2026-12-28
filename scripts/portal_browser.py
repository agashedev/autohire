#!/usr/bin/env python3
"""Persistent, user-controlled browser session for one job portal.
The user signs in directly. No passwords are collected and no access controls are bypassed.
"""
import sys, time, json, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORTALS = {
    "naukri": ("Naukri", "https://www.naukri.com/"),
    "linkedin": ("LinkedIn Jobs", "https://www.linkedin.com/login"),
    "indeed": ("Indeed", "https://secure.indeed.com/auth"),
    "iimjobs": ("IIMJobs", "https://www.iimjobs.com/"),
    "foundit": ("Foundit", "https://www.foundit.in/"),
    "shine": ("Shine", "https://www.shine.com/"),
    "timesjobs": ("TimesJobs", "https://www.timesjobs.com/"),
    "instahyre": ("Instahyre", "https://www.instahyre.com/"),
    "cutshort": ("Cutshort", "https://cutshort.io/"),
    "hirist": ("Hirist", "https://www.hirist.tech/"),
    "wellfound": ("Wellfound", "https://wellfound.com/login"),
    "glassdoor": ("Glassdoor", "https://www.glassdoor.co.in/member/home/index.htm"),
    "remote": ("Remote.co", "https://remote.co/remote-jobs/"),
    "wework": ("We Work Remotely", "https://weworkremotely.com/"),
    "googlejobs": ("Google Jobs", "https://www.google.com/search?q=jobs"),
    "simplyhired": ("SimplyHired", "https://www.simplyhired.com/"),
    "ziprecruiter": ("ZipRecruiter", "https://www.ziprecruiter.com/"),
    "monster": ("Monster", "https://www.monster.com/"),
    "careerbuilder": ("CareerBuilder", "https://www.careerbuilder.com/"),
    "dice": ("Dice", "https://www.dice.com/"),
    "builtin": ("Built In", "https://builtin.com/jobs"),
    "otta": ("Otta / Welcome to the Jungle", "https://www.welcometothejungle.com/"),
    "wellfoundjobs": ("Wellfound Jobs", "https://wellfound.com/jobs"),
    "adzuna": ("Adzuna", "https://www.adzuna.com/"),
    "jooble": ("Jooble", "https://jooble.org/"),
    "jobrapido": ("Jobrapido", "https://www.jobrapido.com/"),
    "jobisjob": ("JobisJob", "https://www.jobisjob.com/"),
    "grabjobs": ("GrabJobs", "https://grabjobs.co/"),
    "jora": ("Jora", "https://www.jora.com/"),
    "jobstreet": ("JobStreet", "https://www.jobstreet.com/"),
    "seek": ("SEEK", "https://www.seek.com.au/"),
    "careers24": ("Careers24", "https://www.careers24.com/"),
    "gulftalent": ("GulfTalent", "https://www.gulftalent.com/"),
    "bayt": ("Bayt", "https://www.bayt.com/"),
    "naukrigulf": ("NaukriGulf", "https://www.naukrigulf.com/"),
    "efinancialcareers": ("eFinancialCareers", "https://www.efinancialcareers.com/"),
    "jobsdb": ("JobsDB", "https://th.jobsdb.com/"),
    "jobthai": ("JobThai", "https://www.jobthai.com/"),
    "workable": ("Workable", "https://apply.workable.com/"),
    "greenhouse": ("Greenhouse Boards", "https://www.greenhouse.io/"),
    "lever": ("Lever Jobs", "https://jobs.lever.co/"),
    "ashby": ("Ashby Jobs", "https://jobs.ashbyhq.com/"),
}


CAPTURE_JS = r"""() => {
  const out=[], seen=new Set();
  for (const a of document.querySelectorAll('a[href]')) {
    const href=a.href; if(!/job|viewjob|\/j\/|listing|vacanc/i.test(href)) continue;
    const key=href.split('?')[0]; if(seen.has(key)) continue;
    const title=((a.innerText||a.getAttribute('aria-label')||a.title||'').trim().split('\n')[0]||'').trim();
    if(title.length<4||title.length>160) continue;
    let card=null, el=a;
    for(let i=0;i<7&&el;i++){ el=el.parentElement; const tx=el&&el.innerText||''; if(tx.length>title.length+25&&tx.length<1300){card=el;break;} }
    seen.add(key); out.push({href, title, card:((card&&card.innerText)||'').slice(0,900)});
    if(out.length>=100) break;
  }
  let detail=null;
  if(/linkedin\.com\/jobs\/view|naukri\.com\/job-listings|foundit\.in\/job|shine\.com\/jobs\/|timesjobs\.com\/job-detail|indeed\.[a-z.]+\/viewjob|iimjobs\.com\/j\//i.test(location.href)){
    const main=document.querySelector('main')||document.body;
    detail={title:((document.querySelector('h1')||{}).innerText||document.title||'').trim(), url:location.href, text:(main.innerText||'').slice(0,18000)};
  }
  return {url:location.href, items:out, detail};
}"""

def main():
    portal_id = (sys.argv[1] if len(sys.argv) > 1 else "").lower()
    if portal_id not in PORTALS:
        raise SystemExit("Unknown portal ID")
    name, url = PORTALS[portal_id]
    profile = ROOT / "portal_profiles" / portal_id
    profile.mkdir(parents=True, exist_ok=True)
    initial_url = sys.argv[2] if len(sys.argv) > 2 else url
    command_file = ROOT / "portal_commands" / f"{portal_id}.json"
    command_file.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        errors=[]
        context=None
        # Prefer bundled Chromium first: branded Chrome/Edge can add platform
        # flags such as --no-sandbox which trigger warnings and occasionally
        # interfere with sign-in flows. Keep sandbox enabled where supported.
        for kwargs in (
            {"headless":False,"viewport":None,"chromium_sandbox":True},
            {"channel":"msedge","headless":False,"viewport":None,"chromium_sandbox":True},
            {"channel":"chrome","headless":False,"viewport":None,"chromium_sandbox":True},
        ):
            try:
                context=p.chromium.launch_persistent_context(str(profile), **kwargs)
                break
            except Exception as exc:
                errors.append(str(exc).splitlines()[0][:300])
        if context is None:
            raise RuntimeError("Could not start a visible browser. " + " | ".join(errors))
        page = context.pages[0] if context.pages else context.new_page()
        status_file = ROOT / "portal_status" / f"{portal_id}.json"
        saved_marker = ROOT / "portal_profiles" / portal_id / ".autohire-profile-saved"
        status_file.parent.mkdir(parents=True, exist_ok=True)
        def update_status():
            try:
                current=context.pages[-1] if context.pages else page
                current_url=current.url or ""
                low=current_url.lower()
                state="unknown"
                detail="Browser is open; sign-in state could not be confirmed"
                if any(x in low for x in ("/login","/signin","/sign-in","/auth")):
                    state="login_required"; detail="Sign-in page is open; complete login/OTP in this browser"
                else:
                    try:
                        body=(current.locator("body").inner_text(timeout=1200) or "").lower()[:12000]
                    except Exception: body=""
                    if any(x in body for x in ("sign out","log out","logout")):
                        state="signed_in"; detail="Signed in — account menu/sign-out text detected"
                        saved_marker.write_text("Authenticated portal profile detected once by AutoHire.\n",encoding="utf-8")
                    elif any(x in low for x in ("/jobs","/job-search","/dashboard","/member/home")) and not any(x in body for x in ("sign in","log in","create account")):
                        state="unknown"; detail="Portal page open; authentication not independently verified"
                if state!="signed_in" and saved_marker.exists() and state=="unknown":
                    state="profile_saved"; detail="Profile saved after a previous detected sign-in; current login not re-verified"
                status_file.write_text(json.dumps({"portal":portal_id,"state":state,"detail":detail,
                    "profileSaved":saved_marker.exists(),"url":current_url,"updatedAt":time.strftime("%Y-%m-%d %H:%M:%S")}),encoding="utf-8")
            except Exception:
                pass
        try:
            try:
                page.goto(initial_url, wait_until="domcontentloaded", timeout=90000)
                print(f"{name}: portal page loaded. Complete sign-in in the visible browser.", flush=True)
            except Exception as exc:
                # A slow/blocked first navigation must NOT terminate the browser window.
                print(f"{name}: browser is open but first page navigation failed: {exc}", flush=True)
                try: page.goto("about:blank", wait_until="load", timeout=10000)
                except Exception: pass
            print(f"{name}: persistent profile at {profile}", flush=True)
            update_status()
            while context.pages:
                update_status()
                if command_file.exists():
                    try:
                        cmd=json.loads(command_file.read_text(encoding="utf-8"))
                        if cmd.get("capture"):
                            # v7.5.60: ONE read of the page the user is currently looking at. No navigation, clicks or scrolling by AutoHire.
                            command_file.unlink(missing_ok=True)
                            cur=context.pages[-1] if context.pages else page
                            payload=cur.evaluate(CAPTURE_JS); payload["requestId"]=cmd["capture"]; payload["portal"]=portal_id
                            outp=ROOT/"portal_captures"/f"{portal_id}.json"; outp.parent.mkdir(parents=True,exist_ok=True)
                            outp.write_text(json.dumps(payload),encoding="utf-8")
                            continue
                        target=cmd.get("url","")
                        command_file.unlink(missing_ok=True)
                        if target.startswith("https://"):
                            active=context.pages[-1] if context.pages else context.new_page()
                            active.goto(target, wait_until="domcontentloaded", timeout=90000)
                    except Exception as exc:
                        print(f"{name}: navigation request failed: {exc}", flush=True)
                time.sleep(1)
        finally:
            try:
                status_file.write_text(json.dumps({"portal":portal_id,"state":"closed","detail":"Portal browser is closed; saved profile remains on disk","updatedAt":time.strftime("%Y-%m-%d %H:%M:%S")}),encoding="utf-8")
            except Exception: pass
            try: context.close()
            except Exception: pass

if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        time.sleep(8)  # leave diagnostic visible long enough when launched manually
        raise
