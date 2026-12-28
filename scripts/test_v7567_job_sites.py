"""v7.5.67: every provider gets part of the request budget; openings are grouped by job site."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.update(SEARCHAPI_API_KEY="x", RAPIDAPI_KEY="y", APIFY_API_TOKEN="z")
os.environ.pop("AUTOHIRE_SEARCHAPI_ENGINES", None)
import portal_apis, job_sites
from candidate_profile import _portal_from_url, _portal_from_label

got = {s["source"] for s in portal_apis.plan_requests(list("abcd"), ["India", "Pune"], 16)}
assert {"searchapi_naukri_jobs", "searchapi_linkedin_jobs", "searchapi_google_jobs", "rapidapi_linkedin", "apify"} <= got, got

assert _portal_from_url("https://www.naukrigulf.com/x") == "NaukriGulf"
assert _portal_from_label("via NaukriGulf") == "NaukriGulf"
assert _portal_from_label("Monster India") == "Foundit"
assert _portal_from_url("https://www.monster.com/job/1") == "Monster"

job = {"title": "Ops Head", "url": "https://www.naukri.com/job-listings-1", "portal": "Naukri",
       "applyOptions": [{"portal": "LinkedIn", "url": "https://in.linkedin.com/jobs/view/1"}, {"portal": "Shine", "url": "javascript:alert(1)"}]}
r = job_sites.report("Operations Director", "Pune", pool=[job, {"url": "https://example.com/j"}])
counts = {s["name"]: s["count"] for s in r["sites"]}
assert counts["Naukri"] == 1 and counts["LinkedIn"] == 1 and counts["Shine"] == 0 and r["otherSources"] == 1
assert len(r["sites"]) == 18 and all(s["searchUrl"].startswith("https://") for s in r["sites"])
assert job_sites.search_link("Naukri", "Operations Director", "Pune")[0] == "https://www.naukri.com/operations-director-jobs-in-pune"
assert job_sites.search_link("Apna", "", "")[1] == "google"
print("ok")
