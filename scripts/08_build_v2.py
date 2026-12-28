#!/usr/bin/env python3
"""AutoHire v2 — enhanced single-file HTML tool.

Tabs: Jobs (expanded filters) | My Resume (upload + client-side re-rank) |
CV Help (tailored bullets + cover letter) | Interview Prep (questions + answers).
Reuses the 50 evaluated jobs from data/ranked_jobs.json (current as of today).
"""
import json, re, html
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "download" / "AutoHire.html"

JOBS = json.loads((DATA / "ranked_jobs.json").read_text())

# ---- clean garbage job titles -------------------------------------------------
# Two source rows (Pingidentity, Neweratech) shipped with the parsed title "Jobs" — a
# fetch artifact. Derive a real title from the snippet, or fall back to a sensible label,
# so the tailored CV never says "targeting the Jobs role".
_TITLE_RE = re.compile(r"\b(VP|Vice President|Director|Senior Director|Head|Manager|Senior Manager|Lead|Specialist|Analyst|Customer Experience Operations|Service Delivery|Operations|Collections|Retention|Sales|Agency Development)\b", re.I)
def _clean_title(j):
    t = (j.get("title") or "").strip()
    if t and not re.fullmatch(r"(jobs?|untitled|n/?a)", t, re.I) and len(t) >= 4:
        return t
    snip = (j.get("snippet") or "")
    m = _TITLE_RE.search(snip)
    if m:
        # take up to the first sentence-ending punctuation or newline, then first 6 words
        frag = snip[m.start():].split("\n")[0]
        frag = re.split(r"[.!|]", frag)[0]
        words = re.findall(r"[A-Za-z][A-Za-z ,&/\-]*", frag)
        cand = " ".join(words).strip(" ,&/-")
        # keep it tight — at most 6 words / 48 chars
        cand_words = cand.split()
        if len(cand_words) > 6:
            cand = " ".join(cand_words[:6])
        if 4 <= len(cand) <= 48:
            return cand
    return "Operations Role"
for _j in JOBS:
    _j["title"] = _clean_title(_j)

# ---- derive workType / function / seniority per job -------------------------
def work_type(j):
    blob = f"{j.get('locationHint','')} {j.get('snippet','')} {j.get('title','')} {j.get('summary','')}".lower()
    if re.search(r"\bremote\b|work from home|wfh|anywhere", blob): return "Remote"
    if re.search(r"\bhybrid\b", blob): return "Hybrid"
    return "Onsite"

def function(j):
    rf = (j.get("roleFamilyActual") or "").lower()
    t = (j.get("title") or "").lower()
    blob = f"{rf} {t}"
    if "bpo" in blob or "bpm" in blob or "contact center" in blob or "call center" in blob: return "BPO / Contact Center"
    if "customer experience" in blob or "cx" in blob: return "Customer Experience"
    if "customer service" in blob or "customer care" in blob or "customer success" in blob: return "Customer Service"
    if "service delivery" in blob or "delivery" in blob: return "Service Delivery"
    if "transformation" in blob or "transition" in blob: return "Business Transformation"
    if "operations" in blob or "ops" in blob: return "Operations"
    return "Other"

def seniority(j):
    t = (j.get("title") or "")
    tl = t.lower()
    if re.search(r"\bvp\b|vice president", tl): return "VP"
    if re.search(r"\bchief\b|c[a-z]o\b", tl): return "C-Level"
    if re.search(r"senior director", tl): return "Senior Director"
    if re.search(r"associate director", tl): return "Associate Director"
    if re.search(r"\bhead\b", tl): return "Head"
    if re.search(r"general manager|\bgm\b", tl): return "GM"
    if re.search(r"director", tl): return "Director"
    return "Other"

def location(j):
    loc = (j.get("locationHint") or "").strip()
    if loc: return loc
    blob = f"{j.get('snippet','')} {j.get('summary','')}"
    m = re.search(r"\b(Bengaluru|Bangalore|Mumbai|Delhi|Noida|Gurugram|Gurgaon|Hyderabad|Chennai|Pune|Mohali|Kochi|Ahmedabad|India|Remote|United States|US|UK|Singapore|Manila|Philippines)\b", blob, re.I)
    return m.group(1) if m else "Not specified"

for j in JOBS:
    j["workType"] = work_type(j)
    j["function"] = function(j)
    j["seniority"] = seniority(j)
    j["location"] = location(j)

# distinct filter values
locations = sorted(set(j["location"] for j in JOBS if j["location"] != "Not specified"))
functions = sorted(set(j["function"] for j in JOBS))
seniorities = ["VP","C-Level","Senior Director","Associate Director","Head","GM","Director","Other"]
seniorities = [s for s in seniorities if s in set(j["seniority"] for j in JOBS)]

PROFILE = {
    "name": "Srikant Kollu",
    "targetRole": "Senior Operations Leadership — BPO/BPM, CX, Customer Success, Sales Operations, Business Transformation",
    "experience": "21+ years",
    "current": "Leading 200+ BPO professionals supporting US/UK operations",
    "skills": ["BPO & Contact Center operations","P&L management","Workforce planning","SLA/KPI governance",
               "AI/GenAI automation","Digital transformation","Site leadership","Multi-location operations",
               "Customer experience (CX)","Quality & training","Stakeholder management","Budget & forecasting"],
}

JOBS_JSON = json.dumps(JOBS, ensure_ascii=False)
PROFILE_JSON = json.dumps(PROFILE, ensure_ascii=False)
LAST_REFRESHED = date.today().isoformat()

# v3: tailored resumes (AI-generated, human-sounding) + interview Q&A seed
TAILORED = []
if (DATA / "tailored_resumes.json").exists():
    TAILORED = json.loads((DATA / "tailored_resumes.json").read_text())
ISEED = []
if (DATA / "interview_seed.json").exists():
    ISEED = json.loads((DATA / "interview_seed.json").read_text())
IANSWERS = {}
if (DATA / "interview_answers.json").exists():
    IANSWERS = json.loads((DATA / "interview_answers.json").read_text())
COMPANY_BRIEFS = {}
if (DATA / "company_briefs.json").exists():
    COMPANY_BRIEFS = json.loads((DATA / "company_briefs.json").read_text())
TAILORED_JSON = json.dumps(TAILORED, ensure_ascii=False)
ISEED_JSON = json.dumps(ISEED, ensure_ascii=False)
COMPANY_BRIEFS_JSON = json.dumps(COMPANY_BRIEFS, ensure_ascii=False)
IANSWERS_JSON = json.dumps(IANSWERS, ensure_ascii=False)

HTML_DOC = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AutoHire — AI Job Search Tool</title>
<style>
:root{
  --bg:#0f172a; --card:#1e293b; --card2:#273449; --border:#334155;
  --text:#e2e8f0; --muted:#94a3b8; --accent:#38bdf8; --accent2:#818cf8;
  --green:#4ade80; --yellow:#facc15; --orange:#fb923c; --red:#f87171;
  --strong:#4ade80; --good:#a3e635; --ok:#facc15; --low:#94a3b8;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  background:var(--bg);color:var(--text);line-height:1.5;-webkit-font-smoothing:antialiased;
  font-size:clamp(14px,2.5vw,16px)}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1100px;margin:0 auto;padding:clamp(12px,3vw,24px)}

/* header */
.header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;
  padding-bottom:16px;border-bottom:1px solid var(--border);margin-bottom:20px}
.header h1{font-size:clamp(1.4rem,4vw,2rem);background:linear-gradient(90deg,var(--accent),var(--accent2));
  -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;font-weight:800}
