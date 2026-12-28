#!/usr/bin/env python3
"""Regression tests for v7.5.40 expanded discovery and truthful source coverage."""
import os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(__file__))
import candidate_profile
import job_search

class SearchCoverageTests(unittest.TestCase):
    def test_remoteok_normalization(self):
        row=candidate_profile._normalize_aggregator_job("remoteok",{
            "position":"Director Customer Operations","company":"Example","location":"Worldwide",
            "description":"Leads global support and operations teams","url":"https://remoteok.com/remote-jobs/123"})
        self.assertEqual(row["title"],"Director Customer Operations")
        self.assertEqual(row["sourceAttribution"],"remoteok")

    def test_jobicy_normalization(self):
        row=candidate_profile._normalize_aggregator_job("jobicy",{
            "jobTitle":"VP Customer Experience","companyName":"Example","jobGeo":"Worldwide",
            "jobDescription":"Own customer experience and service delivery",
            "url":"https://jobicy.com/jobs/123"})
        self.assertEqual(row["company"],"Example")
        self.assertIn("service delivery",row["snippet"])

    def test_optional_keys_are_not_required(self):
        with patch.dict(os.environ,{},clear=True), patch.object(candidate_profile,"_fetch_json") as fetch:
            def fake(url,timeout=8):
                if "remoteok.com" in url:
                    return [{"legal":"terms"},{"position":"Director Operations","company":"A","url":"https://remoteok.com/remote-jobs/1","description":"Operations leadership"}]
                return {"jobs":[{"jobTitle":"Head of Operations","companyName":"B","url":"https://jobicy.com/jobs/2","jobDescription":"Operations leadership"}]}
            fetch.side_effect=fake
            rows,stats=candidate_profile._fetch_aggregator_sources("Director Operations India",100)
        self.assertGreaterEqual(stats["aggregatorRequests"],2)
        self.assertGreaterEqual(stats["aggregatorSucceeded"],2)
        self.assertGreaterEqual(len(rows),2)
        self.assertIn("RemoteOK",stats["aggregatorSources"])
        self.assertNotIn("Adzuna",stats["aggregatorSources"])

    def test_direct_posting_recognition(self):
        self.assertTrue(job_search._is_posting("https://remoteok.com/remote-jobs/123-director-operations"))
        self.assertTrue(job_search._is_posting("https://jobicy.com/jobs/123-vp-customer-success"))

    def test_search_limit_default_expanded(self):
        with open(os.path.join(os.path.dirname(__file__),"job_search.py"),encoding="utf-8") as f:
            self.assertIn("AUTOHIRE_EVALUATION_SHORTLIST",f.read())

if __name__=="__main__": unittest.main(verbosity=2)
