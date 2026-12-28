#!/usr/bin/env python3
"""Generate AutoHire-Issues-Log-v7.5.23.xlsx — the complete issues log
(14 user-raised issues, v7.5.10 → v7.5.23) as a clean reviewable spreadsheet.
Sheet 1: Issues Log (full table). Sheet 2: By Phase (summary)."""
import sys
sys.path.insert(0, "/home/z/my-project/scripts")
from issues_data import ISSUES, PHASES
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = "/home/z/my-project/download/AutoHire-Issues-Log-v7.5.23.xlsx"

wb = Workbook()
wb.properties.creator = "Z.ai"

# ---- styling tokens ----
NAVY = "1F3A5F"; LIGHT = "E8EDF3"; GREEN = "0A7733"; AMBER = "B5651D"; RED = "C33333"
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
BODY_FONT = Font(name="Calibri", size=10)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
THIN = Side(style="thin", color="BFC9D4")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

def status_color(status):
    if status.startswith("Fixed + verified") or "E2E-verified" in status: return "FF"+GREEN
    if "incomplete" in status or "user's step" in status: return "FF"+AMBER
    return "FF555555"

# ============ Sheet 1: Issues Log ============
ws = wb.active
ws.title = "Issues Log"
headers = ["Version", "Phase", "Issue raised (user symptom)", "Root cause",
           "Fix", "Key files changed", "Verification", "Status"]
ws.append(headers)
for c, _ in enumerate(headers, 1):
    cell = ws.cell(row=1, column=c)
    cell.font = HEADER_FONT; cell.fill = HEADER_FILL; cell.alignment = CENTER; cell.border = BORDER

for i, it in enumerate(ISSUES, start=2):
    row = [it["version"], it["phase"], it["issue"], it["root_cause"],
           it["fix"], it["files"], it["verification"], it["status"]]
    ws.append(row)
    for c, _ in enumerate(headers, 1):
        cell = ws.cell(row=i, column=c)
        cell.font = BODY_FONT; cell.alignment = WRAP; cell.border = BORDER
        if i % 2 == 0:
            cell.fill = PatternFill("solid", fgColor=LIGHT)
    # version bold + status colored
    ws.cell(row=i, column=1).font = Font(name="Calibri", size=10, bold=True, color="FF"+NAVY)
    sc = status_color(it["status"])
    ws.cell(row=i, column=8).font = Font(name="Calibri", size=10, bold=True, color=sc)

widths = [10, 22, 38, 42, 50, 30, 34, 22]
for c, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(c)].width = w
ws.freeze_panes = "A2"
ws.row_dimensions[1].height = 30
for i in range(2, len(ISSUES) + 2):
    ws.row_dimensions[i].height = 110
ws.auto_filter.ref = f"A1:H{len(ISSUES)+1}"

# ============ Sheet 2: By Phase ============
ws2 = wb.create_sheet("By Phase")
ws2.append(["Phase", "Versions", "Issue count"])
for c in range(1, 4):
    cell = ws2.cell(row=1, column=c)
    cell.font = HEADER_FONT; cell.fill = HEADER_FILL; cell.alignment = CENTER; cell.border = BORDER
# group by phase preserving order
seen = {}
for it in ISSUES:
    seen.setdefault(it["phase"], []).append(it["version"])
r = 2
for phase in PHASES:
    if phase not in seen:
        continue
    vers = ", ".join(seen[phase])
    ws2.append([phase, vers, len(seen[phase])])
    for c in range(1, 4):
        cell = ws2.cell(row=r, column=c)
        cell.font = BODY_FONT; cell.alignment = WRAP; cell.border = BORDER
        if r % 2 == 0:
            cell.fill = PatternFill("solid", fgColor=LIGHT)
    r += 1
# total
ws2.append(["TOTAL", "", len(ISSUES)])
for c in range(1, 4):
    cell = ws2.cell(row=r, column=c)
    cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor=NAVY); cell.alignment = CENTER; cell.border = BORDER
for col, w in zip("ABC", [34, 30, 12]):
    ws2.column_dimensions[col].width = w
ws2.freeze_panes = "A2"

wb.save(OUT)
print(f"saved: {OUT}")
print(f"sheets: {wb.sheetnames}")
print(f"issues: {len(ISSUES)} rows")
