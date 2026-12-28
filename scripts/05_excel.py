#!/usr/bin/env python3
"""AutoHire v1 — Step 5: generate the Excel shortlist report.

Sheets:
  1. Shortlist       — all ranked jobs, color-coded by recommendation
  2. Eligible Matches — only the eligible ones, full detail incl. strengths/gaps
  3. Methodology     — how jobs were found/evaluated, scoring discipline
"""
import json, datetime
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DL = ROOT / "download"
DL.mkdir(exist_ok=True)

JOBS = json.loads((DATA / "ranked_jobs.json").read_text())
PROFILE = json.loads((DATA / "profile_srikant.json").read_text())
GEN_DATE = datetime.date.today().isoformat()

# ── styles ──────────────────────────────────────────────────────────────────
NAVY = "1D4ED8"; NAVY_FILL = PatternFill("solid", fgColor=NAVY)
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(name="Calibri", bold=True, color="0F172A", size=16)
SUB_FONT = Font(name="Calibri", color="64748B", size=10, italic=True)
BODY_FONT = Font(name="Calibri", color="0F172A", size=10)
LINK_FONT = Font(name="Calibri", color="1D4ED8", size=10, underline="single")
THIN = Side(style="thin", color="E2E8F0")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center")
LEFT = Alignment(horizontal="left", vertical="top", wrap_text=True)

REC_FILL = {
    "Strong match": PatternFill("solid", fgColor="D1FAE5"),
    "Apply":        PatternFill("solid", fgColor="DBEAFE"),
    "Consider":     PatternFill("solid", fgColor="FEF3C7"),
    "Skip":         PatternFill("solid", fgColor="F1F5F9"),
}
REC_FONT = {
    "Strong match": Font(name="Calibri", bold=True, color="047857", size=10),
    "Apply":        Font(name="Calibri", bold=True, color="1D4ED8", size=10),
    "Consider":     Font(name="Calibri", bold=True, color="B45309", size=10),
    "Skip":         Font(name="Calibri", color="64748B", size=10),
}

wb = Workbook()
wb.properties.creator = "AutoHire"

# ── Sheet 1: Shortlist ──────────────────────────────────────────────────────
ws = wb.active
ws.title = "Shortlist"
# Title block
ws["A1"] = "AutoHire — Job Shortlist"
ws["A1"].font = TITLE_FONT
ws["A2"] = f"Candidate: {PROFILE['name']} · {PROFILE['headline']} · {PROFILE['location']} · Generated {GEN_DATE}"
ws["A2"].font = SUB_FONT
elig = [j for j in JOBS if j["eligible"]]
ws["A3"] = f"Total jobs evaluated: {len(JOBS)}  |  Eligible matches: {len(elig)}  |  Strong matches: {sum(1 for j in JOBS if j['recommendation']=='Strong match')}"
ws["A3"].font = SUB_FONT
ws.row_dimensions[1].height = 22
ws.row_dimensions[2].height = 16
ws.row_dimensions[3].height = 16

HEADERS = ["Rank", "Eligible", "Recommendation", "Match Score", "Confidence",
           "Company", "Title", "Role Family (actual)", "Location",
           "Why (in)eligible", "Apply URL"]
HEADER_ROW = 5
for c, h in enumerate(HEADERS, 1):
    cell = ws.cell(row=HEADER_ROW, column=c, value=h)
    cell.font = HEADER_FONT
    cell.fill = NAVY_FILL
    cell.alignment = CENTER
    cell.border = BORDER