.header-meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:clamp(.75rem,2vw,.85rem);color:var(--muted)}
.refresh-badge{background:var(--card2);border:1px solid var(--border);padding:4px 10px;border-radius:999px}
.refresh-badge .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--green);margin-right:5px}
.active-resume-badge{background:rgba(124,58,237,.12);border:1px solid rgba(124,58,237,.35);color:#c4b5fd;padding:4px 12px;border-radius:999px;font-size:.78rem;max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.active-resume-badge .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#a78bfa;margin-right:5px}
.active-resume-badge .meta{font-size:.68rem;opacity:.8}
.toast{position:fixed;left:50%;bottom:26px;transform:translateX(-50%) translateY(20px);background:var(--card);border:1px solid var(--border);
  border-left:4px solid var(--accent);padding:14px 18px;border-radius:12px;font-size:.86rem;line-height:1.55;
  text-align:left;white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere;
  max-width:min(92vw,440px);min-width:220px;z-index:2000;
  opacity:0;pointer-events:none;transition:opacity .25s,transform .25s;box-shadow:0 10px 30px rgba(0,0,0,.4)}
.toast.show{opacity:1;transform:translateX(-50%) translateY(0);pointer-events:auto}
.toast .t-title{display:block;font-weight:700;margin-bottom:3px;color:var(--text)}
.toast .t-body{display:block;color:var(--muted);font-size:.82rem}
.live-indicator{background:var(--card2);border:1px solid var(--border);padding:4px 10px;border-radius:999px;font-size:.76rem;display:inline-flex;align-items:center;gap:6px}
.live-indicator .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--muted)}
.live-indicator.live .dot{background:var(--green);box-shadow:0 0 6px var(--green)}
.live-indicator.live{border-color:rgba(34,197,94,.4)}
.live-indicator.offline .dot{background:var(--yellow)}
#auto-interval{background:var(--card2);border:1px solid var(--border);color:var(--text);padding:5px 8px;border-radius:999px;font-size:.76rem;cursor:pointer}
.greeting{font-size:clamp(1.1rem,3vw,1.5rem);font-weight:700;color:var(--text);margin:6px 0 2px;letter-spacing:.01em}
.greeting .wave{display:inline-block;animation:wave 1.6s ease-in-out infinite;transform-origin:70% 70%}
.greeting .sub{display:block;font-size:.8rem;font-weight:400;color:var(--muted);margin-top:2px}
@keyframes wave{0%,60%,100%{transform:rotate(0)}10%{transform:rotate(14deg)}20%{transform:rotate(-8deg)}30%{transform:rotate(14deg)}40%{transform:rotate(-4deg)}50%{transform:rotate(10deg)}}
.data-notes{margin-top:8px;padding:8px 10px;border-radius:8px;background:rgba(234,179,8,.08);border:1px solid rgba(234,179,8,.3);font-size:.78rem;color:#fcd34d}
.data-notes b{color:var(--yellow)}
/* moving genie: orb + chat card */
.genie-orb{position:fixed;bottom:24px;right:24px;z-index:1600;width:58px;height:58px;border-radius:50%;cursor:grab;
  background:radial-gradient(circle at 30% 30%,#a78bfa,#7c3aed 60%,#1e3a8a);color:#fff;display:flex;align-items:center;justify-content:center;
  box-shadow:0 8px 24px rgba(124,58,237,.45),inset 0 2px 6px rgba(255,255,255,.4);user-select:none;touch-action:none}
.genie-orb:active{cursor:grabbing}
.genie-orb .go-emoji{font-size:1.7rem;filter:drop-shadow(0 1px 2px rgba(0,0,0,.4));animation:genieBob 3s ease-in-out infinite}
.genie-orb .go-badge{position:absolute;top:-4px;right:-4px;width:18px;height:18px;border-radius:50%;background:#1f2937;color:#cbd5e1;
  font-size:.6rem;display:flex;align-items:center;justify-content:center;border:1px solid var(--border);line-height:1}
.genie-orb .go-badge:hover{background:#dc2626;color:#fff}
.genie-orb .go-bubble{position:absolute;right:64px;top:50%;transform:translateY(-50%);max-width:230px;background:var(--card);
  border:1px solid var(--border);border-radius:12px;padding:8px 11px;font-size:.78rem;color:var(--text);line-height:1.4;
  box-shadow:0 6px 20px rgba(0,0,0,.4);display:none;white-space:normal;text-align:left}
.genie-orb .go-bubble.show{display:block;animation:geniePop .25s ease-out}
.genie-orb .go-bubble::after{content:"";position:absolute;right:-6px;top:50%;transform:translateY(-50%);border:6px solid transparent;border-left-color:var(--card)}
@keyframes genieBob{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
@keyframes geniePop{from{opacity:0;transform:translateY(-50%) scale(.9)}to{opacity:1;transform:translateY(-50%) scale(1)}}
.genie-card{position:fixed;bottom:24px;right:24px;z-index:1600;width:340px;max-width:92vw;background:var(--card);
  border:1px solid var(--border);border-radius:16px;box-shadow:0 14px 44px rgba(0,0,0,.5);display:none;flex-direction:column;overflow:hidden}
.genie-card.show{display:flex;animation:geniePop .2s ease-out}
.gc-head{display:flex;align-items:center;gap:8px;padding:10px 12px;background:linear-gradient(135deg,#1e3a8a44,#7c3aed44);cursor:grab;user-select:none}
.gc-head:active{cursor:grabbing}
.gc-emoji{font-size:1.25rem}
.gc-title{font-weight:700;font-size:.92rem}
.gc-title small{display:block;font-weight:400;font-size:.68rem;color:var(--muted)}
.gc-spacer{flex:1}
.gc-btn{background:transparent;border:none;color:var(--muted);font-size:.95rem;cursor:pointer;padding:2px 6px;border-radius:6px}
.gc-btn:hover{color:var(--text);background:rgba(255,255,255,.08)}
.gc-msgs{padding:10px 12px;max-height:46vh;overflow:auto;display:flex;flex-direction:column;gap:8px}
.gc-bubble{padding:9px 11px;border-radius:12px;font-size:.84rem;line-height:1.5;word-wrap:break-word}
.gc-bubble.genie{background:linear-gradient(135deg,#312e81,#4c1d95);color:#e0e7ff;border-bottom-left-radius:3px}
.gc-bubble.you{background:var(--bg);border:1px solid var(--border);color:var(--text);align-self:flex-end;border-bottom-right-radius:3px;max-width:85%}
.gc-bubble.genie b{color:#c7d2fe}
.gc-bubble.genie .gen-out{background:rgba(0,0,0,.25);border-color:rgba(255,255,255,.15);color:#e0e7ff;font-size:.78rem}
.gc-bubble.genie .copy-btn,.gc-bubble.genie .dl-btn{font-size:.74rem}
.gc-chips{display:flex;flex-wrap:wrap;gap:6px;padding:0 12px 8px}
.gc-chip{background:var(--bg);border:1px solid var(--border);color:var(--text);padding:6px 9px;border-radius:999px;font-size:.74rem;cursor:pointer}
.gc-chip:hover{border-color:var(--accent);color:var(--accent)}
.gc-input-row{display:flex;gap:6px;padding:8px 12px 12px;border-top:1px solid var(--border)}
.gc-input-row input{flex:1;padding:9px 11px;font-size:.85rem;border-radius:10px;border:1px solid var(--border);background:var(--bg);color:var(--text)}
.gc-input-row input:focus{outline:none;border-color:var(--accent)}
.gc-send{background:linear-gradient(135deg,#1e3a8a,#7c3aed);color:#fff;border:none;width:38px;border-radius:10px;font-size:1rem;cursor:pointer}
.genie-recall{position:fixed;bottom:24px;right:24px;z-index:1600;width:58px;height:58px;border-radius:50%;border:none;
  background:radial-gradient(circle at 30% 30%,#a78bfa,#7c3aed 60%,#1e3a8a);color:#fff;font-size:1.7rem;cursor:pointer;
  box-shadow:0 8px 24px rgba(124,58,237,.45);display:none}
.genie-recall.show{display:flex;align-items:center;justify-content:center;animation:genieBob 3s ease-in-out infinite}
@media (max-width:560px){.genie-card{width:94vw;right:3vw;bottom:12px}.genie-orb,.genie-recall{right:14px;bottom:14px}.genie-orb .go-bubble{right:54px;max-width:180px}}
.info-btn{background:var(--card2);border:1px solid var(--border);color:var(--muted);padding:4px 10px;border-radius:6px;cursor:pointer;font-size:inherit}
.info-btn:hover{color:var(--text)}
.info-i{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;
  background:rgba(124,58,237,.18);color:var(--accent2);font-size:.7rem;font-weight:700;cursor:help;margin-left:4px;vertical-align:middle}

/* tabs */
.tabs{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:18px;border-bottom:2px solid var(--border)}
.tab{padding:10px 16px;cursor:pointer;color:var(--muted);border:none;background:none;font-size:inherit;
  border-bottom:2px solid transparent;margin-bottom:-2px;font-weight:600;white-space:nowrap}
.tab:hover{color:var(--text)}
.tab.active{color:var(--accent);border-bottom-color:var(--accent)}
.subtabs{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 16px}
.subtab{padding:7px 14px;cursor:pointer;color:var(--muted);border:1px solid var(--border);background:var(--card2);
  border-radius:999px;font-size:.82rem;font-weight:600;white-space:nowrap;transition:all .15s}
.subtab:hover{color:var(--text);border-color:var(--accent2)}
.subtab.active{color:#fff;background:var(--accent);border-color:var(--accent)}
.subpane{min-height:120px}
.subpane .brief{margin-top:4px}
.subpane .q-cat{margin-top:0}
.tab .badge{display:inline-block;background:var(--accent);color:var(--bg);font-size:.7em;
  padding:1px 6px;border-radius:999px;margin-left:4px;font-weight:700}

/* stat boxes */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-bottom:18px}
.stat{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 14px}
.stat .n{font-size:clamp(1.3rem,4vw,1.7rem);font-weight:800;color:var(--accent)}
.stat .l{font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}

/* filters */
.filters{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:14px;margin-bottom:16px}
.filters .search{width:100%;padding:10px 12px;background:var(--bg);border:1px solid var(--border);
  border-radius:8px;color:var(--text);font-size:inherit;margin-bottom:12px}
.filters .search:focus{outline:none;border-color:var(--accent)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
.chip{padding:6px 12px;border-radius:999px;border:1px solid var(--border);background:var(--bg);
  color:var(--muted);cursor:pointer;font-size:.85rem;font-weight:600}
.chip:hover{border-color:var(--accent)}
.chip.active{background:var(--accent);color:var(--bg);border-color:var(--accent)}
.filter-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;align-items:end}
.fg label{display:block;font-size:.75rem;color:var(--muted);margin-bottom:4px;text-transform:uppercase;letter-spacing:.03em}
.fg select,.fg input[type=range]{width:100%;padding:7px 8px;background:var(--bg);border:1px solid var(--border);
  border-radius:6px;color:var(--text);font-size:.85rem}
.fg input[type=range]{padding:0;height:32px}
.toggle-row{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:12px;font-size:.85rem}
.toggle{display:flex;align-items:center;gap:6px;cursor:pointer;color:var(--muted)}
.toggle input{width:16px;height:16px;accent-color:var(--accent)}
.sort-row{display:flex;gap:10px;align-items:center;margin-top:10px;font-size:.85rem;color:var(--muted)}
.sort-row select{padding:5px 8px;background:var(--bg);border:1px solid var(--border);border-radius:6px;color:var(--text)}

/* job cards */
.job-list{display:flex;flex-direction:column;gap:10px}
.job{background:var(--card);border:1px solid var(--border);border-radius:10px;overflow:hidden;transition:border-color .15s}
.job:hover{border-color:var(--accent)}
.job.eligible{border-left:3px solid var(--green)}
.job-head{padding:14px 16px;cursor:pointer}
.job-head h3{font-size:clamp(1rem,2.5vw,1.15rem);font-weight:700;margin-bottom:3px}
.job-meta{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:.82rem;color:var(--muted);align-items:center}
.job-meta .co{color:var(--text);font-weight:600}
.score-pill{display:inline-flex;align-items:center;gap:4px;padding:2px 9px;border-radius:999px;font-weight:700;font-size:.78rem}
.score-pill.strong{background:rgba(74,222,128,.15);color:var(--strong)}
.score-pill.good{background:rgba(163,230,53,.15);color:var(--good)}
.score-pill.ok{background:rgba(250,204,21,.15);color:var(--ok)}
.score-pill.low{background:rgba(148,163,184,.15);color:var(--low)}
.tag{display:inline-block;padding:1px 7px;border-radius:4px;font-size:.72rem;background:var(--card2);color:var(--muted)}
.job-body{display:none;padding:0 16px 16px;border-top:1px solid var(--border);margin-top:0}
.job.open .job-body{display:block}
.dim-bars{margin:12px 0}
.dim{display:grid;grid-template-columns:130px 1fr 38px;gap:8px;align-items:center;margin-bottom:6px;font-size:.83rem}
.dim .bar{height:8px;background:var(--bg);border-radius:4px;overflow:hidden}
.dim .bar i{display:block;height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));border-radius:4px}
.dim .v{text-align:right;color:var(--muted);font-size:.78rem}
.section-label{font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;margin:12px 0 6px;font-weight:600}
.job-body p{font-size:.9rem;margin-bottom:8px}
.job-body ul{margin:0 0 8px 18px;font-size:.88rem}
.job-body li{margin-bottom:4px}
.status-row{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}
.status-btn{padding:6px 12px;border-radius:6px;border:1px solid var(--border);background:var(--bg);
  color:var(--muted);cursor:pointer;font-size:.8rem;font-weight:600}
.status-btn.active{background:var(--accent);color:var(--bg);border-color:var(--accent)}
.apply-link{display:inline-block;margin-top:10px;padding:8px 16px;background:var(--accent);color:var(--bg);
  border-radius:6px;font-weight:700;font-size:.85rem}
.apply-link:hover{background:var(--accent2);text-decoration:none}
.your-fit{display:inline-block;margin-left:8px;padding:2px 8px;border-radius:4px;font-size:.75rem;
  background:rgba(129,140,248,.2);color:var(--accent2);font-weight:700}

/* resume tab */
.panel{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:18px;margin-bottom:14px}
.panel h2{font-size:1.1rem;margin-bottom:8px}
.panel p{color:var(--muted);font-size:.9rem;margin-bottom:12px}
.upload-area{border:2px dashed var(--border);border-radius:10px;padding:24px;text-align:center;margin-bottom:12px}
.upload-area.drag{border-color:var(--accent)}
.upload-area input[type=file]{display:none}
.upload-area label{display:inline-block;padding:10px 18px;background:var(--accent);color:var(--bg);
  border-radius:6px;font-weight:700;cursor:pointer}
.upload-area .hint{margin-top:8px;font-size:.8rem;color:var(--muted)}
textarea.resume{width:100%;min-height:180px;padding:12px;background:var(--bg);border:1px solid var(--border);
  border-radius:8px;color:var(--text);font-size:.85rem;font-family:inherit;resize:vertical}
.btn{padding:9px 18px;background:var(--accent);color:var(--bg);border:none;border-radius:6px;font-weight:700;cursor:pointer;font-size:.85rem;margin-top:10px}
.btn:hover{background:var(--accent2)}
.btn.sec{background:var(--card2);color:var(--text);border:1px solid var(--border)}
.skill-grid{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.skill-tag{padding:4px 10px;border-radius:6px;font-size:.8rem;background:var(--card2);color:var(--text)}
.skill-tag.found{background:rgba(74,222,128,.15);color:var(--green);border:1px solid rgba(74,222,128,.3)}
.profile-box{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:14px;margin-top:12px;font-size:.88rem}
.profile-box .row{display:flex;flex-wrap:wrap;gap:6px 14px;margin-bottom:6px}
.profile-box .row .k{color:var(--muted);min-width:110px}

/* ---- compact skill box (My Resume) — replaces the big per-term tag grid ---- */
.profile-box.compact{padding:10px 14px}
.profile-summary{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.92rem;align-items:baseline}
.ps-item{color:var(--text)}
.ps-item b{color:var(--accent2);font-size:1.05rem;font-weight:800}
.skill-details{margin-top:6px}
.skill-details summary{cursor:pointer;font-size:.82rem;color:var(--accent);font-weight:600;padding:4px 0;list-style:none}
.skill-details summary::-webkit-details-marker{display:none}
.skill-details summary::before{content:"▸ ";color:var(--muted)}
.skill-details[open] summary::before{content:"▾ "}
.skill-compact{display:flex;flex-direction:column;gap:5px;margin-top:6px;padding-left:14px}
.skill-cat{font-size:.84rem;line-height:1.5}
.skill-cat-name{display:inline-block;font-weight:700;color:var(--muted);text-transform:uppercase;font-size:.7rem;letter-spacing:.04em;margin-right:8px;min-width:90px;vertical-align:middle}
.skill-found{color:var(--green)}
.skill-none{font-size:.82rem;color:var(--muted);margin-top:6px}

/* ---- multi-resume list (My Resume) ---- */
.resume-list-head{font-size:.78rem;color:var(--muted);margin:10px 0 4px;text-transform:uppercase;letter-spacing:.04em}
.resume-list-hint{font-size:.72rem;text-transform:none;letter-spacing:0;opacity:.7}
.resume-empty{font-size:.84rem;color:var(--muted);padding:12px;text-align:center;border:1px dashed var(--border);border-radius:8px;margin:6px 0}
.resume-item{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:9px 11px;border:1px solid var(--border);border-radius:8px;margin:5px 0;background:var(--card2)}
.resume-item.active{border-color:var(--accent);background:rgba(124,58,237,.10)}
.rs-radio input{accent-color:var(--accent);width:16px;height:16px;cursor:pointer;margin:0}
.rs-name{flex:1;min-width:140px;font-weight:600;color:var(--text);font-size:.88rem}
.rs-words{font-weight:400;font-size:.74rem;color:var(--muted);margin-left:4px}
.rs{font-size:.72rem;padding:2px 8px;border-radius:10px;font-weight:600;white-space:nowrap}
.rs.ok{background:rgba(74,222,128,.18);color:var(--green)}
.rs.warn{background:rgba(250,204,21,.18);color:var(--yellow)}
.rs.err{background:rgba(248,113,113,.18);color:var(--red)}
.rs.parsing{background:var(--bg);color:var(--muted)}
.rs-reup{font-size:.74rem;color:var(--accent);cursor:pointer;display:inline-flex;align-items:center;gap:3px;white-space:nowrap}
.rs-reup input{display:none}
.rs-reup:hover{text-decoration:underline}
.rs-del{margin-left:auto;background:none;border:0;color:var(--muted);cursor:pointer;font-size:1rem;padding:2px 8px;border-radius:6px}
.rs-del:hover{color:var(--red);background:rgba(248,113,113,.12)}
.dm-resume-meta{font-size:.72rem;opacity:.75}
@media(max-width:560px){.resume-item{gap:6px}.rs-name{min-width:100%;flex-basis:100%}.rs-del{margin-left:0}}

/* ---- file:// warning banner (page opened directly instead of via server) ---- */
.file-banner{position:sticky;top:0;z-index:9999;width:100%;background:linear-gradient(90deg,#7c3aed,#9333ea);
  color:#fff;box-shadow:0 4px 18px rgba(0,0,0,.35);font-family:inherit}
.file-banner .fb-inner{position:relative;max-width:880px;margin:0 auto;padding:14px 44px 16px 18px}
.file-banner .fb-title{font-size:1rem;font-weight:800;line-height:1.3}
.file-banner .fb-body{font-size:.88rem;line-height:1.45;margin-top:6px;opacity:.96}
.file-banner .fb-cmd{display:flex;align-items:center;gap:8px;margin:10px 0 8px;flex-wrap:wrap}
.file-banner .fb-cmd code{background:rgba(0,0,0,.35);color:#fff;padding:9px 14px;border-radius:8px;
  font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.92rem;font-weight:700;
  border:1px solid rgba(255,255,255,.25)}
.file-banner .fb-copy{background:#fff;color:#7c3aed;border:0;border-radius:8px;padding:9px 16px;
  font-weight:700;font-size:.85rem;cursor:pointer}
.file-banner .fb-copy:hover{background:#f3e8ff}
.file-banner .fb-note{font-size:.8rem;line-height:1.45;opacity:.92}
.file-banner .fb-note code{background:rgba(0,0,0,.3);padding:2px 6px;border-radius:4px;font-size:.78rem}
.file-banner .fb-close{position:absolute;top:8px;right:10px;background:rgba(255,255,255,.15);color:#fff;
  border:0;width:28px;height:28px;border-radius:50%;font-size:1.1rem;cursor:pointer;line-height:1}
.file-banner .fb-close:hover{background:rgba(255,255,255,.3)}
@media(max-width:560px){.file-banner .fb-inner{padding:12px 38px 14px 14px}.file-banner .fb-title{font-size:.92rem}}

/* cv help / interview prep */
.selector-row{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin-bottom:16px}
.selector-row select{flex:1;min-width:240px;padding:10px;background:var(--bg);border:1px solid var(--border);
  border-radius:8px;color:var(--text);font-size:.9rem}
.gen-out{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:12px;font-size:.85rem;white-space:pre-wrap;word-break:break-word;min-height:80px;margin-top:8px}
.refresh-btn{background:var(--accent);color:#fff;border:none;padding:7px 14px;border-radius:999px;cursor:pointer;
  font-size:.82rem;font-weight:600;display:inline-flex;align-items:center;gap:5px}
.refresh-btn:hover{filter:brightness(1.08)}
.copy-btn{float:right;padding:5px 12px;background:var(--card2);border:1px solid var(--border);color:var(--muted);
  border-radius:6px;cursor:pointer;font-size:.8rem}
.copy-btn:hover{color:var(--text)}
.q-cat{margin-top:14px}
.q-cat h4{font-size:.85rem;color:var(--accent);text-transform:uppercase;letter-spacing:.04em;margin-bottom:8px}
.q-cat ul{list-style:none;margin-left:0}
.q-cat li{padding:8px 12px;background:var(--bg);border:1px solid var(--border);border-radius:6px;margin-bottom:6px;font-size:.88rem}
.q-acc{background:var(--bg);border:1px solid var(--border);border-radius:8px;margin-bottom:8px;overflow:hidden}
.q-toggle{width:100%;text-align:left;background:none;border:none;padding:12px 14px;cursor:pointer;font-size:.9rem;color:var(--text);font-weight:600;display:flex;gap:8px;align-items:flex-start}
.q-toggle:hover{background:var(--card2)}
.q-arrow{color:var(--accent);flex:none;margin-top:1px}
.q-answer{max-height:0;overflow:hidden;transition:max-height .18s ease;padding:0 14px;font-size:.86rem;color:var(--muted);white-space:pre-wrap;word-break:break-word;line-height:1.55}
.q-acc.open .q-answer{max-height:1200px;padding:2px 14px 14px;border-top:1px solid var(--border)}
.q-answer .al{color:var(--text);font-weight:700}
.q-readyme{display:none}
.brief{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:12px 14px}
.b-row{display:flex;gap:12px;padding:8px 0;border-bottom:1px solid var(--border)}
.b-row:last-child{border-bottom:none}
.b-k{flex:none;width:148px;font-size:.74rem;color:var(--accent);text-transform:uppercase;letter-spacing:.03em;padding-top:2px}
.b-v{flex:1;font-size:.85rem;color:var(--text);line-height:1.5}
.b-v a{color:var(--accent);word-break:break-all}
@media (max-width:560px){.b-row{flex-direction:column;gap:4px}.b-k{width:auto}}
.checklist{margin-top:14px}
.checklist li{padding:6px 0 6px 24px;position:relative;font-size:.88rem;list-style:none}
.checklist li:before{content:"☐";position:absolute;left:0;color:var(--accent)}
.notice{background:rgba(250,204,21,.08);border:1px solid rgba(250,204,21,.3);border-radius:8px;padding:10px 14px;
  font-size:.82rem;color:var(--yellow);margin:10px 0}
.notice.blue{background:rgba(56,189,248,.08);border-color:rgba(56,189,248,.3);color:var(--accent)}
.notice.green{background:rgba(34,197,94,.1);border-color:rgba(34,197,94,.35);color:#86efac}

/* modal */
.modal-bg{display:none;position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:100;align-items:center;justify-content:center;padding:20px}
.modal-bg.open{display:flex}
.modal{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:24px;max-width:520px;width:100%}
.modal h2{margin-bottom:12px;font-size:1.1rem}
.modal p{font-size:.9rem;color:var(--muted);margin-bottom:10px}
.modal .close{float:right;cursor:pointer;color:var(--muted);font-size:1.2rem;background:none;border:none}
.modal code{display:block;background:var(--bg);padding:10px;border-radius:6px;font-size:.8rem;margin:10px 0;word-break:break-word}

.empty{text-align:center;color:var(--muted);padding:40px 20px;font-size:.9rem}
.extras-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.fg textarea{width:100%;min-height:90px;padding:10px;background:var(--bg);border:1px solid var(--border);
  border-radius:8px;color:var(--text);font-size:.85rem;font-family:inherit;resize:vertical}
.resume-preview{background:#fff;color:#202936;border:1px solid var(--border);border-radius:8px;padding:28px 34px;
  margin-top:14px;font:10.5pt/1.3 Calibri,Arial,sans-serif;max-height:560px;overflow-y:auto}
.resume-preview .resume-name{font-size:21pt;font-weight:700;color:#17365d;text-align:center;margin:0 0 5px}
.resume-preview .resume-contact{font-size:9pt;color:#475569;text-align:center;margin:0 0 14px}
.resume-preview .resume-section-heading{font-size:11pt;color:#17365d;border-bottom:1px solid #9aa9ba;padding-bottom:3px;margin:14px 0 6px;text-transform:none;letter-spacing:0}
.resume-preview .resume-role-heading{font-weight:700;margin:9px 0 3px}
.resume-preview .resume-bullets{margin:2px 0 7px 18px;padding:0}
.resume-preview .resume-bullets li{margin-bottom:3px}
.resume-preview .resume-paragraph{margin:2px 0 5px}
.resume-preview .hdr{font-size:1.05rem;font-weight:700;color:var(--text);margin-bottom:10px}
.resume-preview h3{font-size:.92rem;color:var(--accent);margin:14px 0 6px;text-transform:uppercase;letter-spacing:.04em}
.resume-preview h3:first-child{margin-top:0}
.dl-row{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.dl-btn{padding:8px 14px;border-radius:6px;font-weight:700;font-size:.82rem;cursor:pointer;border:none;text-decoration:none;display:inline-block}
.dl-btn.doc{background:#2b579a;color:#fff}
.dl-btn.pdf{background:#dc2626;color:#fff}
.dl-btn.txt{background:var(--card2);color:var(--text);border:1px solid var(--border)}
.dl-btn.copy{background:var(--accent);color:var(--bg)}
.qa-bank{margin-top:18px;border-top:1px solid var(--border);padding-top:14px}
.qa-bank h3{font-size:.95rem;margin-bottom:10px}
.qa-item{background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:12px;margin-bottom:10px}
.qa-item .q{font-weight:700;color:var(--text);font-size:.88rem;margin-bottom:6px}
.qa-item .a{font-size:.85rem;color:var(--muted);white-space:pre-wrap;word-break:break-word}
.qa-item .meta{font-size:.72rem;color:var(--accent);margin-top:6px}
.qa-match{background:rgba(74,222,128,.1);border:1px solid rgba(74,222,128,.3);border-radius:8px;padding:10px;margin-bottom:10px}
@media(max-width:640px){
  .dim{grid-template-columns:110px 1fr 34px}
  .header h1{flex:1 1 100%}
}

/* ---- Deep Match (candidate-specific engine) — all dm- prefixed, no collisions ---- */
.dm-bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;
  background:linear-gradient(135deg,rgba(124,58,237,.12),rgba(56,189,248,.08));
  border:1px solid rgba(124,58,237,.30);border-radius:12px;padding:12px 14px;margin-bottom:14px}
.dm-intro{flex:1;min-width:220px}
.dm-label{font-weight:800;font-size:.92rem;color:#c4b5fd;letter-spacing:.02em;display:inline-flex;align-items:center}
.dm-ico{margin-right:6px}
.dm-sub{display:block;font-size:.78rem;color:var(--muted);margin-top:3px;line-height:1.45;max-width:640px}
.dm-mode{background:var(--card2);border:1px solid var(--border);color:var(--text);padding:8px 10px;border-radius:8px;font-size:.84rem;cursor:pointer}
.dm-btn{background:linear-gradient(135deg,#7c3aed,#4f46e5);color:#fff;border:0;border-radius:8px;
  padding:9px 16px;font-size:.88rem;font-weight:700;cursor:pointer;white-space:nowrap}
.dm-btn:disabled{opacity:.5;cursor:not-allowed}
.dm-btn.ghost{background:var(--card2);color:var(--text);border:1px solid var(--border)}
.dm-resume{font-size:.78rem;color:var(--muted);display:flex;align-items:center;gap:6px;flex-wrap:wrap;max-width:100%}
.dm-resume .ok{color:var(--green)}
.dm-resume .warn{color:var(--yellow)}
.dm-resume input[type=file]{display:none}
.dm-reup{font-size:.78rem;color:var(--accent);text-decoration:underline;cursor:pointer;background:none;border:0;padding:0}
.dm-progress{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 14px;margin-bottom:14px}
.dm-status{font-size:.84rem;color:var(--text);margin-bottom:8px}
.dm-progress-bar{height:8px;background:var(--bg);border-radius:4px;overflow:hidden;margin:6px 0}
.dm-progress-bar>div{height:100%;background:linear-gradient(90deg,var(--accent),var(--accent2));transition:width .3s;width:0}
.dm-stages{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.dm-stage{font-size:.74rem;padding:3px 8px;border-radius:10px;background:var(--card2);color:var(--muted)}
.dm-stage.done{background:rgba(74,222,128,.18);color:var(--green)}
.dm-stage.run{background:rgba(250,204,21,.18);color:var(--yellow)}
.dm-err{color:var(--red);font-size:.84rem;margin-top:8px}
.dm-results{margin-bottom:16px}
.dm-results-head{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;
  border:1px solid rgba(124,58,237,.32);border-radius:10px;padding:10px 14px;margin-bottom:10px;
  background:rgba(124,58,237,.10)}
.dm-results-head h3{margin:0;font-size:clamp(1rem,2.5vw,1.15rem);color:#c4b5fd;font-weight:800}
.dm-disclaimer{font-size:.76rem;color:var(--muted);flex:1;min-width:200px;line-height:1.45}
.dm-job{background:var(--card);border:1px solid var(--border);border-left:3px solid var(--accent2);
  border-radius:10px;padding:12px 14px;margin:10px 0}
.dm-job-head{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap}
.dm-job-title{font-weight:700;color:var(--text);font-size:.95rem}
.dm-job-co{color:var(--muted);font-size:.82rem;margin-top:1px}
.dm-score{font-size:1.35rem;font-weight:800;color:var(--accent2);line-height:1}
.dm-badges{margin-top:5px;display:flex;flex-wrap:wrap;gap:5px;justify-content:flex-end}
.dm-badge{font-size:.7rem;padding:2px 8px;border-radius:10px;font-weight:700;white-space:nowrap}
.dm-b-eligible{background:rgba(74,222,128,.18);color:var(--green)}
.dm-b-ineligible{background:rgba(248,113,113,.18);color:var(--red)}
.dm-job-failed{border-left:3px solid var(--red);opacity:.92}
.dm-score-na{color:var(--muted);font-size:1.3rem}
.dm-b-failed{background:rgba(148,163,184,.22);color:#94a3b8}
.dm-b-Strong{background:rgba(74,222,128,.20);color:var(--green)}
.dm-b-Apply{background:rgba(163,230,53,.18);color:#a3e635}
.dm-b-Consider{background:rgba(250,204,21,.18);color:var(--yellow)}
.dm-b-Low,.dm-b-Skip{background:rgba(248,113,113,.18);color:var(--red)}
.dm-b-conf-Low{background:var(--card2);color:var(--yellow)}
.dm-b-conf-Medium{background:var(--card2);color:var(--muted)}
.dm-b-conf-High{background:var(--card2);color:var(--green)}
.dm-summary{font-size:.84rem;color:var(--text);margin:8px 0;padding:8px 10px;
  background:var(--bg);border-radius:6px;line-height:1.5}
.dm-job details{margin-top:8px}
.dm-job summary{cursor:pointer;font-size:.82rem;color:var(--accent);font-weight:600}
.dm-job table{width:100%;border-collapse:collapse;font-size:.80rem;margin:6px 0}
.dm-job th,.dm-job td{text-align:left;padding:5px 7px;border-bottom:1px solid var(--border);vertical-align:top}
.dm-job th{background:var(--card2);color:var(--muted);font-weight:600;font-size:.72rem;text-transform:uppercase;letter-spacing:.03em}
.dm-st-met{color:var(--green);font-weight:600}
.dm-st-part{color:var(--yellow)}
.dm-st-not,.dm-st-contra{color:var(--red)}
.dm-ev-tag{font-size:.72rem;color:var(--muted);font-style:italic}
.dm-ev-unverified{color:var(--red);font-size:.72rem}
.dm-str ul,.dm-gaps ul{margin:4px 0;padding-left:18px}
.dm-str li,.dm-gaps li{font-size:.82rem;margin:2px 0;color:var(--text)}
.dm-note{font-size:.78rem;color:var(--muted)}
@media(max-width:560px){.dm-job-head{flex-direction:column}.dm-badges{justify-content:flex-start}.dm-intro{min-width:100%}}
</style>
<!-- v3: client-side libraries for .pdf/.docx resume parsing + PDF generation.
     Loaded from CDN; .txt uploads work fully offline. If offline, .pdf/.docx
     parsing falls back to a paste prompt. -->
<script src="https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js" defer></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/mammoth/1.6.0/mammoth.browser.min.js" defer></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js" defer></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js" defer></script>
</head>
<body>
<div class="wrap">

<div class="header">
  <h1>⚡ AutoHire</h1>
  <span class="ver-badge" id="ver-badge" style="font-size:.7rem;font-weight:600;background:var(--accent,#0a7);color:#fff;padding:2px 8px;border-radius:999px;margin-left:10px;vertical-align:middle;cursor:help" title="Running server version. If this is older than the version you downloaded, the launcher did not restart the server — close the 'AutoHire server' window and re-run start-windows.bat.">v…</span>
  <script>fetch("/ping").then(r=>r.json()).then(d=>{const b=document.getElementById("ver-badge");if(b)b.textContent="v"+(d.version||"?");}).catch(()=>{});</script>
  <div class="header-meta">
    <span class="refresh-badge" title="When the job list was last fetched from the web (via scripts/refresh.sh or the daily auto-refresh). The 🔄 button reloads the page to pick up the latest fetch."><span class="dot"></span>Jobs fetched: __LAST__</span>
    <span class="active-resume-badge" id="active-resume-badge" title="Whose resume the tool is currently ranking and prepping against. Upload a different resume in the My Resume tab to switch."></span>
    <span class="live-indicator" id="live-indicator" title="Live mode = a companion server is running, so 🔄 actually searches the web and auto-refresh works. If this shows Offline, open the file via http://localhost:8000 (run scripts/server.py) to enable live refresh."><span class="dot"></span><span class="t">Checking…</span></span>
    <button id="validate-key-btn" type="button" onclick="validateKey()" title="Test the ZAI_API_KEY against Z.ai — confirms evaluations will work before you run Deep Match. Runs automatically on page load." style="font-size:.72rem;padding:3px 10px;border:1px solid var(--accent,#0a7);background:transparent;color:var(--accent,#0a7);border-radius:6px;cursor:pointer">Validate key</button>
    <span id="key-status-badge" style="font-size:.7rem;font-weight:600"></span>
    <script>
    function validateKey(){
      var b=document.getElementById('validate-key-btn'), s=document.getElementById('key-status-badge');
      if(!b||!s)return; b.disabled=true; s.textContent='checking…'; s.style.color='#888';
      // 1. confirm the server is up + get its version (rules out file:// + an old server)
      fetch('/ping').then(function(r){return r.json();}).then(function(p){
        var ver=p.version||'?';
        // 2. call the validate-key endpoint (exists only in v7.5.21+)
        fetch('/api/validate-key',{method:'POST'}).then(function(r){
          if(!r.ok){
            b.disabled=false; s.textContent='✗ no endpoint (HTTP '+r.status+', server v'+ver+')'; s.style.color='#c33';
            s.title='The /api/validate-key endpoint exists only in v7.5.21+. Your server is v'+ver+'. Extract AutoHire-v7.5.21+ and run start-windows.bat to restart on the new version, then reload this page.';
            return null;
          }
          return r.json();
        }).then(function(d){
          if(!d)return;
          b.disabled=false; var v=' (server v'+ver+')';
          if(d.ok){s.textContent='✓ key valid'+v;s.style.color='#0a7';}
          else if(d.status==='expired'){s.textContent='✗ key expired (401)'+v;s.style.color='#c33';s.title=d.detail;}
          else if(d.status==='bad-model'){s.textContent='✗ model '+d.configured+' → use '+d.suggest;s.style.color='#c33';s.title=d.detail;}
          else if(d.status==='unset'){s.textContent='✗ key not set'+v;s.style.color='#c33';s.title=d.detail;}
          else if(d.status==='network'){s.textContent='✗ Z.ai unreachable'+v;s.style.color='#c33';s.title=d.detail;}
          else if(d.status==='http'){s.textContent='✗ HTTP '+(d.code||'?')+v;s.style.color='#c33';s.title=d.detail;}
          else{s.textContent='✗ '+(d.status||'fail')+v;s.style.color='#c33';s.title=d.detail||'';}
        }).catch(function(){b.disabled=false;s.textContent='✗ validate failed (server v'+ver+')';s.style.color='#c33';});
      }).catch(function(){
        b.disabled=false; s.textContent='✗ server not running'; s.style.color='#c33';
        s.title='No reply from /ping. You opened AutoHire.html directly (file://) instead of via http://localhost:8000, OR the server crashed. Run start-windows.bat, then open http://localhost:8000 in your browser.';
      });
    }
    window.addEventListener('load',validateKey);
    </script>
    <select id="auto-interval" title="Auto-refresh interval (needs Live mode). Re-fetches fresh jobs on this cadence while the page is open.">
      <option value="0">Auto: off</option>
      <option value="3">Auto: every 3h</option>
      <option value="6">Auto: every 6h</option>
      <option value="12">Auto: every 12h</option>
      <option value="24">Auto: daily</option>
    </select>
    <button class="refresh-btn" onclick="refreshPage()" title="In Live mode: searches the web for fresh jobs (runs the full pipeline, ~5 min) then reloads. Offline (file opened directly): reloads to pick up the latest fetched data — for live refresh run scripts/server.py and open http://localhost:8000/AutoHire.html">🔄 Refresh</button>
  </div>
</div>
<div id="toast" class="toast"></div>

<div class="greeting" id="greeting"></div>

<div class="tabs">
  <button class="tab active" data-tab="jobs" onclick="switchTab('jobs')">Jobs <span class="badge" id="jobs-badge"></span></button>
  <button class="tab" data-tab="resume" onclick="switchTab('resume')">My Resume</button>
  <button class="tab" data-tab="cv" onclick="switchTab('cv')">CV Help</button>
  <button class="tab" data-tab="prep" onclick="switchTab('prep')">Interview Prep</button>
</div>

<!-- TAB: JOBS -->
<div id="tab-jobs" class="tab-pane">
  <!-- DEEP MATCH: candidate-specific engine. Coexists with Quick Match — renders in its own
       #dm-results panel and NEVER overwrites the Quick Match reference scores in #job-list. -->
  <div class="dm-bar">
    <div class="dm-intro">
      <span class="dm-label"><span class="dm-ico">🧬</span>Deep Match</span>
      <span class="dm-sub">Candidate-specific AI evaluation · fresh job discovery · mandatory gates with resume evidence. Slower than Quick Match (seconds in Test pool, ~5-8 min Live) but far more reliable — no keyword-ratio scores.</span>
    </div>
    <select id="dm-mode" class="dm-mode" title="Test pool = first 10 cached JDs (fast, for a quick check). Live = fresh profile-driven web search.">
      <option value="pool">Test pool (fast)</option>
      <option value="live">Live search (~5-8 min)</option>
    </select>
    <button id="dm-run" class="dm-btn">Run Deep Match</button>
    <button id="dm-cancel" class="dm-btn ghost" hidden>Cancel</button>
    <span class="dm-resume" id="dm-resume-state"></span>
  </div>
  <div class="dm-progress" id="dm-progress" hidden>
    <div class="dm-status" id="dm-status"></div>
    <div class="dm-progress-bar"><div id="dm-pbar"></div></div>
    <div class="dm-stages" id="dm-stages"></div>
    <div class="dm-err" id="dm-err"></div>
  </div>
  <div class="dm-results" id="dm-results" hidden>
    <div class="dm-results-head">
      <h3>🧬 Deep Match results — <span id="dm-count"></span></h3>
      <span class="dm-disclaimer">Candidate-specific evaluation. These scores do <b>not</b> replace the Quick Match reference scores below — the two methods stay separate by design.</span>
      <button class="dm-btn ghost" id="dm-clear" style="padding:5px 12px;font-size:.78rem">Clear</button>
    </div>
    <div id="dm-list"></div>
  </div>
  <!-- END DEEP MATCH -->
  <div class="stats" id="stats"></div>
  <div class="filters">
    <input class="search" id="search" placeholder="Search company, title, keyword…" oninput="renderJobs()">
    <div class="chips" id="verdict-chips"></div>
    <div class="filter-row">
      <div class="fg"><label>Location</label><select id="f-location" onchange="renderJobs()"><option value="all">All</option></select></div>
      <div class="fg"><label>Work type</label><select id="f-work" onchange="renderJobs()"><option value="all">All</option></select></div>
      <div class="fg"><label>Function</label><select id="f-func" onchange="renderJobs()"><option value="all">All</option></select></div>
      <div class="fg"><label>Seniority</label><select id="f-sen" onchange="renderJobs()"><option value="all">All</option></select></div>
      <div class="fg"><label>Min AI score: <span id="score-val">0</span></label><input type="range" id="f-score" min="0" max="100" value="0" oninput="document.getElementById('score-val').textContent=this.value;renderJobs()"></div>
    </div>
    <div class="toggle-row">
      <label class="toggle"><input type="checkbox" id="f-eligible" onchange="renderJobs()"> Eligible only</label>
      <label class="toggle"><input type="checkbox" id="f-status" onchange="renderJobs()"> Hide tracked (applied/skipped)</label>
    </div>
    <div class="sort-row">Sort:
      <select id="sort" onchange="renderJobs()">
        <option value="score">AI match score (high→low)</option>
        <option value="yourfit">Your resume fit (high→low)</option>
        <option value="company">Company (A→Z)</option>
        <option value="seniority">Seniority (VP→Director)</option>
      </select>
    </div>
  </div>
  <div class="job-list" id="job-list"></div>
</div>

<!-- TAB: RESUME -->
<div id="tab-resume" class="tab-pane" style="display:none">
  <div class="panel">
    <h2>Your resumes</h2>
    <p>Upload one or more resumes and pick the one the tool should use (Quick Match, Genie, CV Help and Deep Match all run against the selected resume). Reads happen locally in your browser — nothing leaves your device. Supports <strong>.txt</strong> (read directly), <strong>.pdf</strong> (pdf.js) and <strong>.docx</strong> (mammoth.js). If the libraries can't load (offline), paste the text below.</p>
    <div class="notice blue" style="margin-bottom:14px"><strong>📌 Upload your COMPLETE master resume — every single detail.</strong> Include every role, project, and activity you've ever done, even the small or short-term ones (a 2-month stint, a side project, a one-off turnaround, a certification, a training). The richer and more detailed your master resume, the better this tool can tailor resumes, write cover letters, and generate interview answers with real numbers and examples for you. Don't trim or summarize — leave nothing out. You can always edit down later; the tool can't use what you didn't give it.</div>
    <div class="upload-area" id="upload-area">
      <input type="file" id="resume-file" accept=".txt,text/plain,application/pdf,.pdf,.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document,.doc,application/msword" multiple>
      <label for="resume-file">Add .txt / .pdf / .docx resumes</label>
      <div class="hint" id="upload-hint">Multiple files allowed — each becomes a separate resume you can switch between. Parsed in your browser; nothing leaves your device.</div>
    </div>
    <div id="resume-list"></div>
    <div class="section-label" style="margin-top:14px">✍️ Active resume text <span style="font-weight:400;font-size:.76rem;color:var(--muted)">(edit to fine-tune — editing invalidates the original file, so Deep Match will ask you to re-upload it)</span></div>
    <textarea class="resume" id="resume-text" placeholder="Paste your resume text here…" oninput="saveResume()"></textarea>
    <button class="btn" onclick="analyzeResume()">Analyze & re-rank jobs</button>
    <button class="btn sec" onclick="clearResume()">Clear text</button>
    <div id="resume-out"></div>
  </div>

  <div class="panel">
    <h2>Profile extras — upload or paste (minimal typing)</h2>
    <p>The more the tool knows about you beyond work experience, the better it matches jobs and tailors resumes. <strong>Upload files or paste links instead of typing</strong> — text is extracted in your browser and saved locally. These keywords feed your job re-rank, and the Genie folds them into every request you send.</p>

    <div class="section-label">📎 Upload certificates / awards / diplomas / achievements</div>
    <div class="upload-area" id="extras-upload-area">
      <input type="file" id="extras-files" accept=".txt,text/plain,application/pdf,.pdf,.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document" multiple>
      <label for="extras-files">Choose files (.txt / .pdf / .docx)</label>
      <div class="hint" id="extras-upload-hint">Multiple files allowed. Text is extracted in-browser; nothing is uploaded anywhere.</div>
    </div>
    <div id="extras-files-list"></div>

    <div class="section-label" style="margin-top:16px">🔗 Paste links (one per line)</div>
    <textarea class="resume" id="ex-links" placeholder="https://linkedin.com/in/your-profile&#10;https://your-portfolio.com&#10;https://certification-verify-link&#10;https://the-job-description-url" style="min-height:90px" oninput="saveExtras()"></textarea>

    <div class="section-label" style="margin-top:16px">✍️ Anything else the Genie should know? (optional)</div>
    <textarea class="resume" id="ex-note" placeholder="Hobbies, languages, volunteer work, availability, location preference — anything you'd rather not type much for…" style="min-height:70px" oninput="saveExtras()"></textarea>
    <div id="extras-out"></div>
  </div>
</div>

<!-- TAB: CV HELP -->
<div id="tab-cv" class="tab-pane" style="display:none">
  <div class="panel">
    <h2>CV / Resume tailoring help</h2>
    <p>Pick an eligible job. For jobs with a pre-generated tailored resume (the top matches), you get a <strong>complete, human-sounding tailored resume</strong> — download it as <strong>DOC</strong> or <strong>PDF</strong> (formatting preserved, no copy-paste). Plus a gap analysis, bullet drafts, and a cover-letter starter for every job.</p>
    <div class="selector-row"><select id="cv-job-select" onchange="renderCVHelp()"><option value="">— Select a job —</option></select></div>
    <div id="cv-out"></div>
  </div>
</div>

<!-- TAB: INTERVIEW PREP -->
<div id="tab-prep" class="tab-pane" style="display:none">
  <div class="panel">
    <h2>Interview prep</h2>
    <p>Pick a job, then use the sub-tabs to work through the company, process, pay, scope, reviews and the interview Q&amp;A. Below that is the <strong>answer bank</strong> — your saved Q&amp;A, so a question you've answered once is answered instantly the next time.</p>
    <div class="selector-row"><select id="prep-job-select" onchange="renderPrep()"><option value="">— Select a job —</option></select></div>
    <div id="prep-out"></div>
    <div class="qa-bank">
      <h3>💬 Answer bank — your saved Q&amp;A <span class="info-i" title="What this is: a personal store of interview answers kept in your browser (nothing leaves your device). How to use it: type a question and click Find answer to recall one you've saved (or a seeded sample). To add your own, paste an answer and click Save. Use it to rehearse the same answers across companies without re-typing.">ⓘ</span></h3>
      <p style="font-size:.82rem;color:var(--muted);margin-bottom:10px">Type or paste an interview question. If you've answered it before (or it's in the seeded bank), the saved answer appears instantly. Add new answers by pasting one from the assistant and clicking Save. Everything is stored in your browser.</p>
      <textarea class="resume" id="qa-question" placeholder="Type an interview question… e.g. 'Tell me about a time you turned around an underperforming team.'" style="min-height:70px"></textarea>
      <div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:8px">
        <button class="btn" onclick="findAnswer()">Find answer</button>
        <button class="btn sec" onclick="showAddAnswer()">+ Add new answer</button>
      </div>
      <div id="qa-find-out"></div>
      <div id="qa-add-out" style="display:none;margin-top:10px">
        <textarea class="resume" id="qa-answer" placeholder="Paste the human-like answer here (from the assistant or your own)…" style="min-height:120px"></textarea>
        <button class="btn" onclick="saveAnswer()">Save to answer bank</button>
      </div>
      <div id="qa-list"></div>
    </div>
  </div>
</div>

<!-- TAB: GENIE removed — the Genie now lives as a free-text + voice box on the Jobs home page -->

</div><!-- /wrap -->


<!-- moving genie: a floating orb you can drag anywhere; tap to open a chat card.
     It ANSWERS from the tool's own data (company briefs, rankings, fit) and only
     drafts a prompt for true generation tasks (tailor resume / write cover letter). -->
<div class="genie-orb" id="genie-orb" title="Tap to chat · drag me anywhere">
  <span class="go-emoji">🧞</span>
  <span class="go-badge" title="Hide the Genie" onclick="event.stopPropagation();genieHide()">✕</span>
  <span class="go-bubble" id="go-bubble"></span>
</div>
<div class="genie-card" id="genie-card">
  <div class="gc-head" id="gc-head" title="Drag to move">
    <span class="gc-emoji">🧞</span>
    <span class="gc-title">Genie <small>your job-hunt companion</small></span>
    <span class="gc-spacer"></span>
    <button class="gc-btn" id="gc-mic" onclick="toggleVoice()" title="Speak your question (Chrome)">🎤</button>
    <button class="gc-btn" onclick="genieReadAloud()" title="Read the last reply aloud">🔊</button>
    <button class="gc-btn" onclick="genieClose()" title="Close">✕</button>
  </div>
  <div class="gc-msgs" id="gc-msgs"></div>
  <div class="gc-input-row">
    <input id="gc-input" type="text" placeholder="Ask me anything — e.g. what kind of company is TaskUs? · my fit at WNS? · why Dutch? · how do I prepare for an interview?" onkeydown="if(event.key==='Enter'){event.preventDefault();genieAsk();}">
    <button class="gc-send" onclick="genieAsk()" title="Send">➤</button>
  </div>
</div>
<button class="genie-recall" id="genie-recall" onclick="genieRecall()" title="Bring the Genie back">🧞</button>

<script>
const JOBS = __JOBS__;
const PROFILE = __PROFILE__;
const LAST = "__LAST__";
const TAILORED_RESUMES = __TAILORED__;     // [{url,company,title,rank,resumeText}]
const INTERVIEW_SEED = __ISEED__;          // [{question,answer,jobUrl,company}]
const ANSWERS = __IANSWERS__;              // {slug: answerText} readymade interview answers
const COMPANY_BRIEFS = __COMPANY_BRIEFS__;// {lowercasedCompany: {culture,scope,recruitment_process,...}}
const HAS_TAILORED = new Set(TAILORED_RESUMES.map(t=>t.url));

// ---- skill dictionary for client-side resume analysis ---------------------
const SKILLS = {
  "Operations":["BPO","BPM","contact center","call center","service delivery","operations","SLA","KPI","OKR","workforce","WFM","capacity planning","quality assurance","QA","six sigma","lean","continuous improvement","process optimization"],
  "Leadership":["P&L","profit and loss","budget","forecast","team management","leadership","strategic","governance","stakeholder","executive","board","steering","transformation","transition","migration"],
  "Customer":["customer experience","CX","customer success","customer service","customer care","customer satisfaction","CSAT","NPS","retention","loyalty","escalation","complaint"],
  "Technology":["AI","GenAI","generative AI","automation","RPA","digital transformation","analytics","dashboard","Salesforce","Zendesk","Genesys","NICE","Verint","CRM"],
  "Industry":["telecom","BFSI","banking","financial","insurance","healthcare","retail","e-commerce","technology","SaaS","fintech","travel","hospitality"]
};

const STATUS_KEY="autohire_status_v2";
const RESUME_KEY="autohire_resume_v2";        // legacy single-resume text (migrated on first load)
const RESUMES_KEY="autohire_resumes_v2";      // multi-resume store: {active, list:[{id,name,text}]}

let status = JSON.parse(localStorage.getItem(STATUS_KEY)||"{}");
let resumes = [];            // [{id,name,text,fileObj,fileName,parsing,error}] — fileObj in-memory only
let activeResumeId = null;   // which resume the tool (Quick Match, Genie, Deep Match) runs against
let resumeText = "";         // active resume's text (kept in sync; existing code reads this)
let resumeSkills = {};
let resumeExtras = "";   // profile extras (certs, achievements, etc.) — folded into re-rank
// Deep Match sends the ACTUAL uploaded File to the backend (real bytes → server hash matches the
// CLI cache). File objects are NOT persisted across reloads on purpose — if a resume was only
// restored from storage as text, Deep Match asks for a re-upload rather than silently evaluating
// reconstructed/stale content (guardrail A).
let resumeFileObj = null;    // active resume's File (in-memory only)
let resumeFileName = null;
// ---- load persisted resumes (text only) + migrate legacy single resume ----
(function(){
  let stored=null;
  try{ stored=JSON.parse(localStorage.getItem(RESUMES_KEY)||"null"); }catch(e){}
  if(stored && stored.list && stored.list.length){
    resumes=stored.list.map(r=>({id:r.id, name:r.name, text:r.text||"", fileObj:null, fileName:r.name, parsing:false, error:null}));
    activeResumeId=stored.active || (resumes.length?resumes[0].id:null);
  }else{
    const legacy=localStorage.getItem(RESUME_KEY)||"";
    if(legacy && legacy.trim()){
      resumes=[{id:"r_legacy", name:"My resume", text:legacy, fileObj:null, fileName:"My resume", parsing:false, error:null}];
      activeResumeId="r_legacy";
    }
  }
  resumeText=(resumes.find(x=>x.id===activeResumeId)||{}).text||"";
})();

// ---- init -----------------------------------------------------------------
const QA_KEY="autohire_qa_bank_v3";
let qaBank = JSON.parse(localStorage.getItem(QA_KEY)||"[]");

function init(){
  checkFileOrigin();        // file:// → auto-redirect to the server if running, else show banner
  document.getElementById("resume-text").value = resumeText;
  renderResumeList();
  buildFilterOptions();
  buildChips();
  buildJobSelectors();
  renderJobs();
  if(resumeText) analyzeResume(false);
  loadExtras();
  seedQaBank();
  renderQaList();
  // refresh-date placeholder (the .lf span is updated live by pingServer) + active-resume badge
  document.querySelectorAll(".refresh-badge").forEach(e=>e.innerHTML='<span class="dot"></span>Jobs fetched: <span class="lf">'+LAST+'</span>');
  updateActiveResume();
  // genie greets you on the orb after a beat (only if the card isn't already open)
  if(!sessionStorage.getItem("justRefreshed")){
    setTimeout(()=>{ if(!document.getElementById("genie-card").classList.contains("show")) genieBubble("Hi "+activeName()+"! 👋 Tap me to chat — ask 'what kind of company is TaskUs?' or 'why Dutch?'."); },1200);
  }
  // toast after a manual reload — context-aware
  if(sessionStorage.getItem("justRefreshed")){
    sessionStorage.removeItem("justRefreshed");
    showToast({title:"Page reloaded",body:"Jobs last fetched: "+LAST+(LIVE?"":". For live web refresh, ask the Genie \"how does refresh work\".")},6000);
  }
  // live-mode detection + auto-refresh (only meaningful when served over http)
  (async()=>{
    const live=await pingServer();
    setLive(live);
    setupAuto();
    // stale-on-reopen: if served live and the data is older than the chosen interval, refresh now
    if(live){
      const h=parseInt(localStorage.getItem("autoInterval")||"0",10);
      if(h>0){
        const ageHours=(Date.now()-new Date(LAST+" "+new Date().getFullYear()).getTime())/3600000;
        // LAST is date-only "YYYY-MM-DD"; if that parses stale (older than h hours), kick a refresh
        const today=new Date().toISOString().slice(0,10);
        if(LAST!==today){ liveRefresh(); }
      }
    }
  })();
}

// ---- Q&A answer bank ------------------------------------------------------
function seedQaBank(){
  // fold in the AI-seeded answers (only those not already saved by the user)
  INTERVIEW_SEED.forEach(s=>{
    if(!qaBank.some(q=>q.question.toLowerCase()===s.question.toLowerCase())){
      qaBank.push({question:s.question,answer:s.answer,jobUrl:s.jobUrl,company:s.company,seeded:true});
    }
  });
  localStorage.setItem(QA_KEY,JSON.stringify(qaBank));
}

function normalizeQ(q){return q.toLowerCase().replace(/[^a-z0-9 ]/g,"").replace(/\s+/g," ").trim();}

function findAnswer(){
  const q=document.getElementById("qa-question").value.trim();
  const out=document.getElementById("qa-find-out");
  if(!q){out.innerHTML="";return;}
  const nq=normalizeQ(q);
  const nqWords=nq.split(" ").filter(w=>w.length>3);
  // exact-ish match first
  let best=null,bestScore=0;
  qaBank.forEach(item=>{
    const ni=normalizeQ(item.question);
    if(ni===nq){best=item;bestScore=100;return;}
    // word overlap
    const niWords=ni.split(" ").filter(w=>w.length>3);
    const overlap=nqWords.filter(w=>niWords.includes(w)).length;
    const score=Math.round(overlap/Math.max(nqWords.length,1)*100);
    if(score>bestScore){bestScore=score;best=item;}
  });
  if(best && bestScore>=40){
    out.innerHTML=`<div class="qa-match">
      <div class="q">${esc(best.question)} <span class="meta">${best.company||""} · ${best.seeded?"seeded":"saved"} · ${bestScore}% match</span></div>
      <div class="a">${esc(best.answer)}</div>
      <button class="dl-btn copy" style="margin-top:8px" onclick="navigator.clipboard.writeText(${JSON.stringify(best.answer)}).then(()=>{this.textContent='Copied!';setTimeout(()=>this.textContent='Copy answer',1500)})">Copy answer</button>
    </div>`;
  }else{
    out.innerHTML=`<div class="notice">No saved answer for this question yet (${bestScore}% best match). To get a human-sounding answer, tell the assistant: <code>give me a human-like answer to: ${esc(q)}</code> — then paste it back and click "Add new answer" to save it for next time.</div>`;
  }
}

function showAddAnswer(){document.getElementById("qa-add-out").style.display="block";document.getElementById("qa-answer").focus();}
function saveAnswer(){
  const q=document.getElementById("qa-question").value.trim();
  const a=document.getElementById("qa-answer").value.trim();
  if(!q||!a){alert("Type a question and paste an answer first.");return;}
  const sel=document.getElementById("prep-job-select").value;
  const job=JOBS.find(j=>j.url===sel);
  qaBank.push({question:q,answer:a,jobUrl:sel||"",company:job?job.company:"",seeded:false});
  localStorage.setItem(QA_KEY,JSON.stringify(qaBank));
  document.getElementById("qa-answer").value="";
  document.getElementById("qa-add-out").style.display="none";
  renderQaList();
  findAnswer();
}
function deleteAnswer(i){
  qaBank.splice(i,1);
  localStorage.setItem(QA_KEY,JSON.stringify(qaBank));
  renderQaList();
}
// format a readymade answer: escape, preserve line breaks, render as a readable paragraph.
// (Answers are flowing first-person voice — no SITUATION/TASK/ACTION/RESULT labels.)
function fmtAns(a){
  return "<p>"+esc(a).replace(/\n/g,"<br>")+"</p>";
}
function qaDisclaimer(){
  const own=activeIsOwn();
  const profile = own ? "the built-in sample profile" : "a different sample profile (not yours)";
  return `<div class="notice" style="margin:10px 0;border-left:4px solid var(--yellow);background:rgba(234,179,8,.08);color:#fcd34d;font-size:.82rem;line-height:1.5">⚠ <b>Illustrative templates, not a script.</b> These answers show you <i>how to answer each question in a natural first-person voice</i> — every number, %, tool, method, role and date is a sample grounded in ${profile}. Replace them with <b>your real</b> figures and details before you use any answer in an interview${own?"":" — especially the company names, scale and clients, which are not yours"}.</div>`;
}
function renderQaList(){
  const el=document.getElementById("qa-list");
  if(!qaBank.length){el.innerHTML=`<p class="notice">Answer bank is empty. The TaskUs role comes with 3 seeded answers — they'll appear once you pick that job or search a matching question.</p>`;return;}
  el.innerHTML=qaDisclaimer()+`<div class="section-label" style="margin-top:14px">${qaBank.length} saved answer${qaBank.length!==1?"s":""}</div>`+
    qaBank.map((item,i)=>`<div class="qa-item">
      <div class="q">${esc(item.question)} <span class="meta">${item.company?"· "+esc(item.company):""} ${item.seeded?"· seeded":""}</span></div>
      <div class="a">${esc(item.answer)}</div>
      <button class="dl-btn copy" style="margin-top:6px" onclick="navigator.clipboard.writeText(${JSON.stringify(item.answer)}).then(()=>{this.textContent='Copied!';setTimeout(()=>this.textContent='Copy',1500)})">Copy</button>
      <button class="dl-btn txt" style="margin-top:6px" onclick="deleteAnswer(${i})">Delete</button>
    </div>`).join("");
}

// ---- Genie ----------------------------------------------------------------
const WISH_LABEL={tailor:"a complete tailored resume (full chronology, formatted)",cover:"a cover letter (full-career summary)",interview:"interview prep (likely questions + human-like answers)",answers:"human-like answers to the likely interview questions",chances:"an honest comparison of my profile vs this job, my real chances, and what to fix",referral:"a referral / networking message",negotiate:"a salary negotiation script",generic:"what I asked for, tailored to my profile and the target role"};

// ---- Genie (free-text + voice, lives on the Jobs home page) ---------------
function detectJob(wish){
  const w=(wish||"").toLowerCase();
  // match any eligible job whose company name appears in the wish
  const elig=JOBS.filter(j=>j.eligible);
  for(const j of elig){
    const co=(j.company||"").toLowerCase().trim();
    if(co && w.includes(co)) return j;
  }
  // also try a keyword from the title
  for(const j of elig){
    const t=(j.title||"").toLowerCase();
    const key=t.split(/\s+/).find(k=>k.length>4 && w.includes(k));
    if(key) return j;
  }
  return elig[0]||null; // default to top match
}
function detectIntent(wish){
  const w=(wish||"").toLowerCase();
  if(/\b(resume|tailor|cv)\b/.test(w)) return "tailor";
  if(/\bcover\s*letter|covering\s*letter/.test(w)) return "cover";
  if(/\binterview|prep\s*me|prepare/.test(w)) return "interview";
  if(/\bchances|fit|match\s*me|how\s*(do|are)\s*i|my\s*odds/.test(w)) return "chances";
  if(/\breferral|network|reach\s*out|connect\s*with/.test(w)) return "referral";
  if(/\bsalary|negotiate|offer|compensation|ctc/.test(w)) return "negotiate";
  return "generic";
}

function buildGeniePrompt(wish,intent,j){
  const ex=getExtras();
  const lines=[];
  lines.push("Act as my career assistant. Below is everything about me and exactly what I need. Read it carefully — my career spans 21+ years across MULTIPLE sectors (insurance, travel & hospitality, BPO, NBFC, recruitment & staffing), NOT all in BPO. Project it accurately everywhere, and address me as 'you'.");
  lines.push("");
  lines.push("=== MY RESUME ===");
  lines.push(resumeText||"[No resume uploaded yet — ask me to upload it first.]");
  if((ex.files&&ex.files.length)||ex.links||ex.note){
    lines.push("");
    lines.push("=== MY CERTIFICATES / ACHIEVEMENTS / EXTRAS (uploaded or pasted) ===");
    (ex.files||[]).forEach(f=>{lines.push("--- "+f.name+" ---"); lines.push(f.text);});
    if(ex.links&&ex.links.trim()){lines.push("Links:"); lines.push(ex.links.trim());}
    if(ex.note&&ex.note.trim()){lines.push("Notes:"); lines.push(ex.note.trim());}
  }
  lines.push("");
  lines.push("=== TARGET ROLE ===");
  lines.push(`${j.title} at ${j.company||"(company)"}  |  AI match: ${j.matchScore}/100 (${j.recommendation})`);
  lines.push("Function: "+j.function+"  |  Seniority: "+j.seniority+"  |  Location: "+j.location+"  |  Work type: "+j.workType);
  if(j.summary)lines.push("Match rationale: "+j.summary);
  if(j.strengths&&j.strengths.length)lines.push("Strengths: "+j.strengths.slice(0,5).join(" | "));
  if(j.gaps&&j.gaps.length)lines.push("Gaps to address: "+j.gaps.slice(0,3).join(" | "));
  lines.push("");
  lines.push("=== MY WISH ===");
  lines.push(wish);
  lines.push("");
  lines.push("=== WHAT I NEED ===");
  lines.push("Please produce "+WISH_LABEL[intent]+".");
  lines.push("");
  lines.push("REQUIREMENTS: (1) Human voice — not AI-sounding. Avoid these words completely: spearheaded, orchestrated, leveraged, synergies, passionate, results-driven, proven track record, seamless, holistic, cutting-edge. Use concrete varied verbs with real numbers from my resume. (2) Accurate to my real 21-year multi-sector career — never claim all my years were in BPO or one sector; the framing is '21+ years across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing and NBFC'. (3) If a resume: include ALL 6 real roles in reverse-chronological order with full Mon YYYY dates. (4) Tailored to this job's terminology. (5) Deliver as ready-to-use text (and offer DOC/PDF if it's a resume or cover letter).");
  return lines.join("\n");
}

// ---- Voice input (Web Speech API, Chrome) --------------------------------
let _rec=null,_listening=false;
function toggleVoice(){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  const mic=document.getElementById("gc-mic");
  if(!SR){alert("Voice input needs Google Chrome. Type your question instead.");return;}
  if(_listening){_rec&&_rec.stop();return;}
  genieOpen();
  _rec=new SR();_rec.lang="en-US";_rec.interimResults=true;_rec.continuous=false;
  const input=document.getElementById("gc-input");
  const base=input.value?input.value+" ":"";
  _rec.onstart=()=>{_listening=true;mic.textContent="🔴";mic.style.color="#e74c3c";};
  _rec.onerror=()=>{_listening=false;mic.textContent="🎤";mic.style.color="";};
  _rec.onend=()=>{_listening=false;mic.textContent="🎤";mic.style.color="";};
  _rec.onresult=e=>{
    let txt="";
    for(let i=e.resultIndex;i<e.results.length;i++)txt+=e.results[i][0].transcript;
    input.value=(base+txt).trim();
  };
  _rec.start();
}

function buildFilterOptions(){
  const locs=[...new Set(JOBS.map(j=>j.location).filter(l=>l&&l!=="Not specified"))].sort();
  const works=[...new Set(JOBS.map(j=>j.workType))].sort();
  const funcs=[...new Set(JOBS.map(j=>j.function))].sort();
  const sens=["VP","C-Level","Senior Director","Associate Director","Head","GM","Director","Other"]
    .filter(s=>JOBS.some(j=>j.seniority===s));
  const fill=(id,opts)=>{const el=document.getElementById(id);
    opts.forEach(o=>{const opt=document.createElement("option");opt.value=o;opt.textContent=o;el.appendChild(opt);});};
  fill("f-location",locs);fill("f-work",works);fill("f-func",funcs);fill("f-sen",sens);
}

let curVerdict="all";
const VERDICTS=[["all","All"],["strong","Strong match"],["apply","Apply"],["consider","Consider"],["skip","Skip"]];
function buildChips(){
  const el=document.getElementById("verdict-chips");
  el.innerHTML=VERDICTS.map(([v,l])=>`<button class="chip ${v===curVerdict?'active':''}" onclick="setVerdict('${v}')">${l}</button>`).join("");
}
function setVerdict(v){curVerdict=v;buildChips();renderJobs();}

function buildJobSelectors(){
  const elig=JOBS.filter(j=>j.eligible);
  const cvOpts=elig.map(j=>`<option value="${j.url}">${HAS_TAILORED.has(j.url)?"★ ":""}#${j.rank} ${j.company} — ${j.title}</option>`).join("");
  const prepOpts=elig.map(j=>`<option value="${j.url}">#${j.rank} ${j.company} — ${j.title}</option>`).join("");
  document.getElementById("cv-job-select").innerHTML=`<option value="">— Select a job —</option>`+cvOpts;
  document.getElementById("prep-job-select").innerHTML=`<option value="">— Select a job —</option>`+prepOpts;
}

// ---- tab switching --------------------------------------------------------
let curTab="jobs", lastOpenedJob=null;
function switchTab(t){
  curTab=t;
  document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x.dataset.tab===t));
  ["jobs","resume","cv","prep"].forEach(p=>document.getElementById("tab-"+p).style.display=(p===t?"block":"none"));
}

// ---- jobs rendering -------------------------------------------------------
function band(j){return j.scoreBand|| (j.matchScore>=80?"strong":j.matchScore>=65?"good":j.matchScore>=50?"ok":"low");}
function verdictOf(j){
  const r=(j.recommendation||"").toLowerCase();
  if(r.includes("strong"))return"strong";if(r.includes("apply"))return"apply";
  if(r.includes("consider"))return"consider";return"skip";
}
function yourFit(j){
  if(!resumeText)return null;
  const jobTerms=extractJobTerms(j);
  if(!jobTerms.length)return 0;
  const blob=(resumeText+" "+resumeExtras).toLowerCase();
  const hits=jobTerms.filter(t=>blob.includes(t.toLowerCase()));
  return Math.round(hits.length/jobTerms.length*100);
}

function passesFilters(j){
  const q=safeStr(document.getElementById("search").value).toLowerCase().trim();
  const searchable=[j.company,j.title,j.snippet,j.summary].map(safeStr).join(" ").toLowerCase();
  if(q && !searchable.includes(q))return false;
  if(curVerdict!=="all"){
    if(curVerdict==="strong"&&band(j)!=="strong")return false;
    if(curVerdict==="apply"&&!(j.recommendation||"").toLowerCase().includes("apply"))return false;
    if(curVerdict==="consider"&&!(j.recommendation||"").toLowerCase().includes("consider"))return false;
    if(curVerdict==="skip"&&verdictOf(j)!=="skip")return false;
  }
  if(document.getElementById("f-location").value!=="all"&&safeStr(j.location)!==document.getElementById("f-location").value)return false;
  if(document.getElementById("f-work").value!=="all"&&safeStr(j.workType)!==document.getElementById("f-work").value)return false;
  if(document.getElementById("f-func").value!=="all"&&safeStr(j.function)!==document.getElementById("f-func").value)return false;
  if(document.getElementById("f-sen").value!=="all"&&safeStr(j.seniority)!==document.getElementById("f-sen").value)return false;
  if(j.matchScore<parseInt(document.getElementById("f-score").value))return false;
  if(document.getElementById("f-eligible").checked&&!j.eligible)return false;
  if(document.getElementById("f-status").checked){
    const s=status[j.url];if(s==="applied"||s==="skipped")return false;
  }
  return true;
}

function sortJobs(list){
  const key=document.getElementById("sort").value;
  const senOrder={"C-Level":0,"VP":1,"Senior Director":2,"Director":3,"Associate Director":4,"Head":5,"GM":6,"Other":7};
  list.sort((a,b)=>{
    if(key==="company")return (a.company||"").localeCompare(b.company||"");
    if(key==="seniority")return (senOrder[a.seniority]??9)-(senOrder[b.seniority]??9);
    if(key==="yourfit")return (yourFit(b)||0)-(yourFit(a)||0);
    return b.matchScore-a.matchScore;
  });
  // eligible always above ineligible within same sort
  list.sort((a,b)=>(b.eligible?1:0)-(a.eligible?1:0));
}

function renderJobs(){
  const list=JOBS.filter(passesFilters);
  sortJobs(list);
  // stats
  const elig=JOBS.filter(j=>j.eligible);
  document.getElementById("stats").innerHTML=[
    ["Jobs",JOBS.length],["Eligible",elig.length],["Strong",JOBS.filter(j=>band(j)==="strong").length],
    ["Apply+",JOBS.filter(j=>j.matchScore>=65).length],["Tracked",Object.keys(status).length]
  ].map(([l,n])=>`<div class="stat"><div class="n">${n}</div><div class="l">${l}</div></div>`).join("");
  document.getElementById("jobs-badge").textContent=elig.length;
  const el=document.getElementById("job-list");
  // transparency: when a non-Srikant resume is active, the per-card analysis
  // (strengths/summary/gaps) still reflects the built-in Srikant profile — say so.
  const profileNote=(resumeText && !/srikant/i.test(detectResumeName(resumeText)||""))
    ? `<div class="notice" style="margin:0 0 10px">Heads up — the AI scores and written analysis on each card belong to the built-in reference profile, not your uploaded resume. Candidate-specific fitment is <b>not evaluated</b> yet (no "Your fit %" badge is shown). Ask the 🧞 Genie "analyze <company> for my resume" for a mandatory-requirement evidence check.</div>` : "";
  if(!list.length){el.innerHTML=`${profileNote}<div class="empty">No jobs match these filters.</div>`;return;}
  el.innerHTML=profileNote+list.map(jobCard).join("");
}

function jobCard(j){
  const b=band(j);const yf=yourFit(j);
  const gates=resumeText?checkMandatoryGates(j):null;
  const st=status[j.url]||"";
  const dims=[["Role fit","roleFit"],["Seniority","seniorityFit"],["Responsibility","responsibilityFit"],["Industry","industryFit"],["Experience","experienceFit"]];
  const bars=dims.map(([l,k])=>`<div class="dim"><span>${l}</span><div class="bar"><i style="width:${j.scores[k]||0}%"></i></div><span class="v">${j.scores[k]||0}</span></div>`).join("");
  return `<div class="job ${j.eligible?'eligible':''}" id="card-${j.rank}">
    <div class="job-head" onclick="toggleCard(${j.rank})">
      <h3>${esc(j.title)} <span class="tag">#${j.rank}</span>${HAS_TAILORED.has(j.url)?' <span class="tag" style="background:rgba(129,140,248,.2);color:var(--accent2)">★ tailored resume</span>':''}</h3>
      <div class="job-meta">
        <span class="co">${esc(j.company)}</span>
        <span class="score-pill ${b}">${j.matchScore} · ${(j.recommendation||'').replace('Strong match','Strong').replace('Apply','Apply')}</span>
        ${yf!==null?`<span class="your-fit">Your fit ${yf}%</span>`:''}
        ${gates?`<span class="tag" style="background:rgba(234,179,8,.18);color:#92400e">Gates ${gates.met}/${gates.total}</span>`:''}
        <span class="tag">${j.function}</span>
        <span class="tag">${j.seniority}</span>
        <span class="tag">${j.location}</span>
        <span class="tag">${j.workType}</span>
        ${st?`<span class="tag" style="background:var(--accent);color:var(--bg)">${st}</span>`:''}
      </div>
    </div>
    <div class="job-body">
      <div class="dim-bars">${bars}</div>
      <div class="section-label">Summary</div><p>${esc(personalize(j.summary||''))}</p>
      ${j.strengths&&j.strengths.length?`<div class="section-label">Strengths</div><ul>${j.strengths.map(s=>`<li>${esc(personalize(s))}</li>`).join('')}</ul>`:''}
      ${j.gaps&&j.gaps.length?`<div class="section-label">Gaps</div><ul>${j.gaps.map(g=>`<li>${esc(personalize(g))}</li>`).join('')}</ul>`:''}
      ${j.eligibilityReason?`<div class="section-label">Eligibility</div><p>${esc(personalize(j.eligibilityReason))}</p>`:''}
      ${j.confidenceReason?`<div class="section-label">Confidence (${j.confidence||'?'})</div><p>${esc(personalize(j.confidenceReason))}</p>`:''}
      ${(()=>{const n=jobNotes(j);return n.length?`<div class="data-notes"><b>ℹ Data notes:</b> ${n.map(x=>esc(x)).join(' · ')}</div>`:'';})()}
      <div class="status-row">
        ${['saved','applying','applied','skipped'].map(s=>`<button class="status-btn ${st===s?'active':''}" onclick="setStatus('${j.url}','${s}',event)">${s.charAt(0).toUpperCase()+s.slice(1)}</button>`).join('')}
      </div>
      <a class="apply-link" href="${j.url}" target="_blank" rel="noopener">View original posting →</a>
    </div>
  </div>`;
}

function toggleCard(r){
  const el=document.getElementById("card-"+r);
  const opening=!el.classList.contains("open");
  el.classList.toggle("open");
  if(opening){ lastOpenedJob=JOBS.find(j=>j.rank===r)||null; genieProactive("Opened "+(lastOpenedJob?esc(lastOpenedJob.company):"this job")+" — ask me \"why "+(lastOpenedJob?esc(lastOpenedJob.company):"this company")+"?\" for my take."); }
}

function setStatus(url,s,e){e.stopPropagation();
  if(status[url]===s)delete status[url];else status[url]=s;
  localStorage.setItem(STATUS_KEY,JSON.stringify(status));renderJobs();
  const j=JOBS.find(x=>x.url===url);
  if(j&&status[url]) genieProactive((j.company||"Job")+" → "+status[url]+" ✓ saved.");
}

// ---- resume tab -----------------------------------------------------------
// ---- multi-resume state helpers ----
function persistResumes(){
  try{
    localStorage.setItem(RESUMES_KEY, JSON.stringify({
      active: activeResumeId,
      list: resumes.map(r=>({id:r.id, name:r.name, text:r.text}))
    }));
  }catch(e){}
}
// sync the legacy single-resume view (resumeText / resumeFileObj / resumeFileName + the textarea)
// from whichever resume is active. Existing code (jobCard, renderJobs, Genie, CV, Deep Match) reads
// these, so they stay in sync with the selected resume.
function syncActiveResume(){
  const r=resumes.find(x=>x.id===activeResumeId);
  if(!r){ resumeText=""; resumeFileObj=null; resumeFileName=null; }
  else{
    resumeText=r.text||"";
    resumeFileObj=r.fileObj||null;      // null after reload (not persisted) → guardrail A
    resumeFileName=r.fileName||r.name||null;
  }
  const ta=document.getElementById("resume-text"); if(ta) ta.value=resumeText;
}
function selectResume(id){
  if(!resumes.some(x=>x.id===id)) return;
  activeResumeId=id;
  syncActiveResume();
  persistResumes();
  renderResumeList();
  if(resumeText) analyzeResume();
  else { document.getElementById("resume-out").innerHTML=""; updateActiveResume(); renderJobs(); }
}
function deleteResume(id){
  const wasActive=activeResumeId===id;
  resumes=resumes.filter(x=>x.id!==id);
  if(wasActive){
    activeResumeId=resumes.length?resumes[resumes.length-1].id:null;
    syncActiveResume();
    if(resumeText) analyzeResume();
    else { document.getElementById("resume-out").innerHTML=""; updateActiveResume(); renderJobs(); }
  }
  renderResumeList(); persistResumes();
}
async function reuploadResumeFile(id, fileInput){
  const r=resumes.find(x=>x.id===id); if(!r) return;
  const file=fileInput.files[0]; if(!file) return;
  r.fileObj=file; r.fileName=file.name; r.parsing=true; r.error=null;
  if(activeResumeId===id){ resumeFileObj=file; resumeFileName=file.name; }
  renderResumeList();
  const hint=document.getElementById("upload-hint");
  try{
    const text=await parseResumeText(file, hint, file.name);
    r.text=text; r.parsing=false;
    if(activeResumeId===id){ resumeText=text; document.getElementById("resume-text").value=text; analyzeResume(); if(hint) hint.textContent=file.name+" re-uploaded ✓ — file ready for Deep Match."; }
  }catch(err){
    r.error=(err&&err.message)||String(err); r.parsing=false;
    if(hint) hint.textContent=file.name+" parse failed — "+r.error;
    console.warn(err);
  }
  renderResumeList(); persistResumes();
  fileInput.value="";
}
function renderResumeList(){
  const el=document.getElementById("resume-list"); if(!el) return;
  if(!resumes.length){
    el.innerHTML='<div class="resume-empty">No resumes yet — add one above (or paste text below).</div>';
    return;
  }
  el.innerHTML='<div class="resume-list-head">Your resumes <span class="resume-list-hint">(select one to use it)</span></div>'+
    resumes.map(r=>{
      const active=r.id===activeResumeId;
      const fileReady=!!r.fileObj;
      const status = r.parsing ? '<span class="rs parsing">reading…</span>'
                   : r.error ? '<span class="rs err">⚠ '+esc(r.error)+'</span>'
                   : fileReady ? '<span class="rs ok">file ready ✓</span>'
                   : '<span class="rs warn">text only — re-upload for Deep Match</span>';
      const reup = (!fileReady && !r.parsing) ? '<label class="rs-reup">📎 re-upload<input type="file" accept=".txt,text/plain,application/pdf,.pdf,.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document,.doc,application/msword" onchange="reuploadResumeFile(\''+r.id+'\', this)"></label>' : '';
      const words=r.text? r.text.split(/\s+/).filter(Boolean).length : 0;
      return '<div class="resume-item'+(active?' active':'')+'">'+
        '<label class="rs-radio"><input type="radio" name="active-resume" '+(active?'checked':'')+' onchange="selectResume(\''+r.id+'\')"></label>'+
        '<div class="rs-name">'+esc(r.name||'resume')+(words?' <span class="rs-words">'+words+' words</span>':'')+'</div>'+
        status + reup +
        '<button class="rs-del" title="Remove this resume" onclick="deleteResume(\''+r.id+'\')">✕</button>'+
      '</div>';
    }).join('');
}

// ---- file parse (.txt direct, .pdf via pdf.js, .docx via mammoth.js, .doc best-effort) ----
// Extracted so both addResumeFiles/handleResumeFile and reuploadResumeFile share one parser.
async function parseResumeText(file, hint, label){
  hint=hint||{}; label=label||file.name;
  const name=file.name.toLowerCase();
  const setHint = s => { if(hint && hint.textContent!==undefined) hint.textContent=s; };
  if(name.endsWith(".txt")||file.type==="text/plain"){
    return await file.text();
  }
  if(name.endsWith(".pdf")||file.type==="application/pdf"){
    setHint("Reading "+label+" (PDF)…");
    if(!window.pdfjsLib) throw new Error("pdf.js not loaded (offline?)");
    pdfjsLib.GlobalWorkerOptions.workerSrc="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
    const buf=await file.arrayBuffer();
    const pdf=await pdfjsLib.getDocument({data:buf}).promise;
    return (await extractPdfTextPreservingLayout(pdf)).trim();
  }
  if(name.endsWith(".docx")){
    setHint("Reading "+label+" (DOCX)…");
    if(!window.mammoth) throw new Error("mammoth.js not loaded (offline?)");
    const buf=await file.arrayBuffer();
    const res=await window.mammoth.extractRawText({arrayBuffer:buf});
    return res.value;
  }
  if(name.endsWith(".doc")||file.type==="application/msword"){
    setHint("Reading "+label+" (DOC)…");
    let txt="";
    if(window.mammoth){ try{ const buf=await file.arrayBuffer(); const res=await window.mammoth.extractRawText({arrayBuffer:buf}); txt=(res&&res.value)||""; }catch(_){} }
    if(!txt || txt.length<40){
      // Old binary .doc: UTF-16LE in the WordDocument stream — decode, strip non-printable,
      // drop OLE/style-table tokens + alphabet-sequence garbage.
      const buf=await file.arrayBuffer();
      const u16=new TextDecoder('utf-16le').decode(new Uint8Array(buf));
      txt=u16.replace(/[^\x20-\x7E\u00A0-\u024F\u2010-\u2027\r\n]/g," ")
             .replace(/\r/g,"\n")
             .replace(/\b(Root Entry|Microsoft Word|Word\.Document|MSWord|Normal|Heading|BodyText|Body Text|List|caption|Caption|Index|Preformatted Text|CompObj|OLE|Dokument|Footer|Header|Summary|Table)\b/g," ")
             .replace(/(?:[\x21-\x7E]\s){12,}/g," ")
             .replace(/[\t ]{2,}/g," ").replace(/([a-z])([A-Z])/g,"$1 $2").trim();
      const META=/^(Body|Text|List|Normal|Heading|Index|Root|Entry|Microsoft|Word|Table|CompObj|OLE|Dokument|Doc|Footer|Header|Summary|Caption|Preformatted|MSWord)$/;
      const matches=[...txt.matchAll(/[A-Z][A-Za-z]{2,}\s+[A-Z][A-Za-z]{2,}/g)];
      for(const m of matches){ const w=m[0].split(/\s+/); if(!META.test(w[0])&&!META.test(w[1])&&m[0].length<=40){ txt=txt.slice(m.index).trim(); break; } }
      txt = txt.replace(/^([A-Z][A-Za-z.'’-]+\s+[A-Z][A-Za-z.'’-]+)(?=\s+\S)/, "$1\n");
    }
    if(txt.length<40) throw new Error("too little text extracted");
    return txt;
  }
  throw new Error("unsupported file type");
}

function saveResume(){
  resumeText=document.getElementById("resume-text").value;
  const r=resumes.find(x=>x.id===activeResumeId);
  if(r){
    // text edited in the textarea → it may now differ from the original file's parsed text,
    // so invalidate the File (guardrail A: Deep Match will ask to re-upload rather than send
    // bytes that no longer match the visible text).
    if(r.text!==resumeText){ r.text=resumeText; r.fileObj=null; r.fileName=null; resumeFileObj=null; resumeFileName=null; renderResumeList(); }
    persistResumes();
  }else if(resumeText.trim()){
    // paste-only flow (no file uploaded): create a scratch resume entry so it joins the list.
    const id="r_"+Date.now();
    resumes.push({id, name:"Pasted resume", text:resumeText, fileObj:null, fileName:null, parsing:false, error:null});
    activeResumeId=id; persistResumes(); renderResumeList();
  }
}
function clearResume(){
  const ta=document.getElementById("resume-text"); if(ta) ta.value="";
  resumeText=""; resumeFileObj=null; resumeFileName=null;
  const r=resumes.find(x=>x.id===activeResumeId);
  if(r){ r.text=""; r.fileObj=null; r.fileName=null; }
  document.getElementById("resume-out").innerHTML="";
  persistResumes(); renderResumeList();
  updateActiveResume(); renderJobs();
}

// ---- file upload: each chosen file becomes a new resume; the last one is auto-selected ----
async function handleResumeFile(file){
  const id="r_"+Date.now()+Math.random().toString(36).slice(2,7);
  const entry={id, name:file.name, text:"", fileObj:file, fileName:file.name, parsing:true, error:null};
  resumes.push(entry);
  activeResumeId=id;
  syncActiveResume();           // sets resumeFileObj/resumeFileName from this entry + clears textarea
  renderResumeList();
  const hint=document.getElementById("upload-hint");
  try{
    const text=await parseResumeText(file, hint, file.name);
    entry.text=text; entry.parsing=false;
    resumeText=text; document.getElementById("resume-text").value=text;
    saveResume();               // updates entry.text + persists
    analyzeResume();
    if(hint) hint.textContent=file.name+" added ✓ — selected. Add more, or switch to Jobs → Run Deep Match.";
  }catch(err){
    entry.error=(err&&err.message)||String(err); entry.parsing=false;
    if(hint) hint.textContent=file.name+" parse failed — "+entry.error+". Re-save as .docx/.pdf or paste text below.";
    console.warn(err);
  }
  renderResumeList(); persistResumes();
}
document.getElementById("resume-file").addEventListener("change",function(e){
  const files=e.target.files; if(!files||!files.length) return;
  // sequential so each parse/hint message is intelligible; last one ends up active.
  (async()=>{ for(const f of files){ await handleResumeFile(f); } })();
  e.target.value="";   // allow re-selecting the same file later
});

// ---- profile extras (certifications, achievements, etc.) ------------------
const EXTRAS_KEY="autohire_extras_v3";
function getExtras(){return JSON.parse(localStorage.getItem(EXTRAS_KEY)||'{"links":"","note":"","files":[]}');}
function loadExtras(){
  const ex=getExtras();
  const lk=document.getElementById("ex-links"); if(lk)lk.value=ex.links||"";
  const nt=document.getElementById("ex-note"); if(nt)nt.value=ex.note||"";
  renderExtrasFiles(); updateExtrasNotice();
}
function saveExtras(){
  const ex=getExtras();
  const lk=document.getElementById("ex-links"); const nt=document.getElementById("ex-note");
  if(lk)ex.links=lk.value; if(nt)ex.note=nt.value;
  localStorage.setItem(EXTRAS_KEY,JSON.stringify(ex));
  rebuildExtrasBlob(); updateExtrasNotice();
}
function rebuildExtrasBlob(){
  const ex=getExtras();
  const parts=[];
  if(ex.links&&ex.links.trim())parts.push("Links:\n"+ex.links.trim());
  if(ex.note&&ex.note.trim())parts.push("Notes:\n"+ex.note.trim());
  (ex.files||[]).forEach(f=>parts.push(f.name+":\n"+f.text));
  resumeExtras=parts.join("\n\n");
  if(resumeText)analyzeResume(false); // re-rank with new keywords
}
function updateExtrasNotice(){
  const ex=getExtras();
  const links=(ex.links||"").split(/\n/).filter(l=>l.trim()).length;
  const files=(ex.files||[]).length;
  const note=(ex.note||"").trim()?1:0;
  const total=links+files+note;
  const el=document.getElementById("extras-out");
  if(el) el.innerHTML=total?`<div class="notice blue">${files} file${files!==1?"s":""}, ${links} link${links!==1?"s":""}${note?", notes":""} saved. These keywords now count toward your job re-rank, and the Genie folds them into every request.</div>`:`<div class="notice">Upload files or paste links — they sharpen matching and power the Genie. Minimal typing.</div>`;
}
function renderExtrasFiles(){
  const ex=getExtras(); const el=document.getElementById("extras-files-list");
  if(!el)return;
  if(!ex.files||!ex.files.length){el.innerHTML="";return;}
  el.innerHTML=`<div style="margin-top:10px">${ex.files.map((f,i)=>`<div class="qa-item" style="padding:8px 10px">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
      <span style="font-weight:700;font-size:.85rem">📄 ${esc(f.name)}</span>
      <button class="dl-btn txt" style="padding:4px 10px" onclick="removeExtraFile(${i})">Remove</button>
    </div>
    <div style="font-size:.78rem;color:var(--muted);margin-top:4px;max-height:60px;overflow:hidden">${esc(f.text.slice(0,200))}${f.text.length>200?"…":""}</div>
  </div>`).join("")}</div>`;
}
function removeExtraFile(i){
  const ex=getExtras(); ex.files.splice(i,1);
  localStorage.setItem(EXTRAS_KEY,JSON.stringify(ex));
  renderExtrasFiles(); rebuildExtrasBlob(); updateExtrasNotice();
}
async function handleExtrasFiles(fileList){
  const hint=document.getElementById("extras-upload-hint");
  const ex=getExtras(); if(!ex.files)ex.files=[];
  for(const file of fileList){
    const name=file.name.toLowerCase();
    let text="";
    try{
      if(name.endsWith(".txt")||file.type==="text/plain"){
        text=await file.text();
      }else if(name.endsWith(".pdf")||file.type==="application/pdf"){
        if(!window.pdfjsLib)throw new Error("pdf.js not loaded");
        pdfjsLib.GlobalWorkerOptions.workerSrc="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";
        const buf=await file.arrayBuffer(); const pdf=await pdfjsLib.getDocument({data:buf}).promise;
        text=await extractPdfTextPreservingLayout(pdf);
      }else if(name.endsWith(".docx")){
        if(!window.mammoth)throw new Error("mammoth.js not loaded");
        const buf=await file.arrayBuffer();
        text=(await window.mammoth.extractRawText({arrayBuffer:buf})).value;
      }else{
        hint.textContent="Skipped "+file.name+" (use .txt/.pdf/.docx)"; continue;
      }
      ex.files.push({name:file.name,text:text.trim()});
    }catch(err){hint.textContent="Could not read "+file.name+" — "+err.message;}
  }
  localStorage.setItem(EXTRAS_KEY,JSON.stringify(ex));
  hint.textContent=ex.files.length+" file(s) loaded ✓";
  renderExtrasFiles(); rebuildExtrasBlob(); updateExtrasNotice();
}
document.getElementById("extras-files").addEventListener("change",function(e){
  if(e.target.files&&e.target.files.length)handleExtrasFiles(e.target.files);
});

function analyzeResume(dorender=true){
  resumeText=document.getElementById("resume-text").value;
  if(!resumeText.trim()){document.getElementById("resume-out").innerHTML=`<p class="notice">Paste or upload your resume text first.</p>`;return;}
  resumeSkills={};
  Object.entries(SKILLS).forEach(([cat,terms])=>{
    const found=terms.filter(t=>resumeText.toLowerCase().includes(t.toLowerCase()));
    resumeSkills[cat]=found;
  });
  const yearsMatch=resumeText.match(/(\d{1,2})\+?\s*years/i);
  const years=yearsMatch?yearsMatch[1]:"?";
  const totalFound=Object.values(resumeSkills).reduce((a,b)=>a+b.length,0);
  const catsWithMatches=Object.entries(resumeSkills).filter(([_,f])=>f.length);
  // compact: one summary row always visible + a collapsible details that lists ONLY matched
  // skills per category (the old layout rendered every term of every category as a tag grid).
  let html=`<div class="profile-box compact">
    <div class="profile-summary">
      <span class="ps-item"><b>${years}+</b> yrs experience</span>
      <span class="ps-item"><b>${totalFound}</b> skills matched</span>
      <span class="ps-item">across <b>${catsWithMatches.length}</b>/${Object.keys(resumeSkills).length} categories</span>
    </div>`;
  if(totalFound){
    html+=`<details class="skill-details"><summary>Show matched skills by category (${totalFound})</summary><div class="skill-compact">`;
    catsWithMatches.forEach(([cat,found])=>{
      html+=`<div class="skill-cat"><span class="skill-cat-name">${esc(cat)}</span><span class="skill-found">${found.map(t=>esc(t)).join(', ')}</span></div>`;
    });
    html+=`</div></details>`;
  }else{
    html+=`<div class="skill-none">No skill keywords matched — that's fine, the re-rank still works on your experience text.</div>`;
  }
  html+=`</div>`;
  const name=detectResumeName(resumeText)||"your resume";
  updateActiveResume();
  setCandidateContext();   // candidate id + resume-version hash for candidate-specific eval
  if(dorender)renderJobs();
  setTimeout(()=>{
    genieProactive("Resume uploaded for "+activeName()+". Candidate-specific fitment has not been evaluated yet — the reference-profile AI scores on each card are not your scores. Ask me \"analyze <company> for my resume\" for a mandatory-requirement check.");
  },300);
  html+=`<div class="notice blue">${CANDIDATE_FIT_NOTICE}</div>`;
  html+=`<div class="notice">Tip: switch to the Jobs tab and ask the 🧞 Genie \"analyze <company> for my resume\" — I'll run a mandatory-requirement evidence check (no fabricated score) for jobs that declare one.</div>`;
  document.getElementById("resume-out").innerHTML=html;
}

function extractJobTerms(j){
  const blob=`${j.title} ${j.summary||''} ${(j.strengths||[]).join(' ')} ${j.roleFamilyActual||''} ${j.snippet||''}`;
  const all=[].concat(...Object.values(SKILLS));
  return all.filter(t=>blob.toLowerCase().includes(t.toLowerCase()));
}

// ---- CV help --------------------------------------------------------------
// ---- resume text → HTML (for .doc download + preview) ---------------------
// Convert an arbitrarily-pasted resume into the ### / ** / - marker format that
// resumeToHtml understands, so a tailored resume renders as structured sections
// (bold role headers + bullet points) instead of a flat paragraph dump.
function smartFormatResume(text){
  if(!text)return "";
  const lines=text.split(/\n/);
  const out=[];
  const headingRe=/^(summary|professional summary|core (competencies|skills)|technical skills|key skills|skills|experience|professional experience|employment|work history|work experience|education|certifications?|projects?|achievements?|awards?|profile|objective|highlights)\s*[:\-]?\s*$/i;
  const verbRe=/\b(Led|Drove|Managed|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Decreased|Generated|Streamlined|Implemented|Headed|Oversaw|Steered|Championed|Drove|Mentored|Trained|Hired|Recruited|Negotiated|Partnered|Architected|Designed|Rolled out|Transformed|Cut|Grew|Saved|Won|Secured|Resolved|Automated)\b/i;
  for(const raw of lines){
    const l=(raw||"").replace(/\s+$/,"");
    const t=l.trim();
    if(!t){out.push("");continue;}
    // explicit section heading on its own line
    if(headingRe.test(t)){out.push("### "+t.replace(/[:\-]\s*$/,"").toUpperCase());continue;}
    // explicit bullet markers
    if(/^[-•*▪◦]\s+/.test(t)){out.push("- "+t.replace(/^[-•*▪◦]\s+/,""));continue;}
    if(/^\d+[\.\)]\s+/.test(t)){out.push("- "+t.replace(/^\d+[\.\)]\s+/,""));continue;}
    // job entry: a line with a year-range / dates AND a separator (role at company, company — dates)
    if(/\b(19|20)\d{2}\b/.test(t) && (/—|–|-| at |,\s/.test(t)) && t.length<120){out.push("**"+t+"**");continue;}
    // action-verb line (a responsibility stated as a sentence, no marker)
    if(verbRe.test(t) && t.length<180 && !/:\s*$/.test(t)){out.push("- "+t);continue;}
    out.push(t);
  }
  return out.join("\n");
}
function resumeToHtml(text){
  // Sections delimited by "### TITLE". Body lines: "**bold role**", "- bullet", or plain.
  const clean=text.replace(/^###\s+/,"");          // strip a leading "### " if present
  const sections=clean.split(/\n###\s+/).map(s=>s.trim()).filter(Boolean);
  let html="";
  sections.forEach((sec,i)=>{
    const lines=sec.split(/\n/);
    const title=lines.shift().trim();
    if(i===0){
      // first section is NAME & HEADER — first body line = candidate name (big),
      // remaining lines = contact details (small, muted, below the name).
      const nameLine=(lines[0]||"").trim();
      const contactLine=lines.slice(1).join(" ").trim();
      if(/name\s*&\s*header/i.test(title) && nameLine){
        html+=`<div class="hdr">${esc(nameLine)}</div>`;
        if(contactLine)html+=`<div style="color:#555;font-size:11px;margin-bottom:14px">${esc(contactLine)}</div>`;
      }else{
        html+=`<div class="hdr">${esc(title)}</div>`;
        if(nameLine)html+=`<div style="color:#555;font-size:11px;margin-bottom:14px">${esc((nameLine+" "+contactLine).trim())}</div>`;
      }
      return;
    }
    html+=`<h3>${esc(title)}</h3>`;
    let inList=false;
    lines.forEach(raw=>{
      const line=raw.trim();
      if(!line)return;
      if(line.startsWith("**")){
        if(inList){html+="</ul>";inList=false;}
        const role=line.replace(/^\*\*/,"").replace(/\*\*$/,"").replace(/\*\*/g,"");
        html+=`<p style="margin:10px 0 2px;font-weight:700">${esc(role)}</p>`;
      }else if(line.startsWith("- ")){
        if(!inList){html+="<ul style=\"margin:0 0 6px 18px;padding:0\">";inList=true;}
        html+=`<li style="margin-bottom:3px">${esc(line.slice(2))}</li>`;
      }else{
        if(inList){html+="</ul>";inList=false;}
        html+=`<p style="margin:4px 0">${esc(line)}</p>`;
      }
    });
    if(inList)html+="</ul>";
  });
  return html;
}

// plain-text version (for .txt + jsPDF) — strip markup + normalize bullet chars so jsPDF's
// standard font doesn't garble • (U+2022) into "ð·".
function resumeToPlain(text){
  return text.replace(/^###\s+/gm,"").replace(/\*\*/g,"")
    .replace(/^[•▪◦*]\s*/gm,"- ").replace(/[•▪◦]/g,"-")
    .replace(/^name\s*&\s*header\s*$/im,"").trim();
}

function tailoredFor(url){return TAILORED_RESUMES.find(t=>t.url===url);}
function jobByUrl(url){return JOBS.find(x=>x.url===url);}
// true when the active resume is Srikant's built-in profile (or no resume uploaded yet)
function activeIsOwn(){
  if(!resumeText)return true;
  const n=detectResumeName(resumeText)||"";
  return /srikant/i.test(n);
}
// client-side tailored resume built FROM the uploaded resume (no LLM) — used when a
// non-Srikant resume is active, so downloads are the user's OWN resume, not Srikant's.
// ===== section-aware resume parser =====
// The permanent fix for the recurring tailored-CV problems (raw text + appended
// summary, "skill names" showing up as achievements, generic "Operations professional"
// headline for an insurance candidate): parse the pasted resume into structured
// sections ONCE, then every generator builds from that structure.
function parseResume(rt){
  const out={name:"",contact:"",summary:"",skills:[],experience:[],education:"",raw:rt||""};
  if(!rt)return out;
  const lines=rt.split(/\n/).map(l=>l.replace(/\s+$/,""));
  // heading matchers: match a heading at the START of a line; any text after the
  // heading word (+ optional :/-) is trailing content for that section. The old
  // end-anchored matchers missed real resumes that put "EXECUTIVE SUMMARY <text>"
  // or "PROFESSIONAL EXPERIENCE Company: …" on a single line — which caused the
  // whole resume to be dumped un-parsed and the tailored CV to balloon to 6 pages.
  const HEAD=[
    {k:'summary',   re:/^(executive\s+summary|summary\s+of\s+(qualifications|experience)|professional\s+(summary|profile|objective)|career\s+(objective|profile|summary|highlights)|(summary|objective|profile))\b\s*[:\-]?\s*/i},
    {k:'skills',    re:/^(core\s+(leadership\s+capabilities|competencies|skills|strengths)|technical\s+skills|key\s+skills|areas?\s+of\s+(expertise|strength)|competencies|skills\s*(?:&|and)\s*(expertise|highlights)|skills)\b\s*[:\-]?\s*/i},
    {k:'experience',re:/^(professional\s+experience|work\s+experience|employment(\s+history)?|work\s+history|career\s+history|experience)\b\s*[:\-]?\s*/i},
    {k:'education', re:/^(education(\s+(and|&)\s+certifications?)?|educational\s+qualifications|certifications?|academic\s+qualifications|qualifications)\b\s*[:\-]?\s*/i},
  ];
  const matchHead=(t)=>{for(const h of HEAD){const m=t.match(h.re);if(m)return {k:h.k,rest:t.slice(m[0].length).trim()};}return null;};
  // header = lines before the first recognized section heading
  let firstHeadingIdx=-1;
  for(let i=0;i<lines.length;i++){if(matchHead(lines[i].trim())){firstHeadingIdx=i;break;}}
  const hdrLines=firstHeadingIdx<0?lines.slice(0,Math.min(8,lines.length)):lines.slice(0,firstHeadingIdx);
  // name = first header line that isn't contact info; cut at first "|" or title word
  // so "SRIKANT KOLLU Director - Operations | BPO | P&L | …" yields "SRIKANT KOLLU".
  const TITLE_KW=/\b(Director|Manager|Head|VP|Vice\s+President|President|Chief|General\s+Manager|Associate|Senior|Principal|Lead|Specialist|Analyst|Consultant|Executive|Founder|Co-?founder|CEO|COO|CTO|CFO|CIO|Architect|Engineer|Advisor)\b/i;
  for(const raw of hdrLines){
    const t=raw.trim();if(!t)continue;
    if(/@|\d{3,}/.test(t))continue;
    if(/\b(address|mobile|phone|email|tel|contact|linkedin|github|portfolio)\b/i.test(t))continue;
    let cand=t.split(/\|/)[0].trim();
    const tm=cand.match(TITLE_KW);
    if(tm)cand=cand.slice(0,tm.index).trim();
    cand=cand.replace(/[,|].*$/,"").trim();
    const words=cand.split(/\s+/).filter(Boolean);
    if(words.length>=1&&words.length<=5&&!/\d/.test(cand)){out.name=cand;break;}
  }
  out.contact=hdrLines.filter(l=>l.trim()&&l.trim()!==out.name).join("  |  ").trim();
  // walk sections
  let cur=null,curEntry=null;
  const flushEntry=()=>{if(curEntry&&(curEntry.company||curEntry.position||curEntry.bullets.length)){out.experience.push(curEntry);}curEntry=null;};
  const verbRe=/\b(Led|Drove|Driving|Managed|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Decreased|Generated|Streamlined|Implemented|Headed|Oversaw|Steered|Championed|Mentored|Trained|Hired|Recruited|Negotiated|Partnered|Architected|Designed|Transformed|Cut|Grew|Saved|Won|Secured|Resolved|Automated|Rolled out|Conceptualized|Leveraged|Developed|Responsible|Accountable|Managing|Established|Set\s+up)\b/i;
  const MRE=/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|May|June|July|August|September|October|November|December)/i;
  const DATERX=new RegExp("\\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|May|June|July|August|September|October|November|December)\\s*\\d{2,4}|(?:19|20)\\d{2}|present|current|till\\s+date)\\b","i");
  function pushSkills(t){
    if(/^systems\s+worked\s*[:\-]/i.test(t)||/^tools\s+worked\s*[:\-]/i.test(t)){out.skills.push(...t.replace(/^[a-z\s]+worked\s*[:\-]\s*/i,"").split(/[,;|]/).map(s=>s.trim()).filter(Boolean));return;}
    const stripped=t.replace(/^[-•*▪◦]\s+/,"").replace(/^\d+[\.\)]\s+/,"");
    if(/[,;|]/.test(stripped)&&stripped.length<600){out.skills.push(...stripped.split(/[,;|]/).map(s=>s.trim()).filter(Boolean));}
    else out.skills.push(stripped);
  }
  function splitRoleDate(t){
    const pm=t.match(/\(([^)]+)\)/);
    if(pm)return {position:t.replace(/\([^)]*\)/,"").replace(/\s*\|.*$/,"").replace(/\s+/g," ").trim(),dates:pm[1].trim()};
    const dm=t.match(DATERX);
    if(dm)return {position:t.slice(0,dm.index).replace(/\s*\|.*$/,"").replace(/\s+/g," ").trim(),dates:t.slice(dm.index).replace(/\s*\|.*$/,"").trim()};
    return {position:t.replace(/\s+/g," ").trim(),dates:""};
  }
  function beginEntry(t){
    // "Company: NAME <dates> | <location> Role: TITLE"
    if(/^company\s*[:\-]/i.test(t)){
      flushEntry();
      let rest=t.replace(/^company\s*[:\-]\s*/i,"").trim();
      let position="",dates="";
      const rm=rest.match(/\b(role|position|title)\s*[:\-]\s*/i);
      if(rm){position=rest.slice(rm.index+rm[0].length).trim();rest=rest.slice(0,rm.index).trim();}
      const dm=rest.match(DATERX);
      if(dm){dates=rest.slice(dm.index).replace(/\s*\|.*$/,"").trim();rest=rest.slice(0,dm.index).trim();}
      rest=rest.split(/\s*\|/)[0].trim();
      curEntry={company:rest,position,dates,bullets:[]};return;
    }
    if(/^position\s*[:\-]/i.test(t)){
      if(!curEntry)curEntry={company:"",position:"",dates:"",bullets:[]};
      const sp=splitRoleDate(t.replace(/^position\s*[:\-]\s*/i,""));
      curEntry.position=sp.position;if(sp.dates)curEntry.dates=sp.dates;return;
    }
    if(/^role\s*[:\-]/i.test(t)){
      if(!curEntry)curEntry={company:"",position:"",dates:"",bullets:[]};
      const sp=splitRoleDate(t.replace(/^role\s*[:\-]\s*/i,""));
      curEntry.position=sp.position;if(sp.dates)curEntry.dates=sp.dates;return;
    }
    if(/^reason\s+for\s+(transition|leaving|exit)/i.test(t))return; // drop these lines
    // bare company line (no "Company:" prefix): ends in Ltd/Pvt/Inc/Services/...,
    // has no date and no action verb, isn't a bullet — e.g.
    // "INSPIRESTEK SOFTWARE & SOLUTIONS PVT. LTD."
    if(!curEntry && !/^[-•*▪◦\d]/.test(t) && !verbRe.test(t) && !DATERX.test(t)
       && /\b(ltd|limited|pvt|inc|corp|corporation|company|services|solutions|technologies|systems|group|llp|llc|gmbh)\b/i.test(t)
       && t.length<120){
      curEntry={company:t.replace(/\s*\|.*$/,"").trim(),position:"",dates:"",bullets:[]};return;
    }
    // bare role line with an inline date range: "Director – Ops | Noida   Jun 2024 – Present"
    if(!curEntry && !verbRe.test(t) && DATERX.test(t) && t.length<150){
      const sp=splitRoleDate(t);
      curEntry={company:"",position:sp.position,dates:sp.dates,bullets:[]};return;
    }
    if(curEntry){
      const stripped=t.replace(/^[-•*▪◦]\s+/,"").replace(/^\d+[\.\)]\s+/,"");
      const isBullet=/^[-•*▪◦]/.test(t)||/^\d+[\.\)]\s/.test(t);
      if(isBullet){curEntry.bullets.push(stripped);return;}
      if(/^projects?\s*[:\-]/i.test(t)){curEntry.bullets.push(t.replace(/^projects?\s*[:\-]\s*/i,""));return;}
      if(/^reason\s+for\s+(transition|leaving|exit)/i.test(t))return;
      if(/^process(es)?\s*[:\/]/i.test(t)||/^scope\s*[:\/]/i.test(t)){curEntry.bullets.push(t);return;}
      if(verbRe.test(t)&&t.length<260){curEntry.bullets.push(t);return;}
      if(!curEntry.position&&t.length<150){
        const sp=splitRoleDate(t);curEntry.position=sp.position;if(sp.dates)curEntry.dates=sp.dates;return;
      }
      curEntry.bullets.push(t);
    }
  }
  const startI=firstHeadingIdx<0?hdrLines.length:firstHeadingIdx;
  for(let i=startI;i<lines.length;i++){
    const t=lines[i].trim();
    if(!t)continue;
    const h=matchHead(t);
    if(h){
      flushEntry();cur=h.k;
      if(h.rest){
        if(cur==='summary')out.summary+=(out.summary?" ":"")+h.rest;
        else if(cur==='skills')pushSkills(h.rest);
        else if(cur==='experience')beginEntry(h.rest);
        else if(cur==='education')out.education+=(out.education?"\n":"")+h.rest;
      }
      continue;
    }
    if(cur==="summary"){out.summary+=(out.summary?" ":"")+t;continue;}
    if(cur==="skills"){pushSkills(t);continue;}
    if(cur==="experience"){beginEntry(t);continue;}
    if(cur==="education"){out.education+=(out.education?"\n":"")+t;continue;}
  }
  flushEntry();
  if(!out.name)out.name=detectResumeName(rt)||"Your Name";
  return out;
}
// word-boundary keyword match (stops "AI" matching the "ai" inside "campaign")
function hasKw(text,term){
  return new RegExp("\\b"+term.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")+"\\b","i").test(text);
}
// score + reorder a set of experience bullets by relevance to a job's keyword
// terms: result/quantified bullets and JD-keyword bullets rank first. Used by
// clientTailorResume (per role, top 4 kept) so the tailored resume LEADS with the
// bullets that matter for THIS JD instead of the original paste order.
function orderBulletsForJD(bullets,termsLower){
  const numRe=/\d+%|\d+\s*(cr|lacs?|crore|lakh|million|billion|people|associates|members|agents|advisors|branches|states|months|years|calls|tickets|seats|sites|offices)|\$\d|\b\d{2,}\b/i;
  const resultRe=/\b(recovered|recover|collected|collect|grew|grown|grow|improved|improve|increased|increase|decreased|decrease|reduced|reduce|cut|saved|save|won|achieved|achieve|delivered|deliver|drove|driven|drive|generated|generate|boosted|boost|raised|raise|converted|convert|secured|secure|slashed|doubled|tripled|scaled|scale|expanded|expand|streamlined|launched|launch|built)\b/i;
  const seen=new Set();
  return (bullets||[]).map(b=>{
    const lc=(b||"").toLowerCase();
    const key=lc.replace(/[^a-z0-9]/g,"").slice(0,80);
    const dup=seen.has(key);seen.add(key);
    const kw=termsLower.reduce((n,t)=>n+(lc.includes(t)?1:0),0);
    return {b,score:(resultRe.test(b)?5:0)+(numRe.test(b)?3:0)+kw,dup};
  }).filter(c=>!c.dup).sort((a,b)=>b.score-a.score).map(c=>c.b);
}
// robust job title — Pingidentity/Neweratech have the garbage title "Jobs" in the source
// data; fall back instead of printing "targeting the Jobs role".
function cleanTitle(j){
  const t=(j&&j.title)||"";
  if(!t||/^(jobs?|untitled|n\/a)$/i.test(t)||t.trim().length<4)return "the open role";
  return t;
}
function clientTailorResume(j){
  const rt=resumeText||"";
  const P=parseResume(rt);
  const termsLower=extractJobTerms(j).map(t=>t.toLowerCase());
  const hits=termsLower.filter(t=>hasKw(rt,t));
  const ym=rt.match(/(\d{1,2})\+?\s*years/i);
  const years=ym?ym[1]+"+":"";
  const title=cleanTitle(j), co=j.company||"the company";
  // targeted summary built from the user's PARSED headline (their words), not a generic template
  const sumS=P.summary?P.summary.split(/\.\s+/).filter(Boolean):[];
  const headline=sumS[0]?(sumS[0].replace(/\.$/,"")+"."):`Senior operations leader${years?" with "+years+" years' experience":""}`;
  const summary=`${headline} Targeting the ${title} at ${co}.`
    +(hits.length?` Strong alignment with this role on: ${hits.slice(0,8).join(", ")}.`:"");
  // competencies: job keywords found in resume, then matched parsed skills, then remaining skills
  const matchedSkills=P.skills.filter(s=>termsLower.some(t=>hasKw(s,t)));
  const competencies=[...new Set([...hits,...matchedSkills,...P.skills])].slice(0,14).join(", ");
  let s=`### NAME & HEADER\n${P.name||"Your Name"}${P.contact?("\n"+P.contact):""}`;
  s+=`\n### PROFESSIONAL SUMMARY (targeted for ${title} at ${co})\n${summary}`;
  s+=`\n### CORE COMPETENCIES (matched to this role)\n${competencies||"(add your core skills here)"}`;
  if(P.experience.length){
    s+=`\n### PROFESSIONAL EXPERIENCE`;
    for(const e of P.experience){
      const roleLine=[e.position,e.company].filter(Boolean).join(" — ")||"Role";
      s+=`\n**${roleLine}**${e.dates?" ("+e.dates+")":""}`;
      // ACTUAL tailoring: reorder this role's bullets by relevance to THIS JD,
      // keep the top 4 (was: all bullets in original paste order).
      const ordered=orderBulletsForJD(e.bullets,termsLower).slice(0,4);
      for(const b of ordered)s+=`\n- ${b}`;
      if(!ordered.length)s+=`\n- (add your key achievements for this role)`;
    }
  }else{
    s+=`\n### PROFESSIONAL EXPERIENCE\n(Your experience could not be parsed into roles. Re-paste your resume with a clear "Professional Experience" heading and "Company:" / "Role:" labels per role so the tool can tailor it.)`;
  }
  if(P.education)s+=`\n### EDUCATION & CERTIFICATIONS\n${P.education}`;
  return s;
}
// what the tailored resume actually CHANGED vs the uploaded original — shown in the
// CV Help tab under "Changes made", so the user sees the tailoring that was applied
// (summary rewritten, competencies reordered, bullets reordered + trimmed, gaps
// flagged) instead of a list of generic suggested bullets they had to edit.
function tailorChanges(j){
  const rt=resumeText||"";
  const P=parseResume(rt);
  const exOf=e=>isExcludedCompany(e.company)||isExcludedCompany(e.position||e.title||"");
  const excludedCount=(P.experience||[]).filter(exOf).length;
  P.experience=(P.experience||[]).filter(e=>!exOf(e));
  const termsLower=extractJobTerms(j).map(t=>t.toLowerCase());
  const hits=termsLower.filter(t=>hasKw(rt,t));
  const miss=termsLower.filter(t=>!hasKw(rt,t));
  const title=cleanTitle(j), co=j.company||"the company";
  const hasYears=/\d+\+?\s*years/i.test(rt);
  const ch=[];
  ch.push({t:"Summary", d:`Rewritten to target the ${title} role at ${co}. Leads with ${P.summary?"your existing headline":(hasYears?"your years of experience":"your background")} and the role's priority keywords, instead of a generic profile.`});
  if(hits.length) ch.push({t:"Core competencies", d:`Reordered to lead with the ${hits.length} skill${hits.length===1?"":"s"} this JD asks for: ${hits.slice(0,8).join(", ")}.`});
  if(P.experience.length){
    let kept=0,trimmed=0;
    for(const e of P.experience){
      const cap=5;  // matches BULLETS_PER_ROLE (cleanProfile)
      const n=(e.bullets||[]).length;
      kept+=Math.min(cap,n);
      trimmed+=Math.max(0,n-cap);
    }
    ch.push({t:"Experience bullets", d:`Reordered by relevance to this JD — the strongest, most role-relevant achievement bullet per role moved to the top. Top ${kept} kept${trimmed?`; ${trimmed} lower-relevance bullet${trimmed===1?"":"s"} trimmed to keep the resume concise (~2-3 pages).`:"."}`});
  }else{
    ch.push({t:"Experience bullets", d:`Could not parse your experience into roles. Check the Professional Experience section in the My Resume tab (clear headings + "Company:"/"Role:" labels per role), then upload again.`});
  }
  if(P.projects&&P.projects.length) ch.push({t:"Projects & initiatives", d:`${P.projects.length} project${P.projects.length===1?"":"s"} retained under "Selected Projects" — including employment-linked projects labelled in the source. Genuine career evidence is preserved, not discarded.`});
  if(P.achievements&&P.achievements.length) ch.push({t:"Achievements", d:`${P.achievements.length} quantified achievement${P.achievements.length===1?"":"s"} retained under "Selected Achievements" (e.g. recoveries, collections, ramp-up results).`});
  if((P.tools&&P.tools.length)||(P.languages&&P.languages.length)) ch.push({t:"Systems & languages", d:`${(P.tools||[]).length} system/tool${(P.tools||[]).length===1?"":"s"} separated from competencies under "Systems & Technology"; ${(P.languages||[]).length} language${(P.languages||[]).length===1?"":"s"} retained under "Languages".`});
  if(/\b(date of birth|dob|father'?s? name|mother'?s? name|gender|marital status)\b/i.test(rt)) ch.push({t:"Personal details", d:`Date of birth, gender, marital status and family details were excluded from the tailored resume (present in your source under Personal Details) — modern professional resumes omit these.`});
  if(miss.length) ch.push({t:"Gaps flagged", d:`${miss.length} JD keyword${miss.length===1?"":"s"} not present in your resume: ${miss.slice(0,6).join(", ")}. Consider adding concrete evidence for these before applying.`});
  if(excludedCount) ch.push({t:"Excluded roles", d:`${excludedCount} role${excludedCount===1?"":"s"} omitted per your exclude list (e.g. Iron Man Lifestyle). Edit EXCLUDED_COMPANIES in scripts/resume_engine_v2_patch.js + rebuild to change.`});
  return ch;
}
// pull achievement bullets from the PARSED EXPERIENCE section only (not skills),
// preferring RESULT bullets (a number + a result verb like recovered/grew/improved) over
// plain responsibility lines, max 2 per role for variety.
function clientBullets(j){
  const rt=resumeText||"";
  const P=parseResume(rt);
  if(!P.experience.length)return [];
  const terms=extractJobTerms(j).map(t=>t.toLowerCase());
  const numRe=/\d+%|\d+\s*(cr|lacs?|crore|lakh|million|billion|people|associates|members|agents|advisors|branches|states|months|years|calls|tickets|seats)|\$\d|\b\d{2,}\b/i;
  // result verbs = ACTION forms (base + past), \b-bounded so noun forms like "collection"
  // don't false-match "collect". Matches "recover"/"recovered" but not "collection".
  const resultRe=/\b(recovered|recover|collected|collect|grew|grown|grow|improved|improve|increased|increase|decreased|decrease|reduced|reduce|cut|saved|save|won|achieved|achieve|delivered|deliver|drove|driven|drive|generated|generate|boosted|boost|raised|raise|converted|convert|secured|secure|slashed|doubled|tripled|scaled|scale|expanded|expand|streamlined|organize|organized|launched|launch|built)\b/i;
  const respRe=/\b(managing|responsible for|training and motivating|handling|reporting|preparing|conducting|performing|reviewing|maintaining|personally meeting|taking initiatives to educate)\b/i;
  const cands=[];
  for(const e of P.experience)for(const b of e.bullets)cands.push({l:b,role:e.position||e.company||""});
  const seen=new Set();
  const scored=cands.map(c=>{
    const lc=c.l.toLowerCase();
    const key=lc.replace(/[^a-z0-9]/g,"").slice(0,80);
    const dup=seen.has(key);seen.add(key);
    const kw=terms.reduce((n,t)=>n+(lc.includes(t)?1:0),0);
    const hasNum=numRe.test(c.l)?1:0;
    const isResult=resultRe.test(c.l)?1:0;
    const isResp=respRe.test(c.l)?1:0;
    return {...c,score:isResult*5+hasNum*3+kw-isResp*1,dup};
  }).filter(c=>!c.dup).sort((a,b)=>b.score-a.score);
  const out=[];const roleCount={};
  for(const c of scored){
    if((roleCount[c.role]||0)>=2)continue;
    out.push(c.l);roleCount[c.role]=(roleCount[c.role]||0)+1;
    if(out.length>=6)break;
  }
  return out;
}
function bulletsForUrl(url){
  if(activeIsOwn()) return null; // use the existing generic bullets for the Srikant profile
  const j=jobByUrl(url);return j?clientBullets(j):[];
}
function clientCoverLetter(j){
  const rt=resumeText||"";
  const P=parseResume(rt);
  const name=P.name||"your name";
  const ym=rt.match(/(\d{1,2})\+?\s*years/i);
  const years=ym?ym[1]+"+ years":"several years";
  const terms=extractJobTerms(j);
  const hits=terms.filter(t=>hasKw(rt,t));
  const title=cleanTitle(j), co=j.company||"the company";
  const sumS=P.summary?P.summary.split(/\.\s+/).filter(Boolean):[];
  const headline=sumS[0]?(sumS[0].replace(/\.$/,"")+"."):`A professional with ${years} of experience in my field.`;
  // 2-3 real achievement bullets, numbers preferred
  const wins=clientBullets(j).slice(0,3);
  const topSkills=P.skills.slice(0,8);
  // ---- four paragraphs (~280 words) ----
  const p1=`I am writing to express my interest in the ${title} at ${co}. ${headline} What draws me to this role is the opportunity to bring that background to ${co}, and I believe the fit is a strong one.`;
  const p2 = wins.length
    ? `A few examples from my recent work that are relevant here: ${wins.map(w=>w.replace(/[.\s]+$/,"")+".").join(" ")}`
    : `My work has centred on leading teams, driving delivery against targets, and improving the metrics that matter most to the business — and I'd bring that same focus to this role.`;
  const p3 = (topSkills.length?`Across my career I've built depth in ${topSkills.join(", ")}. `:"")
    + (hits.length?`The role's emphasis on ${hits.slice(0,6).join(", ")} maps directly to work I've already done, so I'd be productive quickly and able to contribute beyond the job description.`:`I'm confident my experience transfers well to this role, and I'd settle in quickly.`);
  const p4=`I would welcome the opportunity to discuss how my experience can contribute to ${co}'s goals. Thank you for your time and consideration — I look forward to hearing from you.`;
  return `Dear Hiring Team,\n\n${p1}\n\n${p2}\n\n${p3}\n\n${p4}\n\nSincerely,\n${name}`;
}
// route: pre-built Srikant tailored resume, or client-side generated from the uploaded resume
function resumeForUrl(url){
  if(activeIsOwn()){const t=tailoredFor(url);return t?t.resumeText:"";}
  const j=jobByUrl(url);return j?clientTailorResume(j):"";
}
function coverForUrl(url){
  if(activeIsOwn()){const t=tailoredFor(url);return t&&t.coverLetter?t.coverLetter:"";}
  const j=jobByUrl(url);return j?clientCoverLetter(j):"";
}

function downloadResumeDoc(url){
  const txt=resumeForUrl(url); if(!txt){alert("Pick a job first.");return;}
  const j=jobByUrl(url)||{};
  const body=resumeToHtml(txt);
  const safeCo=((j.company)||"resume").replace(/[^a-z0-9]+/gi,"_");
  const html=`<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">
<head><meta charset="utf-8"><style>
body{font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#222;line-height:1.4;max-width:680px}
h3{font-size:11pt;text-transform:uppercase;color:#1a4d8f;border-bottom:1px solid #ccc;padding-bottom:2px;margin:16px 0 6px;letter-spacing:.5pt}
.hdr{font-size:18pt;font-weight:700;color:#1a4d8f;margin-bottom:2px}
ul{margin:0 0 6px 22px;padding:0}li{margin-bottom:4pt}
p{margin:4px 0}
</style></head><body>${body}
<p style="margin-top:18px;font-size:9pt;color:#888;border-top:1px solid #eee;padding-top:6px">Tailored for ${esc(j.title||"")} at ${esc(j.company||"")} — generated by AutoHire from your uploaded resume. Review and edit before sending.</p>
</body></html>`;
  const blob=new Blob([html],{type:"application/msword"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);
  a.download=`Tailored_Resume_${safeCo}.doc`;a.click();URL.revokeObjectURL(a.href);
}

function downloadResumePdf(url){
  const txt=resumeForUrl(url); if(!txt){alert("Pick a job first.");return;}
  if(!window.jspdf){alert("PDF library not loaded (offline). Use the DOC or Copy option instead, or open the file online.");return;}
  const {jsPDF}=window.jspdf;
  const doc=new jsPDF({unit:"pt",format:"a4"});
  const plain=resumeToPlain(txt);
  const lines=plain.split(/\n/);
  const margin=46, pageW=doc.internal.pageSize.getWidth(), pageH=doc.internal.pageSize.getHeight();
  const maxW=pageW-2*margin;
  let y=margin;
  let firstSection=true;
  lines.forEach(raw=>{
    const line=raw.trim();
    if(!line){y+=4;return;}
    // section headings are the ALL-CAPS / known headings
    const isHeading=/^(NAME & HEADER|PROFESSIONAL SUMMARY|CORE COMPETENCIES|PROFESSIONAL EXPERIENCE|EDUCATION|CERTIFICATIONS)\b/.test(line);
    if(isHeading){
      if(!firstSection){y+=6;}
      firstSection=false;
      if(y>pageH-60){doc.addPage();y=margin;}
      if(line==="NAME & HEADER"){y+=4;return;} // header handled by first non-empty line
      doc.setFont("helvetica","bold");doc.setFontSize(11);doc.setTextColor(26,77,143);
      doc.text(line,margin,y);y+=16;
      doc.setDrawColor(200);doc.line(margin,y-6,pageW-margin,y-6);
      return;
    }
    // body
    doc.setFont("helvetica","normal");
    const isRole=/^(Vice President|Director|Head|Associate Director|Senior Director|General Manager|VP|Chief)/.test(line);
    doc.setFontSize(isRole?11:10);doc.setTextColor(isRole?20:51,isRole?40:51,isRole?80:51);
    if(isRole)doc.setFont("helvetica","bold");
    const wrapped=doc.splitTextToSize(line,maxW);
    wrapped.forEach(wl=>{
      if(y>pageH-40){doc.addPage();y=margin;}
      doc.text(wl,margin,y);y+=isRole?15:13;
    });
    if(isRole)doc.setFont("helvetica","normal");
  });
  const j=jobByUrl(url)||{};
  const safeCo=((j.company)||"resume").replace(/[^a-z0-9]+/gi,"_");
  doc.save(`Tailored_Resume_${safeCo}.pdf`);
}

function copyResumeText(url){
  const txt=resumeForUrl(url); if(!txt)return;
  navigator.clipboard.writeText(resumeToPlain(txt)).then(()=>{
    const b=document.getElementById("cv-copy-btn");if(b){b.textContent="Copied!";setTimeout(()=>b.textContent="Copy text",1500);}
  });
}

function coverFor(url){return coverForUrl(url);}
function copyCover(url){
  const c=coverForUrl(url); if(!c){alert("Pick a job first.");return;}
  navigator.clipboard.writeText(c).then(()=>{alert("Cover letter copied to clipboard");});
}
function downloadCoverDoc(url){
  const c=coverForUrl(url); if(!c){alert("Pick a job first.");return;}
  const j=jobByUrl(url)||{};
  const safeCo=((j.company)||"cover").replace(/[^a-z0-9]+/gi,"_");
  const paras=c.split(/\n\n+/).map(p=>`<p style="margin:0 0 10px;line-height:1.5">${esc(p.replace(/\n/g,"<br>"))}</p>`).join("");
  const html=`<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40"><head><meta charset="utf-8"><style>body{font-family:Calibri,Arial,sans-serif;font-size:11pt;color:#222;line-height:1.5;max-width:680px}</style></head><body>${paras}</body></html>`;
  const blob=new Blob([html],{type:"application/msword"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);
  a.download=`Cover_Letter_${safeCo}.doc`;a.click();URL.revokeObjectURL(a.href);
}

function renderCVHelp(){
  const url=document.getElementById("cv-job-select").value;
  const out=document.getElementById("cv-out");
  if(!url){out.innerHTML="";return;}
  const j=JOBS.find(x=>x.url===url);if(!j){out.innerHTML="";return;}
  const tailored=tailoredFor(url);
  const jobTerms=extractJobTerms(j);
  const blob=(resumeText+" "+resumeExtras).toLowerCase();
  const have=resumeText?jobTerms.filter(t=>blob.includes(t.toLowerCase())):[];
  const miss=resumeText?jobTerms.filter(t=>!blob.includes(t.toLowerCase())):[];
  const co=j.company||"", title=j.title, func=j.function;
  const own=activeIsOwn(); // Srikant built-in / Srikant uploaded vs a different resume
  // "Changes made" describes what the tailored resume above actually did to the
  // uploaded resume (summary rewritten, competencies reordered, bullets reordered
  // + trimmed, gaps flagged) — replacing the old "Suggested resume bullets" block
  // which only listed generic text the user had to edit.
  const changes = own ? [] : tailorChanges(j);
  const activeName = resumeText ? (detectResumeName(resumeText) || "your uploaded resume") : "Srikant (built-in profile)";
  let clientResume = "", clientCover = "", tailorError = "";
  if(!own){
    try{ clientResume = clientTailorResume(j); }catch(e){ tailorError = String(e.message||e).split("\n")[0]; }
    try{ clientCover = clientCoverLetter(j); }catch(e){ if(!tailorError) tailorError = String(e.message||e).split("\n")[0]; }
  }
  const aiCover = (tailored && tailored.coverLetter) ? tailored.coverLetter : "";
  const tmplCover = `Dear Hiring Team,\n\nI am writing to express my interest in the ${title} position at ${co}. Over the past 21+ years I have led operations across BPO, BFSI, Insurance, Travel & Hospitality, Digital Marketing, Recruitment & Staffing and NBFC — most recently directing 200+ BPO professionals supporting US and UK operations at Inspiretek. Earlier I scaled a multi-site BPO operation from 150 to 600+ associates at Galaxy BPM (US banking for Credit One Bank, international travel, digital marketing, loans, insurance), ran MakeMyTrip travel operations at Motif, and led multi-location insurance retention and collections at Max New York Life.\n\n${(j.strengths||[]).slice(0,2).map(s=>s.replace(/Candidate has /i,'I bring ').replace(/\\(JD[^)]*\\)/g,'').trim()).join(' ')}\n\nI would welcome the opportunity to discuss how this experience maps to ${co}'s goals. Thank you for your consideration.\n\nSincerely,\nSrikant Kollu`;
  const coverLetter = own ? (aiCover || tmplCover) : clientCover;
  let usingNote;
  if(!own){
    usingNote="Tailored resume and cover letter below are generated from YOUR uploaded resume ("+activeName+") — a targeted summary + your real experience, matched to this JD. Edit the wording before sending.";
  }else{
    usingNote="The ready-made tailored resume below matches this active profile.";
  }
  let html="";
  html+=`<div class="notice ${own?'blue':'green'}" style="margin-bottom:12px"><strong>Using: ${esc(activeName)}'s resume</strong> for the gap analysis, tailored resume and Genie prompts. ${esc(usingNote)}</div>`;
  // ===== tailored resume =====
  if(!own && clientResume){
    html+=`<div class="notice green">✦ Tailored resume generated from your uploaded resume — targeted for ${esc(title)} at ${esc(co)}. Experience reordered by relevance to this JD; lower-relevance bullets trimmed. Edit wording + your real numbers before sending.</div>
    <div class="dl-row">
      <button class="dl-btn doc" onclick="downloadResumeDoc('${url}')">⬇ Download DOC</button>
      <button class="dl-btn pdf" onclick="downloadResumePdf('${url}')">⬇ Download PDF</button>
      <button class="dl-btn copy" id="cv-copy-btn" onclick="copyResumeText('${url}')">Copy text</button>
    </div>
    <div class="section-label">Tailored resume preview</div>
    <div class="resume-preview">${resumeToHtml(clientResume)}</div>
    <div class="notice">The targeted summary and matched competencies are integrated with your parsed experience as one document. The DOC opens in Word; the PDF is rendered in your browser. Review and edit before applying.</div>`;
  }else if(!own && tailorError){
    html+=`<div class="notice" style="background:#fef2f2;color:#991b1b;border:1px solid #fecaca">⚠ Resume generation stopped: ${esc(tailorError)}. Check the name and Professional Experience section in the My Resume tab (clear headings + "Company:"/"Role:" labels per role), then upload again. No DOC/PDF is produced until the resume parses safely.</div>`;
  }else if(tailored){
    html+=`<div class="notice blue">✦ Complete tailored resume ready for this role — generated from real operations experience, written in a human voice (not AI-sounding), matched to the JD's terminology.</div>
    <div class="dl-row">
      <button class="dl-btn doc" onclick="downloadResumeDoc('${url}')">⬇ Download DOC</button>
      <button class="dl-btn pdf" onclick="downloadResumePdf('${url}')">⬇ Download PDF</button>
      <button class="dl-btn copy" id="cv-copy-btn" onclick="copyResumeText('${url}')">Copy text</button>
    </div>
    <div class="section-label">Tailored resume preview</div>
    <div class="resume-preview">${resumeToHtml(tailored.resumeText)}</div>
    <div class="notice">The DOC opens in Word with formatting intact. The PDF is rendered in your browser. Edit in your real numbers and any extras before applying.</div>`;
  }else{
    html+=`<div class="notice">No pre-generated tailored resume for this job yet. The top ${TAILORED_RESUMES.length} matches have one ready (look for the ★ jobs). To get one for this role, tell the assistant: <code>tailor my resume for #${j.rank} ${co}</code></div>`;
  }
  // ===== gap analysis + bullets + cover letter (every job) =====
  html+=`<div class="section-label" style="margin-top:18px">Job requirements vs your resume</div>
    <div class="skill-grid">${jobTerms.map(t=>`<span class="skill-tag ${have.includes(t)?'found':''}">${t}</span>`).join('')}</div>
    ${resumeText?`<p style="margin-top:8px;font-size:.82rem;color:var(--muted)">${have.length} matched · ${miss.length} gap${miss.length!==1?'s':''} to address</p>`:`<p style="margin-top:8px;font-size:.82rem;color:var(--yellow)">Upload your resume in the My Resume tab to see your personal gap analysis.</p>`}
    <div class="section-label" style="margin-top:18px"><button class="copy-btn" onclick="copyText(this,'bullets')">Copy</button>Changes made</div>
    <div class="gen-out" id="bullets">${changes.length?changes.map((c,i)=>`<strong>${i+1}. ${esc(c.t)}:</strong> ${esc(c.d)}`).join('<br><br>'):'<span style="color:var(--muted)">No automatic changes — using the ready-made tailored resume for this profile. Upload your own resume in the My Resume tab to see live tailoring.</span>'}</div>
    <div class="section-label" style="margin-top:18px"><button class="copy-btn" onclick="copyText(this,'cover')">Copy</button>Cover letter ${aiCover?'(AI-written, full-career summary, human voice)':'(template — accurate multi-sector summary)'}</div>
    <div class="gen-out" id="cover">${esc(coverLetter)}</div>
    ${aiCover?`<div class="dl-row"><button class="dl-btn doc" onclick="downloadCoverDoc('${url}')">⬇ Cover letter DOC</button><button class="dl-btn copy" onclick="copyCover('${url}')">Copy cover letter</button></div>`:''}`;
  out.innerHTML=html;
}

// ---- interview prep -------------------------------------------------------
let prepSub="overview"; // active sub-tab inside Interview Prep
function setPrepSub(t){prepSub=t;renderPrep();}
function renderPrep(){
  const url=document.getElementById("prep-job-select").value;
  const out=document.getElementById("prep-out");
  if(!url){out.innerHTML="";return;}
  const j=JOBS.find(x=>x.url===url);if(!j){out.innerHTML="";return;}
  const co=j.company||"this company",title=j.title,func=j.function,sen=j.seniority;
  const brief=COMPANY_BRIEFS[(j.company||"").toLowerCase()]||null;
  const leadership=[
    {q:"Walk me through your career and what makes you the right "+title+" for "+co+".",key:"walk-me-through"},
    {q:"How large a team have you led? Describe the structure and your span of control.",key:"team-size"},
    {q:"Tell me about a time you turned around an underperforming team or site.",key:"turnaround"},
    {q:"How do you build and develop leaders below you? Give an example.",key:"develop-leaders"},
    {q:"Describe a difficult leadership decision and its outcome.",key:"difficult-decision"}
  ];
  const ops=[
    {q:"What SLAs/KPIs have you owned, and how did you consistently hit them?",key:"slas"},
    {q:"Describe a time you scaled operations — headcount, locations, or volume.",key:"scaling"},
    {q:"How do you approach workforce planning and capacity management?",key:"workforce-planning"},
    {q:"Tell me about a process you re-engineered and the measurable result.",key:"process-reengineered"},
    {q:"How do you manage P&L for an operations function? What was your budget scope?",key:"pnl"}
  ];
  const behavioral=[
    {q:"Tell me about a time you handled a major escalation from a key client.",key:"escalation"},
    {q:"Describe a situation where you had to drive change against resistance.",key:"change-resistance"},
    {q:"Give an example of a failure in operations and what you learned.",key:"failure"},
    {q:"Tell me about delivering a critical project under tight timelines.",key:"tight-timeline"},
    {q:"Describe a time you balanced conflicting priorities from stakeholders.",key:"conflicting-priorities"}
  ];
  const strategic=[
    {q:"Where do you see "+func+" evolving in the next 3 years, and how would you lead "+co+" there?",key:"strategic-3years"},
    {q:"How would you approach your first 90 days as "+title+" here?",key:"first-90-days"},
    {q:"What is your philosophy on AI/automation in operations?",key:"ai-philosophy"},
    {q:"What metrics would you present to the board in your first quarter?",key:"board-metrics"}
  ];
  // company-specific questions folded in from the research brief
  if(brief){
    if(hasInfo(brief.scope)) strategic.push({q:"What's your read on "+co+"'s business, and where would this "+title+" role add the most value?",key:"co-read"});
    if(hasInfo(brief.culture)) strategic.push({q:"How does your leadership style fit "+co+"'s culture?",key:"co-culture"});
  }
  // questions to ask THEM — company-specific first (from the brief), then the universal ones
  let toAsk=[];
  if(brief){
    if(hasInfo(brief.notable)){const n=firstSent(brief.notable);toAsk.push('I came across this: "'+n+'". How does that shape the priorities for this '+title+' role?');}
    if(hasInfo(brief.recruitment_process)) toAsk.push("Could you walk me through the remaining interview steps and what each round focuses on for this level?");
    if(hasInfo(brief.culture)) toAsk.push("What does a typical day look like for this team — what's valued most in how people operate here?");
    if(hasInfo(brief.salary_structure)) toAsk.push("How is the role structured on variable pay and growth — what does strong performance unlock?");
  }
  toAsk=toAsk.concat([
    "What does success look like for this role in the first 6–12 months?",
    "How is the team structured, and what would I inherit in the first 30 days?",
    "What are the current SLA / CSAT / cost-per-transaction targets I'd own?",
    "What's the biggest operational challenge "+co+" is facing right now?",
    "How does this function interface with product, sales, and technology here?",
    "What does the growth trajectory look like for this function over the next 2–3 years?"
  ]);
  const checklist=[
    "Re-read the full JD on the source posting and note 5 must-have requirements.",
    "Read the About "+co+" research above — note 2 facts to weave into your answers.",
    "Prepare 2 concrete stories per question category, each with real numbers.",
    "Have your 90-day plan outline ready (listen · assess · quick wins · structure).",
    "Prepare 3–5 metrics you've moved (CSAT, SLA, cost, headcount, retention).",
    "Research "+co+"'s recent news, leadership, and competitors.",
    "Prepare the questions-to-ask list above and bring a printed copy.",
    "Confirm logistics: time, platform, interviewers, format, dress code.",
    "Send a thank-you note within 24 hours referencing one discussion point."
  ];
  // accordion category: each question expands to reveal its readymade answer
  const cat=(title2,items)=>`<div class="q-cat"><h4>${title2}</h4>`+
    items.map(it=>{
      let raw=ANSWERS[it.key]||"";
      if(!raw && it.key.indexOf("co-")===0) raw=coAnswer(it.key,brief,co,title);
      const ans=raw?raw.replace(/{co}/g,co).replace(/{title}/g,title).replace(/{func}/g,func):"";
      return `<div class="q-acc">
        <button class="q-toggle" onclick="toggleQ(this)"><span class="q-arrow">▸</span> ${esc(it.q)}</button>
        <div class="q-answer">${ans?fmtAns(ans):'<span class="meta">No readymade answer yet — open the 🧞 Genie (bottom-right) and ask "prep me for a '+esc(co)+' interview" to generate one.</span>'}</div>
      </div>`;
    }).join("")+`</div>`;
  const catPlain=(title2,qs)=>`<div class="q-cat"><h4>${title2}</h4><ul>${qs.map(q=>`<li>${esc(q)}</li>`).join('')}</ul></div>`;
  // company research panel
  const bRow=(k,v)=>`<div class="b-row"><span class="b-k">${k}</span><div class="b-v">${v}</div></div>`;
  const srcLinks=(brief&&brief.sources&&brief.sources.length)?brief.sources.slice(0,4).map(u=>`<a href="${esc(u)}" target="_blank" rel="noopener">${esc(safeStr(u).replace(/^https?:\/\//,'').slice(0,46))}</a>`).join(" · "):"";
  const verifyNote=`<div class="notice" style="margin-top:8px;font-size:.78rem">Researched at build time from public sources (Glassdoor, AmbitionBox, company site, news). Verify specifics with your recruiter before the interview.</div>`;
  const noBrief=`<div class="data-notes"><b>No company research available for ${esc(co)}.</b> The job posting was sourced via <b>${sourcePlatform(j.url)}</b>, but public information on this company (Glassdoor, AmbitionBox, company website, news) couldn't be confirmed. This is a transparency note — the tool won't invent culture, salary, or process details it couldn't verify. Verify the exact company name and website with your recruiter, then ask the 🧞 Genie "research ${esc(co)}: culture, recruitment process, salary for ${esc(title)}" to generate a brief.</div>`;
  // ---- sub-tab panels ----
  const panelOverview = brief ? `<div class="brief">${hasInfo(brief.scope)?bRow("What they do / scope",esc(brief.scope)):""}${hasInfo(brief.notable)?bRow("Notable facts",esc(brief.notable)):""}${srcLinks?bRow("Sources",srcLinks):""}</div>${verifyNote}` : noBrief;
  const panelProcess = brief ? `<div class="brief">${hasInfo(brief.recruitment_process)?bRow("Recruitment process / style",esc(brief.recruitment_process)):""}${hasInfo(brief.requirements)?bRow("Typical requirements",esc(brief.requirements)):""}${srcLinks?bRow("Sources",srcLinks):""}</div>${verifyNote}` : noBrief;
  const panelSalary = brief ? `<div class="brief">${hasInfo(brief.salary_structure)?bRow("Salary structure (India)",esc(brief.salary_structure)):""}${bRow("Increment / bonus trends","Not separately researched — the salary figure above is the total package reported. Ask the recruiter about the variable-pay split, annual increment range (typically 8–15% in Indian BPO/CX ops), and performance bonus structure; confirm for this exact role and level.")}</div>${verifyNote}` : noBrief;
  const scopeSyn = brief ? `After joining as ${esc(title)}, the role typically grows into a wider span — larger headcount or multi-site ownership, full P&L for the function, then vertical head or site director. ${(hasInfo(brief.scope)?firstSent(brief.scope)+" ":"")}The business trajectory above tells you whether this is a scale-up or a steady-state mandate; in a scale-up, expect the scope to expand fast (more teams, new service lines, AI/automation ownership); in steady state, the growth is depth — tighter metrics ownership and client portfolios. Use the first 90 days to clarify with your manager which of these the role is set up for.` : "";
  const panelScope = brief ? `<div class="brief">${bRow("What this role leads to",esc(scopeSyn))}${srcLinks?bRow("Sources",srcLinks):""}</div>${verifyNote}` : noBrief;
  const panelReviews = brief ? `<div class="brief">${hasInfo(brief.culture)?bRow("Work culture &amp; reviews",esc(brief.culture)):""}${srcLinks?bRow("Sources",srcLinks):""}</div>${verifyNote}` : noBrief;
  const panelInterview = `${qaDisclaimer()}${cat("Leadership & people",leadership)}${cat("Operations & delivery",ops)}${cat("Behavioral",behavioral)}${cat("Strategic & company-specific",strategic)}${catPlain("Questions to ask them "+(brief?"(tailored to "+esc(co)+")":""),toAsk)}<div class="q-cat"><h4>Prep checklist</h4><ul class="checklist">${checklist.map(c=>`<li>${esc(c)}</li>`).join('')}</ul></div>`;
  const panels={overview:panelOverview,process:panelProcess,salary:panelSalary,scope:panelScope,reviews:panelReviews,interview:panelInterview};
  const subBtn=(id,label)=>`<button class="subtab ${prepSub===id?'active':''}" onclick="setPrepSub('${id}')">${label}</button>`;
  out.innerHTML=`
    <div class="notice blue">Prep briefing for <strong>${esc(co)} — ${esc(title)}</strong> (${sen}, ${func}). Use the sub-tabs below to work through every angle — company, process, pay, scope, reviews, then the interview Q&amp;A.</div>
    <div class="subtabs">
      ${subBtn("overview","Company Overview")}
      ${subBtn("process","Selection Process")}
      ${subBtn("salary","Salary &amp; increments")}
      ${subBtn("scope","Scope after hiring")}
      ${subBtn("reviews","Employee Reviews")}
      ${subBtn("interview","Interview Prep")}
    </div>
    <div class="subpane">${panels[prepSub]||panelOverview}</div>`;
}
function hasInfo(s){return !!(s && s.trim() && !/not publicly available|not disclosed|not published|^—$/i.test(s));}
function firstSent(s){if(!s)return "";const m=s.split(/[.!?]/);return (m[0]||s).trim();}
function coAnswer(key,brief,co,title){
  if(!brief)return "";
  const own=activeIsOwn(); // built-in Srikant profile vs your uploaded resume
  if(key==="co-read"){
    const scope=firstSent(brief.scope);
    if(own){
      return `From what I've read, ${co} ${scope?scope.toLowerCase()+". ":""}That's a space I know well — I've run delivery across banking, travel, insurance, NBFC and recruitment staffing, most recently two hundred plus BPO professionals at Inspiretek. My read is that the biggest lever for this ${title} role is steadying delivery and building a layer of strong team leads under you, so quality and SLA don't wobble as volume grows. In my first ninety days I'd sit with the floor and the top two clients, fix one stuck process for a quick win, and then put the dashboard and coaching cadence in place — tied back to CSAT, cost per transaction, and utilization.`;
    }
    return `From the research, ${co} ${scope?scope.toLowerCase()+". ":""}Use this as a frame for your own answer: open with what ${co} does and where this ${title} role adds the most value, then tie it to a delivery lever you've actually owned (steady quality/SLA as volume grows, build a strong layer of team leads, fix one stuck process for a quick win in your first 90 days, then stand up the dashboard and coaching cadence tied to CSAT, cost per transaction and utilization). Swap in your real numbers, scale and clients — this is a template, not your story.`;
  }
  if(key==="co-culture"){
    const cult=firstSent(brief.culture);
    const base=`What I gather about ${co}'s culture — ${cult?cult.toLowerCase()+". ":""}—`;
    if(own){
      return base+` is close to how I actually operate. I'm a dashboards-and-coaching leader: I put the numbers where the team can see them, I grow team leads by handing them real ownership early, and I'd rather fix the structure than blame the person. That tends to land well in cultures that value ownership and delivery over hierarchy. Before I change anything I'd want to hear from the team what they feel is working and what isn't.`;
    }
    return base+` Frame your answer around how YOU actually lead — a concrete style (dashboards-and-coaching, ownership over hierarchy, fix-the-structure-not-the-person) and one real example of it landing well in a similar culture. Close with "before I change anything, I'd want to hear from the team what's working and what isn't." This is a template — use your real leadership style and example.`;
  }
  return "";
}
function toggleQ(btn){
  const acc=btn.parentElement;
  const open=acc.classList.toggle("open");
  btn.querySelector(".q-arrow").textContent=open?"▾":"▸";
}

// ---- helpers --------------------------------------------------------------
function esc(s){return (s||"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}
function copyText(btn,id){const t=document.getElementById(id).innerText;
  navigator.clipboard.writeText(t).then(()=>{btn.textContent="Copied!";setTimeout(()=>btn.textContent="Copy",1500);});}
function closeModal(){}
// ---- live refresh via the companion server (scripts/server.py) ----
let LIVE=false, _autoTimer=null, _pollTimer=null;
async function pingServer(){
  // only meaningful when served over http(s); file:// can't reach a server
  if(!/^https?:/.test(location.protocol)) return false;
  try{
    const r=await fetch("/ping",{cache:"no-store"});
    if(!r.ok) return false;
    const d=await r.json();
    if(d&&d.lastFetch) document.querySelectorAll(".refresh-badge .lf").forEach(e=>e.textContent=d.lastFetch);
    return true;
  }catch(e){ return false; }
}

// ---- file:// safety net ----------------------------------------------------
// If the page was opened as a file (double-clicked) instead of through the server, Deep Match
// and live jobs can't work (no backend to talk to). Self-heal: probe the usual ports for a
// running AutoHire server and, if one answers, auto-redirect to the served URL. If none does,
// show a prominent banner with the one command to start it.
async function checkFileOrigin(){
  if(/^https?:/.test(location.protocol)) return;        // already served correctly — nothing to do
  const ports = [8000, 8765, 8080, 5000];
  for(const p of ports){
    try{
      const r = await fetch(`http://localhost:${p}/ping`, {mode:"cors", cache:"no-store"});
      if(r.ok){
        const d = await r.json();
        if(d && d.server){                               // it's our companion server
          location.replace(`http://localhost:${p}/AutoHire.html`);
          return;
        }
      }
    }catch(e){ /* server not on this port — try the next */ }
  }
  showFileBanner();                                      // no server found → tell the user how to start one
}
function showFileBanner(){
  if(document.getElementById("file-banner")) return;
  const b = document.createElement("div");
  b.id = "file-banner"; b.className = "file-banner";
  b.innerHTML =
    '<div class="fb-inner">'+
      '<button class="fb-close" title="Dismiss" onclick="document.getElementById(\'file-banner\').remove()">×</button>'+
      '<div class="fb-title">⚠️ You opened this page as a file — Deep Match &amp; live jobs won\'t work</div>'+
      '<div class="fb-body">This app needs the companion server running on your machine. Run this <b>one command</b> in a terminal, from the project folder — it starts the server <em>and</em> opens this page in your browser at the correct address:</div>'+
      '<div class="fb-cmd"><code>python3 scripts/server.py</code><button class="fb-copy" onclick="copyFBCmd(this)">Copy</button></div>'+
      '<div class="fb-note">A browser tab should open automatically to <code>http://localhost:8000/AutoHire.html</code>. Use that tab — <b>not</b> this file. (If a browser doesn\'t open, copy the URL into your browser.)</div>'+
    '</div>';
  document.body.prepend(b);
}
function copyFBCmd(btn){
  const t = "python3 scripts/server.py";
  let ok = false;
  try{ navigator.clipboard.writeText(t); ok = true; }catch(e){
    // fallback for non-secure contexts (file:// has no clipboard API)
    const ta = document.createElement("textarea"); ta.value = t;
    document.body.appendChild(ta); ta.select();
    try{ ok = document.execCommand("copy"); }catch(_){}
    document.body.removeChild(ta);
  }
  if(btn){ const orig = btn.textContent; btn.textContent = ok ? "Copied ✓" : "Press Ctrl+C"; setTimeout(()=>btn.textContent = orig, 1600); }
}
function setLive(on){
  LIVE=on;
  const el=document.getElementById("live-indicator");
  if(!el)return;
  el.classList.toggle("live",on); el.classList.toggle("offline",!on);
  el.querySelector(".dot").style.background=on?"":"";
  el.querySelector(".t").textContent=on?"Live — 🔄 searches the web":"Offline — reload only";
  const ai=document.getElementById("auto-interval");
  if(ai){ai.disabled=!on; ai.title=on?"Auto-refresh interval — re-fetches fresh jobs on this cadence while the page is open.":"Needs Live mode: run scripts/server.py and open http://localhost:8000/AutoHire.html";}
}
async function liveRefresh(){
  if(!LIVE){ return reloadOnly(); }
  try{
    showToast({title:"🔄 Searching the web for fresh jobs…",body:"Running the full pipeline (~5 min). The page will reload when done."},20000);
    await fetch("/refresh",{method:"POST",cache:"no-store"});
    // poll until the pipeline finishes
    let ticks=0;
    clearInterval(_pollTimer);
    _pollTimer=setInterval(async()=>{
      ticks++;
      try{
        const r=await fetch("/refresh-status",{cache:"no-store"});
        const d=await r.json();
        if(!d.running){
          clearInterval(_pollTimer); _pollTimer=null;
          try{sessionStorage.setItem("justRefreshed","1");}catch(e){}
          location.reload();
        }else if(ticks%6===0){
          showToast({title:"Still refreshing…",body:"Searching + ranking + tailoring. Hang on."},4000);
        }
      }catch(e){}
    },5000);
  }catch(e){ reloadOnly(); }
}
function reloadOnly(){
  try{sessionStorage.setItem("justRefreshed","1");}catch(e){}
  try{location.reload(true);}catch(e){location.reload();}
}
function refreshPage(){
  // Live mode (companion server): real web search. Offline: reload + guidance toast.
  if(LIVE){ liveRefresh(); return; }
  reloadOnly();
}
// auto-refresh on a cadence (only in Live mode)
function setupAuto(){
  const sel=document.getElementById("auto-interval"); if(!sel)return;
  const saved=localStorage.getItem("autoInterval")||"0";
  sel.value=saved;
  sel.onchange=()=>{
    localStorage.setItem("autoInterval",sel.value);
    scheduleAuto();
  };
  scheduleAuto();
}
function scheduleAuto(){
  clearInterval(_autoTimer); _autoTimer=null;
  if(!LIVE)return;
  const h=parseInt(localStorage.getItem("autoInterval")||"0",10);
  if(!h)return;
  _autoTimer=setInterval(()=>{ liveRefresh(); }, h*3600*1000);
}
// detect the resume holder's name from the first few lines of the text
function detectResumeName(text){
  if(!text)return "";
  const lines=text.split(/\n/).map(l=>l.trim()).filter(Boolean);
  for(const l of lines.slice(0,8)){
    if(l.length>60||/[@\d]/.test(l)||/resume|curriculum|cv\b|email|phone|mobile/i.test(l))continue;
    const cleaned=l.replace(/\s*[|:].*$/,"").trim();
    const words=cleaned.split(/\s+/);
    if(words.length>=1&&words.length<=5)return cleaned;
  }
  return "";
}
// header badge: whose resume is the tool currently ranking/prepping against?
function updateActiveResume(){
  const b=document.getElementById("active-resume-badge");if(!b)return;
  if(resumeText){
    const name=detectResumeName(resumeText)||"uploaded";
    b.innerHTML='<span class="dot"></span>Your resume: '+esc(name)+' <span class="meta">(uploaded)</span>';
  }else{
    b.innerHTML='<span class="dot"></span>Your resume: Srikant <span class="meta">(built-in)</span>';
  }
  updateGreeting();
  dmUpdateResumeState();
}
// active resume holder's first name (or "Srikant" when using the built-in profile)
function activeName(){
  if(resumeText){
    const n=detectResumeName(resumeText);
    if(n) return n.split(/\s+/)[0];
  }
  return "Srikant";
}
// rewrite "Candidate has/leads..." → the active person, grammar-safe.
// Built-in Srikant profile: attribute the evaluation to Srikant (third person).
// A different resume active: speak in second person ("you/your") so the built-in
// evaluation isn't misattributed to the new person by name.
function personalize(s){
  if(!s)return s;
  const isOwn = !resumeText || /srikant/i.test(detectResumeName(resumeText)||"");
  if(isOwn){
    const n="Srikant";
    return s
      .replace(/\bthe candidate['’]?s?\b/gi, m=>/['’]?s/i.test(m)?n+"'s":n)
      .replace(/\bcandidate['’]?s\b/gi, n+"'s")
      .replace(/\bCandidate\b/g, n)
      .replace(/\bcandidate\b/gi, n);
  }
  return s
    .replace(/\bthe candidate['’]?s?\b/gi, m=>/['’]?s/i.test(m)?"your":"you")
    .replace(/\bcandidate['’]?s\b/gi, "your")
    .replace(/\bCandidate has\b/g, "You have")
    .replace(/\bCandidate leads\b/g, "You lead")
    .replace(/\bCandidate\b/g, "You")
    .replace(/\bcandidate has\b/gi, "you have")
    .replace(/\bcandidate leads\b/gi, "you lead")
    .replace(/\bcandidate mentions\b/gi, "you mention")
    .replace(/\bcandidate\b/gi, "you");
}
// top-of-page greeting — also confirms which resume is active
function updateGreeting(){
  const g=document.getElementById("greeting");if(!g)return;
  const first=activeName();
  const full = resumeText ? (detectResumeName(resumeText)||first) : "Srikant";
  g.innerHTML='<span class="wave">👋</span> Hello, '+esc(first)+'!'
    +'<span class="sub">Your job hunt, ranked and prepped against '+(resumeText?'your uploaded resume':'the built-in Srikant profile')
    +'. '+(resumeText && !/srikant/i.test(full)?'Switch tabs to see everything re-ranked for you.':'')+'</span>';
}
// which job board / ATS a posting came from (for transparency notes)
function sourcePlatform(url){
  const u=(url||"").toLowerCase();
  if(u.includes("lever.co"))return "Lever";
  if(u.includes("greenhouse.io"))return "Greenhouse";
  if(u.includes("ashby"))return "Ashby";
  if(u.includes("linkedin.com"))return "LinkedIn";
  if(u.includes("naukri.com"))return "Naukri";
  if(u.includes("indeed.com"))return "Indeed";
  try{const h=new URL(url).hostname.replace(/^www\./,"");return h;}catch(e){return "the source site";}
}
// transparency: surface anything the tool could not fully do for this job
function jobNotes(j){
  const notes=[];
  const co=(j.company||"").trim();
  if(!co) notes.push("Company name missing from the posting — verify with the recruiter.");
  else if(!COMPANY_BRIEFS[co.toLowerCase()]) notes.push("Company research unavailable for "+co+" — the job was sourced via "+sourcePlatform(j.url)+", but public info (Glassdoor/AmbitionBox/company site) couldn't be confirmed.");
  const sum=(j.summary||"").trim();
  if(sum && sum.length<60) notes.push("JD summary is limited — re-read the full posting before prepping.");
  if(j.confidence && /low|weak/i.test(j.confidence)) notes.push("Match confidence is "+j.confidence+" — treat the ranking as tentative.");
  return notes;
}
function showToast(msg,ms){
  const t=document.getElementById("toast");if(!t)return;
  if(msg && typeof msg==="object" && (msg.title||msg.body)){
    t.innerHTML=(msg.title?`<span class="t-title">${msg.title}</span>`:"")+(msg.body?`<span class="t-body">${msg.body}</span>`:"");
  }else{
    t.innerHTML=`<span class="t-body">${msg}</span>`;
  }
  t.classList.add("show");
  clearTimeout(t._tm);t._tm=setTimeout(()=>t.classList.remove("show"),ms||4000);
}

// ---- moving genie v2: floating orb + chat card that ANSWERS from the tool's data ----
function genieHelloText(){
  return "Hi "+activeName()+"! 👋 I'm your job-hunt genie — ask me anything and I'll answer from the tool's data. Try: <i>what kind of company is TaskUs?</i> · <i>my fit at WNS?</i> · <i>why Dutch?</i> · <i>how do I prepare for an interview?</i> · <i>top match</i>. For tailoring a resume or writing a cover letter, I'll draft a prompt for your LLM.";
}
function genieOpen(){
  const card=document.getElementById("genie-card"), orb=document.getElementById("genie-orb");
  if(!card)return;
  card.classList.add("show"); orb&&(orb.style.display="none");
  document.getElementById("genie-recall").classList.remove("show");
  if(!document.getElementById("gc-msgs").childElementCount) genieSay(genieHelloText());
  positionCard();
  document.getElementById("gc-input").focus();
}
function genieClose(){ // ✕ on the card → collapse back to the orb
  document.getElementById("genie-card").classList.remove("show");
  document.getElementById("genie-orb").style.display="flex";
}
function genieHide(){ // orb ✕ → fully hide, show recall
  document.getElementById("genie-orb").style.display="none";
  document.getElementById("genie-card").classList.remove("show");
  document.getElementById("genie-recall").classList.add("show");
}
function genieRecall(){ document.getElementById("genie-orb").style.display="flex"; document.getElementById("genie-recall").classList.remove("show"); }
function positionCard(){
  const orb=document.getElementById("genie-orb"), card=document.getElementById("genie-card");
  if(!card)return;
  // anchor the card above the orb's saved position; clamp to viewport
  let l=parseFloat(orb.style.left), t=parseFloat(orb.style.top);
  const hasPos = !isNaN(l) && !isNaN(t);
  const cw=card.offsetWidth||340, ch=card.offsetHeight||360;
  if(hasPos){
    let nl=l, nt=t-ch-10;
    nl=Math.max(6,Math.min(window.innerWidth-cw-6,nl));
    nt=Math.max(6,nt);
    card.style.left=nl+"px"; card.style.top=nt+"px"; card.style.right="auto"; card.style.bottom="auto";
  }
}
function genieSay(html){ // genie speaks into the chat card (opens it)
  const msgs=document.getElementById("gc-msgs");
  if(!msgs)return;
  const card=document.getElementById("genie-card");
  if(!card.classList.contains("show")){ card.classList.add("show"); document.getElementById("genie-orb").style.display="none"; positionCard(); }
  const b=document.createElement("div"); b.className="gc-bubble genie"; b.innerHTML=html;
  msgs.appendChild(b); msgs.scrollTop=msgs.scrollHeight;
}
function genieUserSay(text){
  const msgs=document.getElementById("gc-msgs"); if(!msgs)return;
  const b=document.createElement("div"); b.className="gc-bubble you"; b.textContent=text;
  msgs.appendChild(b); msgs.scrollTop=msgs.scrollHeight;
}
let _bubbleTimer=null;
function genieBubble(text){ // transient speech bubble on the orb (when card closed)
  const card=document.getElementById("genie-card");
  if(card.classList.contains("show")){ genieSay(text); return; }
  const bub=document.getElementById("go-bubble"); if(!bub)return;
  bub.textContent=text; bub.classList.add("show");
  clearTimeout(_bubbleTimer); _bubbleTimer=setTimeout(()=>bub.classList.remove("show"),5200);
}
function genieProactive(html){ genieBubble(html); }
// ---- local-knowledge answering (no backend needed) ----
function findBrief(co){
  if(!co)return null;
  const lc=co.toLowerCase().trim();
  if(COMPANY_BRIEFS[lc]) return COMPANY_BRIEFS[lc];
  for(const k in COMPANY_BRIEFS){ if(k.includes(lc)||lc.includes(k)) return COMPANY_BRIEFS[k]; }
  return null;
}
function findJobByCompany(co){
  if(!co)return null;
  const lc=co.toLowerCase();
  const m=JOBS.filter(j=>{const c=(j.company||"").toLowerCase(); return c && (c.includes(lc)||lc.includes(c));});
  m.sort((a,b)=>(b.matchScore||0)-(a.matchScore||0));
  return m[0]||null;
}
function extractCompany(q){
  const lc=q.toLowerCase();
  const names=[...new Set(JOBS.map(j=>j.company).filter(Boolean))].sort((a,b)=>b.length-a.length);
  for(const n of names){ if(lc.includes(n.toLowerCase())) return n; }
  return null;
}
function genieWhyThisJob(){
  const j=lastOpenedJob || JOBS.filter(x=>x.eligible)[0] || JOBS[0];
  if(!j){genieSay("Open a job card first (on the Jobs tab), then I'll explain my take.");return;}
  genieSayWhy(j);
}
// user-derived fit explanation (from the uploaded resume), used INSTEAD of j.summary /
// j.strengths when a non-Srikant resume is active — those fields are analysis of the
// built-in Srikant profile and would leak his career into your answer.
function userFitExplain(j){
  const terms=extractJobTerms(j);
  const blob=(resumeText+" "+resumeExtras).toLowerCase();
  const hits=terms.filter(t=>blob.includes(t.toLowerCase()));
  const miss=terms.filter(t=>!blob.includes(t.toLowerCase()));
  const yf=yourFit(j);
  return "your resume matches "+hits.length+" of "+terms.length+" job keywords"+(hits.length?" ("+hits.slice(0,6).map(esc).join(", ")+(hits.length>6?"…":"")+")":"")+(miss.length?"; gaps to address: "+miss.slice(0,4).map(esc).join(", "):".")+(yf!==null?" Your keyword fit: <b>"+yf+"%</b>.":"");
}
function genieSayWhy(j){
  const own=activeIsOwn();
  const yf=yourFit(j);
  const dims=[["role fit",j.scores?.roleFit],["seniority",j.scores?.seniorityFit],["responsibility",j.scores?.responsibilityFit],["industry",j.scores?.industryFit],["experience",j.scores?.experienceFit]];
  const top=dims.filter(d=>d[1]>=75).map(d=>d[0]).slice(0,3);
  const weak=dims.filter(d=>d[1]<55).map(d=>d[0]);
  let h="<b>"+esc(j.company)+" — "+esc(j.title)+" (#"+j.rank+")</b><br>";
  if(own){
    const st=(j.strengths||[]).slice(0,2).map(s=>personalize(s).replace(/\(JD[^)]*\)/g,"").trim());
    h+="Here's my honest take: I ranked it "+(j.eligible?"<b>eligible</b> ":"")+"at <b>"+j.matchScore+"/100</b> ("+(j.recommendation||"—")+"). ";
    h+="I scored it on "+dims.map(d=>d[0]+" "+(d[1]||0)).join(", ")+". ";
    if(top.length)h+="<b>Strongest:</b> "+top.join(", ")+". ";
    if(weak.length)h+="<b>Watch:</b> "+weak.join(", ")+". ";
    if(yf!==null)h+="Your resume fit is <b>"+yf+"%</b>. ";
    if(st.length)h+="<b>Why it fits:</b> "+st.join(" ");
    if(j.eligibilityReason)h+=" <i>Eligibility:</i> "+personalize(j.eligibilityReason);
    if(j.confidence&&/low|weak/i.test(j.confidence))h+=" <i>(confidence is "+j.confidence+" — treat the ranking as tentative.)</i>";
  }else{
    h+="Here's how this role lines up with <b>your</b> resume: "+userFitExplain(j)+" ";
    h+="The overall <b>"+j.matchScore+"/100</b> match and the dimension scores below are the built-in sample profile's ranking (a benchmark), not an evaluation of your uploaded resume. ";
    h+="<b>Dimension scores (sample profile):</b> "+dims.map(d=>d[0]+" "+(d[1]||0)).join(", ")+". ";
    if(top.length)h+="<b>Strongest dimensions:</b> "+top.join(", ")+". ";
    if(weak.length)h+="<b>Watch:</b> "+weak.join(", ")+". ";
    if(j.confidence&&/low|weak/i.test(j.confidence))h+="<i>(confidence is "+j.confidence+".)</i>";
  }
  genieSay(h);
}
function genieSayFit(j){
  if(!resumeText){ genieSay("Upload your resume in the <b>My Resume</b> tab and I'll compute your keyword-fit % at "+esc(j.company)+". For now, my AI match for "+esc(j.company)+" is <b>"+j.matchScore+"/100</b> ("+(j.recommendation||"—")+")."); return; }
  const yf=yourFit(j);
  const terms=extractJobTerms(j);
  const hits=terms.filter(t=>(resumeText+" "+resumeExtras).toLowerCase().includes(t.toLowerCase()));
  genieSay("Your keyword fit at <b>"+esc(j.company)+"</b> is <b>"+yf+"%</b> — "+hits.length+" of "+terms.length+" job keywords found in your resume ("+hits.slice(0,6).map(esc).join(", ")+(hits.length>6?"…":"")+"). My overall AI match is "+j.matchScore+"/100.");
}
function genieSaySummary(j){
  const own=activeIsOwn();
  let h="<b>"+esc(j.company)+" — "+esc(j.title)+" (#"+j.rank+", "+j.matchScore+"/100)</b><br>";
  if(own){
    h+=personalize(j.summary||"");
    const st=(j.strengths||[]).slice(0,3).map(s=>"• "+personalize(s).replace(/\(JD[^)]*\)/g,"").trim());
    if(st.length)h+="<br><b>Top strengths:</b><br>"+st.join("<br>");
  }else{
    h+=userFitExplain(j)+" The "+j.matchScore+"/100 overall match is the built-in sample profile's benchmark, not your score.";
  }
  const b=findBrief(j.company);
  if(b){ h+="<br><b>About "+esc(j.company)+":</b> "+(b.scope||"scope unknown")+(b.salary?(" · Salary: "+b.salary):""); }
  genieSay(h);
}
function genieSayCompany(co){
  const b=findBrief(co);
  if(!b){
    const j=findJobByCompany(co);
    const plat=j?sourcePlatform(j.url):"its source site";
    genieSay("I don't have a confirmed research brief for <b>"+esc(co)+"</b>. The job was sourced via <b>"+plat+"</b>, but public info (Glassdoor/AmbitionBox/company site) couldn't be verified — so I won't invent culture or salary. Verify the company name with your recruiter, then ask me to research it and I'll draft a prompt for a deep dive.");
    return;
  }
  let h="<b>"+esc(co)+"</b> — here's what I've confirmed about them:<br>";
  if(b.scope)h+="<b>What they do:</b> "+esc(b.scope)+"<br>";
  if(b.culture)h+="<b>Culture / known for:</b> "+esc(b.culture)+"<br>";
  if(b.process)h+="<b>Recruitment process:</b> "+esc(b.process)+"<br>";
  if(b.salary)h+="<b>Salary (this role/level):</b> "+esc(b.salary)+"<br>";
  if(b.sources&&b.sources.length)h+="<b>Sources:</b> "+b.sources.slice(0,3).map(u=>'<a href="'+esc(u)+'" target="_blank" rel="noopener">'+esc(safeStr(u).replace(/^https?:\/\//,'').slice(0,40))+'</a>').join(" · ");
  genieSay(h);
}
function genieTopMatch(){
  const elig=JOBS.filter(j=>j.eligible).sort((a,b)=>(b.matchScore||0)-(a.matchScore||0));
  if(!elig.length){ genieSay("No eligible jobs in this batch. Loosen the filters and I'll look again."); return; }
  const j=elig[0]; lastOpenedJob=j;
  let h="🏆 Your top match is <b>"+esc(j.company)+" — "+esc(j.title)+"</b> (#"+j.rank+", "+j.matchScore+"/100, "+(j.recommendation||"—")+"). ";
  if(resumeText){ const gates=checkMandatoryGates(j); if(gates) h+="Mandatory requirements evidenced: <b>"+gates.met+"/"+gates.total+"</b> (not a fit score). "; }
  h+="Ask me <b>\"why "+esc(j.company)+"?\"</b> for my full take, or open the card on the Jobs tab.";
  genieSay(h);
}
function genieFitHere(){
  const j=lastOpenedJob || JOBS.filter(x=>x.eligible)[0];
  if(!j){ genieSay("Open a job card first, then I'll compute your fit there."); return; }
  genieSayFit(j);
}
function genieSayEligible(){
  const elig=JOBS.filter(j=>j.eligible);
  genieSay("<b>"+elig.length+" eligible jobs</b> out of "+JOBS.length+" total. "+elig.slice(0,5).map(j=>"#"+j.rank+" "+esc(j.company)+" ("+j.matchScore+")").join(" · ")+(elig.length>5?"…":"")+"<br>Filter by 'Strong match' or 'Apply' on the Jobs tab to narrow further.");
}
function genieSayCompare(){
  const elig=JOBS.filter(j=>j.eligible).sort((a,b)=>(b.matchScore||0)-(a.matchScore||0)).slice(0,3);
  if(!elig.length){ genieSay("No eligible jobs to compare."); return; }
  genieSay("Top 3 by AI match:<br>"+elig.map((j,i)=>"<b>"+(i+1)+".</b> "+esc(j.company)+" — "+esc(j.title)+" · "+j.matchScore+"/100"+(resumeText?" · your fit "+yourFit(j)+"%":"")).join("<br>"));
}
// generation tasks (tailor / cover / interview) → draft a prompt for a full LLM
// tool-guidance questions: direct the user to the right section + concrete steps.
// Returns true if it handled the question (so genieAsk stops). Checked BEFORE generation.
function genieGuide(q,co){
  const lc=q.toLowerCase();
  const name=activeName();
  // interview-prep guidance (NOT generation — the user is asking HOW to prepare). Checked first
  // so "prepare for the interview" routes here, not to the overview. Exclude explicit generate
  // verbs ("prep me", "prepare me", "give me answers") — those mean "generate answers for me".
  const wantGen=/\b(prep me|prepare me|give me (interview )?answers|interview answers|interview questions)\b/.test(lc);
  if(!wantGen && ((/\b(prepar(e|ed|ing|ation)?|prep)\b/.test(lc)&&/\binterview\b/.test(lc))||/\bhow (do|should|would|can) (i )?(prepare|get ready|study|practice)\b/.test(lc)||/\bhelp me (prepare|get ready|with (the|my) interview)\b/.test(lc)||/\binterview preparation\b/.test(lc))){
    switchTab("prep");
    const elig=JOBS.filter(j=>j.eligible).sort((a,b)=>(b.matchScore||0)-(a.matchScore||0));
    const top=elig[0];
    genieSay(`Here's how to get interview-ready, ${name}:<br>1. I've opened the <b>Interview Prep</b> tab for you${top?` — start with your top match, <b>${esc(top.company)}</b> (${top.matchScore}/100).`:"."}<br>2. Work through the sub-tabs — <b>Company Overview, Selection Process, Salary, Scope, Reviews</b>, then <b>Interview Prep</b>.<br>3. Expand any question for a readymade <b>first-person answer</b> — written as if you're the candidate, with concrete numbers you swap for your own. These are illustrative.<br>4. Use the <b>questions to ask them</b> — tailored to that company.<br>5. Want fresh answers or a mock Q&amp;A for a specific company? Ask <i>"prep me for a ${top?esc(top.company):"TaskUs"} interview"</i> and I'll draft a prompt for your LLM.`);
    return true;
  }
  // how does the tool work / what is AutoHire (mechanics, not just a feature list)
  if(/\bhow (does|do|did)\b.{0,24}\b(tool|autohire|app|site|page|it|you)\b.{0,12}\b(works?|functions?|operate)s?\b/.test(lc)
     || /\b(what is autohire|what is this (tool|app|site|page)|explain (how|what).*(tool|autohire|it|work)|tell me about (this|the) (tool|app|site)|how (do|does) (you|this) (work|operate|function))\b/.test(lc)){
    genieSay(`How AutoHire works, in one breath: it's a single self-contained HTML file that ranks ${JOBS.length} senior operations jobs and gets you interview-ready for any of them — no account, no server needed (unless you want live web refresh).<br><br>• <b>Jobs tab</b> — ${JOBS.length} postings scored 0–100 across five dimensions (role fit, seniority, responsibility, industry, experience), combined into an overall match and a verdict (Strong match / Apply / Consider / Skip). Each card opens to a full analysis.<br>• <b>My Resume tab</b> — paste or upload your resume. <b>Candidate-specific fitment is not evaluated client-side</b> — the AI scores on each card belong to the built-in reference profile, not your resume (no "Your fit %" badge is shown). Ask "analyze &lt;company&gt; for my resume" for a mandatory-requirement evidence check. The header badge shows whose resume is active.<br>• <b>CV Help tab</b> — pick a job and get a tailored resume, a cover letter, a gap analysis (your resume vs the JD's keywords) and suggested bullets — all generated from <i>your</i> uploaded resume when one's active, with DOC/PDF/Copy downloads.<br>• <b>Interview Prep tab</b> — pick a job and work through six sub-tabs: Company Overview, Selection Process, Salary &amp; increments, Scope after hiring, Employee Reviews, then the Interview Q&amp;A (readymade first-person answers + questions to ask them + a checklist). Plus a saved-answer bank.<br>• <b>Me, the 🧞 Genie</b> — I answer from the tool's own data: ask about any company, your fit, how to prepare, or how any part of the tool works. For things that need a real LLM (fresh tailored resumes, fresh answers), I draft a prompt you can paste into your LLM.<br>• <b>Refresh</b> — jobs auto-refresh daily (9 AM IST) via a scheduled pipeline; the 🔄 button reloads to pick up the latest. Ask <i>"how does refresh work?"</i> for more.`);
    return true;
  }
  // overview / what can you do / how can you help
  if(/\b(how (can|do|would) (you|this|the tool) help|what can you do|what do you do|how do you work|how (do|would) you help|help me with|what are you (for|capable))\b/.test(lc)){
    genieSay(`Here's what I can do for you, ${name}:<br>• <b>Jobs</b> — ${JOBS.length} ranked postings; ask <i>"top match"</i>, <i>"how many eligible?"</i>, or <i>"why TaskUs?"</i>.<br>• <b>My Resume</b> — upload your resume to re-rank everything by your fit. Ask <i>"how do I upload my resume?"</i>.<br>• <b>CV Help</b> — pick a job for a tailored resume, cover letter and gap analysis, built from YOUR resume.<br>• <b>Interview Prep</b> — company research (sub-tabbed) + readymade first-person answers + questions to ask. Ask <i>"how do I prepare for an interview?"</i> for the step-by-step.<br>• Ask me about any company — <i>"what kind of company is TaskUs?"</i> — I answer from researched data.<br>• For tailoring a resume or writing a cover letter, I'll draft a prompt for your LLM.`);
    return true;
  }
  // upload / change resume
  if(/\b(upload|change|switch|replace|add) (my )?(resume|cv)\b/.test(lc)||/\bhow (do|to) (i )?(upload|change|use|add)[^.]*resume\b/.test(lc)){
    switchTab("resume");
    genieSay(`To use your own resume: paste it (or upload .txt/.pdf/.docx) on the <b>My Resume</b> tab (I've opened it), then hit <b>Analyze &amp; re-rank</b>. Everything — rankings, your-fit %, tailored resumes and cover letters — then follows YOUR resume. Right now I'm using ${resumeText?"your uploaded resume":"the built-in Srikant profile"}.`);
    return true;
  }
  // refresh / new jobs
  if(/\b(refresh|new jobs|update jobs|latest jobs|when (do|will)[^.]* (update|refresh|new))\b/.test(lc)){
    genieSay(`How refresh works: AutoHire is one self-contained HTML file, so a click in the browser <b>can't</b> reach out and search the web on its own. Two layers handle it:<br>• <b>Built-in daily auto-refresh (default, nothing to run)</b> — a scheduled job runs the full pipeline (LinkedIn, Greenhouse, Lever, Ashby, BPO career pages → rank → tailor → rewrite this file) every day at 9 AM IST. Open the latest AutoHire.html and the jobs are fresh; the 🔄 button just reloads to pick up that fetch.<br>• <b>Optional Live mode</b> — run <code>python scripts/server.py</code> and open <code>http://localhost:8000/AutoHire.html</code>, then 🔄 actually searches the web on demand and the Auto dropdown re-fetches on a cadence.<br>If the list looks similar day to day, that's the market — senior ops roles don't turn over daily; new postings are added as they appear.`);
    return true;
  }
  // what the header badge means
  if(/\b(badge|your resume|active resume|whose resume|what.*resume.*mean|what is active)\b/.test(lc)){
    genieSay(`The header has two badges:<br>• <b>Jobs fetched: &lt;date&gt;</b> — when the job list was last pulled from the web (daily auto-refresh or a manual refresh.sh). 🔄 reloads to pick up the latest.<br>• <b>Your resume: &lt;name&gt;</b> — whose resume the tool is ranking, scoring and prepping against. It shows <i>Srikant (built-in)</i> until you upload your own on the My Resume tab; after that it shows your name <i>(uploaded)</i>. Everything — rankings, your-fit %, tailored resumes and cover letters — follows whichever resume is active.`);
    return true;
  }
  // how the match score is computed
  if(/\b(how (is|does).*(score|rank|match)|how.*computed|match score|how do you rank|how do you score)\b/.test(lc)){
    genieSay(`Each job is scored 0–100 across five dimensions — role fit, seniority, responsibility, industry and experience — combined into the overall match score and a verdict (Strong match / Apply / Consider / Skip). That score is the <b>built-in reference profile's</b> evaluation, <b>not</b> an evaluation of your uploaded resume. Candidate-specific fitment (a percentage for <i>your</i> resume) requires a candidate-specific evaluation that verifies evidence for mandatory requirements; until one is attached, no "Your fit %" is shown. Ask <i>"why &lt;company&gt;?"</i> for my take, or <i>"analyze &lt;company&gt; for my resume"</i> for a mandatory-requirement evidence check.`);
    return true;
  }
  // where the data comes from
  if(/\b(where.*(data|jobs|info).*(from|come)|data source|where do you get|how do you find|sources?)\b/.test(lc)){
    genieSay(`Where the data comes from: job postings are sourced from LinkedIn, Greenhouse, Lever, Ashby and direct BPO career pages. Company research (culture, recruitment process, salary) is compiled from Glassdoor and AmbitionBox and cited per company on the Interview Prep tab. Anything that couldn't be verified is flagged with a transparency note on the job card rather than invented — I won't make up culture, salary or process details I couldn't confirm.`);
    return true;
  }
  // what is the answer bank / saved answers
  if(/\b(answer bank|saved answer|saved q&a|cached answer|what.*answers?)\b/.test(lc)&&!wantGen){
    genieSay(`The <b>Answer bank</b> (bottom of the Interview Prep tab) is your personal store of interview Q&amp;A, kept in your browser — nothing leaves your device. Type a question and click <b>Find answer</b> to recall one you've saved (or a seeded sample); paste a fresh answer and click <b>Save</b> to add it. It lets you rehearse the same answers across companies without re-typing. The 19 seeded answers are illustrative first-person answers — swap in your real numbers and stories.`);
    return true;
  }
  // what is the tailored resume / how does CV Help work
  if(/\b(tailored resume|tailor.*work|cv help|how.*tailor.*resume|what.*tailor)\b/.test(lc)){
    genieSay(`On <b>CV Help</b>, pick a job and you get a tailored resume, a cover letter, a gap analysis (your resume vs the JD's keywords) and suggested bullets. When your own resume is active, the tailored resume + cover letter + bullets are generated from <b>your</b> uploaded resume (a targeted summary + your real experience, matched to the JD) — not the sample. The DOC opens in Word; the PDF renders in-browser; edit before sending.`);
    return true;
  }
  // find / search / list jobs
  if((/\b(find|search|show|list) (me )?(jobs?|postings?)\b/.test(lc)||/\bhow many jobs\b/.test(lc))&&!co){
    switchTab("jobs");
    genieSay(`You're on the <b>Jobs</b> tab — ${JOBS.length} postings, ${JOBS.filter(j=>j.eligible).length} eligible for you. Use the filters (location, work type, function, seniority). The AI scores on each card belong to the built-in reference profile — candidate-specific fitment is <b>not</b> evaluated client-side (no "Your fit %" badge). Ask <i>"top match"</i>, <i>"why TaskUs?"</i>, or <i>"analyze TaskUs for my resume"</i> for a mandatory-requirement check.`);
    return true;
  }
  return false;
}
function genieDraft(q, co){
  const j=(co&&findJobByCompany(co))||lastOpenedJob||JOBS.filter(x=>x.eligible)[0]||JOBS[0];
  if(!j){ genieSay("Pick a job first (Jobs tab) and I'll draft that for you."); return; }
  const intent=detectIntent(q);
  const prompt=buildGeniePrompt(q,intent,j);
  let inst="";
  if(intent==="tailor"&&HAS_TAILORED.has(j.url)) inst=`<div class="dl-row" style="margin-top:6px"><button class="dl-btn doc" onclick="downloadResumeDoc('${j.url}')">⬇ Resume DOC</button><button class="dl-btn pdf" onclick="downloadResumePdf('${j.url}')">⬇ Resume PDF</button></div>`;
  else if(intent==="cover"&&HAS_TAILORED.has(j.url)){ const t=tailoredFor(j.url); inst=t&&t.coverLetter?`<div class="dl-row" style="margin-top:6px"><button class="dl-btn doc" onclick="downloadCoverDoc('${j.url}')">⬇ Cover DOC</button><button class="dl-btn copy" onclick="copyCover('${j.url}')">Copy cover</button></div>`:""; }
  genieSay(`This needs a full write-up, so I've drafted a prompt for your LLM (one-click delivery comes with the live backend; for now copy it into ChatGPT/Gemini/z.ai). Detected: <b>${WISH_LABEL[intent]}</b> · target <b>${esc(j.company)}</b>.<div class="gen-out" id="genie-prompt">${esc(prompt)}</div><div class="dl-row" style="margin-top:6px"><button class="dl-btn copy" onclick="copyGeniePrompt()">📋 Copy prompt</button></div>${inst}`);
}
function genieAsk(){
  const inp=document.getElementById("gc-input"); if(!inp)return;
  const q=inp.value.trim(); if(!q)return;
  genieUserSay(q); inp.value="";
  const lc=q.toLowerCase();
  const co=extractCompany(q);
  // tool-guidance questions (how do I…, how can you help…) → direct to the right section
  if(genieGuide(q,co)) return;
  // generation tasks → draft a prompt (only explicit generate-verbs, not "interview" alone)
  if(/\b(tailor|rewrite|redo|update)\b.*\b(resume|cv)\b/.test(lc)||/\bresume\b.*\b(for|tailor|against|target)\b/.test(lc)||/\bcover\s*letter\b/.test(lc)||/\b(prep me|prepare me|give me (interview )?answers|interview answers|interview questions)\b/.test(lc)){ genieDraft(q,co); return; }
  // data questions → answer locally
  if(co && /\b(what kind|what type|who is|what is|tell me about|about|research|company)\b/.test(lc)){ genieSayCompany(co); return; }
  if(co && /\bwhy\b/.test(lc)){ const j=findJobByCompany(co); return j?genieSayWhy(j):genieSay("I couldn't find a job for "+esc(co)+". Try 'top match'."); }
  if(co && /\b(fit|chances|my|match)\b/.test(lc)){ const j=findJobByCompany(co); return j?genieSayFit(j):genieSay("I couldn't find a job for "+esc(co)+"."); }
  if(co && /\b(summar|tldr|tl;dr)\b/.test(lc)){ const j=findJobByCompany(co); return j?genieSaySummary(j):genieSay("I couldn't find a job for "+esc(co)+"."); }
  if(/\b(top|best|strongest)\b/.test(lc)&&!co){ genieTopMatch(); return; }
  if(/\b(eligible|how many|count)\b/.test(lc)){ genieSayEligible(); return; }
  if(/\b(compare|top 3|top three)\b/.test(lc)){ genieSayCompare(); return; }
  if(/\b(hi|hello|hey|help|what can you)\b/.test(lc)){ genieSay(genieHelloText()); return; }
  // live web fetch on demand — the Genie can't (a static file can't scrape cross-origin)
  if(/\b(search the web|fetch jobs now|live search|scrape|go online|live refresh now)\b/.test(lc)){
    genieSay(`Sorry, I can't search the web for jobs on demand — a single HTML file can't scrape cross-origin sites or run Python in your browser. The built-in daily auto-refresh keeps the list fresh; for on-demand live fetch, run <code>python scripts/server.py</code> and open <code>http://localhost:8000/AutoHire.html</code>, then 🔄 searches live. Ask <i>"how does refresh work?"</i> for the full picture.`);
    return;
  }
  // genuine generation the static file can't do itself → draft a prompt (the honest alternative)
  if(/\b(write|generate|draft) (me )?(a |my |the )?(resume|cover|answer|email|letter)\b/.test(lc)){
    genieDraft(q,co); return;
  }
  genieSay(`Sorry — I'm not sure that's in my scope. I can answer about <b>any company</b> (culture, salary, process), your <b>fit &amp; rankings</b>, <b>how to prepare</b>, and <b>how the tool works</b> (refresh, the badge, the score, where data comes from). Try <i>"what kind of company is TaskUs?"</i>, <i>"my fit at WNS?"</i>, <i>"how do I prepare for an interview?"</i>, or <i>"how does refresh work?"</i>. For tailoring a resume or writing a cover letter I'll draft a prompt for your LLM.`);
}
function genieReadAloud(){
  const msgs=document.getElementById("gc-msgs");
  let text="";
  if(msgs){ const bs=[...msgs.querySelectorAll(".gc-bubble.genie")]; if(bs.length) text=bs[bs.length-1].innerText; }
  if(!text) text=document.getElementById("go-bubble").innerText;
  if(!text)return;
  if(!("speechSynthesis" in window)){ genieSay("Read-aloud needs the Web Speech API (Chrome/Edge)."); return; }
  window.speechSynthesis.cancel();
  const u=new SpeechSynthesisUtterance(text.replace(/[🏆💡📊🔊✕#★▾▸→]/g," "));
  u.rate=1.0; window.speechSynthesis.speak(u);
}
function copyGeniePrompt(){
  const el=document.getElementById("genie-prompt"); if(!el)return;
  navigator.clipboard.writeText(el.textContent).then(()=>{
    const b=[...document.querySelectorAll('#gc-msgs .dl-btn.copy')].pop();
    if(b){const o=b.textContent;b.textContent="✓ Copied!";setTimeout(()=>b.textContent=o,1800);}
  });
}
// orb: tap to open chat; drag to move (with tap-vs-drag detection so the ✕ badge still works)
(function(){
  const orb=document.getElementById("genie-orb");
  if(!orb)return;
  const saved=localStorage.getItem("geniePos");
  if(saved){try{const p=JSON.parse(saved); if(p.l!==null&&p.t!==null){orb.style.left=p.l+"px";orb.style.top=p.t+"px";orb.style.right="auto";orb.style.bottom="auto";}}catch(e){}}
  let sx=0,sy=0,ox=0,oy=0,drag=false,moved=false;
  orb.addEventListener("pointerdown",e=>{
    if(e.target.classList.contains("go-badge"))return; // let the ✕ badge handle its own click
    drag=true;moved=false;
    const r=orb.getBoundingClientRect();
    sx=e.clientX;sy=e.clientY;ox=r.left;oy=r.top;
    orb.setPointerCapture(e.pointerId);
  });
  orb.addEventListener("pointermove",e=>{
    if(!drag)return;
    const dx=e.clientX-sx, dy=e.clientY-sy;
    if(Math.abs(dx)>4||Math.abs(dy)>4)moved=true;
    let nl=ox+dx, nt=oy+dy;
    const w=orb.offsetWidth, h=orb.offsetHeight;
    nl=Math.max(4,Math.min(window.innerWidth-w-4,nl));
    nt=Math.max(4,Math.min(window.innerHeight-h-4,nt));
    orb.style.left=nl+"px";orb.style.top=nt+"px";orb.style.right="auto";orb.style.bottom="auto";
  });
  orb.addEventListener("pointerup",e=>{
    if(!drag)return; drag=false;
    const r=orb.getBoundingClientRect();
    try{localStorage.setItem("geniePos",JSON.stringify({l:r.left,t:r.top}));}catch(e){}
    if(!moved){ // it was a tap → open the chat card
      const card=document.getElementById("genie-card");
      if(card.classList.contains("show")) genieClose(); else genieOpen();
      if(document.getElementById("genie-card").classList.contains("show")) positionCard();
    }
  });
  // reposition the card if the orb was dragged while card open
  new MutationObserver(()=>{ if(document.getElementById("genie-card").classList.contains("show")) positionCard(); }).observe(orb,{attributes:true,attributeFilter:["style"]});
})();

// === RESUME ENGINE V2 PATCH (v14) ===
/*
 * AutoHire Resume Engine Fix – integration patch for v13
 *
 * PURPOSE
 * 1) Preserve PDF line/paragraph boundaries during PDF.js extraction.
 * 2) Parse a resume into structured sections and work-history records.
 * 3) Refuse to generate a resume when the parser cannot identify real work history.
 * 4) Build a single integrated, ATS-friendly resume (not original + appended summary).
 * 5) Generate a factual, JD-specific cover letter without invented claims.
 * 6) Render structured sections consistently in preview and Word-compatible DOC.
 *
 * INTEGRATION
 * - In scripts/08_build_v2.py, replace the corresponding JavaScript functions with
 *   the functions below (they are plain JS intended to be embedded in the HTML).
 * - Replace PDF upload extraction with extractPdfTextPreservingLayout(pdf).
 * - Add this file's JavaScript inside the main HTML <script>, after the existing
 *   functions and before init(); so the compatibility overrides take effect.
 * - Keep the existing esc(), jobByUrl(), cleanTitle(), resumeText, resumeExtras,
 *   and download button wiring. This patch routes ANY uploaded resume through
 *   its own parser; only the untouched built-in profile uses prebuilt data.
 * - The helper uses actual JD text if job.jdText exists. Until the pipeline embeds
 *   full JD text, it falls back to title + description fields and labels gaps as
 *   unverified. Do not treat strengths/gaps written by a previous evaluator as JD.
 */

// ---------- 0. Explicitly excluded employers (user-controlled) ----------
// Employers the candidate has marked to omit from tailored output. The engine
// respects this list rather than carrying every source entry forward. Edit this
// list in scripts/resume_engine_v2_patch.js (then rebuild) to control which roles
// appear in tailored output.
const EXCLUDED_COMPANIES = [/Iron\s*Man\s*Lifestyle/i, /\bIML\b/i];
function isExcludedCompany(name){ if(!name) return false; return EXCLUDED_COMPANIES.some(re=>re.test(String(name))); }

// ---------- 1. PDF.js extraction that preserves visual lines ----------
async function extractPdfTextPreservingLayout(pdf) {
  const pages = [];
  for (let pageNo = 1; pageNo <= pdf.numPages; pageNo++) {
    const page = await pdf.getPage(pageNo);
    const content = await page.getTextContent({ normalizeWhitespace: true });
    const rows = [];

    for (const item of content.items) {
      if (!item.str || !item.str.trim()) continue;
      const x = Number(item.transform && item.transform[4]) || 0;
      const y = Number(item.transform && item.transform[5]) || 0;
      // PDF coordinate Y grows upward. Group items on approximately the same baseline.
      let row = rows.find(r => Math.abs(r.y - y) <= 2.5);
      if (!row) {
        row = { y, items: [] };
        rows.push(row);
      }
      row.items.push({ x, text: item.str, width: Number(item.width) || 0 });
    }

    rows.sort((a, b) => b.y - a.y);
    const pageLines = rows.map(row => {
      row.items.sort((a, b) => a.x - b.x);
      let line = "";
      let prev = null;
      for (const item of row.items) {
        if (prev) {
          const gap = item.x - (prev.x + prev.width);
          // Add a space only when the visual gap indicates a word boundary.
          if (gap > 1.8 && !/\s$/.test(line) && !/^\s/.test(item.text)) line += " ";
        }
        line += item.text;
        prev = item;
      }
      return line.replace(/\s+/g, " ").trim();
    }).filter(Boolean);

    pages.push(pageLines.join("\n"));
  }
  return pages.join("\n\n").replace(/\u00a0/g, " ").trim();
}

// ---------- 2. Normalize text without flattening paragraphs ----------
function normalizeResumeTextV2(raw) {
  return String(raw || "")
    .replace(/\r\n?/g, "\n")
    .replace(/[\u00a0\u2007\u202f]/g, " ")
    .replace(/[\t ]+$/gm, "")
    .replace(/\n{3,}/g, "\n\n")
    // Common PDF extraction artifacts. Deliberately conservative.
    .replace(/\bB\s+PO\b/gi, "BPO")
    .replace(/\bP\s*&\s*L\b/gi, "P&L")
    .replace(/\bGen\s+AI\b/gi, "GenAI")
    .trim();
}

// ---------- 3. Structured resume parser ----------
function parseResumeV2(raw) {
  const text = normalizeResumeTextV2(raw);
  const result = {
    name: "", contact: "", summary: "", skills: [],
    experience: [], education: [], certifications: [], projects: [],
    raw: text, errors: [], warnings: []
  };
  if (!text) {
    result.errors.push("No resume text was supplied.");
    return result;
  }

  const headingPatterns = {
    summary: /^(professional\s+)?(executive\s+)?(summary|profile|objective|career\s+summary)\s*[:\-]?$/i,
    skills: /^(core\s+)?(leadership\s+)?(capabilities|competencies|skills|key\s+skills|technical\s+skills|areas\s+of\s+(expertise|strength))\s*[:\-]?$/i,
    experience: /^(professional\s+experience|work\s+experience|employment\s+history|work\s+history|career\s+history|experience)\s*[:\-]?$/i,
    education: /^(education|education\s*al\s+qualifications|educational\s+qualifications|academic\s+qualifications|qualifications)\s*[:\-]?$/i,
    certifications: /^(certifications|licenses|professional\s+certifications)\s*[:\-]?$/i,
    projects: /^(key\s+)?(projects|projects\s+and\s+initiatives|key\s+projects|transformation\s+initiatives|selected\s+projects)\s*[:\-]?$/i
  };
  const sectionOf = line => {
    const t = line.trim().replace(/^#+\s*/, "").replace(/:$/, "");
    for (const [key, re] of Object.entries(headingPatterns)) if (re.test(t)) return key;
    return null;
  };

  // Split inline section labels into their own lines. This rescues some DOC/PDF
  // extracts that have headings glued to the preceding paragraph.
  const inlineHeading = /\b( PROFESSIONAL EXPERIENCE| WORK EXPERIENCE| CORE COMPETENCIES| PROFESSIONAL SUMMARY| EXECUTIVE SUMMARY| EDUCATION(?:AL QUALIFICATIONS)?| CERTIFICATIONS| KEY PROJECTS(?: & TRANSFORMATION INITIATIVES)?)\b/gi;
  const expanded = text
    .replace(inlineHeading, "\n$1")
    // Resume templates often export Company/Role labels and bullets mid-line.
    .replace(/\s+(Company|Role|Position|Designation|Dates?|Period|Scope|Processes?)\s*:/gi, "\n$1:")
    .replace(/\s+[|]\s*[-•]\s+(?=[A-Z])/g, "\n- ")
    .replace(/\s+-\s+(?=(?:Led|Managed|Drove|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Generated|Implemented|Partnered|Established|Developed|Oversaw|Supported|Created|Designed|Negotiated|Automated|Coached|Monitored|Handled|Worked|Used|Conducted|Planned|Expanded|Transformed)\b)/g, "\n- ");
  const lines = expanded.split("\n").map(x => x.trim()).filter(Boolean);

  let section = "header";
  let headerLines = [];
  const exp = [];
  let current = null;
  const flush = () => {
    if (current && (current.company || current.title || current.bullets.length)) exp.push(current);
    current = null;
  };
  const newEntry = () => ({ company: "", title: "", location: "", dates: "", bullets: [] });
  const clean = s => String(s || "").replace(/^\s*[-•▪◦*]+\s*/, "").trim();

  function parseCompanyRoleLine(line) {
    const c = line.match(/\bCompany\s*:\s*([^|]+?)(?=\s+(?:Role|Position|Scope|Process|Team\s+Size)\s*[:\-]|$)/i);
    const r = line.match(/\b(?:Role|Position)\s*:\s*([^|]+?)(?=\s+(?:Scope|Process|Team\s+Size|Location|Dates?)\s*[:\-]|$)/i);
    const d = line.match(/\b(?:Dates?|Period)\s*:\s*([^|]+)/i);
    const loc = line.match(/\bLocation\s*:\s*([^|]+)/i);
    if (c || r) {
      // Company and Role labels are often separate lines in DOCX/PDF extraction.
      if (c && current && (current.company || current.title || current.bullets.length)) flush();
      if (!current) current = newEntry();
      if (c) {
        let companyRaw = c[1].trim();
        const dateInCompany = companyRaw.match(/\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}\s*[–—-]\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4})/i);
        if (dateInCompany && !current.dates) current.dates = dateInCompany[0];
        companyRaw = companyRaw.replace(dateInCompany ? dateInCompany[0] : /$^/, "");
        const parts = companyRaw.split("|").map(x => x.trim()).filter(Boolean);
        if (parts.length > 1 && !current.location) current.location = parts.slice(1).join(", ");
        current.company = parts[0] || companyRaw;
      }
      if (r) current.title = r[1].trim();
      if (d) current.dates = d[1].trim();
      if (loc) current.location = loc[1].trim();
      return true;
    }
    return false;
  }

  for (const line0 of lines) {
    const line = line0.trim();
    const h = sectionOf(line);
    if (h) {
      if (section === "experience") flush();
      section = h;
      continue;
    }

    if (section === "header") {
      headerLines.push(line);
      continue;
    }
    if (section === "summary") {
      result.summary += (result.summary ? " " : "") + line;
      continue;
    }
    if (section === "skills") {
      result.skills.push(...line.split(/[|,;•]/).map(clean).filter(Boolean));
      continue;
    }
    if (section === "education") {
      result.education.push(line);
      continue;
    }
    if (section === "certifications") {
      result.certifications.push(line);
      continue;
    }
    if (section === "projects") {
      result.projects.push(clean(line));
      continue;
    }
    if (section === "experience") {
      if (parseCompanyRoleLine(line)) continue;
      const companyOnly = line.match(/^Company\s*[:\-]\s*(.+)$/i);
      const roleOnly = line.match(/^(?:Role|Position|Designation)\s*[:\-]\s*(.+)$/i);
      const datesOnly = line.match(/^(?:Dates?|Duration|Period)\s*[:\-]\s*(.+)$/i);
      if (companyOnly) {
        if (current && (current.company || current.title || current.bullets.length)) flush();
        current = newEntry(); current.company = companyOnly[1].trim(); continue;
      }
      if (roleOnly) {
        if (!current) current = newEntry();
        current.title = roleOnly[1].trim(); continue;
      }
      if (datesOnly) {
        if (!current) current = newEntry();
        current.dates = datesOnly[1].trim(); continue;
      }
      if (!current) current = newEntry();
      // Common resume layout: employer name on one line, designation + dates on the next.
      if (!current.company && !current.title && !/^[-•▪◦*]/.test(line0) &&
          !/\b(19|20)\d{2}\b/.test(line) && line.length <= 100 &&
          !/^(?:scope|process(?:es)?|team\s+size)\s*[:\-]/i.test(line) &&
          !/^(Led|Managed|Drove|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Generated|Implemented|Partnered|Established|Developed|Oversaw|Supported|Created|Designed|Negotiated|Automated|Coached|Monitored|Handled|Worked|Used|Conducted|Planned|Expanded|Transformed)\b/i.test(line)) {
        current.company = line.replace(/[|]+$/g, "").trim();
        continue;
      }
      if (current.company && !current.title && /\b(19|20)\d{2}\b/.test(line) && !/^[-•▪◦*]/.test(line0)) {
        const dm = line.match(/(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}\s*[–—-]\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4})/i);
        if (dm) current.dates = dm[0];
        current.title = line.replace(dm ? dm[0] : /$^/, "").replace(/[|\t]+/g, " | ").trim();
        continue;
      }
      // Company names frequently wrap over two extracted lines before the Role label.
      if (current.company && !current.title && !current.bullets.length &&
          !/^(?:scope|process(?:es)?|team\s+size)\s*[:\-]/i.test(line)) {
        const dm = line.match(/\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}\s*[–—-]\s*(?:Present|Current|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4})/i);
        if (dm) current.dates = dm[0];
        const cleanCompanyContinuation = line.replace(dm ? dm[0] : /$^/, "").replace(/\|/g, " ").trim();
        if (cleanCompanyContinuation) current.company += " " + cleanCompanyContinuation;
        continue;
      }
      const bullet = clean(line);
      if (/^(?:scope|process(?:es)?|team\s+size)\s*[:\-]/i.test(bullet)) {
        current.bullets.push(bullet.replace(/^[^:\-]+[:\-]\s*/, ""));
      } else if (/^[-•▪◦*]/.test(line0) || /^(Led|Managed|Drove|Built|Scaled|Improved|Reduced|Launched|Owned|Delivered|Spearheaded|Directed|Executed|Achieved|Increased|Generated|Implemented|Partnered|Established|Developed|Oversaw|Supported|Created|Designed|Negotiated|Automated|Coached|Monitored|Handled|Worked|Used|Conducted|Planned|Expanded|Transformed)\b/i.test(bullet)) {
        current.bullets.push(bullet);
      } else if (!current.title && !current.company && /\b(19|20)\d{2}\b/.test(bullet)) {
        current.title = bullet;
      } else {
        // Keep content rather than silently dropping it. It will be flagged for review.
        current.bullets.push(bullet);
      }
    }
  }
  if (section === "experience") flush();

  // Name/contact extraction: prefer explicit email/phone lines; never invent "Your Name".
  const emailLine = headerLines.find(x => /[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}/.test(x)) || "";
  const phoneLine = headerLines.find(x => /(?:\+?\d[\d ()-]{7,}\d)/.test(x)) || "";
  const nameCandidate = headerLines.find(x => {
    const t = x.replace(/\s+/g, " ").trim();
    return t && t.length <= 120 && !/^your\s+name$/i.test(t) && !/@|(?:\+?\d[\d ()-]{7,}\d)/.test(t) &&
      !/resume|curriculum vitae|\blinkedin\b|executive summary/i.test(t);
  });
  result.name = "";
  if (nameCandidate) {
    const candidateLine = nameCandidate.split(/[|•]/)[0].trim();
    // PDF extraction sometimes puts the name and executive headline on one line.
    const beforeTitle = candidateLine.match(/^([A-Z][A-Z.'-]+(?:\s+[A-Z][A-Z.'-]+){1,3})(?=\s+(?:Director|Vice\s+President|VP|Head|Chief|Senior|Operations)\b)/);
    result.name = beforeTitle ? beforeTitle[1].trim() : candidateLine;
  }
  result.contact = [emailLine, phoneLine,
    headerLines.find(x => /linkedin\.com/i.test(x)) || "",
    headerLines.find(x => /Delhi|Mumbai|Bengaluru|Bangalore|Hyderabad|Pune|India/i.test(x)) || ""
  ].filter(Boolean).join(" | ");

  result.experience = exp.filter(e => e.company || e.title);
  result.skills = [...new Set(result.skills.map(x => x.trim()).filter(x => x.length > 1))];
  result.education = [...new Set(result.education)];
  result.certifications = [...new Set(result.certifications)];
  result.projects = [...new Set(result.projects)];

  if (!result.name) result.errors.push("Candidate name could not be confidently identified. Correct the resume header before generating.");
  if (!result.experience.length) result.errors.push("No work-history records were parsed. Resume generation is blocked to prevent an empty or fabricated experience section.");
  if (result.experience.some(e => !e.company || !e.title)) result.warnings.push("One or more work-history records are missing a company or designation. Review before downloading.");
  if (result.experience.some(e => !e.bullets.length)) result.warnings.push("One or more roles have no extracted achievement/responsibility bullets.");
  return result;
}

// ---------- 3b. Post-parse cleanup: fix company/title/date split + cap bullets ----------
// PDF extraction often splits a role's date range across lines or glues the role
// line onto the company. This re-splits each role cleanly: pull any date range
// out of the company/title blob into dates, split company vs title at the first
// senior role keyword, and cap bullets per role so the resume stays ~2-3 pages.
const BULLETS_PER_ROLE = 5;
function cleanProfile(profile){
  const ROLE_KW=/\b(Vice\s+President|VP|Business\s+Head|General\s+Manager|Assistant\s+Manager|Senior\s+Manager|Team\s+Leader|Director|Head|Manager|Principal|Lead|Specialist|Analyst|Consultant|Executive|Founder|CEO|COO|CTO|CFO)\b/i;
  const DRX=/((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}|(?:19|20)\d{2})\s*[–—-]\s*(Present|Current|Till\s+Date|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{2,4}|(?:19|20)\d{2})/i;
  profile.experience=profile.experience.map(role=>{
    let company=(role.company||"").trim(), title=(role.title||role.position||"").trim();
    // "Role — Company" mashed into the position (company empty): split at the first em/en-dash.
    if(!company && /[—–]/.test(title)){ const m=title.match(/^(.+?)\s*[—–]\s*(.+)$/); if(m && m[1].trim().length>3){ company=m[2].replace(/[,.;:|]+$/,"").trim(); title=m[1].trim(); } }
    let dates=(role.dates||"").trim(), location=(role.location||"").trim();
    let blob=[company,title].filter(Boolean).join(" ");
    const dm=blob.match(DRX);
    if(dm){ if(!dates)dates=dm[0]; blob=blob.replace(dm[0]," ").replace(/\s+/g," ").trim(); }
    const km=blob.match(ROLE_KW);
    if(km){
      let tPart=blob.slice(km.index).trim();
      let cPart=blob.slice(0,km.index).replace(/[|•–—\s]+$/,"").trim();
      if(tPart.includes("|")){const[i,...r]=tPart.split("|");tPart=i.trim();if(!location)location=r.join("|").trim();}
      else{const m2=tPart.split(/\s{2,}/); if(m2.length>1){tPart=m2[0].trim(); if(!location)location=m2.slice(1).join(" ").trim();}}
      if(cPart.includes("|")){const[i,...r]=cPart.split("|");cPart=i.trim();if(!location)location=r.join("|").trim();}
      if(cPart)company=cPart;
      if(tPart)title=tPart;
    }else{
      company=blob.split("|")[0].trim();
    }
    return {company,position:title,title,location,dates,bullets:(role.bullets||[]).slice(0,BULLETS_PER_ROLE)};
  });
  return profile;
}

// ---------- 4. JD evidence and safe tailoring ----------
function getJdEvidenceText(job) {
  // Full extracted JD is preferred. Do not use prior candidate-specific strengths/gaps.
  return [job.jdText, job.description, job.requirements, job.title, job.function]
    .filter(Boolean).join("\n");
}
function getCandidateEvidenceText(profile) {
  return [profile.summary, profile.skills.join(" "),
    ...profile.experience.flatMap(e => [e.title, e.company, ...e.bullets]),
    ...profile.projects, ...profile.certifications].join(" ");
}
function getMatchedResumeSkills(profile, job) {
  const jd = getJdEvidenceText(job).toLowerCase();
  return profile.skills.filter(skill => {
    const s = skill.toLowerCase().trim();
    return s.length > 1 && new RegExp("(^|[^a-z0-9])" + s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "([^a-z0-9]|$)", "i").test(jd);
  });
}
function scoreExperienceBullets(profile, job) {
  const jd = getJdEvidenceText(job).toLowerCase();
  return profile.experience.map(role => ({
    ...role,
    bullets: role.bullets.map((text, index) => {
      const words = text.toLowerCase().match(/[a-z0-9+#]+/g) || [];
      const unique = [...new Set(words.filter(w => w.length > 2))];
      const matched = unique.filter(w => jd.includes(w));
      const quantified = /\d+\s*%|\b\d{2,}\b|\b(?:cr|crore|lakh|million|billion)\b/i.test(text);
      return { text, index, score: matched.length + (quantified ? 2 : 0), matched, quantified };
    }).sort((a, b) => b.score - a.score)
      .map(x => x.text) // retain every source bullet; only order relevant evidence first
  }));
}
function clientTailorResumeV2(job) {
  const profile = parseResumeV2(resumeText);
  profile.experience = profile.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.title));
  cleanProfile(profile);
  if (profile.errors.length) {
    throw new Error(profile.errors.join(" "));
  }
  const title = cleanTitle(job);
  const company = job.company || "the employer";
  const jd = getJdEvidenceText(job);
  const matchedSkills = getMatchedResumeSkills(profile, job);
  const evidenceRoles = scoreExperienceBullets(profile, job);

  // Preserve the candidate's own summary and factual claims. Do not add unsupported metrics.
  const summary = profile.summary || "Experienced professional with a background documented in the employment history below.";
  const competencies = [...new Set([...matchedSkills, ...profile.skills])].slice(0, 16);
  const lines = [];
  lines.push("### NAME & HEADER", profile.name, profile.contact);
  lines.push("### PROFESSIONAL SUMMARY", summary);
  if (competencies.length) lines.push("### CORE COMPETENCIES", competencies.join(" | "));
  lines.push("### PROFESSIONAL EXPERIENCE");
  for (const role of evidenceRoles) {
    const roleHeader = [role.title, role.company].filter(Boolean).join(" — ") +
      (role.location ? " | " + role.location : "") +
      (role.dates ? " | " + role.dates : "");
    lines.push("**" + roleHeader + "**");
    role.bullets.forEach(b => lines.push("- " + b));
  }
  if (profile.projects.length) lines.push("### SELECTED PROJECTS & TRANSFORMATION", ...profile.projects.map(x => "- " + x));
  if (profile.education.length) lines.push("### EDUCATION", ...profile.education);
  if (profile.certifications.length) lines.push("### CERTIFICATIONS", ...profile.certifications);

  // Guardrail: no blank name, no empty experience, no placeholder text.
  const output = lines.filter(x => x !== undefined && x !== null && String(x).trim()).join("\n");
  if (/Your Name|experience could not be parsed|add your core skills/i.test(output)) {
    throw new Error("Resume contains a placeholder or parser warning. Review source resume before download.");
  }
  return output;
}

// ---------- 5. Evidence-based cover letter ----------
function clientCoverLetterV2(job) {
  const profile = parseResumeV2(resumeText);
  profile.experience = profile.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.title));
  cleanProfile(profile);
  if (profile.errors.length) throw new Error(profile.errors.join(" "));
  const title = cleanTitle(job);
  const company = job.company || "your organization";
  const jdText = getJdEvidenceText(job);
  const roles = scoreExperienceBullets(profile, job);
  const evidence = roles.flatMap(r => r.bullets.map(b => ({
    role: r.title, company: r.company, bullet: b,
    score: (b.toLowerCase().match(/[a-z0-9+#]+/g) || []).filter(w => w.length > 3 && jdText.toLowerCase().includes(w)).length
  }))).sort((a, b) => b.score - a.score).slice(0, 3);
  const skills = getMatchedResumeSkills(profile, job).slice(0, 5);

  const p1 = `Dear Hiring Team,\n\nI am applying for the ${title} opportunity at ${company}. My background, as set out in my resume, combines senior operational leadership with experience in ${skills.length ? skills.join(", ") : "business operations, service delivery and team leadership"}.`;
  const careerPath = profile.experience.slice(0, 5)
    .map(r => [r.title, r.company].filter(Boolean).join(" at "))
    .filter(Boolean).join("; ");
  const p2 = `My career has included leadership responsibilities across ${careerPath || "the organizations listed in my resume"}. This breadth has given me experience in leading teams, improving operational discipline and working across business and customer-facing functions.`;
  const p3 = evidence.length
    ? `Examples relevant to this opportunity include:\n${evidence.map(e => `• ${e.bullet} (${e.role}${e.company ? `, ${e.company}` : ""})`).join("\n")}`
    : `The attached resume provides the detail of my responsibilities and achievements. I would welcome the opportunity to discuss the evidence most relevant to your requirements.`;
  const p4 = `The role's stated priorities include ${skills.length ? skills.join(", ") : title}. I would welcome a conversation about how my documented experience aligns with those priorities and where I could contribute to ${company}.`;
  return `${p1}\n\n${p2}\n\n${p3}\n\n${p4}\n\nSincerely,\n${profile.name}`;
}

// ---------- 6. Structured preview renderer ----------
function resumeToHtmlV2(text) {
  const lines = String(text || "").split(/\n/);
  let html = "";
  let section = "";
  let listOpen = false;
  let nameRendered = false;
  const closeList = () => { if (listOpen) { html += "</ul>"; listOpen = false; } };
  for (const raw of lines) {
    const line = raw.trim();
    if (!line) { closeList(); continue; }
    if (line.startsWith("### ")) {
      closeList();
      section = line.slice(4).trim();
      if (/NAME\s*&\s*HEADER/i.test(section)) continue;
      html += `<h3 class="resume-section-heading">${esc(section)}</h3>`;
      continue;
    }
    if (line.startsWith("**") && line.endsWith("**")) {
      closeList();
      const role = line.slice(2, -2);
      html += `<p class="resume-role-heading">${esc(role)}</p>`;
      continue;
    }
    if (line.startsWith("- ") || line.startsWith("• ")) {
      if (!listOpen) { html += "<ul class=\"resume-bullets\">"; listOpen = true; }
      html += `<li>${esc(line.replace(/^[-•]\s*/, ""))}</li>`;
      continue;
    }
    closeList();
    if (section === "NAME & HEADER" && !nameRendered) {
      html += `<div class="resume-name">${esc(line)}</div>`;
      nameRendered = true;
    }
    else if (section === "NAME & HEADER") html += `<div class="resume-contact">${esc(line)}</div>`;
    else if (!html && !section) html += `<div class="resume-name">${esc(line)}</div>`;
    else html += `<p class="resume-paragraph">${esc(line)}</p>`;
  }
  closeList();
  return html;
}

// ---------- 7. Word-compatible .doc download ----------
function downloadResumeDocV2(url) {
  const job = jobByUrl(url) || {};
  let text;
  try { text = clientTailorResume(job); }
  catch (e) { alert("Resume not generated: " + e.message); return; }
  const content = resumeToHtmlV2(text);
  const css = `
    @page { size: A4; margin: 0.65in 0.7in; }
    body { font-family: Calibri, Arial, sans-serif; color:#202936; font-size:10.5pt; line-height:1.22; }
    .resume-name { font-size:21pt; font-weight:700; color:#17365d; text-align:center; margin:0 0 4pt; }
    .resume-contact { font-size:9pt; color:#475569; text-align:center; margin:0 0 12pt; }
    .resume-section-heading { font-size:11pt; color:#17365d; border-bottom:1px solid #9aa9ba; padding:0 0 3pt; margin:13pt 0 5pt; page-break-after:avoid; }
    .resume-role-heading { font-size:10.5pt; font-weight:700; margin:8pt 0 2pt; page-break-after:avoid; }
    .resume-bullets { margin:2pt 0 6pt 17pt; padding:0; }
    .resume-bullets li { margin:0 0 3pt; }
    .resume-paragraph { margin:2pt 0 5pt; }
  `;
  const html = `<html><head><meta charset="utf-8"><style>${css}</style></head><body>${content}</body></html>`;
  const blob = new Blob(["\ufeff", html], { type: "application/msword" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `Tailored_Resume_${(job.company || "Resume").replace(/[^a-z0-9]+/gi, "_")}.doc`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

// ---------- 8. Cover-letter Word-compatible .doc download ----------
function downloadCoverLetterDocV2(url) {
  const job = jobByUrl(url) || {};
  let letter;
  try { letter = clientCoverLetter(job); }
  catch (e) { alert("Cover letter not generated: " + e.message); return; }
  const body = letter.split(/\n\n+/).map(p => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`).join("");
  const html = `<html><head><meta charset="utf-8"><style>@page{size:A4;margin:0.85in}body{font:11pt/1.5 Calibri,Arial,sans-serif;color:#202936}p{margin:0 0 13pt}</style></head><body>${body}</body></html>`;
  const blob = new Blob(["\ufeff", html], { type: "application/msword" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
  a.download = `Cover_Letter_${(job.company || "Company").replace(/[^a-z0-9]+/gi, "_")}.doc`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
}

/*
 * PDF DOWNLOAD NOTE
 * The existing jsPDF function is text-only and strips most visual hierarchy.
 * For a consistent PDF, use the same resumeToHtmlV2() markup inside an off-screen
 * A4-width element and render it with jsPDF.html() (requires html2canvas) OR use
 * the browser's print dialog with @page A4 CSS and Save as PDF. Do not use the
 * old plain-line loop if identical DOC/PDF formatting is required.
 *
 * Minimal browser-print helper:
 */
function downloadResumePdfV2(url) {
  const job = jobByUrl(url) || {};
  let text;
  try { text = clientTailorResume(job); }
  catch (e) { alert("Resume not generated: " + e.message); return; }
  if (!window.jspdf || !window.jspdf.jsPDF) {
    alert("PDF engine is unavailable. Use Download DOC or enable jsPDF."); return;
  }
  const { jsPDF } = window.jspdf;
  const doc = new jsPDF({ unit: "pt", format: "a4", orientation: "portrait" });
  const margin = 42, pageW = doc.internal.pageSize.getWidth(), pageH = doc.internal.pageSize.getHeight();
  const maxW = pageW - margin * 2;
  let y = margin;
  const lh = 13.5;
  const ensure = (h) => { if (y + h > pageH - margin) { doc.addPage(); y = margin; } };
  const write = (t, size, style, color, indent) => {
    doc.setFont("helvetica", style || "normal");
    doc.setFontSize(size || 10.5);
    const c = color || [32, 41, 54];
    doc.setTextColor(c[0], c[1], c[2]);
    const lines = doc.splitTextToSize(String(t), maxW - (indent || 0));
    for (const ln of lines) { ensure(lh); doc.text(ln, margin + (indent || 0), y); y += lh; }
  };
  let inHeader = false, headerLines = 0;
  for (const raw of String(text).split("\n")) {
    const line = raw.trim();
    if (!line) { y += 5; continue; }
    if (line.startsWith("### ")) {
      const h = line.slice(4).trim();
      inHeader = /NAME\s*&\s*HEADER/i.test(h);
      headerLines = 0;
      y += 10; ensure(30);
      doc.setFont("helvetica", "bold"); doc.setFontSize(12); doc.setTextColor(23, 54, 93);
      doc.text(h, margin, y); y += 4;
      doc.setDrawColor(154, 169, 186); doc.setLineWidth(0.8); doc.line(margin, y, pageW - margin, y);
      y += 12;
      continue;
    }
    if (line.startsWith("**") && line.endsWith("**")) {
      y += 4; write(line.slice(2, -2), 11, "bold", [32, 41, 54], 0); continue;
    }
    if (line.startsWith("- ") || line.startsWith("• ")) {
      write("•  " + line.replace(/^[-•]\s*/, ""), 10.5, "normal", [32, 41, 54], 14); continue;
    }
    if (inHeader) {
      headerLines++;
      if (headerLines === 1) { y += 4; write(line, 18, "bold", [23, 54, 93], 0); }       // candidate name (big)
      else { write(line, 9.5, "normal", [71, 85, 105], 0); }                              // contact line
      continue;
    }
    write(line, 10.5, "normal", [32, 41, 54], 0);
  }
  const safeCo = (job.company || "Resume").replace(/[^a-z0-9]+/gi, "_");
  doc.save(`Tailored_Resume_${safeCo}.pdf`);
}

function printResumePdfV2(url) {
  const job = jobByUrl(url) || {};
  let text;
  try { text = clientTailorResume(job); }
  catch (e) { alert("Resume not generated: " + e.message); return; }
  const css = `@page{size:A4;margin:16mm 17mm}body{font:10.5pt/1.25 Calibri,Arial,sans-serif;color:#202936}.resume-name{font-size:21pt;font-weight:700;color:#17365d;text-align:center}.resume-contact{text-align:center;color:#475569;font-size:9pt}.resume-section-heading{font-size:11pt;color:#17365d;border-bottom:1px solid #9aa9ba;margin:13pt 0 5pt;padding-bottom:3pt}.resume-role-heading{font-weight:700;margin:8pt 0 2pt}.resume-bullets{margin:2pt 0 6pt 17pt;padding:0}.resume-bullets li{margin-bottom:3pt}`;
  const w = window.open("", "_blank");
  if (!w) { alert("Please allow pop-ups to print the PDF."); return; }
  w.document.write(`<html><head><title>Tailored Resume</title><style>${css}</style></head><body>${resumeToHtmlV2(text)}<script>window.onload=()=>window.print()<\/script></body></html>`);
  w.document.close();
}


// ---------- 9. Compatibility aliases: keep existing AutoHire button wiring ----------
// Place this patch AFTER the original function declarations in the generated HTML.
// A resume uploaded by the user must use its own parsed content even when its
// candidate name is Srikant. Only the untouched built-in profile uses prebuilt data.
function activeIsOwn() { return !resumeText || !String(resumeText).trim(); }
function parseResume(rt) { return parseResumeV2(rt); }
function extractJobTerms(j) {
  const source = getJdEvidenceText(j);
  const allTerms = Object.values(SKILLS || {}).flat();
  return [...new Set(allTerms.filter(term => hasKw(source, term)))];
}
function clientTailorResume(j) { return clientTailorResumeV2(j); }
function clientCoverLetter(j) { return clientCoverLetterV2(j); }
function resumeToHtml(text) { return resumeToHtmlV2(text); }
function downloadResumeDoc(url) { return downloadResumeDocV2(url); }
function downloadResumePdf(url) { return downloadResumePdfV2(url); }
function downloadCoverDoc(url) { return downloadCoverLetterDocV2(url); }

// === END RESUME ENGINE V2 PATCH (v14) ===

// === RESUME SECTIONS PATCH (v15) ===
/*
AutoHire v13 — Resume Sections & Content Preservation Patch
Replace the existing parseResume(rt) and clientTailorResume(j) functions
in scripts/08_build_v2.py's embedded JavaScript with the versions below.

Dependencies retained from AutoHire:
  hasKw(), extractJobTerms(), cleanTitle(), resumeText, esc()
This patch does not generate facts. It preserves source content and classifies it.
*/


function detectResumeName(text) {
  if (!text) return "";
  const lines = text.replace(/\r\n?/g, "\n").split("\n").map(x => x.trim()).filter(Boolean);
  const skip = /^(resume|curriculum vitae|cv|objective|summary|professional summary|profile|work experience|professional experience|education|skills)$/i;
  for (const line of lines.slice(0, 14)) {
    if (skip.test(line) || line.length > 55 || /@|https?:\/\/|\d{4,}/.test(line)) continue;
    if (/\b(address|mobile|phone|email|linkedin|contact)\b/i.test(line)) continue;
    if (/^[A-Z][A-Za-z.'’-]+(?:\s+[A-Z][A-Za-z.'’-]+){1,4}$/.test(line)) return line;
  }
  return "";
}

function parseResume(rt) {
  const out = {
    name: "", contact: "", summary: "", skills: [], tools: [],
    experience: [], education: [], certifications: [], projects: [],
    achievements: [], languages: [], additional: [], raw: rt || "",
    warnings: []
  };
  if (!rt) return out;

  const normalize = s => (s || "")
    .replace(/\u00a0/g, " ")
    .replace(/[ \t]+/g, " ")
    .replace(/^\s*[•▪◦●‣\uf0b7]\s*/, "- ")
    .trim();

  const lines = rt.replace(/\r\n?/g, "\n").split("\n")
    .map(normalize).filter(Boolean);

  const H = {
    summary: /^(professional\s+)?(executive\s+)?(summary|profile|objective|career\s+(objective|profile))\s*[:\-]?$/i,
    skills: /^(skills|core\s+(competencies|skills)|technical\s+skills|key\s+skills|areas\s+of\s+(expertise|strength)|competencies)$/i,
    experience: /^(work\s+experience|professional\s+experience|experience|employment(\s+history)?|work\s+history|career\s+history)$/i,
    educationCombined: /^education\s*(and|&)\s*certifications?$/i,
    education: /^(education|academic\s+(background|qualifications)|qualifications|educational\s+background)$/i,
    certifications: /^(certifications?|certifications?\s*(and|&)\s*professional\s+development|licenses?\s*(and|&)\s*certifications?|professional\s+development|training\s*(and|&)\s*certifications?)$/i,
    projects: /^(projects?|key\s+projects?|selected\s+projects?|projects?\s*(and|&)\s*(initiatives|achievements)|selected\s+.*initiatives|.*transformation\s+initiatives)$/i,
    achievements: /^(initiatives(\s+taken)?(\s*(and|&)\s*achievements?)?|achievements?|awards?\s*(and|&)\s*recognition|key\s+achievements?)$/i,
    languages: /^(languages?|languages?\s+known)$/i,
    tools: /^(systems?\s+(worked|used)|tools?\s+(worked|used)|technology\s+stack|technology\s*(and|&)\s*analytical\s*capabilities|technical\s+tools|software\s+and\s+tools)$/i,
    personal: /^(personal\s+details?|personal\s+information|hobbies|interests)$/i
  };

  function headingOf(t) {
    for (const k of Object.keys(H)) if (H[k].test(t)) return k;
    return null;
  }

  function cleanBullet(t) {
    return normalize(t).replace(/^[-*]\s*/, "")
      .replace(/^\d+[\.)]\s*/, "").trim();
  }

  function pushUnique(arr, value) {
    const v = (value || "").trim();
    if (!v) return;
    if (!arr.some(x => x.toLowerCase() === v.toLowerCase())) arr.push(v);
  }

  function appendWrapped(arr, value) {
    const v = (value || "").trim();
    if (!v) return;
    const last = arr[arr.length - 1];
    const isDateOnly = /^(?:\(?\s*(?:19|20)\d{2}\s*[-–]\s*(?:19|20)\d{2}\s*\)?|\(?\s*(?:19|20)\d{2}\s*\)?)$/.test(v);
    if (last && (isDateOnly || /(?:\b(?:a|an|the|with|for|of|to|and|less|from|across|in|by|on|through|via))$/i.test(last) ||
        /^[a-z0-9]/.test(v) && !/^[A-Z][A-Za-z .&/-]{2,40}$/.test(v))) {
      arr[arr.length - 1] = last + " " + v;
    } else {
      pushUnique(arr, v);
    }
  }

  // Split combined "Education and Certifications" content using credential evidence.
  function credentialType(line) {
    const s = line.toLowerCase();
    const cert = /\b(six sigma|lean six sigma|yellow belt|green belt|black belt|pmp|prince2|scrum|certified|certification|license|licence|workshop|mastermind|training|development programme|development program)\b/i;
    const degree = /\b(mba|pgdm|pgdbm|b\.?\s?sc|bachelor|master|b\.?\s?com|b\.?\s?a|m\.?\s?sc|m\.?\s?com|ph\.?d|diploma|graduation|post.?graduate|university|college|institute)\b/i;
    if (cert.test(s)) return "certification";
    if (degree.test(s)) return "education";
    return "education"; // preserve ambiguous credentials under Education, never invent a certification
  }

  // Find candidate name/contact from the document header.
  const firstHeadingIdx = lines.findIndex(x => headingOf(x));
  const header = lines.slice(0, Math.min(12, lines.length));
  const contactLines = [];
  for (const line of header) {
    if (/@|\+?\d[\d\s().-]{7,}/.test(line) ||
        /\b(address|mobile|phone|email|tel|linkedin|contact)\b/i.test(line)) {
      contactLines.push(line);
      continue;
    }
    if (!out.name && line.split(/\s+/).length <= 5 &&
        !/^(resume|curriculum vitae|cv|objective|professional summary|summary|profile)$/i.test(line) &&
        !/^(skills|education|work experience|professional experience)$/i.test(line) &&
        /^[A-Z][A-Za-z.'’-]+(?:\s+[A-Z][A-Za-z.'’-]+){1,4}$/.test(line)) {
      out.name = line.replace(/[|•]+$/g, "").trim();
    }
  }
  out.contact = contactLines.join(" | ");

  let section = null;
  let entry = null;
  let pendingCompany = "";
  let pendingDate = "";

  const flushEntry = () => {
    if (entry && (entry.company || entry.position || entry.bullets.length)) {
      entry.bullets = entry.bullets.filter(Boolean);
      out.experience.push(entry);
    }
    entry = null;
  };

  const dateLine = s => {
    const v = (s || "").trim();
    if (v.length > 85) return false;
    return /\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[’']?\s*\d{2,4}\b/i.test(v) ||
      /\b(?:19|20)\d{2}\s*[-–]\s*(?:(?:19|20)\d{2}|present|current)\b/i.test(v) ||
      /\b(?:till|to)\s+date\b/i.test(v) ||
      /^\s*(?:present|current)\s*$/i.test(v);
  };

  const isCompanyLabel = s => /^company\s*[:\-]/i.test(s);
  const isPositionLabel = s => /^(position|designation|role|title)\s*[:\-]/i.test(s);

  const isLikelyCompanyLine = s =>
    s.length > 3 && s.length < 120 &&
    !dateLine(s) && !/^[-*]/.test(s) &&
    !/^(projects?|responsibilities|scope|location)\s*[:\-]/i.test(s);

  for (let lineIndex = 0; lineIndex < lines.length; lineIndex++) {
    const t = normalize(lines[lineIndex]);
    const h = headingOf(t);
    if (h) {
      flushEntry();
      section = h;
      continue;
    }

    // Explicit company labels always begin an employment entry, even when a source
    // resume places achievements before a later role or uses a non-standard order.
    if (isCompanyLabel(t)) {
      flushEntry();
      section = "experience";
      entry = { company: t.replace(/^company\s*[:\-]\s*/i, "").trim(), position: "", dates: "", bullets: [] };
      continue;
    }

    // Section content
    if (section === "summary") {
      out.summary += (out.summary ? " " : "") + cleanBullet(t);
      continue;
    }

    if (section === "skills") {
      const v = cleanBullet(t);
      const systemMatch = v.match(/^(systems?|tools?)\s+(worked|used)\s*[:\-]\s*(.*)$/i);
      if (systemMatch) {
        systemMatch[3].split(/\s*[|;,]\s*/).filter(Boolean)
          .forEach(x => pushUnique(out.tools, x));
      } else {
        // Skills are commonly separated by pipes, commas or semicolons.
        v.split(/\s*[|;,]\s*/).filter(Boolean).forEach(x => pushUnique(out.skills, x));
      }
      continue;
    }

    if (section === "tools") {
      const v = t.replace(/^(systems?|tools?)\s+(worked|used)\s*[:\-]\s*/i, "");
      v.split(/\s*[|;,]\s*/).filter(Boolean).forEach(x => pushUnique(out.tools, x));
      continue;
    }

    if (section === "education" || section === "educationCombined" ||
        section === "certifications") {
      const v = cleanBullet(t);
      if (section === "certifications") {
        appendWrapped(out.certifications, v);
      } else if (section === "educationCombined") {
        if (credentialType(v) === "certification") appendWrapped(out.certifications, v);
        else appendWrapped(out.education, v);
      } else {
        appendWrapped(out.education, v);
      }
      continue;
    }

    if (section === "projects") {
      const project = cleanBullet(t);
      if (project) appendWrapped(out.projects, project);
      continue;
    }

    if (section === "achievements") {
      const achievement = cleanBullet(t);
      if (achievement) appendWrapped(out.achievements, achievement);
      continue;
    }

    if (section === "languages") {
      cleanBullet(t).split(/\s*[,;|]\s*/).filter(Boolean)
        .forEach(x => pushUnique(out.languages, x));
      continue;
    }

    if (section === "personal") {
      // Deliberately do not include DOB, gender, marital status or family details.
      if (/^(date of birth|dob|father'?s name|mother'?s name|gender|marital status|nationality)\s*:/i.test(t)) continue;
      if (/^(hobbies|interests)\s*$/i.test(t)) continue;
      pushUnique(out.additional, cleanBullet(t));
      continue;
    }

    if (section === "experience") {
      if (isPositionLabel(t)) {
        if (!entry) entry = { company: pendingCompany, position: "", dates: "", bullets: [] };
        let value = t.replace(/^(position|designation|role|title)\s*[:\-]\s*/i, "");
        const dm = value.match(/[([]([^()[\]]{3,45})[)\]]/);
        if (dm) {
          entry.dates = dm[1].trim();
          value = value.replace(dm[0], "").trim();
        }
        entry.position = value;
        continue;
      }

      const bullet = /^[-*]\s*/.test(t);
      const value = cleanBullet(t);

      if (!entry) entry = { company: pendingCompany, position: "", dates: "", bullets: [] };

      // Generic layouts: company line, date line, designation line, then bullets.
      const nextLine = normalize(lines[lineIndex + 1] || "");
      const nextLooksLikeDate = nextLine && dateLine(nextLine);

      // Generic layouts: company name is often followed by a separate date line.
      // A new company is detected when a completed role is followed by another
      // company-like line and then a date line.
      if (entry.company && entry.position && nextLooksLikeDate &&
          isLikelyCompanyLine(value) && !dateLine(value) &&
          !/^[-*]/.test(t) && !/\b(led|managed|responsible|handling|driving|maintaining|monitoring|conducted|developed|worked|supported)\b/i.test(value)) {
        flushEntry();
        entry = { company: value, position: "", dates: "", bullets: [] };
        pendingCompany = value;
        continue;
      }

      if (!entry.company && !entry.position && isLikelyCompanyLine(value) && !dateLine(value)) {
        pendingCompany = value;
        entry.company = value;
        continue;
      }

      if (!entry.dates && dateLine(value) && value.length < 120) {
        // Combined role/date lines such as "Director – Operations | June 2024 – Present".
        const dateMatch = value.match(/((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[’']?\s*\d{2,4}.*?(?:Present|Current|Till\s+date|To\s+date|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[’']?\s*\d{2,4})|\b(?:19|20)\d{2}\s*[-–]\s*(?:Present|Current|(?:19|20)\d{2})\b)/i);
        if (dateMatch) {
          const left = value.slice(0, dateMatch.index).replace(/[|–—-]+\s*$/, "").trim();
          if (left && !entry.position) entry.position = left;
          entry.dates = dateMatch[1].trim();
        } else {
          entry.dates = value;
        }
        pendingDate = entry.dates;
        continue;
      }

      if (!entry.position && !bullet && value.length < 130 &&
          !/^(scope|location|client)\s*[:\-]/i.test(value)) {
        entry.position = value;
        if (!entry.dates && pendingDate) entry.dates = pendingDate;
        continue;
      }

      if (/^projects?\s*[:\-]/i.test(value)) {
        let project = value.replace(/^projects?\s*[:\-]\s*/i, "");
        // Join PDF-wrapped continuation lines while the project phrase is unfinished.
        while (lineIndex + 1 < lines.length &&
          /\b(?:less|of|for|with|and|to|from|across|in|by|through|via|the|a|an)$/i.test(project)) {
          const continuation = normalize(lines[lineIndex + 1]);
          if (!continuation || headingOf(continuation) || isCompanyLabel(continuation) ||
              isPositionLabel(continuation) || /^[-*]/.test(continuation) || dateLine(continuation)) break;
          project += " " + cleanBullet(continuation);
          lineIndex++;
        }
        pushUnique(out.projects, project);
        entry.bullets.push("Project: " + project);
        continue;
      }

      if (value) {
        if (bullet) pushUnique(entry.bullets, value);
        else appendWrapped(entry.bullets, value);
      }
      continue;
    }

    // Before a recognized section or after an unknown heading, preserve no personal data
    // automatically. Avoid silently assigning unrelated lines to a resume section.
  }

  flushEntry();

  // If the source has no explicit projects heading, project labels inside experience
  // have already been captured above. Keep achievements distinct from projects.
  if (!out.name && typeof detectResumeName === "function") {
    out.name = detectResumeName(rt) || "";
  }
  if (!out.name) out.warnings.push("Candidate name could not be confidently identified.");
  if (!out.experience.length) out.warnings.push("No employment entries were confidently parsed.");
  if (!out.education.length && !out.certifications.length) {
    out.warnings.push("No education or certification entries were identified.");
  }
  return out;
}

// section post-processor: re-split education/certifications, recover inline tools + languages
function enhanceSections(P, rt){
  // clean the contact: keep only email/phone/linkedin, drop title-tag noise glued by PDF extraction
  if(P.contact){
    const parts=[];
    const em=P.contact.match(/[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}/); if(em)parts.push(em[0]);
    const ph=P.contact.match(/\+?\d[\d\s().-]{7,}\d/); if(ph)parts.push(ph[0].trim());
    const li=P.contact.match(/(https?:\/\/)?(www\.)?linkedin\.com\/[^\s|]+/i); if(li)parts.push(li[0]);
    if(parts.length)P.contact=parts.join(" | ");
  }
  const certRe=/\b(six sigma|lean six sigma|yellow belt|green belt|black belt|pmp|prince2|scrum|certified|certification|license|licence|workshop|mastermind|training|development programme|development program)\b/i;
  const degreeRe=/\b(mba|pgdm|pgdbm|b\.?\s?sc|bachelor|master|b\.?\s?com|b\.?\s?a|m\.?\s?sc|m\.?\s?com|ph\.?\s?d|diploma|graduation|post.?graduate|university|college|institute)\b/i;
  const moved=[];
  P.education=(P.education||[]).filter(line=>{ if(certRe.test(line)&&!degreeRe.test(line)){moved.push(line);return false;} return true; });
  if(moved.length) P.certifications=[...moved, ...(P.certifications||[])];
  if(!(P.tools&&P.tools.length)){
    const tm=(rt||"").match(/(?:systems?\s*(?:and|&)?\s*tools?|systems?|tools?)\s+(?:worked\s+on|worked|used)\s*[:\-]\s*([^\n]+)/i);
    if(tm) tm[1].split(/\s*[|;,]\s*/).filter(Boolean).forEach(x=>{ if(!(P.tools=P.tools||[]).includes(x)) P.tools.push(x); });
  }
  if(!(P.languages&&P.languages.length)){
    const lm=(rt||"").match(/languages?\s*(?:known)?\s*[:\-]\s*([^\n]+)/i);
    if(lm) lm[1].split(/\s*[,;|]\s*/).filter(Boolean).filter(x=>x.length<25).forEach(x=>{ if(!(P.languages=P.languages||[]).includes(x)) P.languages.push(x); });
  }
  return P;
}

function clientTailorResume(j) {
  const rt = resumeText || "";
  const P = parseResume(rt);
  P.experience = P.experience.filter(e => !isExcludedCompany(e.company) && !isExcludedCompany(e.position));
  cleanProfile(P);
  enhanceSections(P, rt);
  const critical = P.warnings.filter(w => /name could not|No employment entries/i.test(w));
  if (critical.length) throw new Error(critical.join("; "));
  const title = cleanTitle(j);
  const company = j.company || "the company";
  const terms = extractJobTerms(j);
  const sourceText = [
    P.summary, P.skills.join(" "), P.tools.join(" "),
    P.experience.map(e => [e.position, e.company, e.bullets.join(" ")].join(" ")).join(" "),
    P.projects.join(" "), P.achievements.join(" ")
  ].join(" ");
  const hits = terms.filter(t => hasKw(sourceText, t));

  const summary = P.summary
    ? P.summary
    : "Experienced professional with a background reflected in the employment history below.";
  const competencies = [...new Set([
    ...hits,
    ...P.skills.filter(s => terms.some(t => hasKw(s, t))),
    ...P.skills
  ])].slice(0, 18);

  let output = `### NAME & HEADER\n${P.name || "Candidate Name"}`;
  if (P.contact) output += `\n${P.contact}`;

  output += `\n### PROFESSIONAL SUMMARY\n${summary}`;
  output += `\nTarget role: ${title} | ${company}.`;
  if (competencies.length) {
    output += `\n### CORE COMPETENCIES\n${competencies.join(" | ")}`;
  }

  if (P.experience.length) {
    output += "\n### PROFESSIONAL EXPERIENCE";
    for (const e of P.experience) {
      const heading = [e.position, e.company].filter(Boolean).join(" — ");
      output += `\n**${heading || "Professional Experience"}**${e.dates ? " | " + e.dates : ""}`;
      for (const bullet of e.bullets) {
        if (!/^Project:\s*/i.test(bullet)) output += `\n- ${bullet}`;
      }
    }
  } else {
    output += "\n### PROFESSIONAL EXPERIENCE\n" +
      "Employment history could not be reliably structured. Please review the source resume before downloading.";
  }

  if (P.projects.length) {
    output += "\n### SELECTED PROJECTS\n" + P.projects.map(x => "- " + x).join("\n");
  }
  if (P.achievements.length) {
    output += "\n### SELECTED ACHIEVEMENTS\n" + P.achievements.map(x => "- " + x).join("\n");
  }
  if (P.education.length) {
    output += "\n### EDUCATION\n" + P.education.map(x => "- " + x).join("\n");
  }
  if (P.certifications.length) {
    output += "\n### CERTIFICATIONS & PROFESSIONAL DEVELOPMENT\n" +
      P.certifications.map(x => "- " + x).join("\n");
  }
  if (P.tools.length) {
    output += "\n### SYSTEMS & TECHNOLOGY\n" + P.tools.join(" | ");
  }
  if (P.languages.length) {
    output += "\n### LANGUAGES\n" + P.languages.join(", ");
  }

  if (P.warnings.length) {
    output += "\n### REVIEW REQUIRED\n" + P.warnings.map(x => "- " + x).join("\n");
  }
  return output;
}

// === END RESUME SECTIONS PATCH (v15) ===

// === SCORING SAFETY PATCH (v16) ===
// Candidate-specific fitment: do NOT show a keyword-ratio percentage as a fit score.
// A score appears only when a validated candidate-specific evaluation is attached.
const CANDIDATE_FIT_NOTICE = 'Resume uploaded. Your resume has been parsed, but candidate-specific fitment has not yet been evaluated. The reference-profile AI score is not your score.';

// Stable hash of the resume text (invalidates the evaluation when the resume changes)
function resumeHash(text){
  const s = String(text || "");
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
  return (h >>> 0).toString(36);
}

// Set on every resume upload: candidate id (from name) + resume-version hash
function setCandidateContext(){
  try {
    const name = (detectResumeName(resumeText) || "candidate").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || "candidate";
    localStorage.setItem("autohire_active_candidate_id", name);
    localStorage.setItem("autohire_active_resume_hash", resumeHash(resumeText));
  } catch(e){ console.warn("could not set candidate context", e); }
}

// Candidate-specific evaluation lookup, keyed by candidate + resume-version + job.
// If the resume changes the hash changes -> no stale evaluation is returned.
function getCandidateJobEvaluation(j){
  try {
    const candidateId = localStorage.getItem("autohire_active_candidate_id");
    const resumeHashV = localStorage.getItem("autohire_active_resume_hash");
    if (!candidateId || !j || !j.url) return null;
    const all = JSON.parse(localStorage.getItem("autohire_candidate_job_evaluations_v1") || "{}");
    return all[candidateId + "::" + (resumeHashV || "") + "::" + j.url] || null;
  } catch (e) { console.warn("Could not read candidate-specific evaluation", e); return null; }
}

// Mandatory-requirement gates for jobs that declare them (the Entrata Head of Service
// Operations India role). A failed mandatory gate cannot be hidden by a high score.
// These are EVIDENCE checks against the uploaded resume — not a fit score.
const MANDATORY_GATES = {
  "https://in.linkedin.com/jobs/view/head-of-service-operations-india-at-entrata-india-4490307609": [
    { c: "15+ years progressive operations / shared services / BPO",
      p: [/\b(?:15|16|17|18|19|20|21|22|23|24|25)\s*\+?\s*years\b/i], alt: /\b(?:shared\s+services|bpo|contact\s+center)\b[^\n]{0,80}\byears\b/i },
    { c: "24x7 operations across voice, data and document processing",
      p: [/24\s*[x\u00d7]\s*7|24\/7|round[\s-]*the[\s-]*clock|24\s*hours/i, /\bvoice\b/i, /\b(?:data\s+entry|document\s+processing|invoice|data\s+export)\b/i], min: 2 },
    { c: "Production AI / RPA / automation with measurable efficiency gains",
      p: [/\b(?:rpa|automation|conversational\s+ai|genai|gen\s+ai|artificial\s+intelligence)\b/i], alt: /\b(?:uipath|kore\.ai|agentforce|document\s+ai)\b/i },
    { c: "SaaS / modern operational technology stack",
      p: [/\bsaas\b|software[\s-]*as[\s-]*a[\s-]*service|\bcloud\b/i] },
    { c: "Shared-services transition to lower-cost locations",
      p: [/shared[\s-]*services.*(?:transition|migration|expansion)|offshore|lower[\s-]*cost|nearshore/i] },
    { c: "Pune operating environment / willingness to relocate",
      p: [/\bpune\b/i] },
    { c: "AI platforms — UiPath / Kore.ai / Agentforce / Document AI",
      p: [/\b(?:uipath|kore\.ai|agentforce|document\s+ai)\b/i] },
    { c: "Lean / Six Sigma",
      p: [/\b(?:lean\s+six\s+sigma|six\s+sigma|green\s+belt|black\s+belt|yellow\s+belt)\b/i] }
  ]
};

// Check the resume against a job's mandatory gates. Returns { gates, met, total } or null.
// No score is produced — only evidence status (met / partial / not_evidenced).
function checkMandatoryGates(j){
  if (!j || !j.url || !MANDATORY_GATES[j.url] || !resumeText) return null;
  const blob = (resumeText + " " + resumeExtras).toLowerCase();
  const gates = MANDATORY_GATES[j.url].map(g => {
    let hits = 0, evidence = "";
    for (const re of g.p) { const m = blob.match(re); if (m) { hits++; if (!evidence) evidence = m[0]; } }
    if (!hits && g.alt) { const m = blob.match(g.alt); if (m) { hits = 1; evidence = m[0]; } }
    const need = g.min || 1;
    const status = hits >= need ? "met" : (hits > 0 ? "partial" : "not_evidenced");
    return { criterion: g.c, status, evidence };
  });
  const met = gates.filter(g => g.status === "met").length;
  return { gates, met, total: gates.length };
}

// Replaces the keyword-ratio yourFit. Returns null (badge hidden) unless a validated
// candidate-specific evaluation is attached.
function yourFit(j){
  const ev = getCandidateJobEvaluation(j);
  if (!ev || ev.status !== "complete" || ev.validated !== true) return null;
  if (!Number.isFinite(ev.matchScore)) return null;
  return Math.max(0, Math.min(100, Math.round(ev.matchScore)));
}

function userFitExplain(j){
  const ev = getCandidateJobEvaluation(j);
  const gates = checkMandatoryGates(j);
  if (!ev || ev.status !== "complete" || ev.validated !== true) {
    let msg = "This uploaded resume has not been independently evaluated against the complete job description. The displayed AI score belongs to the built-in reference profile and must not be treated as your score.";
    if (gates) {
      const failed = gates.gates.filter(g => g.status !== "met").length;
      msg += " Mandatory-requirement check: " + gates.met + " of " + gates.total + " evidenced" + (failed ? " (" + failed + " not yet evidenced)" : "") + ".";
    }
    return msg;
  }
  const strengths = Array.isArray(ev.strengths) ? ev.strengths : [];
  const gaps = Array.isArray(ev.gaps) ? ev.gaps : [];
  return "Candidate-specific evaluation: " + ev.matchScore + "/100. Supported requirements: " + strengths.length + "; gaps or unverified requirements: " + gaps.length + ".";
}

function genieSayFit(j){
  const ev = getCandidateJobEvaluation(j);
  const gates = checkMandatoryGates(j);
  if (!ev || ev.status !== "complete" || ev.validated !== true) {
    let h = "I cannot give this uploaded resume a genuine fit percentage yet. The <b>" + j.matchScore + "/100</b> score is the precomputed reference-profile score, not an evaluation of the currently uploaded resume. A candidate-specific evaluation must compare the complete resume with the complete job description and verify evidence for mandatory criteria.";
    if (gates) {
      h += "<br><b>Mandatory-requirement check (resume evidence — not a score):</b><br>";
      h += gates.gates.map(g => "\u2022 " + g.criterion + " \u2014 <b>" + g.status.replace(/_/g, " ") + "</b>" + (g.evidence ? " (\"" + esc(g.evidence) + "\")" : "")).join("<br>");
    }
    genieSay(h);
    return;
  }
  const strengths = Array.isArray(ev.strengths) ? ev.strengths : [];
  const gaps = Array.isArray(ev.gaps) ? ev.gaps : [];
  genieSay("Candidate-specific fit for <b>" + esc(j.company) + "</b>: <b>" + ev.matchScore + "/100</b>. <b>Evidence-backed strengths:</b> " + (strengths.length ? strengths.map(x => esc(x.requirement || x)).join("; ") : "None recorded") + ". <b>Gaps:</b> " + (gaps.length ? gaps.map(x => esc(x.requirement || x)).join("; ") : "None recorded") + ".");
}
// === END SCORING SAFETY PATCH (v16) ===

// ===========================================================================
// DEEP MATCH — candidate-specific evaluation engine (Phase 1 integration).
// Coexists with Quick Match: POSTs the ACTIVE resume File to /api/evaluate,
// polls /api/evaluate/status/:id, and renders ranked cards with mandatory gates
// in a SEPARATE panel (#dm-results). Quick Match scores in #job-list are NEVER
// touched. State is independent (dmTimer / dmEvalId) — no collision with the
// /refresh-status poller. Reuses the existing esc() helper; no duplicated parser.
// ===========================================================================
const DM_STAGE_MAP = {profile:"Profile", search:"Search", fetch:"Fetch", evaluation:"Evaluation"};
const DM_REC_CLASS  = {"Strong Match":"dm-b-Strong","Apply":"dm-b-Apply","Consider":"dm-b-Consider","Low Fit / Skip":"dm-b-Low","Skip":"dm-b-Skip"};
let dmTimer = null, dmEvalId = null, dmRunning = false;

// Synced from updateActiveResume() — reflects the active resume's File availability.
function dmUpdateResumeState(){
  const el = document.getElementById("dm-resume-state"); if(!el) return;
  const name = resumeFileName || (resumeText ? (detectResumeName(resumeText) || "uploaded") : null);
  if(resumeFileObj){
    el.innerHTML = '<span class="ok">●</span> Active: ' + esc(name || "resume") + ' ✓ <span class="dm-resume-meta">(file ready)</span>';
  }else if(resumeText){
    el.innerHTML = '<span class="ok">●</span> Active: ' + esc(name || "resume") + ' ✓ <span class="dm-resume-meta">(text ready — Deep Match sends it as a file)</span>';
  }else{
    el.innerHTML = '<span class="warn">●</span> No resume — <button class="dm-reup" onclick="switchTab(\'resume\')">add one in My Resume</button>';
  }
}

function dmPrefs(){
  // Minimal hints — the engine builds the candidate profile from the resume itself.
  return {targetTitles:[], locations:[], workModes:[], excludeRoles:[], salaryFloor:null};
}

// Surface a Deep Match error visibly (in the progress panel) with the Run button restored.
function dmFlashErr(msg){
  const prog = document.getElementById("dm-progress");
  if(prog){
    prog.hidden = false;
    document.getElementById("dm-results").hidden = true;
    document.getElementById("dm-status").textContent = "Cannot start Deep Match";
    document.getElementById("dm-pbar").style.width = "0";
    document.getElementById("dm-stages").innerHTML = "";
  }
  const err = document.getElementById("dm-err"); if(err) err.textContent = msg;
  dmReset();
}

async function dmRun(){
  if(dmRunning) return;
  // Build the resume payload for the backend. The backend extracts text from
  // whatever file it receives, so when the original File isn't in memory (resume
  // selected from the stored list after a reload, or edited in-place), reconstruct
  // a .txt File from the active resumeText. This lets Deep Match run on the
  // already-selected resume every time — no re-upload. resumeText is the source of
  // truth (it carries any edits), so this is more correct than a stale original.
  let resumePayload = resumeFileObj;
  let payloadName = resumeFileName || "resume.txt";
  if(!resumePayload){
    if(!resumeText){
      switchTab("resume");
      dmFlashErr("No resume yet. Add one in My Resume (upload a .txt / .pdf / .docx), then Run Deep Match.");
      return;
    }
    resumePayload = new File([resumeText], payloadName.toLowerCase().endsWith(".txt") ? payloadName : payloadName + ".txt", {type:"text/plain"});
  }
  // pre-flight: must be served over http(s) AND the companion server must be reachable.
  // "TypeError: Failed to fetch" almost always means the server isn't running / page opened via file://.
  if(!/^https?:/.test(location.protocol)){
    dmFlashErr("Deep Match needs the AutoHire server, but this page was opened as a local file (file://). Start the server — python3 scripts/server.py — and open http://localhost:8000/AutoHire.html instead.");
    return;
  }
  let pong;
  try{ pong = await fetch("/ping", {cache:"no-store"}); }catch(e){ pong = null; }
  if(!pong || !pong.ok){
    dmFlashErr("Cannot reach the AutoHire server — Deep Match needs the backend running. Start it with:  python3 scripts/server.py  — then reload this page (http://localhost:8000/AutoHire.html).");
    return;
  }
  const mode = document.getElementById("dm-mode").value;
  const fd = new FormData();
  fd.append("resume", resumePayload, payloadName);
  fd.append("preferences", JSON.stringify(dmPrefs()));
  fd.append("mode", mode);
  if(mode === "pool") fd.append("jd_set", "test10");
  dmRunning = true;
  document.getElementById("dm-run").hidden = true;
  document.getElementById("dm-cancel").hidden = false;
  const prog = document.getElementById("dm-progress");
  prog.hidden = false;
  document.getElementById("dm-results").hidden = true;
  document.getElementById("dm-err").textContent = "";
  document.getElementById("dm-status").textContent = "Uploading resume…";
  document.getElementById("dm-pbar").style.width = "0";
  document.getElementById("dm-stages").innerHTML = "";
  try{
    const r = await fetch("/api/evaluate", {method:"POST", body:fd});
    const j = await r.json();
    if(!r.ok){ document.getElementById("dm-err").textContent = j.error || ("upload failed (HTTP " + r.status + ")"); dmReset(); return; }
    dmEvalId = j.evaluation_id;
    dmPoll(j.evaluation_id, 1000);
  }catch(e){
    document.getElementById("dm-err").textContent = "Network error talking to the server: " + e + ". If the server stopped, restart it (python3 scripts/server.py) and try again.";
    dmReset();
  }
}

function dmPoll(id, delay){
  clearTimeout(dmTimer);
  dmTimer = setTimeout(async () => {
    try{
      const r = await fetch("/api/evaluate/status/" + id, {cache:"no-store"});
      const j = await r.json();
      dmRenderProgress(j);
      if(j.resultsAvailable) dmRenderResults(j);
      if(["completed","failed","cancelled","partial"].includes(j.status)){ dmReset(); return; }
      dmPoll(id, Math.min(delay * 1.5, 5000));
    }catch(e){ document.getElementById("dm-err").textContent = "poll error: " + e; dmReset(); }
  }, delay);
}

async function dmCancel(){
  if(!dmEvalId) return;
  try{ await fetch("/api/evaluate/cancel/" + dmEvalId, {method:"POST"}); }catch(e){}
}

function dmReset(){
  dmRunning = false; dmEvalId = null; clearTimeout(dmTimer);
  document.getElementById("dm-run").hidden = false;
  document.getElementById("dm-cancel").hidden = true;
}

function dmRenderProgress(j){
  document.getElementById("dm-status").textContent = "Status: " + j.status.replace(/_/g," ") +
    (j.jobsFound ? "  ·  " + j.jobsEvaluated + "/" + j.jobsFound + " jobs evaluated" : "") +
    ((j.progress||{}).searchDetail ? "  ·  " + (j.progress||{}).searchDetail : "");
  const pct = j.jobsFound ? Math.round(j.jobsEvaluated / j.jobsFound * 100) : (j.status === "completed" ? 100 : 0);
  document.getElementById("dm-pbar").style.width = pct + "%";
  const pr = j.progress || {};
  document.getElementById("dm-stages").innerHTML = Object.keys(DM_STAGE_MAP).map(k => {
    const s = pr[k]; const cls = s === "completed" ? "done" : (s === "running" ? "run" : "");
    return '<span class="dm-stage ' + cls + '">' + DM_STAGE_MAP[k] + (s ? ': ' + esc(s) : '') + '</span>';
  }).join("");
  if(j.error) document.getElementById("dm-err").textContent = j.error;
}

function dmRenderResults(j){
  const res = j.results || [];
  document.getElementById("dm-results").hidden = false;
  document.getElementById("dm-count").textContent = res.length + " job" + (res.length !== 1 ? "s" : "") + " evaluated";
  document.getElementById("dm-list").innerHTML = res.map(dmRenderJob).join("");
}

function dmTailoringSection(r){
  // Smart-fit & tailoring panel: surfaces transferable skills (competencies the
  // candidate has under a different domain label), concrete resume-positioning
  // suggestions for THIS JD, and an adjustedFitScore = the fit if the candidate
  // tailors + credits transferable skills. Honest: does not change eligibility
  // or the raw weightedScore; only shows reachable fit via positioning.
  const tx = r.transferable || [];
  const tl = r.tailoring || [];
  const adj = (typeof r.adjustedFitScore === 'number') ? r.adjustedFitScore : null;
  if(!tx.length && !tl.length && adj === null) return '';
  const rawScore = (r.suitability && r.suitability.weightedScore) || 0;
  const txRows = tx.length ? '<table><tr><th>JD need</th><th>Your transferable skill</th><th>Bridge</th></tr>' +
    tx.map(t => '<tr><td>' + esc(t.jdSkill || '') + '</td><td>' + esc(t.candidateSkill || '') + '</td><td>' + esc(t.bridge || '') + '</td></tr>').join('') + '</table>' : '';
  const tlRows = tl.length ? '<ul>' + tl.map(s => '<li>' + esc(s) + '</li>').join('') + '</ul>' : '';
  const adjBadge = adj !== null ? '<span class="dm-badge dm-b-Consider">Tailored fit: ' + adj + '</span>' : '';
  const lift = (adj !== null && adj > rawScore) ? ' <span style="color:#16a34a;font-weight:600">+' + (adj - rawScore) + ' if tailored</span>' : '';
  return '<details open class="dm-tailor"><summary>Smart fit &amp; tailoring</summary>' + adjBadge + lift +
    (tx.length ? '<div class="dm-str" style="margin-top:6px"><b>Transferable skills (' + tx.length + ')</b>' + txRows + '</div>' : '') +
    (tl.length ? '<div class="dm-str" style="margin-top:6px"><b>How to tailor your resume for this JD</b>' + tlRows + '</div>' : '') +
    '</details>';
}
function dmRenderJob(r){
  if(r.evaluation_status === "failed"){
    const job = r.job || {};
    return '<div class="dm-job dm-job-failed">' +
      '<div class="dm-job-head"><div><div class="dm-job-title">' + esc(job.title || job.url || '(untitled)') + '</div>' +
      '<div class="dm-job-co">' + esc(job.company || '') + '</div></div>' +
      '<div style="text-align:right"><div class="dm-score dm-score-na">—</div>' +
      '<div class="dm-badges"><span class="dm-badge dm-b-failed">Not evaluated</span></div></div></div>' +
      '<div class="dm-summary dm-err">Evaluation failed: ' + esc(r.error || r.summary || '') + '</div>' +
      '<div class="dm-note">This job was not scored — the AI evaluation call failed (most often a missing/incorrect ZAI_API_KEY or model name). Set ZAI_API_KEY in .env, restart the server, and re-run Deep Match.</div>' +
      '</div>';
  }
  const score = (r.suitability && r.suitability.weightedScore) || 0;
  const rec = safeStr(r.recommendation || "Low Fit / Skip");
  const conf = safeStr(r.confidence || "Low");
  const job = r.job || {};
  const elig = r.eligible;
  const gates = Array.isArray(r.gates) ? r.gates : [];
  const str = Array.isArray(r.strengths) ? r.strengths : [];
  const gaps = Array.isArray(r.gaps) ? r.gaps : [];
  const gateRows = gates.map(g => {
    const stCls = {"met":"dm-st-met","partially_met":"dm-st-part","not_evidenced":"dm-st-not","contradicted":"dm-st-contra"}[g.status] || "";
    const ev = (g.resumeEvidence || []).map(e => esc(e)).join("; ") || '<span class="dm-ev-tag">none</span>';
    const verified = g.evidenceVerified === false ? ' <span class="dm-ev-unverified">⚠ unverified</span>' : '';
    return '<tr><td>' + esc(g.text) + '</td><td>' + esc(g.classification) + '</td><td>' + (g.mandatory ? '✔' : '') + '</td><td class="' + stCls + '">' + esc(g.status) + '</td><td>' + ev + verified + '</td></tr>';
  }).join("");
  const strRows = str.length ? '<div class="dm-str"><ul>' + str.map(s => '<li>' + esc(s.resumeFact) + ' → <span class="dm-ev-tag">req ' + esc(s.jdRequirement) + '</span></li>').join('') + '</ul></div>' : '<div class="dm-note">None evidenced.</div>';
  const gapRows = gaps.length ? '<ul>' + gaps.map(g => '<li>' + esc(g) + '</li>').join('') + '</ul>' : '<ul><li>None flagged.</li></ul>';
  const dims = r.suitability && r.suitability.dimensions;
  const dimRows = dims ? Object.entries(dims).map(([k,v]) => '<tr><td>' + esc(k) + '</td><td>' + v.score + '</td><td>' + Math.round(v.weight*100) + '%</td></tr>').join('') : '';
  return '<div class="dm-job">' +
    '<div class="dm-job-head"><div><div class="dm-job-title">' + esc(job.title || job.url || '(untitled)') + '</div>' +
    '<div class="dm-job-co">' + esc(job.company || '') + (job.jdSourceQuality ? (' · JD: ' + esc(job.jdSourceQuality)) : '') + '</div></div>' +
    '<div style="text-align:right"><div class="dm-score">' + score + '</div>' +
    '<div class="dm-badges">' +
    '<span class="dm-badge ' + (elig ? 'dm-b-eligible' : 'dm-b-ineligible') + '">' + (elig ? 'eligible' : 'not eligible') + '</span>' +
    '<span class="dm-badge ' + (DM_REC_CLASS[rec] || 'dm-b-Low') + '">' + esc(rec) + '</span>' +
    '<span class="dm-badge dm-b-conf-' + conf + '">conf: ' + esc(conf) + '</span></div></div></div>' +
    '<div class="dm-summary">' + esc(r.summary || '') + '</div>' +
    (gates.length ? '<details open><summary>Mandatory gates (' + gates.length + ')</summary><table><tr><th>Requirement</th><th>Type</th><th>Mand.</th><th>Status</th><th>Resume evidence</th></tr>' + gateRows + '</table></details>' : '') +
    '<details><summary>Strengths (' + str.length + ') &amp; gaps (' + gaps.length + ')</summary>' + strRows + '<div class="dm-gaps"><b>Gaps:</b>' + gapRows + '</div></details>' +
    dmTailoringSection(r) +
    (dimRows ? '<details><summary>Suitability dimensions</summary><table><tr><th>Dimension</th><th>Score</th><th>Weight</th></tr>' + dimRows + '</table></details>' : '') +
    '</div>';
}

function dmClear(){
  document.getElementById("dm-results").hidden = true;
  document.getElementById("dm-list").innerHTML = "";
  document.getElementById("dm-progress").hidden = true;
}

// ---- wire controls (elements exist: markup precedes this script) ----
(function(){
  const run = document.getElementById("dm-run"), cancel = document.getElementById("dm-cancel"),
        clear = document.getElementById("dm-clear");
  if(run)    run.addEventListener("click", dmRun);
  if(cancel) cancel.addEventListener("click", dmCancel);
  if(clear)  clear.addEventListener("click", dmClear);
})();

init();
</script>
</body>
</html>
"""

HTML_DOC = HTML_DOC.replace("__JOBS__", JOBS_JSON)\
                  .replace("__PROFILE__", PROFILE_JSON)\
                  .replace("__LAST__", LAST_REFRESHED)\
                  .replace("__TAILORED__", TAILORED_JSON)\
                  .replace("__ISEED__", ISEED_JSON)\
                  .replace("__IANSWERS__", IANSWERS_JSON)\
                  .replace("__COMPANY_BRIEFS__", COMPANY_BRIEFS_JSON)

OUT.write_text(HTML_DOC)
print(f"AutoHire v13 -> {OUT}  ({len(HTML_DOC):,} bytes)")
print(f"  jobs embedded: {len(JOBS)}  (eligible: {sum(1 for j in JOBS if j['eligible'])})")
print(f"  tailored resumes: {len(TAILORED)} (with AI cover letters)  |  interview Q&A seed: {len(ISEED)}")
print(f"  last refreshed: {LAST_REFRESHED}")
print(f"  tabs: Jobs / My Resume / CV Help / Interview Prep / Genie")
print(f"  v4 features: accurate multi-sector resumes, AI cover letters, Genie prompt assembler, upload-based extras")
