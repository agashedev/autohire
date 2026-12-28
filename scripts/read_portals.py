#!/usr/bin/env python3
"""Read the uploaded AutoHire_Job_Portal_Inventory.xlsx and print every sheet's
rows so I can compare the user's priority portal list against what the tool
actually searches. Read-only; openpyxl does not execute macros."""
import sys
from openpyxl import load_workbook
WB = "/home/z/my-project/upload/AutoHire_Job_Portal_Inventory.xlsx"
wb = load_workbook(WB, data_only=True, read_only=True)
for ws in wb.worksheets:
    print(f"\n=== SHEET: {ws.title}  (dims {ws.max_row}x{ws.max_column}) ===")
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        cells = [str(c).strip() if c is not None else "" for c in row]
        if any(cells):
            print(f"  r{i}: {cells}")
        if i > 120:
            print("  ... (truncated)"); break
