#!/usr/bin/env python3
"""Scrub ranked_jobs.json — fix the two accuracy/voice issues EVERYWHERE.

Issue 1 (personal voice): "excellent match for Srikant Kollu's ... his background"
  -> "excellent match for your ... your background". The tool talks to ONE user.

Issue 2 (21+ years single-sector): "21+ years of BPO operations leadership
  experience" -> "21+ years across BPO, BFSI, Insurance, Travel & Hospitality,
  Digital Marketing, Recruitment & Staffing and NBFC operations".

Applied to every candidate-rationale text field (summary, reasoning,
recommendation, strengths, gaps) on every job — not just one place.
"""
import json, re
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "data" / "ranked_jobs.json"
jobs = json.loads(P.read_text())

MULTI = ("21+ years across BPO, BFSI, Insurance, Travel & Hospitality, "
         "Digital Marketing, Recruitment & Staffing and NBFC operations")

# name -> you/your (personal voice; possessive only, to preserve verb agreement)
NAME_REPL = [
    (re.compile(r"\bSrikant Kollu's\b"), "your"),
    (re.compile(r"\bSrikant Kollu\b"),   "you"),
    (re.compile(r"\bSrikant's\b"),       "your"),
    (re.compile(r"\bSrikant\b"),         "you"),
    (re.compile(r"\bhis\b"),             "your"),   # candidate-rationale fields
]

# 21+ years <single-sector BPO/contact-center qualifier> -> multi-sector
# catches: "21+ years of BPO operations leadership experience",
# "21+ years in BPO & Contact Center operations", "21+ years leading BPO/
# contact center operations", "21+ years as a Director in BPO/Contact Center
# operations", "21+ years of experience in BPO and contact center operations",
# "21+ years in BPO operations", etc.
YR_BPO = re.compile(
    r"21\+?\s*years?\s+"
    r"(?:of\s+(?:experience\s+(?:in\s+)?|experience\s+)?|in\s+|leading\s+|as a Director in\s+)?"
    r"BPO\s*(?:[/&,\s]+(?:and\s+)?(?:Contact Center|contact center)\s*)?"
    r"operations(?:\s+(?:leadership\s+)?(?:experience|management))?",
    re.I)

def scrub_str(s):
    if not isinstance(s, str): return s
    for pat, rep in NAME_REPL:
        s = pat.sub(rep, s)
    # only rewrite single-sector framings (skip any that already say "across")
    def repl(m):
        return MULTI
    s = YR_BPO.sub(repl, s)
    # tidy double spaces from replacements
    s = re.sub(r" {2,}", " ", s)
    return s

FIELDS = ("summary", "reasoning", "recommendation")
LIST_FIELDS = ("strengths", "gaps")

changed = 0
for j in jobs:
    for f in FIELDS:
        if f in j and isinstance(j[f], str):
            new = scrub_str(j[f])
            if new != j[f]: j[f] = new; changed += 1
    for f in LIST_FIELDS:
        if f in j and isinstance(j[f], list):
            for i, item in enumerate(j[f]):
                if isinstance(item, str):
                    new = scrub_str(item)
                    if new != item: j[f][i] = new; changed += 1

P.write_text(json.dumps(jobs, indent=2, ensure_ascii=False))

# verify
jobs2 = json.loads(P.read_text())
leftover_name = sum(1 for j in jobs2 for f in FIELDS+LIST_FIELDS
                    for s in ([j[f]] if isinstance(j.get(f),str) else j.get(f,[]))
                    if isinstance(s,str) and re.search(r"\bSrikant\b", s))
leftover_21bpo = sum(1 for j in jobs2 for f in FIELDS+LIST_FIELDS
                     for s in ([j[f]] if isinstance(j.get(f),str) else j.get(f,[]))
                     if isinstance(s,str) and YR_BPO.search(s))
print(f"scrubbed {changed} fields across {len(jobs)} jobs")
print(f"leftover 'Srikant' refs: {leftover_name}  |  leftover single-sector 21yr-BPO: {leftover_21bpo}")
print("\n=== TaskUs summary (after scrub) ===")
t = [j for j in jobs2 if j["rank"]==1][0]
print(t.get("summary","")[:280])