for i, j in enumerate(JOBS):
    r = HEADER_ROW + 1 + i
    row_vals = [
        j["rank"], "Yes" if j["eligible"] else "No",
        j["recommendation"], j["matchScore"], j["confidence"],
        j["company"], j["title"], j["roleFamilyActual"],
        j["locationHint"] or "—",
        j["eligibilityReason"], j["url"],
    ]
    for c, v in enumerate(row_vals, 1):
        cell = ws.cell(row=r, column=c, value=v)
        cell.border = BORDER
        cell.alignment = LEFT if c >= 6 else CENTER
        cell.font = BODY_FONT
    # color the recommendation cell
    rec_cell = ws.cell(row=r, column=3)
    rec_cell.fill = REC_FILL.get(j["recommendation"], PatternFill())
    rec_cell.font = REC_FONT.get(j["recommendation"], BODY_FONT)
    rec_cell.alignment = CENTER
    # color the eligible cell
    elig_cell = ws.cell(row=r, column=2)
    elig_cell.fill = PatternFill("solid", fgColor="D1FAE5") if j["eligible"] else PatternFill("solid", fgColor="FEE2E2")
    elig_cell.font = Font(name="Calibri", bold=True, size=10,
                          color="047857" if j["eligible"] else "B91C1C")
    elig_cell.alignment = CENTER
    # score cell color
    sc = ws.cell(row=r, column=4)
    band = j["scoreBand"]
    sc.fill = PatternFill("solid", fgColor={"strong":"047857","good":"1D4ED8","ok":"B45309","low":"94A3B8"}[band])
    sc.font = Font(name="Calibri", bold=True, color="FFFFFF", size=10)
    sc.alignment = CENTER
    # URL as hyperlink
    url_cell = ws.cell(row=r, column=11)
    url_cell.hyperlink = j["url"]
    url_cell.value = "Open posting →"
    url_cell.font = LINK_FONT
    url_cell.alignment = LEFT

# column widths
widths = [6, 10, 16, 12, 12, 22, 38, 30, 16, 50, 18]
for c, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(c)].width = w
ws.freeze_panes = "A6"
ws.auto_filter.ref = f"A{HEADER_ROW}:{get_column_letter(len(HEADERS))}{HEADER_ROW+len(JOBS)}"

# ── Sheet 2: Eligible Matches (full detail) ─────────────────────────────────
ws2 = wb.create_sheet("Eligible Matches")
ws2["A1"] = "Eligible Matches — Full Detail"
ws2["A1"].font = TITLE_FONT
ws2["A2"] = f"Roles that passed the role-family gate for {PROFILE['name']}. Review each before applying."
ws2["A2"].font = SUB_FONT
ws2.row_dimensions[1].height = 22

r = 4
if not elig:
    ws2["A4"] = "No eligible matches in this run."
    ws2["A4"].font = BODY_FONT
