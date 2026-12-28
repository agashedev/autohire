"""Offline regression checks for v7.5.26 live-search parsing and aggregation."""
import json
import candidate_profile
import job_search

# Gemini can return grounded URLs in metadata even when response text is not JSON.
mock = {
    "text": "Found two relevant roles.",
    "raw": {"candidates": [{"content": {"parts": [{"text": "Found two relevant roles."}]},
        "groundingMetadata": {"groundingChunks": [
            {"web": {"title": "Director Operations", "uri": "https://jobs.lever.co/acme/12345678-abcd-1234-abcd-123456789012"}},
            {"web": {"title": "VP Customer Experience", "uri": "https://job-boards.greenhouse.io/acme/jobs/123456"}}
        ]}}]}, "grounding": {}
}
items = candidate_profile._extract_search_items(mock, 10)
assert len(items) == 2
assert items[0]["title"] == "Director Operations"

# JSON response path remains supported.
mock_json = {"text": json.dumps([{"title": "Head of Operations", "url": "https://careers.example.com/job/head-ops-123456"}]), "raw": {}, "grounding": {}}
assert candidate_profile._extract_search_items(mock_json, 10)[0]["title"] == "Head of Operations"

# Posting/index-page filtering.
assert job_search._is_posting(items[0]["url"])
assert job_search._is_posting(items[1]["url"])
assert not job_search._is_posting("https://www.linkedin.com/jobs/search/?keywords=director")

# Full aggregation and diagnostic stats with a deterministic mocked search provider.
old = job_search.web_search
job_search.web_search = lambda q, num=10: [{"title": "Director Operations", "url": "https://jobs.lever.co/acme/12345678-abcd-1234-abcd-123456789012", "company": "Acme", "snippet": "India operations leadership role"}]
profile = {"inferences": {"searchTitleSynonyms": ["Director Operations"], "roleFamilies": [{"name": "Operations"}], "industryExperience": [{"industry": "BPO"}], "seniority": "senior"}, "preferences": {"locations": ["India"]}, "facts": {"careerGraph": {"computed": {}}}}
jobs, stats = job_search.search_jobs(profile, per_group=1, locations=["India"], return_stats=True)
job_search.web_search = old
assert jobs and jobs[0]["title"] == "Director Operations" and jobs[0]["company"] == "Acme"
assert stats["queriesSucceeded"] == 3 and stats["directPostingsAccepted"] == 1
print("PASS: Gemini grounding extraction, JSON extraction, posting filters, aggregation and diagnostics")
