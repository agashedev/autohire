"""v7.5.52 regression checks for reported portal and workflow failures."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
html=(ROOT/"download"/"AutoHire.html").read_text(encoding="utf-8")
server=(ROOT/"scripts"/"server.py").read_text(encoding="utf-8")
launcher=(ROOT/"scripts"/"launch-windows.cmd").read_text(encoding="utf-8")
import re as _re; assert _re.search(r'VERSION = "7\.5\.\d+"', server)
assert 'playwright install chromium' in launcher.lower()
assert 'pip install' in launcher.lower() and '.venv' in launcher
assert 'String(w && (w.text||w.bullet||w.description||w)' in html
assert 'Array.isArray(j.strengths)' in html
assert 'activeIsOwn() && !!tailored' in html
assert 'repeat(5,minmax(0,1fr))' in html
assert 'portalConnect' in html and '/api/portals/open' in html
assert 'Browser did not stay open.' in server
print("v7.5.52 regression checks: PASS")
