#!/usr/bin/env python3
"""Verify all v7.5.21 fixes are present in the built zip + run E2E."""
import subprocess, zipfile, re, sys
Z = "/home/z/my-project/download/AutoHire-v7.5.21.zip"

def rd(path):
    with zipfile.ZipFile(Z) as z:
        try: return z.read(path).decode("utf-8", "replace")
        except KeyError: return ""

checks = [
    ("_load_env override (os.environ[k]=v)",      "AutoHire/scripts/server.py",         "os.environ[k] = v"),
    ("/api/validate-key endpoint",                 "AutoHire/scripts/server.py",         "/api/validate-key"),
    ("validate_zai_key() in engine",               "AutoHire/scripts/candidate_profile.py","def validate_zai_key"),
    ("/api/config key fingerprint (ends {_fp})",   "AutoHire/scripts/server.py",         "ends {_fp}"),
    ("HTML Validate button (#validate-key-btn)",   "AutoHire/download/AutoHire.html",    "validate-key-btn"),
    ("HTML auto-runs validateKey on load",         "AutoHire/download/AutoHire.html",    "addEventListener('load',validateKey)"),
    ("08_build_v2.py source patched",              "AutoHire/scripts/08_build_v2.py",    "validate-key-btn"),
    ("v7.5.20 force-restart (_kill_running)",      "AutoHire/start.py",                  "_kill_running"),
    ("v7.5.20 version stamp (VERSION=7.5.20)",     "AutoHire/scripts/server.py",         'VERSION = "7.5.20"'),
    ("v7.5.19 concurrent search (ThreadPool)",     "AutoHire/scripts/job_search.py",     "ThreadPoolExecutor"),
    ("v7.5.19 25s timeout carried",                "AutoHire/scripts/candidate_profile.py","timeout=25"),
]
print("=== v7.5.21 fix presence ===")
all_ok = True
for label, path, needle in checks:
    n = rd(path).count(needle)
    ok = n >= 1
    all_ok = all_ok and ok
    print(f"  {'OK ' if ok else 'MISS'}  {label}: {n}")

with zipfile.ZipFile(Z) as z:
    names = z.namelist()
print(f"  {'OK ' if 'AutoHire/PATCH-NOTES-v7.5.21.md' in names else 'MISS'}  PATCH-NOTES-v7.5.21.md in zip")
print(f"  README banner: {rd('AutoHire/README.md').splitlines()[0][:75] if rd('AutoHire/README.md') else '(missing)'}")
print(f"\nall fixes present: {all_ok}")

print("\n=== E2E 27/27 against v7.5.21 ===")
e2e = open("/home/z/my-project/scripts/run_e2e_v7513.py").read().replace("AutoHire-v7.5.12-Corrected-Source.zip", "AutoHire-v7.5.21.zip")
open("/tmp/run_e2e_v7521.py", "w").write(e2e)
r = subprocess.run(["python3", "/tmp/run_e2e_v7521.py"], capture_output=True, text=True, timeout=240)
print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:])
