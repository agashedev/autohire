import pathlib, re, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class V7555Dedup(unittest.TestCase):
 def test_version_bumped(self):
  self.assertRegex((ROOT/'scripts/server.py').read_text(), r'VERSION = \"7\.5\.\d+\"')
 def test_canonical_dedupe_before_grouping(self):
  s=(ROOT/'download/AutoHire.html').read_text()
  self.assertIn('function dmCanonicalJobKey(job)',s)
  self.assertIn('function dmUniqueEvaluationResults(results)',s)
  self.assertIn('const all = dmUniqueEvaluationResults(raw);',s)
  self.assertLess(s.index('const all = dmUniqueEvaluationResults(raw);'),s.index('const res = all.filter',s.index('function dmRenderResults')))
 def test_same_identity_used_in_dashboard_merge(self):
  s=(ROOT/'download/AutoHire.html').read_text()
  self.assertIn('const existing=JOBS.find(x=>dmCanonicalJobKey(x)===key&&(x.searchMode||"deep")==="deep");',s)   # same identity, but kept per search mode
 def test_sample_jobs_remain_isolated(self):
  s=(ROOT/'download/AutoHire.html').read_text()
  self.assertIn('const added = dmLastMode === "live" ? dmMergeIntoJobs(res) : 0;',s)
 def test_job_object_shutdown_guard(self):
  s=(ROOT/'scripts/server.py').read_text()
  self.assertIn('JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE',s)
  self.assertIn('_enable_kill_on_server_exit()',s)
if __name__=='__main__':unittest.main(verbosity=2)
