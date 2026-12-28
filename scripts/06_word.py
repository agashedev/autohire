#!/usr/bin/env python3
"""AutoHire v1 — Step 6: generate the Word shortlist report (.docx).

Structure:
  Cover (title block + key stats)
  [page break]
  1. How to use this shortlist
  2. Your eligible matches (one sub-section per eligible job, full detail)
  3. Other reviewed jobs (table)
  4. How this shortlist was built (methodology)
  5. Next steps

Built with python-docx (the docx skill's strict cover recipes target docx-js;
the spirit — clean cover, no overflow, 1.3x spacing — is followed).
"""
import json, datetime
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DL = ROOT / "download"
DL.mkdir(exist_ok=True)

JOBS = json.loads((DATA / "ranked_jobs.json").read_text())
PROFILE = json.loads((DATA / "profile_srikant.json").read_text())
GEN_DATE = datetime.date.today().strftime("%d %B %Y")

NAVY = RGBColor(0x1D, 0x4E, 0xD8)
SLATE = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x64, 0x74, 0x8B)
EMERALD = RGBColor(0x04, 0x78, 0x57)
AMBER = RGBColor(0xB4, 0x53, 0x09)
ROSE = RGBColor(0xB9, 0x1C, 0x1C)

doc = Document()

# ── base style: Calibri 11, 1.3x line spacing ───────────────────────────────
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
pf = normal.paragraph_format
pf.line_spacing = 1.3
pf.space_after = Pt(6)

# page margins
for section in doc.sections:
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement("w:tcMar")
    for tag, val in [("top",top),("bottom",bottom),("start",left),("end",right)]:
        e = OxmlElement(f"w:{tag}")
        e.set(qn("w:w"), str(val)); e.set(qn("w:type"), "dxa"); m.append(e)
    tcPr.append(m)

def p(text="", size=11, bold=False, color=SLATE, align=None, italic=False, space_after=6):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.size = Pt(size); run.font.bold = bold; run.font.italic = italic
    run.font.color.rgb = color
    if align: para.alignment = align
    para.paragraph_format.space_after = Pt(space_after)
    return para

def h1(text, color=NAVY):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.size = Pt(18); run.font.bold = True; run.font.color.rgb = color
    para.paragraph_format.space_before = Pt(14); para.paragraph_format.space_after = Pt(8)
    # bottom border
    pPr = para._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single"); bot.set(qn("w:sz"), "6")
    bot.set(qn("w:space"), "4"); bot.set(qn("w:color"), "1D4ED8")
    pbdr.append(bot); pPr.append(pbdr)
    return para

def h2(text, color=SLATE):
    para = doc.add_paragraph()
    run = para.add_run(text)
    run.font.size = Pt(13); run.font.bold = True; run.font.color.rgb = color
    para.paragraph_format.space_before = Pt(10); para.paragraph_format.space_after = Pt(4)
    return para

def bullet(text, color=SLATE, marker_color=EMERALD):
    para = doc.add_paragraph(style="List Bullet")
    run = para.add_run(text)
    run.font.size = Pt(10.5); run.font.color.rgb = color
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.line_spacing = 1.25
    return para

# ── COVER ───────────────────────────────────────────────────────────────────
# Top brand bar (a 1-cell shaded table acting as a banner)
banner = doc.add_table(rows=1, cols=1)
banner.autofit = False
cell = banner.rows[0].cells[0]
cell.width = Cm(16.5)
shade(cell, "0F172A")
set_cell_margins(cell, top=240, bottom=240, left=240, right=240)
# clear default empty para
cell.text = ""
para = cell.paragraphs[0]
run = para.add_run("AutoHire")
run.font.size = Pt(28); run.font.bold = True; run.font.color.rgb = RGBColor(0xFF,0xFF,0xFF)
para2 = cell.add_paragraph()
r2 = para2.add_run("AI Job Shortlist Report")
r2.font.size = Pt(13); r2.font.color.rgb = RGBColor(0xCB,0xD5,0xE1)

# candidate block
p("", space_after=14)
p(PROFILE["name"], size=20, bold=True, color=SLATE, space_after=2)
p(PROFILE["headline"], size=12, color=MUTED, space_after=2)
p(f"{PROFILE['location']}  ·  {PROFILE['experienceYears']} years experience  ·  Generated {GEN_DATE}",
  size=10.5, color=MUTED, space_after=14)

# stats table (2x3)
elig = [j for j in JOBS if j["eligible"]]
strong = [j for j in JOBS if j["recommendation"] == "Strong match"]
apply_c = [j for j in JOBS if j["recommendation"] == "Apply"]
stats = [
    ("Jobs evaluated", str(len(JOBS)), SLATE),
    ("Eligible matches", str(len(elig)), EMERALD if elig else MUTED),
    ("Strong matches", str(len(strong)), EMERALD if strong else MUTED),
    ("Apply recommendation", str(len(apply_c)), NAVY),
    ("Not eligible (correctly rejected)", str(len(JOBS) - len(elig)), MUTED),
    ("Generated", GEN_DATE, MUTED),
]
st = doc.add_table(rows=2, cols=3)
st.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, (label, val, color) in enumerate(stats):
    r, c = divmod(i, 3)
    cell = st.rows[r].cells[c]
    shade(cell, "F1F5F9")
    set_cell_margins(cell, top=120, bottom=120, left=160, right=160)
    cell.text = ""
    p1 = cell.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rv = p1.add_run(val); rv.font.size = Pt(18); rv.font.bold = True; rv.font.color.rgb = color
    p2 = cell.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rl = p2.add_run(label); rl.font.size = Pt(9); rl.font.color.rgb = MUTED

