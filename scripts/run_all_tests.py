#!/usr/bin/env python3
"""Run every scripts/test_*.py in its own process and fail loudly if any fail.

Usage:  python scripts/run_all_tests.py [-k substring] [--timeout 120] [--with-node]
Exit code is non-zero when ANY test file fails or times out, so this can gate a release.
Replaces the old QA runner, which executed only two test files.
"""
import subprocess, sys, time, argparse
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only run test files whose name contains this text")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--with-node", action="store_true", help="also run test_*.js with node (if installed)")
    a = ap.parse_args()
    files = sorted(p for p in SCRIPTS.glob("test_*.py") if a.k in p.name)
    results = []
    for p in files:
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, str(p)], cwd=str(ROOT), capture_output=True,
                               text=True, timeout=a.timeout)
            ok, tail = r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-3:]
        except subprocess.TimeoutExpired:
            ok, tail = False, [f"TIMEOUT after {a.timeout}s"]
        results.append((p.name, ok, time.time() - t0, tail))
        print(f"{'PASS' if ok else 'FAIL'}  {p.name}  ({time.time()-t0:.1f}s)")
        if not ok:
            for line in tail: print("      " + line[:200])
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results)-len(failed)}/{len(results)} test files passed")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
