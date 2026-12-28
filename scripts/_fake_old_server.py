#!/usr/bin/env python3
"""Fake OLD server (v7.5.10) for the force-restart test. Responds to /ping with
an OLD version + /api/config, but has NO /shutdown endpoint (like the user's real
v7.5.18) — so the launcher must fall back to force-killing the PID on the port.
This is the exact trap the user was in: an old server on port 8000 that ignores
every update."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ping":
            body = json.dumps({"ok": True, "server": "AutoHire companion", "version": "7.5.10", "lastFetch": ""}).encode()
        elif self.path == "/api/config":
            body = json.dumps({"zai_api_key": "set (40 chars)", "zai_api_url": "https://api.z.ai", "zai_model": "glm-4.6"}).encode()
        else:
            self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        # NO /shutdown (mirrors v7.5.18) — forces the launcher to use taskkill/fuser.
        self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers()
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8000), H).serve_forever()