p("", space_after=8)
p("This shortlist is your human review gate. Nothing was auto-applied. Every eligible match below "
  "includes the original posting link — open it and verify on the source site before you act.",
  size=10.5, italic=True, color=MUTED)

# page break to main content
doc.add_page_break()

# ── 1. How to use ───────────────────────────────────────────────────────────
h1("1. How to use this shortlist")
p("Read the eligible matches in Section 2 first — these are the only roles the AI judged to be in your "
  "actual function (BPO / Contact Center / CX operations / Business Transformation) at Director level or "
  "above. For each, the match score reflects real evidence, not keyword overlap. Open the original "
  "posting using the link provided, verify the role still exists on the source site, and only then decide "
  "to apply.")
p("Section 3 lists every other role that was reviewed and rejected, with the reason. This is deliberate: "
  "the previous version of this tool inflated specialist 'Director' titles to 90%+. This one does not. "
  "Roles like HR Director, PR Director, Support Engineering Director and Market Access Director are "
  "shown as rejected because they are not your function — even though the title says 'Director'.")

# ── 2. Eligible matches (detailed) ──────────────────────────────────────────
h1("2. Your eligible matches")
if not elig:
    p("No eligible matches in this run. See Section 3 for the reviewed-and-rejected roles, and ask for a "
      "fresh run with adjusted search terms if needed.", color=MUTED, italic=True)
