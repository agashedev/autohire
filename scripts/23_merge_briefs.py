#!/usr/bin/env python3
"""Merge data/company_briefs_part{1,2,3}.json into data/company_briefs.json
keyed by lowercased company name (for O(1) lookup in renderPrep)."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
merged = {}
for p in ["company_briefs_part1.json", "company_briefs_part2.json", "company_briefs_part3.json"]:
    fp = DATA / p
    if not fp.exists():
        print(f"  missing {p}")
        continue
    for entry in json.loads(fp.read_text()):
        key = entry.get("company", "").strip().lower()
        if key:
            merged[key] = entry
        else:
            print("  skipped entry with empty company name")

out = DATA / "company_briefs.json"
out.write_text(json.dumps(merged, indent=2, ensure_ascii=False))
print(f"merged {len(merged)} company briefs -> {out}")
for k, v in merged.items():
    gaps = [f for f in ["culture", "scope", "recruitment_process", "salary_structure"]
            if "not publicly available" in (v.get(f, "") or "").lower() or not v.get(f)]
    print(f"  - {v['company']}: {'OK' if not gaps else 'gaps: ' + ', '.join(gaps)}")
