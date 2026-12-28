#!/usr/bin/env python3
"""
Make every scripts/*.py portable: replace hardcoded /home/z/my-project paths
with __file__-relative paths (ROOT = Path(__file__).resolve().parent.parent),
so the app runs from wherever the user extracts the zip.

Idempotent: safe to run repeatedly.
"""
import pathlib, re

ROOT = pathlib.Path("/home/z/my-project")
SCRIPTS = ROOT / "scripts"

# --- files where the whole line is  ROOT = Path("/home/z/my-project")  (or pathlib.Path) ---
ROOT_LINE_FILES = [
    "01_search_jobs.py", "01b_search_bpo.py", "01c_search_broad.py",
    "02_fetch_jds.py", "03_evaluate.py", "04_build_tool.py", "05_excel.py",
    "06_word.py", "08_build_v2.py", "10_tailor_resumes.py", "14_tailor_v4.py",
    "17_tailor_v5.py", "candidate_profile.py", "evaluate_candidate.py",
    "fresh_search_shruti.py", "fresh_search_shruti_round2.py", "job_search.py",
    # dev/patch tools (fixed for completeness):
    "apply_scoring_safety_patch.py", "apply_sections_patch.py", "apply_v2_patch.py",
    "sync_artifact.py",
]

# --- files with a specific hardcoded data/script path (exact old -> new) ---
SPECIFIC = {
    "16_scrub_data.py": (
        'P = Path("/home/z/my-project/data/ranked_jobs.json")',
        'P = Path(__file__).resolve().parent.parent / "data" / "ranked_jobs.json"',
    ),
    "19_trim_bullets.py": (
        'P = Path("/home/z/my-project/data/tailored_resumes.json")',
        'P = Path(__file__).resolve().parent.parent / "data" / "tailored_resumes.json"',
    ),
    "20_build_answers.py": (
        'out = Path("/home/z/my-project/data/interview_answers.json")',
        'out = Path(__file__).resolve().parent.parent / "data" / "interview_answers.json"',
    ),
    "23_merge_briefs.py": (
        'DATA = Path("/home/z/my-project/data")',
        'DATA = Path(__file__).resolve().parent.parent / "data"',
    ),
    "24_fix_cvbanner.py": (
        'p = Path("/home/z/my-project/scripts/08_build_v2.py")',
        'p = Path(__file__).resolve().parent / "08_build_v2.py"',
    ),
    "build_company_briefs.py": (
        'out_path = "/home/z/my-project/data/company_briefs_part1.json"',
        'out_path = str(Path(__file__).resolve().parent.parent / "data" / "company_briefs_part1.json")',
    ),
    "write_company_briefs_part2.py": (
        'OUT = "/home/z/my-project/data/company_briefs_part2.json"',
        'OUT = str(Path(__file__).resolve().parent.parent / "data" / "company_briefs_part2.json")',
    ),
}

def ensure_path_import(text):
    """If the replacement uses Path(...) but `from pathlib import Path` is absent, add it."""
    if "from pathlib import Path" in text or "import pathlib" in text:
        return text
    # insert after the first import line
    lines = text.splitlines(keepends=True)
    for i, ln in enumerate(lines):
        if ln.startswith("import ") or ln.startswith("from "):
            lines.insert(i + 1, "from pathlib import Path\n")
            return "".join(lines)
    return "from pathlib import Path\n" + text

changed = []
for name in ROOT_LINE_FILES:
    fp = SCRIPTS / name
    if not fp.exists():
        continue
    t = fp.read_text(encoding="utf-8")
    orig = t
    # match: ROOT = Path("/home/z/my-project")  OR  ROOT = pathlib.Path("/home/z/my-project")
    t = re.sub(
        r'ROOT\s*=\s*pathlib\.Path\("/home/z/my-project"\)',
        'ROOT = pathlib.Path(__file__).resolve().parent.parent',
        t,
    )
    t = re.sub(
        r'ROOT\s*=\s*Path\("/home/z/my-project"\)',
        'ROOT = Path(__file__).resolve().parent.parent',
        t,
    )
    if "Path(__file__)" in t and "from pathlib import Path" not in t and "import pathlib" not in t:
        t = ensure_path_import(t)
    if t != orig:
        fp.write_text(t, encoding="utf-8")
        changed.append(name)

for name, (old, new) in SPECIFIC.items():
    fp = SCRIPTS / name
    if not fp.exists():
        continue
    t = fp.read_text(encoding="utf-8")
    orig = t
    if old in t:
        t = t.replace(old, new)
    # sync_artifact uses pathlib.Path already covered above; this block handles string-path files
    if "Path(__file__)" in t and "from pathlib import Path" not in t and "import pathlib" not in t:
        t = ensure_path_import(t)
    if t != orig:
        fp.write_text(t, encoding="utf-8")
        changed.append(name)

print(f"✓ Rewrote {len(changed)} files:")
for c in changed:
    print(f"   - {c}")

# --- verify: any hardcoded /home/z/my-project left? ---
import subprocess
r = subprocess.run(["grep", "-rlE", "/home/z/my-project", "scripts/"],
                   cwd=str(ROOT), capture_output=True, text=True)
leftover = [x for x in r.stdout.strip().splitlines() if x]
print(f"\nRemaining files with /home/z/my-project: {len(leftover)}")
for x in leftover:
    print(f"   ! {x}")
