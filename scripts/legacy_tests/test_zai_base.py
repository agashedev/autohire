#!/usr/bin/env python3
"""Verify the hardened _zai_base: normal lookup + the 'not on PATH' fallback
path (candidate search → npm prefix → npx) resolves to a real z-ai invocation."""
import sys, py_compile
py_compile.compile("/home/z/my-project/scripts/candidate_profile.py", doraise=True)
py_compile.compile("/home/z/my-project/scripts/evaluate_candidate.py", doraise=True)
print("compile OK")
sys.path.insert(0, "/home/z/my-project/scripts")
import candidate_profile as cp, shutil

# 1. normal lookup (this sandbox has z-ai on PATH)
base = cp._zai_base()
print(f"normal:  _zai_base() -> {base}")

# 2. simulate 'z-ai NOT on PATH' (the user's Windows situation) by hiding it
_real_which = shutil.which
cp.shutil.which = lambda name: None if name == "z-ai" else _real_which(name)
try:
    base2 = cp._zai_base()
    print(f"fallback: _zai_base() -> {base2}")
    assert any("z-ai" in str(x) for x in base2), "fallback didn't resolve to z-ai"
    print("FALLBACK OK: resolves z-ai even when shutil.which('z-ai') is None")
finally:
    cp.shutil.which = _real_which

# 3. confirm the argv actually runs (chat --help)
import subprocess
r = subprocess.run(cp._zai_base() + ["chat", "--help"], capture_output=True, text=True, timeout=30)
print(f"\nself-check: `z-ai chat --help` rc={r.returncode}, "
      f"stdout has 'Chat Completion' = {'Chat Completion' in r.stdout}")
