"""v7.5.56 - Indian job-portal coverage via licensed aggregator APIs (offline, mocked)."""
import os, sys, json, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import candidate_profile as cp
import jd_fetch

LONG_JD = ("Lead customer operations for a 300 seat contact centre. Own SLAs, P&L and client governance. "
           "Requirements: 12+ years in BPO/BPM operations, people leadership, analytics. ") * 6

SERP = {"jobs_results": [{
    "title": "Director - Customer Operations", "company_name": "Acme BPO", "location": "Gurugram, Haryana, India",
    "via": "via Naukri.com", "description": LONG_JD, "detected_extensions": {"posted_at": "2 days ago"},
    "apply_options": [{"title": "Apply on Company Site", "link": "https://careers.acme.com/job/1"},
                      {"title": "Apply on Naukri.com", "link": "https://www.naukri.com/job-listings-director-acme-123"},
                      {"title": "Apply on LinkedIn", "link": "https://in.linkedin.com/jobs/view/director-acme-999"}]}]}
JS = {"data": [{
    "job_title": "Head of Service Delivery", "employer_name": "Globex", "job_city": "Noida", "job_state": "UP", "job_country": "IN",
    "job_description": LONG_JD, "job_publisher": "Foundit", "job_apply_link": "https://www.foundit.in/job/globex-77",
    "apply_options": [{"publisher": "Foundit", "apply_link": "https://www.foundit.in/job/globex-77"}],
    "job_posted_at_datetime_utc": "2026-12-01T00:00:00.000Z", "job_is_remote": False}]}

