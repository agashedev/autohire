#!/usr/bin/env python3
"""
Package the AutoHire app into ONE downloadable zip with the launchers at the top,
next to scripts/ — so extracting it and double-clicking a launcher Just Works.

Output: download/AutoHire-app.zip
"""
import os, shutil, zipfile, pathlib, sys

ROOT = pathlib.Path("/home/z/my-project")
DL   = ROOT / "download"
STAGE = pathlib.Path("/tmp/autohire_stage")
PKG   = STAGE / "AutoHire"
OUT   = DL / "AutoHire-app.zip"

# ---------- 1. clean stage ----------
if STAGE.exists():
    shutil.rmtree(STAGE)
PKG.mkdir(parents=True)

def copy_tree(src, dst, ignore_dirs=(), ignore_exts=(), ignore_files=()):
    """copytree that also skips given dirs (anywhere), file extensions, and filenames."""
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    for sp in src.rglob("*"):
        rel = sp.relative_to(src)
        # skip any path component in ignore_dirs
        if any(part in ignore_dirs for part in rel.parts):
            continue
        if sp.is_dir():
            (dst / rel).mkdir(parents=True, exist_ok=True)
        elif sp.is_file():
            if sp.suffix.lower() in ignore_exts:
                continue
            if sp.name in ignore_files:
                continue
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dst / rel)

# ---------- 2. launchers at the top level ----------
for name in ("start-AutoHire.bat", "start-AutoHire.command", "start-AutoHire.sh"):
    shutil.copy2(DL / name, PKG / name)
os.chmod(PKG / "start-AutoHire.command", 0o755)
os.chmod(PKG / "start-AutoHire.sh", 0o755)

# ---------- 3. scripts/ (exclude caches, bytecode, dev/test .js, dev patch tools) ----------
copy_tree(ROOT / "scripts", PKG / "scripts",
          ignore_dirs={"__pycache__", ".eval_cache", ".taskstore"},
          ignore_exts={".pyc", ".js"},
          ignore_files={"package_app.py", "fix_portable_paths.py", "sync_artifact.py",
                        "apply_scoring_safety_patch.py", "apply_sections_patch.py",
                        "apply_v2_patch.py"})

# ---------- 4. data/ (all — source data for the app + refresh) ----------
copy_tree(ROOT / "data", PKG / "data")

# ---------- 5. download/AutoHire.html only (self-contained app page) ----------
(PKG / "download").mkdir(parents=True, exist_ok=True)
shutil.copy2(DL / "AutoHire.html", PKG / "download" / "AutoHire.html")
shutil.copy2(DL / "job-sites.html", PKG / "download" / "job-sites.html")

# ---------- 6. README / requirements / .env.example / START_HERE ----------
(PKG / "requirements.txt").write_text(
    "pdfplumber\npython-docx\nrequests\n", encoding="utf-8")

(PKG / ".env.example").write_text(
    "# AutoHire environment — OPTIONAL\n"
    "# The app server (scripts/server.py) does NOT read any environment variables.\n"
    "# It uses local SQLite at scripts/.taskstore/autohire.db (auto-created).\n"
    "#\n"
    "# Deep Match (new evaluations) and Refresh (fetch new jobs) call the `z-ai` CLI\n"
    "# via subprocess. That CLI must be installed and configured with YOUR API key\n"
    "# separately — it is not set in this file. See README.md.\n",
    encoding="utf-8")

