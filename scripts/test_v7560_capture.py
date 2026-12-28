"""v7.5.60 - capture of the page the user is looking at in their own signed-in portal window (opt-in, throttled)."""
import os, sys, json, time, socket, subprocess, threading, tempfile, unittest, urllib.request, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import alert_import as al
from pathlib import Path

LIST = {"url": "https://www.linkedin.com/jobs/search/?keywords=operations", "items": [
    {"href": "https://www.linkedin.com/jobs/view/3456789012/?refId=abc", "title": "Head of Customer Operations",
     "card": "Head of Customer Operations\nLenskart\nGurugram, Haryana, India (Hybrid)\nActively hiring\n2 days ago\nEasy Apply"},
    {"href": "https://www.naukri.com/job-listings-vp-service-delivery-globex-noida-12-to-18-years-120626001234", "title": "VP Service Delivery",
     "card": "VP Service Delivery\nGlobex Solutions\n12-18 Yrs\n₹ Not disclosed\nNoida, Delhi / NCR\n5 days ago"},
    {"href": "https://www.linkedin.com/help/linkedin", "title": "Help Center", "card": "Help Center"},
    {"href": "https://www.linkedin.com/jobs/view/3456789012/?refId=zzz", "title": "Head of Customer Operations", "card": "dup"}], "detail": None}
DETAIL = {"url": "https://www.linkedin.com/jobs/view/999/", "items": [], "detail": {"url": "https://www.linkedin.com/jobs/view/999/", "title": "Director Operations",
          "text": "Director Operations\nAcme Corp\nHyderabad, Telangana\n" + "Lead the operations function and own SLAs, P&L and client governance. " * 12}}

class Parse(unittest.TestCase):
    def test_list_page(self):
        rows = al.parse_capture(LIST, "linkedin")
        self.assertEqual([r["title"] for r in rows], ["Head of Customer Operations", "VP Service Delivery"])
        a, b = rows
        self.assertEqual((a["company"], a["portal"], a["postedAt"]), ("Lenskart", "LinkedIn", "2 days ago")); self.assertIn("Gurugram", a["location"])
        self.assertEqual((b["company"], b["portal"]), ("Globex Solutions", "Naukri")); self.assertIn("Noida", b["location"]); self.assertIn("12-18 Yrs", b["snippet"])
    def test_single_job_page_keeps_full_description(self):
        rows = al.parse_capture(DETAIL, "linkedin")
        self.assertEqual(len(rows), 1); self.assertGreater(len(rows[0]["prefetchedJD"]), 400); self.assertEqual(rows[0]["company"], "Acme Corp")
    def test_later_capture_adds_description_to_known_job(self):
        al.STORE = Path(tempfile.mkdtemp()) / "i.json"
        r1 = al.parse_capture({"items": [{"href": "https://www.linkedin.com/jobs/view/999/", "title": "Director Operations", "card": "x\nAcme"}]}, "linkedin")
        al.save_imported(r1); al.save_imported(al.parse_capture(DETAIL, "linkedin"))
        self.assertGreater(len(al.load_imported()[0].get("prefetchedJD", "")), 400)

def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
def _call(port, path, body=None):
    req = urllib.request.Request(f"http://localhost:{port}{path}", data=json.dumps(body or {}).encode() if body is not None else None, headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=40); return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())

class Endpoint(unittest.TestCase):
    def _server(self, enabled):
        port = _free_port(); env = dict(os.environ, AUTOHIRE_ENABLE_PAGE_CAPTURE="1" if enabled else "0")
        srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "scripts", "server.py"), str(port), "-n"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try: urllib.request.urlopen(f"http://localhost:{port}/ping", timeout=1); return srv, port
            except Exception: time.sleep(0.3)
        srv.terminate(); self.fail("server did not start")
    def setUp(self):                                    # never destroy the user's real imported jobs when tests run in their folder
        self._store = Path(ROOT) / "data" / "imported_jobs.json"; self._bak = self._store.read_bytes() if self._store.exists() else None
    def tearDown(self):
        if self._bak is None:
            try: self._store.unlink()
            except Exception: pass
        else: self._store.write_bytes(self._bak)
        for d, n in (("portal_status", "zzcap.json"), ("portal_commands", "zzcap.json"), ("portal_captures", "zzcap.json")):
            try: (Path(ROOT) / d / n).unlink()
            except Exception: pass
    def test_disabled_by_default(self):
        srv, port = self._server(False)
        try:
            code, d = _call(port, "/api/portals/capture", {"portal": "zzcap"}); self.assertEqual(code, 403); self.assertIn("switched off", d["error"])
            self.assertFalse(_call(port, "/api/imported-jobs")[1]["captureEnabled"])
        finally: srv.terminate()
    def test_capture_roundtrip_throttle_and_closed_window(self):
        srv, port = self._server(True)
        try:
            self.assertEqual(_call(port, "/api/portals/capture", {"portal": "zzcap"})[0], 409)               # no browser window open
            sd = Path(ROOT) / "portal_status"; sd.mkdir(exist_ok=True)
            (sd / "zzcap.json").write_text(json.dumps({"portal": "zzcap", "state": "signed_in", "updatedAt": time.strftime("%Y-%m-%d %H:%M:%S")}))
            def fake_browser():                                                                            # plays the part of portal_browser.py
                cmd = Path(ROOT) / "portal_commands" / "zzcap.json"
                for _ in range(80):
                    if cmd.exists():
                        rid = json.loads(cmd.read_text())["capture"]; cmd.unlink()
                        out = Path(ROOT) / "portal_captures"; out.mkdir(exist_ok=True)
                        (out / "zzcap.json").write_text(json.dumps(dict(LIST, requestId=rid, portal="zzcap"))); return
                    time.sleep(0.25)
            th = threading.Thread(target=fake_browser); th.start()
            code, d = _call(port, "/api/portals/capture", {"portal": "zzcap"}); th.join()
            self.assertEqual(code, 200, d); self.assertEqual((d["found"], d["added"]), (2, 2))
            self.assertEqual(_call(port, "/api/portals/capture", {"portal": "zzcap"})[0], 429)              # 15 s minimum gap
            self.assertIn("zzcap", _call(port, "/api/imported-jobs")[1]["openPortals"])
        finally: srv.terminate()

if __name__ == "__main__":
    unittest.main(verbosity=1)
