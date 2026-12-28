#!/usr/bin/env python3
"""AutoHire v1 — Step 4: build ranked_jobs.json + the self-contained HTML tool.

  - Reads data/evaluations.json
  - Cleans titles (Greenhouse/Lever prefix noise like "Job Application for ... at X")
  - Sorts: eligible first (by matchScore desc), then ineligible (by score desc)
  - Adds display fields: rank, scoreBand, locationHint
  - Writes data/ranked_jobs.json
  - Generates download/AutoHire.html — a self-contained dashboard:
      * ranked cards with score ring, recommendation badge, confidence
      * expandable detail: 5-dimension score bars, strengths, gaps, summary
      * status tracking (Save / Applying / Applied / Skip) in localStorage
      * filters: Eligible-only, recommendation, search text
      * apply link opens the original posting
      * fully responsive, no external deps
"""
import json, re, html, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DL = ROOT / "download"
DL.mkdir(exist_ok=True)

PROFILE = json.loads((DATA / "profile_srikant.json").read_text())
EVALS = json.loads((DATA / "evaluations.json").read_text())

def clean_title(raw: str, company: str) -> str:
    t = (raw or "").strip()
    # Greenhouse/Lever page-title noise
    t = re.sub(r"^Job Application for\s+", "", t)
    t = re.sub(r"\s+at\s+.+$", "", t)
    t = re.sub(r"\s*-\s*Greenhouse$", "", t, flags=re.I)
    t = re.sub(r"\s*-\s*Burson$", "", t, flags=re.I)
    t = re.sub(r"^Lightcast\s*-\s*", "", t, flags=re.I)
    t = re.sub(r"^Kobie Marketing\s*-\s*", "", t, flags=re.I)
    t = re.sub(r"^Dutch\s*-\s*", "", t, flags=re.I)
    t = re.sub(r"^Omnidian\s*-\s*", "", t, flags=re.I)
    t = re.sub(r"^Join the Charge.*$", "ChargePoint role", t, flags=re.I)
    t = re.sub(r"^Jobs at .*$", f"{company} role", t, flags=re.I)
    t = re.sub(r"^Robinhood Careers.*$", "Robinhood role", t, flags=re.I)
    return t.strip() or (company + " role")

def pretty_company(c: str) -> str:
    if not c: return "Unknown"
    # split camelCase / snake → words, title-case
    s = re.sub(r"[_-]+", " ", c)
    s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", s)
    parts = [w for w in s.split() if w]
    return " ".join(p.capitalize() for p in parts)

def location_hint(snippet: str, title: str) -> str:
    blob = f"{snippet} {title}"
    m = re.search(r"\b(Bengaluru|Bangalore|Mumbai|Delhi|Noida|Gurugram|Gurgaon|Hyderabad|Chennai|Pune|Mohali|India|Remote|Oakland|California|United States|US|UK)\b", blob, re.I)
    return m.group(1) if m else ""

def score_band(ms: int) -> str:
    if ms >= 80: return "strong"
    if ms >= 65: return "good"
    if ms >= 50: return "ok"
    return "low"

def company_from_title(title: str) -> str:
    """For LinkedIn posts where company isn't in the URL: pull it from the title.
    Title shape: 'Vice President, Operations at TaskUs - Jobs - LinkedIn'."""
    t = title or ""
    t = re.sub(r"\s*[-–]\s*(Jobs|LinkedIn|Glassdoor|Indeed|Naukri).*$", "", t, flags=re.I)
    if " at " in t:
        co = t.rsplit(" at ", 1)[-1].strip()
        co = re.sub(r"\s*[—–-]\s.*$", "", co).strip()
        if co and len(co) <= 60:
            return co
    return ""

# build ranked list
eligible = [e for e in EVALS if e.get("eligible")]
ineligible = [e for e in EVALS if not e.get("eligible")]
eligible.sort(key=lambda x: x.get("matchScore", 0), reverse=True)
ineligible.sort(key=lambda x: x.get("matchScore", 0), reverse=True)