(PKG / "START_HERE.txt").write_text(
    "AutoHire — Quick Start\n"
    "======================\n\n"
    "1. Install Python 3.9+  (https://www.python.org/downloads/)\n"
    "   On Windows, tick 'Add Python to PATH' during install.\n\n"
    "2. (Once) Install the Python packages the server needs.\n"
    "   Open a terminal IN THIS FOLDER and run:\n"
    "       pip install -r requirements.txt\n\n"
    "3. DOUBLE-CLICK the launcher for your OS:\n"
    "       macOS   ->  start-AutoHire.command\n"
    "       Linux   ->  start-AutoHire.sh\n"
    "       Windows ->  start-AutoHire.bat\n"
    "   A terminal window opens, the server starts, and your browser opens\n"
    "   to http://localhost:8000/AutoHire.html automatically.\n\n"
    "4. Use AutoHire. Close that terminal window (or Ctrl+C) to stop the server.\n\n"
    "Notes\n"
    "-----\n"
    "• macOS first time: if it says 'cannot be opened from an unidentified\n"
    "  developer', right-click the .command -> Open -> confirm. One-time only.\n"
    "• Viewing jobs, resumes, and existing data works right away.\n"
    "• Deep Match (new evaluations) and Refresh (fetch new jobs) need the\n"
    "  `z-ai` CLI installed and configured with your API key. See README.md.\n"
    "• Don't open AutoHire.html by double-clicking it directly — use the launcher.\n",
    encoding="utf-8")

(PKG / "README.md").write_text(
    "# AutoHire\n\n"
    "A local web app for senior-operations job matching, resume tailoring, and\n"
    "interview prep. Runs entirely on your machine.\n\n"
    "## Run it\n\n"
    "1. Install **Python 3.9+** (https://www.python.org/downloads/). On Windows,\n"
    "   tick **Add Python to PATH** during install.\n"
    "2. (Once) Install the server's Python dependencies — open a terminal **in this\n"
    "   folder** and run:\n"
    "   ```\n"
    "   pip install -r requirements.txt\n"
    "   ```\n"
    "3. **Double-click** the launcher for your OS:\n"
    "   - macOS: `start-AutoHire.command`\n"
    "   - Linux: `start-AutoHire.sh`\n"
    "   - Windows: `start-AutoHire.bat`\n\n"
    "   A terminal window opens, the server starts, and your browser opens to\n"
    "   <http://localhost:8000/AutoHire.html> automatically.\n"
    "4. Close that terminal window (or press Ctrl+C) to stop the server.\n\n"
    "## What works without extra setup\n\n"
    "- Browse jobs, company briefs, and tailored resumes already in the app.\n"
    "- The My Resume, CV Help, and Interview Prep tabs.\n"
    "- Uploading a resume and viewing the skill-match panel.\n\n"
    "## Deep Match & Refresh — need the `z-ai` CLI\n\n"
    "Deep Match (scoring a resume against live job descriptions) and Refresh\n"
    "(fetching fresh jobs from the web) call the **`z-ai`** command-line tool via\n"
    "subprocess. Install and configure it with **your own API key**:\n\n"
    "```\n"
    "# install the z-ai CLI (follow your provider's instructions)\n"
    "# then log in / set your API key so `z-ai function -n web_search ...` works\n"
    "z-ai --help\n"
    "```\n\n"
    "Until that's set up, Deep Match and Refresh will report that they can't reach\n"
    "the model — everything else in the app still works.\n\n"
    "## Folder layout\n\n"
    "```\n"
    "AutoHire/\n"
    "  start-AutoHire.bat / .command / .sh   <- double-click one of these\n"
    "  START_HERE.txt                        <- the short version of this file\n"
    "  requirements.txt\n"
    "  scripts/         server.py + pipeline modules + refresh.sh\n"
    "  data/            jobs, company briefs, resumes, interview answers\n"
    "  download/AutoHire.html   the app page (served by the server)\n"
    "```\n\n"
    "## Fallback (if a launcher ever misbehaves)\n\n"
    "Open a terminal in this folder and run:\n"
    "```\n"
    "python3 scripts/server.py\n"
    "```\n"
    "then open <http://localhost:8000/AutoHire.html> in your browser.\n",
    encoding="utf-8")

# ---------- 7. zip it ----------
if OUT.exists():
    OUT.unlink()
count = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in sorted(PKG.rglob("*")):
        if p.is_file():
            z.write(p, arcname=p.relative_to(STAGE))
            count += 1

size_mb = OUT.stat().st_size / (1024 * 1024)
print(f"✓ Packaged {count} files -> {OUT}")
print(f"  size: {size_mb:.1f} MB")
print(f"  top-level: {sorted(p.name for p in PKG.iterdir())}")
