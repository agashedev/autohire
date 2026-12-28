"""Every POST/GET route must answer with JSON (never drop the connection). Regression for the v7.5.64 UnboundLocalError that broke /api/validate-key."""
import os, sys, json, time, socket, subprocess, unittest, urllib.request, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Routes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); cls.port = s.getsockname()[1]; s.close()
        env = dict(os.environ, GEMINI_API_KEY="AIzaFAKE-for-tests", AUTOHIRE_ENABLE_PAGE_CAPTURE="0")
        cls.srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "scripts", "server.py"), str(cls.port), "-n"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try: urllib.request.urlopen(f"http://localhost:{cls.port}/ping", timeout=1); break
            except Exception: time.sleep(0.3)
    @classmethod
    def tearDownClass(cls): cls.srv.terminate()
    def call(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"http://localhost:{self.port}{path}", data=data if body is not None else (b"" if path.startswith("/api/validate") else None),
                                     method="POST" if (body is not None or path.startswith("/api/validate")) else "GET", headers={"Content-Type": "application/json"})
        try: r = urllib.request.urlopen(req, timeout=60); return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
    def test_validate_key_answers_json_even_when_gemini_is_unreachable(self):
        code, d = self.call("/api/validate-key"); self.assertEqual(code, 200); self.assertFalse(d["ok"]); self.assertIn(d["status"], ("network", "busy", "invalid", "quota", "error"))
    def test_all_other_routes_answer_json(self):
        for path, body, want in [("/api/assess-job", {"url": "https://x.com/j", "resumeText": "short"}, 400), ("/api/parse-resume", {"resumeText": "x"}, 400),
                                 ("/api/company-brief", {}, 400), ("/api/interview-prep", {"resumeText": "short"}, 400), ("/api/portals/capture", {"portal": "naukri"}, 403),
                                 ("/api/quick/terms", {"resumeText": "Director Operations"}, 200), ("/api/import-alerts", {"text": "no links here"}, 200)]:
            code, d = self.call(path, body); self.assertEqual(code, want, (path, code, d)); self.assertIsInstance(d, dict)
        for path in ("/ping", "/api/imported-jobs", "/api/search-sources"): self.assertEqual(self.call(path)[0], 200)

if __name__ == "__main__":
    unittest.main(verbosity=1)