for j in elig:
    # one block per job
    ws2.cell(row=r, column=1, value=f"#{j['rank']}  {j['company']} — {j['title']}").font = Font(name="Calibri", bold=True, size=13, color="0F172A")
    ws2.cell(row=r, column=1).fill = PatternFill("solid", fgColor="DBEAFE")
    ws2.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    r += 1
    meta = [
        ("Match score", f"{j['matchScore']} / 100"),
        ("Recommendation", j["recommendation"]),
        ("Confidence", f"{j['confidence']} — {j['confidenceReason']}"),
        ("Role family", j["roleFamilyActual"]),
        ("Location", j["locationHint"] or "not stated in posting"),
        ("Apply URL", j["url"]),
    ]
    for k, v in meta:
        ws2.cell(row=r, column=1, value=k).font = Font(name="Calibri", bold=True, size=10, color="64748B")
        ws2.cell(row=r, column=1).alignment = LEFT
        c = ws2.cell(row=r, column=2, value=v)
        c.font = BODY_FONT; c.alignment = LEFT
        if k == "Apply URL":
            c.hyperlink = v; c.font = LINK_FONT
        ws2.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
        r += 1
    # scores
    ws2.cell(row=r, column=1, value="Fitment dimensions").font = Font(name="Calibri", bold=True, size=10, color="64748B")
    r += 1
    for dim in ["roleFit","seniorityFit","responsibilityFit","industryFit","experienceFit"]:
        lbl = {"roleFit":"Role fit","seniorityFit":"Seniority","responsibilityFit":"Responsibility","industryFit":"Industry","experienceFit":"Experience"}[dim]
        ws2.cell(row=r, column=1, value=lbl).font = BODY_FONT
        ws2.cell(row=r, column=1).alignment = LEFT
        sc = ws2.cell(row=r, column=2, value=int(j["scores"].get(dim, 0) or 0))
        sc.font = BODY_FONT; sc.alignment = LEFT
        ws2.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
        r += 1
    # summary
    ws2.cell(row=r, column=1, value="Summary").font = Font(name="Calibri", bold=True, size=10, color="64748B")
    r += 1
    c = ws2.cell(row=r, column=1, value=j["summary"]); c.font = BODY_FONT; c.alignment = LEFT
    ws2.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    ws2.row_dimensions[r].height = 48
    r += 1
    # strengths
    ws2.cell(row=r, column=1, value="Strengths").font = Font(name="Calibri", bold=True, size=10, color="047857")
    r += 1
    for s in j["strengths"]:
        c = ws2.cell(row=r, column=1, value="• " + s); c.font = BODY_FONT; c.alignment = LEFT
        ws2.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        ws2.row_dimensions[r].height = max(16, 14*(1+len(s)//90))
        r += 1
    # gaps
    ws2.cell(row=r, column=1, value="Gaps").font = Font(name="Calibri", bold=True, size=10, color="B45309")
    r += 1
    for g in j["gaps"]:
        c = ws2.cell(row=r, column=1, value="• " + g); c.font = BODY_FONT; c.alignment = LEFT
        ws2.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
        ws2.row_dimensions[r].height = max(16, 14*(1+len(g)//90))
        r += 1
    r += 2  # gap between jobs

ws2.column_dimensions["A"].width = 24
for col in ["B","C","D","E","F"]:
    ws2.column_dimensions[col].width = 18

# ── Sheet 3: Methodology ────────────────────────────────────────────────────
ws3 = wb.create_sheet("Methodology")
ws3["A1"] = "How this shortlist was built"
ws3["A1"].font = TITLE_FONT
ws3.column_dimensions["A"].width = 100
method = [
    "",
    "1. Search — 38 targeted web queries (LinkedIn, Greenhouse, Lever, Ashby, Naukri) covering",
    "   the candidate's role family: BPO / Contact Center / Customer Experience / Business",
    "   Transformation / Operations leadership at Director/VP/Head level, India + remote.",
    "   Only individual job-posting URLs were kept; listing pages were discarded.",
    "",
    "2. Fetch — each posting was retrieved with SSRF-safe, DNS-pinned HTTPS. The job",
    "   description text was extracted from the page.",
    "",
    "3. Evaluate — each JD + the candidate's resume was sent to the AI with a strict system",
    "   prompt that enforces:",
    "     • ELIGIBILITY IS SEPARATE FROM FITMENT. A role is 'eligible' only if its actual",
    "       day-to-day function is in the candidate's role family (BPO/Contact Center/CX ops,",
    "       Sales Ops, Business Transformation, P&L operations) AND seniority is Director+.",
    "       Specialist 'Director' roles that aren't actually ops (HR Director, PR Director,",
    "       Support Engineering Director, Market Access Director, Clinical Director) are",
    "       marked NOT eligible — they cannot earn a high score by averaging.",
    "     • EVIDENCE-BASED STRENGTHS — every strength cites a resume fact + a JD requirement.",
    "     • CONFIDENCE IS SEPARATE FROM FIT — thin or vague JDs get Low confidence and the",
    "       score is NOT inflated to compensate.",
    "     • SCORING DISCIPLINE — 90-100 is reserved for near-exact matches with strong",
    "       evidence. Most eligible roles land 55-78.",
    "",
    "4. Score — five dimensions: Role fit (35%), Responsibility fit (25%), Seniority fit (15%),",
    "   Experience fit (15%), Industry fit (10%). If not eligible, matchScore is capped at 25.",
    "",
    "5. Rank — eligible jobs first (by matchScore desc), then ineligible (by score desc).",
    "",
    "What this tool does NOT do:",
    "     • It never auto-applies. Every Apply click opens the original posting for your review.",
    "     • It does not store your resume on any server. The resume lives only in the data file.",
    "     • It does not require login, a database, or a public URL.",
    "",
    f"Generated {GEN_DATE} for {PROFILE['name']} ({PROFILE['headline']}).",
]
for i, line in enumerate(method, start=2):
    c = ws3.cell(row=i, column=1, value=line)
    c.font = Font(name="Calibri", size=10, color="0F172A" if line and not line.startswith("     ") else "475569")
    c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

out = DL / "AutoHire_Shortlist.xlsx"
wb.save(out)
print(f"Excel report -> {out}  ({out.stat().st_size:,} bytes)")
print(f"  Sheet 1 'Shortlist': {len(JOBS)} rows")
print(f"  Sheet 2 'Eligible Matches': {len(elig)} detailed")
print(f"  Sheet 3 'Methodology': {len(method)} lines")
