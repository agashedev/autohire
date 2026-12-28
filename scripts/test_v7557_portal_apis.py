"""v7.5.57 - SearchApi / RapidAPI / Apify connectors (offline; payloads copied from the providers' documentation)."""
import os, sys, json, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import portal_apis as pa
import candidate_profile as cp

NAUKRI = {"jobs": [{
    "position": 1, "job_id": "170626015636", "title": "Director - Customer Operations", "company_name": "Hexaware Technologies",
    "location": "Hyderabad, Pune, Bengaluru", "experience": {"text": "12-18 Yrs", "min": 12, "max": 18}, "salary": {"text": "Not disclosed"},
    "skills": ["Contact Centre", "SLA", "P&L", "Transformation"], "date": "2026-11-26", "posted_at": "Today",
    "link": "https://www.naukri.com/job-listings-director-customer-operations-hexaware-170626015636",
    "apply_link": "https://www.naukri.com/job-listings-director-customer-operations-hexaware-170626015636",
    "is_remote": False, "is_hybrid": True}]}
LONG = "Lead a 300 seat contact centre and own SLAs, P&L and client governance. " * 8
GOOGLE = {"jobs": [{"title": "Director Customer Operations", "company_name": "Hexaware Technologies", "location": "Pune, India",
    "via": "via Naukri.com", "description": LONG, "detected_extensions": {"posted_at": "1 day ago"},
    "apply_link": "https://careers.hexaware.com/job/1",
    "apply_links": [{"link": "https://careers.hexaware.com/job/1", "source": "Hexaware Careers"},
                    {"link": "https://www.naukri.com/job-listings-director-customer-operations-hexaware-170626015636", "source": "Naukri.com"}]}]}
FANTASTIC = [{"id": "1", "title": "Head of Operations", "organization": "Globex", "url": "https://in.linkedin.com/jobs/view/head-of-operations-1",
              "locations_derived": ["Mumbai, Maharashtra, India"], "description_text": LONG, "date_posted": "2026-12-01"}]
APIFY = [{"jobId": "9", "title": "VP Service Delivery", "companyName": "Acme", "location": "Noida", "jobUrl": "https://www.naukri.com/job-listings-vp-9",
          "skills": ["BPO", "Transformation"], "experience": "15-20 Yrs", "salary": "Not disclosed"}]

