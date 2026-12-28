#!/usr/bin/env python3
"""AutoHire launcher (v7.5.35).

Run via start-windows.bat (double-click) or directly:  python start.py

What it does (all in Python — no fragile batch logic):
  1. Makes sure .env exists and GEMINI_API_KEY is set (opens Notepad if not).
  2. If a server is already running but is an OLDER version than the local code,
     force-restarts it (graceful POST /shutdown, then taskkill on the port) so
     your fix actually takes effect — this is what was silently defeating every
     previous update (the launcher reused the old server on port 8000). If the
     running server is current, reuses it. Otherwise starts one in its own
     console window (run-server.bat on Windows); on Linux/Mac it runs detached
     with a log.
  3. Polls http://127.0.0.1:8000/api/config for up to ~20s.
  4. Prints [OK] + the config + the running version, or [FAIL] + exactly what to check.

The server itself opens the browser to AutoHire.html once it is up.
"""
import os, sys, time, json, subprocess, urllib.request, shutil
from pathlib import Path

ROOT    = Path(__file__).resolve().parent
SERVER  = ROOT / "scripts" / "server.py"
RUN_BAT = ROOT / "run-server.bat"     # Windows: visible, persistent server window
ENV     = ROOT / ".env"
EXAMPL  = ROOT / ".env.example"
LOG     = ROOT / "server.log"         # non-Windows: server stdout/stderr lands here
PORT    = 8000
BASE    = f"http://127.0.0.1:{PORT}"


def _read_key():
    """Return the GEMINI_API_KEY value from .env, or '' if missing/empty."""
    if not ENV.is_file():
        return ""
    for line in ENV.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, _, v = s.partition("=")
        if k.strip() == "GEMINI_API_KEY":
            return v.strip().strip('"').strip("'")
    return ""


def _edit_env():
    """Open .env in Notepad (Windows) so the user can paste the key."""
    if os.name == "nt":
        print("    Opening .env in Notepad ...")
        print('    Find the line  GEMINI_API_KEY=  and paste your key after the =')
        print("    (no spaces, no quotes). Then SAVE (Ctrl+S) and CLOSE Notepad.\n")
        try:
            subprocess.run(["notepad", str(ENV)])
        except Exception:
            print(f"    Could not open Notepad. Edit {ENV} by hand, then re-run.")
    else:
        print(f"    Edit {ENV}, set  GEMINI_API_KEY=your-key , then re-run this.")


def _ping():
    """True if a server is already answering on port 8000."""
    try:
        urllib.request.urlopen(f"{BASE}/ping", timeout=2).read()
        return True
    except Exception:
        return False


def _local_version():
    """Read the VERSION constant from scripts/server.py (the code we're about to run).
    Strips trailing comments so `VERSION = "7.5.20"  # note` → "7.5.20"."""
    import re
    try:
        for line in SERVER.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r'''^VERSION\s*=\s*["']?([^"'\s#]+)''', line.strip())
            if m:
                return m.group(1)
    except Exception:
        pass
    return ""


def _vparse(v):
    """Parse a dotted version into a tuple of ints for correct ordering
    (so '7.5.9' < '7.5.20', which plain string comparison gets wrong)."""
    import re
    try:
        return tuple(int(p) for p in re.findall(r'\d+', str(v)))
    except Exception:
        return ()


def _running_version():
    """Version string reported by the server already on PORT, or '' if none/no version."""
    try:
        with urllib.request.urlopen(f"{BASE}/ping", timeout=2) as r:
            return str(json.loads(r.read().decode()).get("version") or "")
    except Exception:
        return ""


def _kill_running(port):
    """Stop whatever is serving PORT. Tries graceful POST /shutdown (v7.5.25+),
    then force-kills the PID listening on the port (netstat+taskkill on Windows,
    fuser/lsof on Linux/Mac). Returns True if PORT is free afterwards."""
    try:
        urllib.request.urlopen(urllib.request.Request(f"{BASE}/shutdown", method="POST"), timeout=2).read()
    except Exception:
        pass
    time.sleep(1.0)
    if not _ping():
        return True
    if os.name == "nt":
        try:
            out = subprocess.check_output(["netstat", "-ano"], text=True, errors="replace")
            pids = set()
            for ln in out.splitlines():
                p = ln.split()
                if len(p) >= 5 and "LISTENING" in p and p[1].endswith(f":{port}"):
                    pids.add(p[-1])
            for pid in pids:
                subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
        except Exception:
            pass
    else:
        try: subprocess.run(["fuser", "-k", f"{port}/tcp"], capture_output=True)
        except Exception:
            try: subprocess.run(f"lsof -ti:{port} | xargs -r kill", shell=True, capture_output=True)
            except Exception: pass
    time.sleep(1.5)
    return not _ping()


