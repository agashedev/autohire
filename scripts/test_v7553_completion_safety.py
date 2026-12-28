import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/"download/AutoHire.html").read_text(encoding="utf-8")
class CompletionSafety(unittest.TestCase):
 def test_safe_string_helper_exists(self): self.assertIn("function safeStr(v)",HTML)
 def test_terminal_status_checked_before_result_render(self): self.assertIn("if(terminal){",HTML); self.assertIn("dmReset(); return;",HTML)
 def test_render_error_not_treated_as_poll_error(self): self.assertIn("progress display had a formatting issue",HTML); self.assertIn("results display encountered a data-format issue",HTML)
 def test_aggregator_sources_array_guard(self): self.assertIn("Array.isArray(ps.aggregatorSources)",HTML)
 def test_job_filter_normalizes_values(self): self.assertIn("const searchable=[j.company,j.title,j.snippet,j.summary].map(safeStr)",HTML)
 def test_result_arrays_guarded(self): self.assertIn("Array.isArray(r.gates) ? r.gates : []",HTML)
if __name__=="__main__": unittest.main(verbosity=2)