ranked = []
for rank, e in enumerate(eligible + ineligible, 1):
    raw_company = e.get("company", "") or ""
    company = pretty_company(raw_company) if raw_company else ""
    title = clean_title(e.get("title", ""), raw_company)
    # LinkedIn / job-board posts: company usually missing from URL — pull from title
    if (not company or company == "Unknown") and " at " in (e.get("title","") or ""):
        co_from_title = company_from_title(e.get("title",""))
        if co_from_title:
            company = co_from_title
    ms = int(e.get("matchScore", 0) or 0)
    # Clean up evaluator-failure fallback messages for user-facing display
    elig_reason = e.get("eligibilityReason", "") or ""
    conf_reason = e.get("confidenceReason", "") or ""
    summary = e.get("summary", "") or ""
    if "evaluator failed" in elig_reason.lower() or "evaluator call failed" in conf_reason.lower():
        elig_reason = "Could not be evaluated automatically — the AI service timed out on this posting. Manual review recommended before deciding."
        conf_reason = "Evaluation did not complete; treat the score as provisional."
        summary = "This posting was fetched but the AI evaluator could not complete its analysis (service timeout). Open the original posting and review it manually."
    strengths = [s for s in (e.get("strengths") or []) if s and "evaluator" not in str(s).lower()]
    gaps = [g for g in (e.get("gaps") or []) if g and "evaluator" not in str(g).lower()]
    if not strengths: strengths = ["Not assessed — manual review required."]
    if not gaps: gaps = ["Not assessed — manual review required."]
    ranked.append({
        "rank": rank,
        "url": e.get("url", ""),
        "company": company,
        "title": title,
        "host": e.get("host", ""),
        "locationHint": location_hint(e.get("snippet", ""), title),
        "snippet": e.get("snippet", ""),
        "eligible": bool(e.get("eligible")),
        "eligibilityReason": elig_reason,
        "roleFamilyActual": e.get("roleFamilyActual", "") or "Not assessed",
        "matchScore": ms,
        "scoreBand": score_band(ms),
        "scores": e.get("scores", {}),
        "confidence": e.get("confidence", "") or "Low",
        "confidenceReason": conf_reason,
        "strengths": strengths,
        "gaps": gaps,
        "recommendation": e.get("recommendation", "") or "Skip",
        "summary": summary,
    })

(DATA / "ranked_jobs.json").write_text(json.dumps(ranked, indent=2, ensure_ascii=False))
print(f"ranked_jobs.json: {len(ranked)} jobs ({len(eligible)} eligible, {len(ineligible)} not)")
for r in ranked[:5]:
    print(f"  #{r['rank']:>2} {r['matchScore']:>3}  {r['company']:<22}  {r['title'][:50]}  [{r['recommendation']}]")

# ─── HTML tool ──────────────────────────────────────────────────────────────
JOBS_JSON = json.dumps(ranked, ensure_ascii=False)
PROFILE_JSON = json.dumps({
    "name": PROFILE["name"], "headline": PROFILE["headline"],
    "location": PROFILE["location"], "experienceYears": PROFILE["experienceYears"],
    "skills": PROFILE["skills"][:25],
}, ensure_ascii=False)
GEN_DATE = datetime.date.today().isoformat()