def _start_server():
    """Start the server. Windows: own console window via run-server.bat.
    Linux/Mac: detached, output to server.log."""
    if os.name == "nt":
        # `start "title" "<path>"` opens a new window; run-server.bat ends with
        # an unconditional `pause` so the window stays open even on a crash.
        subprocess.Popen(
            ["cmd", "/c", "start", "AutoHire server - keep open", str(RUN_BAT)],
            cwd=str(ROOT),
        )
    else:
        f = open(LOG, "w")
        subprocess.Popen(
            [sys.executable, str(SERVER), "--no-browser"],
            cwd=str(ROOT),
            stdout=f, stderr=subprocess.STDOUT, start_new_session=True,
        )


def _ensure_portal_browser():
    """Install the small Playwright Python driver once; reuse installed Edge/Chrome.
    No portal credentials are requested or stored by AutoHire.
    """
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except Exception:
        print("[setup] Installing the browser-session component (one-time setup)...")
        try:
            rc = subprocess.call([sys.executable, "-m", "pip", "install", "playwright>=1.50,<2"])
            if rc != 0:
                print("[warning] Portal login windows unavailable: Playwright installation failed. Other AutoHire features remain available.")
                return False
            return True
        except Exception as e:
            print(f"[warning] Portal login windows unavailable: {e}")
            return False


def main():
    print("\n=== AutoHire launcher (v7.5.35) ===\n")

    if not SERVER.is_file():
        print(f"[error] {SERVER} not found.")
        print("        start.py must live in the AutoHire folder (next to scripts\\).")
        return 1

    # 0. prepare persistent portal browser support (best-effort; other features remain usable)
    _ensure_portal_browser()

    # 1. ensure .env exists
    if not ENV.is_file():
        if EXAMPL.is_file():
            shutil.copy(EXAMPL, ENV)
            print("[setup] Created .env from .env.example")
        else:
            print("[error] No .env.example here. Re-extract the zip.")
            return 1

    # 2. Gemini is optional: core search, saved jobs and local workflows must start
    # even when no paid/external AI key is configured.
    if not _read_key():
        print("[notice] Optional GEMINI_API_KEY is not set. Core AutoHire will start;")
        print("         AI-assisted evaluation/tailoring will show a clear unavailable state.")
        print("         You can add a key later in .env without reinstalling AutoHire.\\n")

    # 3. start the server — but force-restart if the running one is an OLDER version
    local_v = _local_version()
    running_v = _running_version()
    if running_v:
        if local_v and _vparse(running_v) < _vparse(local_v):
            print(f"[upgrade] Running server is v{running_v}, local code is v{local_v} — the old server would ignore the fix.")
            print(f"[upgrade] Stopping the old server so the new code can take over ...")
            if _kill_running(PORT):
                print(f"[start] Old server stopped. Launching v{local_v} ...")
                _start_server()
            else:
                print(f"\n[action] Could NOT stop the old server automatically.")
                print(f"         1. Find the window titled 'AutoHire server - keep open' and close it (or press Ctrl+C in it).")
                print(f"         2. Then re-run start-windows.bat.")
                print(f"         (Until you do, you'll keep hitting the old v{running_v} server.)\n")
        else:
            print(f"[notice] Server already running (v{running_v}) — reusing it.\n")
    else:
        print(f"[start] Launching the server in its own window ({BASE}) ...")
        _start_server()

    # 4. poll /api/config (up to ~20s)
    print(f"[check] Waiting for the server (up to ~20s) ...\n")
    cfg = None
    for i in range(1, 11):
        time.sleep(2)
        try:
            with urllib.request.urlopen(f"{BASE}/api/config", timeout=2) as r:
                cfg = json.loads(r.read().decode())
                print(f"   try {i:>2}/10: server responded.")
                break
        except Exception:
            print(f"   try {i:>2}/10: not up yet ...")

    # 5. verdict
    if cfg:
        rv = _running_version()
        print(f"\n[OK] Server is running on {BASE}" + (f"   (v{rv})" if rv else ""))
        print(f"     /api/config -> {json.dumps(cfg)}")
        if local_v and rv and _vparse(rv) < _vparse(local_v):
            print(f"\n[WARNING] Running server reports v{rv}, but the local code is v{local_v}.")
            print(f"          The restart did NOT take effect. Close the 'AutoHire server' window + re-run.")
        ks = str(cfg.get("gemini_api_key", ""))
        if ks.lower().startswith("set"):
            print("\n     The browser should be opening to AutoHire.html.")
            print("     You can close THIS window. Keep the 'AutoHire server' window open.")
        else:
            print(f"\n     The key is NOT SET. Edit {ENV}, fill GEMINI_API_KEY, then close")
            print("     the server window and re-run this launcher.")
        return 0
    else:
        print(f"\n[FAIL] Server did not come up within ~20s.")
        print("       Check the 'AutoHire server' window for an error. If it closed")
        print("       instantly, open a cmd window in this folder and run:")
        print("         python scripts\\server.py")
        if os.name != "nt" and LOG.is_file():
            print("\n--- server.log (last 15 lines) ---")
            for ln in LOG.read_text(errors="replace").splitlines()[-15:]:
                print("   " + ln)
        return 1


if __name__ == "__main__":
    sys.exit(main())