class PortalApis(unittest.TestCase):
    def setUp(self):
        self.keys = {k: os.environ.pop(k, None) for k in ("SEARCHAPI_API_KEY", "RAPIDAPI_KEY", "APIFY_API_TOKEN", "AUTOHIRE_SEARCHAPI_ENGINES",
                                                          "AUTOHIRE_RAPIDAPI_APIS", "AUTOHIRE_APIFY_ENABLED", "JSEARCH_API_KEY", "SERPAPI_API_KEY")}
        os.environ["AUTOHIRE_FEED_CACHE_TTL"] = "0"
        self.orig = pa._http_json; self.calls = []
        def fake(method, url, headers, body=None, timeout=40):
            self.calls.append((method, url, headers, body))
            if "engine=naukri_jobs" in url: return NAUKRI
            if "engine=google_jobs" in url: return GOOGLE
            if "linkedin-job-search-api" in url: return FANTASTIC
            if "api.apify.com" in url: return APIFY
            return {"jobs": []}
        pa._http_json = fake
    def tearDown(self):
        pa._http_json = self.orig
        for k, v in self.keys.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v

    def test_nothing_runs_without_keys(self):
        rows, st = pa.fetch_portal_apis(["a"], ["India"], 16)
        self.assertEqual((rows, st["requests"], self.calls), ([], 0, []))

    def test_searchapi_naukri_mapping_and_header_auth(self):
        os.environ["SEARCHAPI_API_KEY"] = "SA"; os.environ["AUTOHIRE_SEARCHAPI_ENGINES"] = "naukri_jobs"
        rows, st = pa.fetch_portal_apis(["director customer operations"], ["India"], 5)
        self.assertEqual(len(rows), 1); r = rows[0]
        self.assertEqual(r["portal"], "Naukri"); self.assertIn("naukri.com", r["url"])
        self.assertIn("Experience required: 12-18 Yrs", r["snippet"]); self.assertIn("Key skills: Contact Centre", r["snippet"])
        self.assertNotIn("prefetchedJD", r)                    # Naukri via SearchApi has no JD text: stays honest/partial
        m, url, hdr, _ = self.calls[0]
        self.assertEqual(hdr["Authorization"], "Bearer SA"); self.assertNotIn("api_key", url); self.assertNotIn("location=", url)  # India = nationwide

    def test_searchapi_google_jobs_prefers_naukri_link_and_keeps_full_jd(self):
        os.environ["SEARCHAPI_API_KEY"] = "SA"; os.environ["AUTOHIRE_SEARCHAPI_ENGINES"] = "google_jobs"
        rows, _ = pa.fetch_portal_apis(["director"], ["India"], 5)
        r = rows[0]
        self.assertEqual(r["portal"], "Naukri"); self.assertGreaterEqual(len(r["prefetchedJD"]), 400)
        self.assertTrue({o["portal"] for o in r["applyOptions"]} >= {"Naukri"})

    def test_rapidapi_linkedin_tolerant_mapping(self):
        os.environ["RAPIDAPI_KEY"] = "RK"
        rows, _ = pa.fetch_portal_apis(["head of operations"], ["India"], 5)
        r = [x for x in rows if x["source"] == "rapidapi_linkedin"][0]
        self.assertEqual((r["company"], r["portal"], r["location"]), ("Globex", "LinkedIn", "Mumbai, Maharashtra, India"))
        self.assertGreaterEqual(len(r["prefetchedJD"]), 400)
        hdrs = [c[2] for c in self.calls if "linkedin-job-search-api" in c[1]][0]
        self.assertEqual(hdrs["X-RapidAPI-Key"], "RK")

    def test_apify_actor_post_and_mapping(self):
        os.environ["APIFY_API_TOKEN"] = "AT"
        rows, _ = pa.fetch_portal_apis(["vp service delivery"], ["India"], 5)
        m, url, hdr, body = [c for c in self.calls if "apify" in c[1]][0]
        self.assertEqual(m, "POST"); self.assertIn("scrapesage~naukri-scraper", url); self.assertEqual(body["keyword"], "vp service delivery")
        self.assertEqual(hdr["Authorization"], "Bearer AT")
        self.assertEqual(rows[0]["portal"], "Naukri"); self.assertIn("Experience required: 15-20 Yrs", rows[0]["snippet"])

    def test_budget_is_a_hard_cap(self):
        os.environ["SEARCHAPI_API_KEY"] = "SA"
        pa.fetch_portal_apis(["a", "b", "c", "d"], ["India", "Delhi"], 3)
        self.assertEqual(len(self.calls), 3)

    def test_errors_never_contain_keys_or_urls(self):
        os.environ["SEARCHAPI_API_KEY"] = "SUPERSECRET"
        def boom(*a, **k): raise RuntimeError("HTTP 401 at https://www.searchapi.io/api/v1/search?q=x Bearer SUPERSECRET")
        pa._http_json = boom
        _, st = pa.fetch_portal_apis(["a"], ["India"], 2)
        blob = json.dumps(st); self.assertNotIn("SUPERSECRET", blob); self.assertNotIn("searchapi.io/api", blob)

    def test_custom_rapidapi_config_provider(self):
        os.environ["RAPIDAPI_KEY"] = "RK"
        orig = pa._cfg
        pa._cfg = lambda: {"rapidapi": [{"name": "naukri_scraper_api", "label": "Naukri API", "enabled": True, "host": "naukri.p.rapidapi.com",
                           "path": "/search", "method": "GET", "params": {"keyword": "{query}", "location": "{location}"}, "list_path": "data", "portal": "Naukri"}]}
        try: plan = pa.plan_requests(["ops head"], ["Pune"], 20)
        finally: pa._cfg = orig
        c = [p for p in plan if p["source"] == "rapidapi_naukri_scraper_api"][0]
        self.assertIn("keyword=ops+head", c["url"]); self.assertIn("location=Pune", c["url"]); self.assertEqual(c["headers"]["X-RapidAPI-Host"], "naukri.p.rapidapi.com")

    def test_integrated_into_aggregator_and_dedupes_to_best_row(self):
        os.environ["SEARCHAPI_API_KEY"] = "SA"; os.environ["AUTOHIRE_SEARCHAPI_ENGINES"] = "naukri_jobs,google_jobs"
        orig = cp._fetch_json; cp._fetch_json = lambda *a, **k: {}
        try: rows, stats = cp._fetch_aggregator_sources("director customer operations")
        finally: cp._fetch_json = orig
        self.assertIn("SearchApi Naukri", stats["aggregatorSources"])
        self.assertGreaterEqual(stats["aggregatorSourceCounts"].get("searchapi_naukri_jobs", 0), 1)
        hexa = [r for r in rows if r["company"].startswith("Hexaware")]
        self.assertEqual(len(hexa), 1)                                   # same Naukri URL from two providers -> one row
        self.assertTrue(hexa[0].get("prefetchedJD"))                     # the row with the full description wins
        self.assertTrue(any("naukri.com" in o["url"] for o in hexa[0]["applyOptions"]))

if __name__ == "__main__":
    unittest.main(verbosity=1)