for j in elig:
    h2(f"#{j['rank']}  {j['company']} — {j['title']}")
    # meta table
    mt = doc.add_table(rows=4, cols=2)
    mt.autofit = False
    meta_rows = [
        ("Match score", f"{j['matchScore']} / 100  ({j['recommendation']})"),
        ("Confidence", f"{j['confidence']} — {j['confidenceReason']}"),
        ("Role family", j['roleFamilyActual']),
        ("Location", j['locationHint'] or 'not stated in posting'),
    ]
    for i, (k, v) in enumerate(meta_rows):
        c0 = mt.rows[i].cells[0]; c1 = mt.rows[i].cells[1]
        c0.width = Cm(3.6); c1.width = Cm(12.5)
        shade(c0, "F1F5F9")
        set_cell_margins(c0); set_cell_margins(c1)
        c0.text = ""; c1.text = ""
        rk = c0.paragraphs[0].add_run(k); rk.font.bold = True; rk.font.size = Pt(10); rk.font.color.rgb = MUTED
        rv = c1.paragraphs[0].add_run(v); rv.font.size = Pt(10); rv.font.color.rgb = SLATE
    p("", space_after=4)
    # summary
    p("Summary", size=11, bold=True, color=MUTED, space_after=2)
    p(j['summary'], size=10.5, color=SLATE, space_after=8)
    # scores as a small table
    p("Fitment dimensions", size=11, bold=True, color=MUTED, space_after=2)
    dims = [("Role fit","roleFit"),("Responsibility fit","responsibilityFit"),
            ("Seniority fit","seniorityFit"),("Experience fit","experienceFit"),
            ("Industry fit","industryFit")]
    dt = doc.add_table(rows=1, cols=len(dims))
    dt.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = dt.rows[0].cells
    for i,(lbl,_) in enumerate(dims):
        shade(hdr[i], "1D4ED8"); set_cell_margins(hdr[i])
        hdr[i].text = ""
        rr = hdr[i].paragraphs[0].add_run(lbl)
        rr.font.bold = True; rr.font.size = Pt(9); rr.font.color.rgb = RGBColor(0xFF,0xFF,0xFF)
        hdr[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    row = dt.add_row().cells
    for i,(_,key) in enumerate(dims):
        v = int(j['scores'].get(key, 0) or 0)
        band = "047857" if v>=80 else "1D4ED8" if v>=65 else "B45309" if v>=50 else "94A3B8"
        shade(row[i], band); set_cell_margins(row[i])
        row[i].text = ""
        rr = row[i].paragraphs[0].add_run(str(v))
        rr.font.bold = True; rr.font.size = Pt(12); rr.font.color.rgb = RGBColor(0xFF,0xFF,0xFF)
        row[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p("", space_after=6)
    # strengths
    p("Strengths", size=11, bold=True, color=EMERALD, space_after=2)
    for s in j['strengths']:
        bullet(s)
    p("", space_after=4)
    # gaps
    p("Gaps", size=11, bold=True, color=AMBER, space_after=2)
    for g in j['gaps']:
        bullet(g, marker_color=AMBER)
    p("", space_after=4)
    # apply link
    para = doc.add_paragraph()
    rl = para.add_run("Apply / view original posting:  ")
    rl.font.size = Pt(10); rl.font.bold = True; rl.font.color.rgb = SLATE
    ru = para.add_run(j['url'])
    ru.font.size = Pt(10); ru.font.color.rgb = NAVY; ru.font.underline = True
    para.paragraph_format.space_after = Pt(12)

# ── 3. Other reviewed jobs ──────────────────────────────────────────────────
h1("3. Other reviewed jobs (correctly rejected)")
p("These roles were reviewed and judged NOT eligible — they are outside your role family even though "
  "several carry a 'Director' title. They are listed here so you can see what was rejected and why.",
  size=10.5, color=MUTED, italic=True)

inelig = [j for j in JOBS if not j["eligible"]]
cols = ["#", "Company", "Title", "Score", "Reason not eligible"]
ot = doc.add_table(rows=1, cols=len(cols))
ot.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr = ot.rows[0].cells
for i, name in enumerate(cols):
    shade(hdr[i], "0F172A"); set_cell_margins(hdr[i])
    hdr[i].text = ""
    rr = hdr[i].paragraphs[0].add_run(name)
    rr.font.bold = True; rr.font.size = Pt(9.5); rr.font.color.rgb = RGBColor(0xFF,0xFF,0xFF)
# column widths
widths = [Cm(0.9), Cm(3.4), Cm(5.0), Cm(1.4), Cm(6.0)]
for j_idx, j in enumerate(inelig, 1):
    row = ot.add_row().cells
    for i, val in enumerate([str(j['rank']), j['company'], j['title'], str(j['matchScore']), j['eligibilityReason']]):
        row[i].width = widths[i]
        set_cell_margins(row[i])
        row[i].text = ""
        rr = row[i].paragraphs[0].add_run(val)
        rr.font.size = Pt(9); rr.font.color.rgb = SLATE if i != 3 else MUTED
        if j_idx % 2 == 0:
            shade(row[i], "F8FAFC")
# repeat header on page break
tr = ot.rows[0]._tr
trPr = tr.get_or_add_trPr()
th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
for r_ in ot.rows:
    rPr = r_._tr.get_or_add_trPr()
    cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); rPr.append(cs)

# ── 4. Methodology ──────────────────────────────────────────────────────────
h1("4. How this shortlist was built")
p("Search. 38 targeted web queries across LinkedIn, Greenhouse, Lever, Ashby and Naukri, covering your "
  "role family at Director / VP / Head level in India and remote. Only individual job-posting URLs were "
  "kept; listing pages and search-result pages were discarded.")
p("Fetch. Each posting was retrieved with SSRF-safe, DNS-pinned HTTPS so a malicious host cannot redirect "
  "the fetch to a private address. The job description text was extracted from the page.")
p("Evaluate. Each job description plus your resume was sent to the AI with a strict prompt that enforces "
  "four rules the previous AutoHire violated:")
bullet("Eligibility is separate from fitment. A role is 'eligible' only if its actual day-to-day function "
       "is BPO / Contact Center / CX operations / Sales Ops / Business Transformation / P&L operations AND "
       "the seniority is Director or higher. Specialist 'Director' roles that are not actually operations "
       "(HR, PR, Support Engineering, Market Access, Clinical, Supply Chain) are marked not eligible — "
       "they cannot earn a high score by averaging.")
bullet("Evidence-based strengths. Every strength cites a fact from your resume plus a requirement from the "
       "JD. No generic praise.")
bullet("Confidence is separate from fit. A thin or vague JD gets Low confidence and the score is not "
       "inflated to compensate.")
bullet("Scoring discipline. 90–100 is reserved for near-exact matches with strong evidence. Most eligible "
       "roles land 55–78. A score of 85+ is rare and must be justified.")
p("Score. Five dimensions: Role fit (35%), Responsibility fit (25%), Seniority fit (15%), Experience fit "
  "(15%), Industry fit (10%). If a role is not eligible, the match score is capped at 25 — so a rejected "
  "role can never outrank an eligible one.")
p("Rank. Eligible jobs first, sorted by match score descending; then rejected jobs, also sorted by score. "
  "The ranking you see reflects both eligibility and fitment, not a single inflated number.")

# ── 5. Next steps ───────────────────────────────────────────────────────────
h1("5. Next steps")
p("Open the HTML tool (AutoHire.html) alongside this report — it lets you filter, expand each job's full "
  "analysis, mark status (Saved / Applying / Applied / Skipped), and click through to apply. Status "
  "changes are saved in your browser only; nothing is sent anywhere.")
p("If the eligible list is thin, ask for a fresh run with adjusted search terms (specific companies, "
  "additional markets, or a different resume from the three — Srikant, Shruti or Shakshi). The tool is "
  "designed so that swapping the resume file and re-running produces a new shortlist for that profile.")
p("What this tool will never do: auto-apply, store your resume on a server, require a login, or expose "
  "your data on a public URL. Every application decision is yours.")

out = DL / "AutoHire_Shortlist_Report.docx"
doc.save(out)
print(f"Word report -> {out}  ({out.stat().st_size:,} bytes)")
print(f"  eligible detailed: {len(elig)}")
print(f"  rejected table rows: {len(inelig)}")
