import re, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
HTML=(ROOT/'download'/'AutoHire.html').read_text(encoding='utf-8')
SERVER=(ROOT/'scripts'/'server.py').read_text(encoding='utf-8')
BROWSER=(ROOT/'scripts'/'portal_browser.py').read_text(encoding='utf-8')

class PortalAndWorkflowTests(unittest.TestCase):
    def test_version_tracks_current_release(self):
        self.assertRegex(SERVER, r'VERSION = \"7\.5\.\d+\"')

    def test_live_result_gets_discovery_timestamp(self):
        self.assertIn('discoveredAt:src.discoveredAt||new Date().toISOString()', HTML)

    def test_live_result_retained_by_fresh_job_filter(self):
        self.assertIn('!Number.isFinite(Date.parse(j.discoveredAt))', HTML)

    def test_new_jobs_flow_to_both_selectors(self):
        self.assertIn('buildJobSelectors();\n  renderJobs();', HTML)
        self.assertIn('id="cv-job-select"', HTML)
        self.assertIn('id="prep-job-select"', HTML)
        self.assertIn('const elig=JOBS.filter(j=>j.eligible&&Number(j.matchScore||0)>=60)', HTML)

    def test_full_jd_is_carried_to_cv_and_prep(self):
        self.assertIn('"jdText":j.get("jdText","")', SERVER)
        self.assertIn('"jdText"', SERVER)
        self.assertIn('job.jdText', HTML)
        self.assertIn('getJdEvidenceText(j)', HTML)

    def test_cv_and_interview_use_same_job_record(self):
        self.assertIn('function renderCVHelp()', HTML)
        self.assertIn('function renderPrep()', HTML)
        self.assertIn('const j=jobByUrl(url)', HTML)
        self.assertIn('const dm=j.deepMatchResult||{}', HTML)

    def test_portal_grid_is_grouped_searchable_and_responsive(self):
        self.assertIn('portal-grid-inner', HTML)
        self.assertIn('portal-filter', HTML)
        self.assertIn('repeat(5,minmax(0,1fr))', HTML)
        self.assertIn('"Indian"', HTML)
        self.assertIn('"Global"', HTML)

    def test_stale_bundled_jobs_are_removed_and_old_cache_is_not_loaded(self):
        self.assertIn('const JOBS = [];', HTML)
        self.assertIn('autohire-discovered-jobs-v2', HTML)
        self.assertNotIn('autohire-discovered-jobs-v1', HTML)

    def test_job_scores_are_normalized_before_dashboard_render(self):
        self.assertIn('scores:(()=>{', HTML)
        self.assertIn('const scoreDims=j.scores||{}', HTML)

    def test_cv_and_prep_show_runtime_errors_instead_of_blank_panels(self):
        self.assertIn('function renderCVHelpSafe()', HTML)
        self.assertIn('function renderPrepSafe()', HTML)

    def test_portal_sessions_are_persistent_and_isolated(self):
        self.assertIn('launch_persistent_context(str(profile)', BROWSER)
        self.assertIn('ROOT / "portal_profiles" / portal_id', BROWSER)

    def test_portal_login_never_requests_passwords(self):
        self.assertNotRegex(BROWSER.lower(), r'get_by_label\([^)]*password|input\[type=["\']password')
        self.assertIn('Complete sign-in in the visible browser.', BROWSER)

    def test_portal_session_endpoints_exist(self):
        self.assertIn('/api/portals/open', SERVER)
        self.assertIn('/api/portals/status', SERVER)

    def test_portal_catalog_matches_browser_allowlist(self):
        html_ids=set(re.findall(r"\{id:'([^']+)'", HTML[HTML.find('const PORTAL_ITEMS'):HTML.find('function renderPortalHub')]))
        server_ids=set(re.search(r'PORTAL_IDS = \{([^}]+)\}',SERVER,re.S).group(1).replace('"','').replace("'",'').replace('\n','').split(','))
        server_ids={x.strip() for x in server_ids if x.strip()}
        self.assertGreaterEqual(len(html_ids),7)
        self.assertTrue(html_ids.issubset(server_ids), sorted(html_ids-server_ids))

if __name__=='__main__': unittest.main(verbosity=2)
