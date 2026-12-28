#!/usr/bin/env python3
"""Verify start.py force-restarts an OLD server. Reproduces the user's exact trap:
an old v7.5.10 server is already on port 8000 (no /shutdown, like v7.5.18); running
start.py must detect v7.5.10 < v7.5.20, force-kill it, and start the real v7.5.20
server — instead of silently reusing the old one (which is what defeated every
previous update). Runs against the staged package layout at /tmp/ah_test/."""
import sys, time, json, subprocess, urllib.request
from pathlib import Path

SRC  = Path("/home/z/my-project")          # working tree (fake old server lives here)
PKG  = Path("/tmp/ah_test")                # staged package root (start.py at root, scripts/ beside)
PORT = 8000
BASE = f"http://127.0.0.1:{PORT}"

def ping_version():
    try:
        with urllib.request.urlopen(f"{BASE}/ping", timeout=2) as r:
            return str(json.loads(r.read().decode()).get("version") or "")
    except Exception:
        return ""

def kill_port(port):
    try: subprocess.run(["fuser", "-k", f"{port}/tcp"], capture_output=True)
    except Exception: pass
    try: subprocess.run(f"lsof -ti:{port} | xargs -r kill -9", shell=True, capture_output=True)
    except Exception: pass
    time.sleep(1)

# 0. clean slate
kill_port(PORT)
assert ping_version() == "", f"port {PORT} not free at start (version='{ping_version()}')"

# 1. start the FAKE OLD server (v7.5.10, no /shutdown — mirrors v7.5.18)
fake = subprocess.Popen([sys.executable, str(SRC / "scripts" / "_fake_old_server.py")],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
time.sleep(1.5)
v = ping_version()
assert v == "7.5.10", f"fake old server not up (got '{v}')"
print(f"[setup] fake OLD server v7.5.10 is running on :{PORT} (no /shutdown, like v7.5.18)")

# 2. run start.py from the staged package — MUST detect v7.5.10 < v7.5.20, kill, start v7.5.20
print(f"[run]   python {PKG}/start.py  (cwd={PKG}) ...")
out = subprocess.run([sys.executable, str(PKG / "start.py")], cwd=str(PKG),
                     capture_output=True, text=True, timeout=60)
print("------- start.py stdout -------")
print(out.stdout)
print("------- (end stdout) -------")
if out.returncode != 0:
    print(f"[note] start.py exit code {out.returncode} (stderr: {out.stderr[:300]})")

# 3. verify the real v7.5.20 server replaced the fake
time.sleep(2)
v = ping_version()
print(f"[check] /ping version AFTER start.py: '{v}'")
ok = True
if "upgrade" not in out.stdout.lower():
    print("FAIL: start.py did not print [upgrade]"); ok = False
if "v7.5.10" not in out.stdout:
    print("FAIL: start.py did not detect/report the old v7.5.10"); ok = False
if "v7.5.20" not in out.stdout:
    print("FAIL: start.py did not mention v7.5.20"); ok = False
if v != "7.5.20":
    print(f"FAIL: running server is v'{v}', expected v7.5.20 (force-restart did not take)"); ok = False
if ok:
    print("[PASS] start.py force-killed the old v7.5.10 server + started the real v7.5.20")

# 4. cleanup — stop the real server via /shutdown (v7.5.20 has it)
try: urllib.request.urlopen(urllib.request.Request(f"{BASE}/shutdown", method="POST"), timeout=2)
except Exception: pass
time.sleep(1.5)
kill_port(PORT)
print(f"[cleanup] port {PORT} free now: {ping_version() == ''}")
print("\n" + ("ALL FORCE-RESTART TESTS PASSED" if ok else "FORCE-RESTART TEST FAILED"))
sys.exit(0 if ok else 1)