HTML_DOC = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AutoHire — Job Shortlist for {html.escape(PROFILE['name'])}</title>
<style>
:root {{
  --bg:#0f172a; --panel:#ffffff; --ink:#0f172a; --muted:#64748b; --line:#e2e8f0;
  --brand:#1d4ed8; --brand-soft:#dbeafe; --emerald:#059669; --emerald-soft:#d1fae5;
  --amber:#d97706; --amber-soft:#fef3c7; --rose:#dc2626; --rose-soft:#fee2e2;
  --strong:#047857; --good:#1d4ed8; --ok:#b45309; --low:#94a3b8;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,'Noto Sans',sans-serif;
  background:#f1f5f9; color:var(--ink); line-height:1.5; }}
header.topbar {{ background:var(--bg); color:#fff; padding:18px 20px; }}
header.topbar .wrap {{ max-width:1100px; margin:0 auto; display:flex; flex-wrap:wrap; gap:18px; align-items:center; justify-content:space-between; }}
header.topbar h1 {{ margin:0; font-size:clamp(1.3rem,3vw,1.7rem); font-weight:700; letter-spacing:-.01em; }}
header.topbar .sub {{ color:#cbd5e1; font-size:.9rem; margin-top:2px; }}
header.topbar .meta {{ text-align:right; font-size:.85rem; color:#cbd5e1; }}
.stats {{ display:flex; gap:10px; flex-wrap:wrap; }}
.stat {{ background:#1e293b; border:1px solid #334155; border-radius:10px; padding:10px 14px; min-width:90px; }}
.stat .n {{ font-size:1.4rem; font-weight:700; color:#fff; }}
.stat .l {{ font-size:.72rem; color:#94a3b8; text-transform:uppercase; letter-spacing:.04em; }}
main {{ max-width:1100px; margin:0 auto; padding:18px 16px 60px; }}
.controls {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px; margin-bottom:18px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; }}
.controls input[type=search] {{ flex:1 1 220px; padding:10px 12px; border:1px solid var(--line); border-radius:8px; font-size:.95rem; }}
.chip {{ padding:7px 12px; border-radius:999px; border:1px solid var(--line); background:#fff; cursor:pointer; font-size:.85rem; color:var(--muted); }}
.chip.active {{ background:var(--brand); color:#fff; border-color:var(--brand); }}
.chip .c {{ font-weight:700; margin-left:6px; }}
.summary-bar {{ font-size:.85rem; color:var(--muted); margin-bottom:14px; }}
.job {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; margin-bottom:12px; overflow:hidden; }}
.job.ineligible {{ opacity:.78; }}
.job-head {{ display:grid; grid-template-columns:48px 1fr auto; gap:14px; padding:14px 16px; align-items:center; cursor:pointer; }}
.job-head:hover {{ background:#f8fafc; }}
.rank {{ width:42px; height:42px; border-radius:10px; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:1.05rem; background:#f1f5f9; color:var(--muted); }}
.job.eligible .rank {{ background:var(--brand-soft); color:var(--brand); }}
.title-co {{ min-width:0; }}
.title-co .t {{ font-weight:600; font-size:1rem; color:var(--ink); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.title-co .c {{ font-size:.85rem; color:var(--muted); }}
.title-co .loc {{ font-size:.78rem; color:#94a3b8; margin-top:2px; }}
.score {{ text-align:center; min-width:70px; }}
.score .ring {{ width:54px; height:54px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:1rem; color:#fff; }}
.scoreband-strong .ring {{ background:var(--strong); }}
.scoreband-good .ring {{ background:var(--good); }}
.scoreband-ok .ring {{ background:var(--ok); }}
.scoreband-low .ring {{ background:var(--low); }}
.score .lbl {{ font-size:.7rem; color:var(--muted); margin-top:2px; }}
.badges {{ display:flex; gap:6px; flex-wrap:wrap; margin-top:6px; }}
.badge {{ font-size:.72rem; padding:3px 8px; border-radius:999px; font-weight:600; }}
.badge.rec-Strong\ match {{ background:var(--emerald-soft); color:var(--emerald); }}
.badge.rec-Apply {{ background:var(--brand-soft); color:var(--brand); }}
.badge.rec-Consider {{ background:var(--amber-soft); color:var(--amber); }}
.badge.rec-Skip {{ background:#f1f5f9; color:var(--muted); }}
.badge.conf-High {{ background:#dcfce7; color:#15803d; }}
.badge.conf-Medium {{ background:#fef9c3; color:#a16207; }}
.badge.conf-Low {{ background:#fee2e2; color:#b91c1c; }}
.badge.inelig {{ background:var(--rose-soft); color:var(--rose); }}
.badge.status {{ background:#0f172a; color:#fff; }}
.detail {{ display:none; padding:0 16px 16px; border-top:1px solid var(--line); }}
.detail.open {{ display:block; }}
.detail .section {{ margin-top:14px; }}
.detail h4 {{ margin:0 0 6px; font-size:.82rem; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }}
.dim-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px; }}
.dim {{ }}
.dim .lab {{ display:flex; justify-content:space-between; font-size:.82rem; margin-bottom:3px; }}
.dim .bar {{ height:8px; background:#e2e8f0; border-radius:99px; overflow:hidden; }}
.dim .bar i {{ display:block; height:100%; background:var(--brand); border-radius:99px; }}
.lists {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
@media (max-width:640px) {{ .lists {{ grid-template-columns:1fr; }} .job-head {{ grid-template-columns:36px 1fr auto; }} }}
.lists ul {{ margin:0; padding-left:18px; }}
.lists li {{ font-size:.88rem; margin-bottom:5px; }}
.lists.strengths li::marker {{ color:var(--emerald); }}
.lists.gaps li::marker {{ color:var(--amber); }}
.reason {{ font-size:.85rem; background:#f8fafc; border-left:3px solid var(--brand); padding:8px 12px; border-radius:0 6px 6px 0; color:#334155; }}
.actions {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:14px; align-items:center; }}
.btn {{ padding:9px 14px; border-radius:8px; border:1px solid var(--line); background:#fff; cursor:pointer; font-size:.85rem; font-weight:600; }}
.btn:hover {{ background:#f8fafc; }}
.btn.primary {{ background:var(--brand); color:#fff; border-color:var(--brand); }}
.btn.primary:hover {{ background:#1e40af; }}
.btn.status-btn.active {{ background:var(--ink); color:#fff; border-color:var(--ink); }}
.apply-link {{ margin-left:auto; text-decoration:none; }}
.empty {{ text-align:center; padding:40px; color:var(--muted); }}
footer.foot {{ text-align:center; color:var(--muted); font-size:.82rem; padding:24px; }}
.kbd {{ background:#f1f5f9; border:1px solid var(--line); border-radius:4px; padding:1px 5px; font-size:.78rem; }}
</style>
</head>
<body>
<header class="topbar">
  <div class="wrap">
    <div>
      <h1>AutoHire</h1>
      <div class="sub">{html.escape(PROFILE['headline'])} · {html.escape(PROFILE['location'])} · {PROFILE['experienceYears']} yrs</div>
    </div>
    <div class="meta">
      <div>Generated {GEN_DATE}</div>
      <div style="margin-top:4px">Shortlist for {html.escape(PROFILE['name'])}</div>
    </div>
  </div>
  <div class="wrap" style="margin-top:14px">
    <div class="stats" id="stats"></div>
  </div>
</header>

<main>
  <div class="controls">
    <input type="search" id="q" placeholder="Search company, title, role family…" aria-label="Search">
    <button class="chip active" data-f="all">All <span class="c" id="c-all"></span></button>
    <button class="chip" data-f="eligible">Eligible <span class="c" id="c-eligible"></span></button>
    <button class="chip" data-f="Strong match">Strong <span class="c" id="c-Strong"></span></button>
    <button class="chip" data-f="Apply">Apply <span class="c" id="c-Apply"></span></button>
    <button class="chip" data-f="Consider">Consider <span class="c" id="c-Consider"></span></button>
    <button class="chip" data-f="Skip">Skip <span class="c" id="c-Skip"></span></button>
  </div>
  <div class="summary-bar" id="summary"></div>
  <div id="list"></div>
</main>

<footer class="foot">
  AutoHire v1 · ranked by evaluated fitment score · nothing auto-applies — every Apply click opens the original posting for your review.
  <br>Status changes are saved in this browser only. To refresh the shortlist, ask for a new run.
</footer>

<script>
const JOBS = {JOBS_JSON};
const PROFILE = {PROFILE_JSON};
const STATUSES = ['New','Saved','Applying','Applied','Skipped'];
const ST_KEY = 'autohire_status_v1';

function loadStatus() {{
  try {{ return JSON.parse(localStorage.getItem(ST_KEY) || '{{}}'); }} catch(e) {{ return {{}}; }}
}}
function saveStatus(s) {{ localStorage.setItem(ST_KEY, JSON.stringify(s)); }}
let status = loadStatus();
let filter = 'all';
let query = '';

function stat(k) {{ return status[k] || 'New'; }}

function renderStats() {{
  const eligible = JOBS.filter(j => j.eligible);
  const strong = JOBS.filter(j => j.recommendation === 'Strong match');
  const applied = JOBS.filter(j => stat(j.url)==='Applied').length;
  const saved = JOBS.filter(j => stat(j.url)==='Saved').length;
  const stats = [
    {{n: JOBS.length, l:'Jobs found'}},
    {{n: eligible.length, l:'Eligible'}},
    {{n: strong.length, l:'Strong match'}},
    {{n: saved, l:'Saved'}},
    {{n: applied, l:'Applied'}},
  ];
  document.getElementById('stats').innerHTML = stats.map(s =>
    `<div class="stat"><div class="n">${{s.n}}</div><div class="l">${{s.l}}</div></div>`).join('');
}}

function chipCounts() {{
  const cnt = (f) => JOBS.filter(j => f==='all'?true : f==='eligible'?j.eligible : j.recommendation===f).length;
  document.getElementById('c-all').textContent = cnt('all');
  document.getElementById('c-eligible').textContent = cnt('eligible');
  document.getElementById('c-Strong').textContent = cnt('Strong match');
  document.getElementById('c-Apply').textContent = cnt('Apply');
  document.getElementById('c-Consider').textContent = cnt('Consider');
  document.getElementById('c-Skip').textContent = cnt('Skip');
}}

function scoreRing(j) {{
  return `<div class="score scoreband-${{j.scoreBand}}">
    <div class="ring">${{j.matchScore}}</div><div class="lbl">fit</div></div>`;
}}

function dimBar(label, val) {{
  const v = Math.max(0, Math.min(100, val||0));
  return `<div class="dim"><div class="lab"><span>${{label}}</span><span>${{v}}</span></div>
    <div class="bar"><i style="width:${{v}}%"></i></div></div>`;
}}

function li(arr) {{ return arr.length ? `<ul>${{arr.map(x=>`<li>${{escapeHtml(x)}}</li>`).join('')}}</ul>` : '<p style="color:#94a3b8;font-size:.85rem">— none —</p>'; }}

function escapeHtml(s) {{ return (s||'').replace(/[&<>\"']/g, c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}})[c]); }}

function statusBtns(j) {{
  const cur = stat(j.url);
  return STATUSES.map(s => `<button class="btn status-btn ${{s===cur?'active':''}}" data-st="${{s}}" data-url="${{escapeHtml(j.url)}}">${{s}}</button>`).join('');
}}

function jobCard(j) {{
  const inelig = j.eligible ? '' : ' ineligible';
  const badges = [
    j.eligible ? '' : `<span class="badge inelig">Not eligible</span>`,
    `<span class="badge rec-${{escapeHtml(j.recommendation)}}">${{escapeHtml(j.recommendation)}}</span>`,
    `<span class="badge conf-${{escapeHtml(j.confidence)}}">Confidence: ${{escapeHtml(j.confidence)}}</span>`,
    stat(j.url)!=='New' ? `<span class="badge status">${{escapeHtml(stat(j.url))}}</span>` : '',
  ].filter(Boolean).join('');
  const dims = ['roleFit','seniorityFit','responsibilityFit','industryFit','experienceFit'];
  const dimLabels = {{roleFit:'Role fit', seniorityFit:'Seniority', responsibilityFit:'Responsibility', industryFit:'Industry', experienceFit:'Experience'}};
  return `<div class="job${{inelig}}" data-url="${{escapeHtml(j.url)}}">
    <div class="job-head" onclick="toggle(this)">
      <div class="rank">#${{j.rank}}</div>
      <div class="title-co">
        <div class="t">${{escapeHtml(j.title)}}</div>
        <div class="c">${{escapeHtml(j.company)}} · ${{escapeHtml(j.roleFamilyActual || '—')}}</div>
        <div class="loc">${{escapeHtml(j.locationHint || 'location not stated')}} · ${{escapeHtml(j.host)}}</div>
        <div class="badges">${{badges}}</div>
      </div>
      ${{scoreRing(j)}}
    </div>
    <div class="detail">
      <div class="section"><h4>Summary</h4>
        <p style="margin:0;font-size:.92rem">${{escapeHtml(j.summary)}}</p>
      </div>
      ${{j.eligible ? '' : `<div class="section"><h4>Why not eligible</h4><div class="reason">${{escapeHtml(j.eligibilityReason)}}</div></div>`}}
      <div class="section"><h4>Fitment dimensions</h4>
        <div class="dim-grid">${{dims.map(d=>dimBar(dimLabels[d], j.scores[d])).join('')}}</div>
      </div>
      <div class="section"><h4>Confidence: ${{escapeHtml(j.confidence)}}</h4>
        <div class="reason">${{escapeHtml(j.confidenceReason)}}</div>
      </div>
      <div class="section lists">
        <div class="strengths"><h4>Strengths</h4>${{li(j.strengths)}}</div>
        <div class="gaps"><h4>Gaps</h4>${{li(j.gaps)}}</div>
      </div>
      <div class="actions">
        ${{statusBtns(j)}}
        <a class="btn primary apply-link" href="${{escapeHtml(j.url)}}" target="_blank" rel="noopener">View original posting →</a>
      </div>
    </div>
  </div>`;
}}

function toggle(headEl) {{
  headEl.parentElement.querySelector('.detail').classList.toggle('open');
}}

function setStatus(url, s) {{
  status[url] = s; saveStatus(status);
  render(); renderStats();
}}

function render() {{
  let jobs = JOBS.slice();
  if (filter === 'eligible') jobs = jobs.filter(j => j.eligible);
  else if (filter !== 'all') jobs = jobs.filter(j => j.recommendation === filter);
  if (query) {{
    const q = query.toLowerCase();
    jobs = jobs.filter(j => (j.company+' '+j.title+' '+j.roleFamilyActual+' '+j.snippet).toLowerCase().includes(q));
  }}
  document.getElementById('summary').textContent =
    `Showing ${{jobs.length}} of ${{JOBS.length}} jobs · sorted by fitment score, eligible first.`;
  document.getElementById('list').innerHTML = jobs.length
    ? jobs.map(jobCard).join('')
    : '<div class="empty">No jobs match this filter.</div>';
  // wire status buttons
  document.querySelectorAll('.status-btn').forEach(b =>
    b.addEventListener('click', e => {{ e.stopPropagation(); setStatus(b.dataset.url, b.dataset.st); }}));
}}

document.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => {{
  document.querySelectorAll('.chip').forEach(x => x.classList.remove('active'));
  c.classList.add('active'); filter = c.dataset.f; render();
}}));
document.getElementById('q').addEventListener('input', e => {{ query = e.target.value; render(); }});

chipCounts(); renderStats(); render();
</script>
</body>
</html>
"""

out_path = DL / "AutoHire.html"
out_path.write_text(HTML_DOC, encoding="utf-8")
print(f"\nHTML tool -> {out_path}  ({out_path.stat().st_size:,} bytes)")