class Portals(unittest.TestCase):
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("SERPAPI_API_KEY", "JSEARCH_API_KEY", "ADZUNA_APP_ID", "ADZUNA_APP_KEY",
                                                  "JOOBLE_API_KEY", "AUTOHIRE_PORTAL_API_MAX_REQUESTS", "AUTOHIRE_FEED_CACHE_TTL")}
        for k in self.env: os.environ.pop(k, None)
        os.environ["AUTOHIRE_FEED_CACHE_TTL"] = "0"
        self.orig = cp._fetch_json; self.calls = []
        def fake(url, timeout=20, headers=None):
            self.calls.append((url, headers))
            if "serpapi.com" in url: return SERP
            if "jsearch.p.rapidapi.com" in url: return JS
            return {"jobs": []} if "remote" in url or "himalayas" in url or "jobicy" in url else {}
        cp._fetch_json = fake
    def tearDown(self):
        cp._fetch_json = self.orig
        for k, v in self.env.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v

    def test_portal_detection(self):
        self.assertEqual(cp._portal_from_url("https://www.naukri.com/job-listings-x"), "Naukri")
        self.assertEqual(cp._portal_from_url("https://in.linkedin.com/jobs/view/1"), "LinkedIn")
        self.assertEqual(cp._portal_from_url("https://www.foundit.in/job/1"), "Foundit")
        self.assertEqual(cp._portal_from_label("via Naukri.com"), "Naukri")
        self.assertEqual(cp._portal_from_url("https://notnaukri.com/x"), "")

    def test_serpapi_row_prefers_indian_portal_and_keeps_full_jd(self):
        row = cp._normalize_aggregator_job("serpapi", SERP["jobs_results"][0])
        self.assertEqual(row["portal"], "Naukri"); self.assertIn("naukri.com", row["url"])
        self.assertEqual(row["sourceAttribution"], "Google Jobs via Naukri")
        self.assertGreaterEqual(len(row["prefetchedJD"]), 400)
        self.assertEqual({o["portal"] for o in row["applyOptions"]} >= {"Naukri", "LinkedIn"}, True)

    def test_jsearch_row(self):
        row = cp._normalize_aggregator_job("jsearch", JS["data"][0])
        self.assertEqual(row["portal"], "Foundit"); self.assertEqual(row["location"], "Noida, UP, IN")
        self.assertTrue(row["sourceAttribution"].startswith("JSearch"))

    def test_no_keys_means_no_paid_api_calls(self):
        cp._fetch_aggregator_sources("director operations | head of service delivery")
        self.assertFalse(any("serpapi" in u or "rapidapi" in u for u, _ in self.calls))

    def test_keys_enable_sources_and_budget_is_capped(self):
        os.environ["SERPAPI_API_KEY"] = "SK"; os.environ["JSEARCH_API_KEY"] = "JK"; os.environ["AUTOHIRE_PORTAL_API_MAX_REQUESTS"] = "3"
        rows, stats = cp._fetch_aggregator_sources("a | b | c | d | e")
        paid = [c for c in self.calls if "serpapi.com" in c[0] or "rapidapi" in c[0]]
        self.assertEqual(len(paid), 3)                                      # hard cap honoured
        self.assertTrue(any(h and h.get("X-RapidAPI-Key") == "JK" for _, h in paid))   # key in header
        self.assertIn("Google Jobs (SerpApi)", stats["aggregatorSources"])
        self.assertTrue(any(r.get("portal") == "Naukri" for r in rows) or any(r.get("portal") == "Foundit" for r in rows))

    def test_serpapi_no_results_is_not_a_failure(self):
        os.environ["SERPAPI_API_KEY"] = "SK"
        cp._fetch_json = lambda url, timeout=20, headers=None: {"error": "Google hasn't returned any results for this query."} if "serpapi" in url else {}
        _, stats = cp._fetch_aggregator_sources("zzz")
        self.assertEqual(stats["aggregatorErrors"], [])

    def test_api_key_never_appears_in_error_text(self):
        os.environ["SERPAPI_API_KEY"] = "TOPSECRETKEY"
        def boom(url, timeout=20, headers=None): raise RuntimeError("HTTP 401")
        cp._fetch_json = boom
        _, stats = cp._fetch_aggregator_sources("director")
        self.assertNotIn("TOPSECRETKEY", json.dumps(stats))

    def test_prefetched_jd_skips_the_login_walled_page(self):
        job = {"url": "https://www.naukri.com/job-listings-x", "title": "Director", "snippet": "short", "prefetchedJD": LONG_JD}
        jd, quality = jd_fetch.fetch_jd_for_job(job)
        self.assertEqual(quality, "full"); self.assertEqual(jd, LONG_JD.strip())
        jd2, q2 = jd_fetch.fetch_jd_for_job({"url": "https://www.naukri.com/x", "title": "Director", "snippet": "short"})
        self.assertEqual(q2, "partial")                                      # without prefetched text it stays honest

    def test_cross_portal_duplicates_collapse(self):
        from ranking import dedupe_cross_source
        a = {"title": "Director Customer Operations", "company": "Acme BPO", "host": "www.naukri.com", "sourceQuality": "partial", "_discoveryRank": 5}
        b = {"title": "Director - Customer Operations", "company": "Acme BPO", "host": "in.linkedin.com", "sourceQuality": "partial", "_discoveryRank": 4}
        out, dropped = dedupe_cross_source([a, b])
        self.assertEqual(len(out), 1); self.assertEqual(dropped, 1)

    def test_search_jobs_keeps_portal_fields_end_to_end(self):
        import job_search
        row = cp._normalize_aggregator_job("serpapi", SERP["jobs_results"][0])
        orig = job_search.web_search
        job_search.web_search = lambda q, num=500: [row]
        try:
            prof = {"resumeHash": "x", "facts": {}, "preferences": {}, "inferences": {"roleFamilies": [{"name": "Customer Operations"}]}}
            jobs = job_search.search_jobs(prof, per_group=1, locations=["India"])
        finally: job_search.web_search = orig
        self.assertTrue(jobs)
        j = jobs[0]
        self.assertEqual(j["portal"], "Naukri"); self.assertGreaterEqual(len(j["prefetchedJD"]), 400)
        self.assertTrue(j["applyOptions"]); self.assertEqual(j["location"], "Gurugram, Haryana, India")

    def test_registry_reports_configuration(self):
        import server
        reg = server._search_source_registry()
        names = {p["name"]: p["status"] for p in reg["activeProviders"]}
        self.assertEqual(names["Google Jobs via SerpApi"], "api_key_required")
        os.environ["SERPAPI_API_KEY"] = "SK"
        reg = server._search_source_registry()
        self.assertEqual({p["name"]: p["status"] for p in reg["activeProviders"]}["Google Jobs via SerpApi"], "implemented")
        self.assertTrue(any(p["name"] == "Naukri" and p["coveredViaAggregator"] for p in reg["loginPortals"]))

if __name__ == "__main__":
    unittest.main(verbosity=1)
