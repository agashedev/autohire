#!/usr/bin/env python3
"""Cap experience bullets per role to MAX_PER (default 10). Deterministic.
Only trims roles that exceed the cap; leaves well-sized resumes untouched."""
import json, re
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "data" / "tailored_resumes.json"
MAX_PER = 10
resumes = json.loads(P.read_text())

def cap_resume(text):
    lines = text.split("\n")
    out = []
    role_bullets = 0
    in_exp = False
    for ln in lines:
        s = ln.strip()
        # detect entering PROFESSIONAL EXPERIENCE section
        if s.startswith("### ") and "EXPERIENCE" in s.upper():
            in_exp = True
        elif s.startswith("### "):  # another section -> leave experience
            in_exp = False
            role_bullets = 0
        if in_exp and s.startswith("**") and re.search(r"(20\d\d|Present)", s):
            role_bullets = 0  # new role
        if in_exp and s.startswith("- "):
            role_bullets += 1
            if role_bullets > MAX_PER:
                continue  # skip bullets beyond the cap
        out.append(ln)
    return "\n".join(out)

changed = 0
for r in resumes:
    before = len([l for l in r["resumeText"].split("\n") if l.strip().startswith("- ")])
    new = cap_resume(r["resumeText"])
    after = len([l for l in new.split("\n") if l.strip().startswith("- ")])
    if new != r["resumeText"]:
        r["resumeText"] = new
        changed += 1
    # per-role counts after
    cur=None; cnt=0; roles=[]
    for l in new.split("\n"):
        s=l.strip()
        if s.startswith("**") and re.search(r"(20\d\d|Present)",s):
            if cur: roles.append(cnt)
            cur=s; cnt=0
        elif s.startswith("- "): cnt+=1
    if cur: roles.append(cnt)
    over=[c for c in roles if c>MAX_PER]
    print(f"#{r['rank']} {r['company'][:16]}: bullets {before}->{after} perRole={roles} overCap={over}")

P.write_text(json.dumps(resumes, indent=2, ensure_ascii=False))
print(f"\ntrimmed {changed} resume(s); cap={MAX_PER} bullets/role")
