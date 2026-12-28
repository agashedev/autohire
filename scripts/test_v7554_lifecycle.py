import pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class V7554LifecycleAndRendering(unittest.TestCase):
    def test_server_version(self):
        s=(ROOT/"scripts/server.py").read_text(encoding="utf-8")
        self.assertRegex(s, r'VERSION = \"7\.5\.\d+\"')

    def test_portal_descendants_are_killed_on_shutdown(self):
        s=(ROOT/"scripts/server.py").read_text(encoding="utf-8")
        self.assertIn('def _stop_portal_browsers():', s)
        self.assertIn('JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE', s)
        self.assertIn('_enable_kill_on_server_exit()', s)
        self.assertIn('"taskkill","/PID",str(proc.pid),"/T","/F"', s)

    def test_missing_gemini_key_does_not_block_launcher(self):
        s=(ROOT/"scripts/start.py").read_text(encoding="utf-8")
        self.assertIn('Optional GEMINI_API_KEY is not set', s)
        self.assertNotIn('if not _read_key():\n            print(f"\\n[error] GEMINI_API_KEY is still empty', s)

    def test_non_string_strengths_do_not_crash_personalizer(self):
        s=(ROOT/"download/AutoHire.html").read_text(encoding="utf-8")
        self.assertIn('if(typeof s!=="string")', s)
        self.assertIn('String(skill && (skill.name||skill.text||skill.label||skill) || "")', s)

    def test_portal_hub_opens_login_and_reads_session_status(self):
        s=(ROOT/"download/AutoHire.html").read_text(encoding="utf-8")
        self.assertIn('async function refreshPortalSessionStatus()', s)
        self.assertIn('async function openPortalLogin(id,btn)', s)
        self.assertIn("fetch('/api/portals/status'", s)
        self.assertIn("fetch('/api/portals/open'", s)
        self.assertIn('const groups=["Indian","Direct","Global"]', s)
        self.assertIn("Greenhouse employer boards", s)

    def test_sample_pool_is_marked_as_test_and_not_merged(self):
        s=(ROOT/"download/AutoHire.html").read_text(encoding="utf-8")
        self.assertIn('mode === "pool"', s)
        self.assertIn('const origin = dmLastMode === "pool" ? "from sample jobs (system test)"', s)
        self.assertIn('const added = dmLastMode === "live" ? dmMergeIntoJobs(res) : 0;', s)

if __name__ == "__main__":
    unittest.main(verbosity=2)
