#!/usr/bin/env bash
# AutoHire full data refresh — one command to fetch fresh jobs, rank them,
# tailor resumes + cover letters, scrub the data, and rebuild the HTML.
#
# Usage:  bash scripts/refresh.sh
# Then open download/AutoHire.html (or click 🔄 Refresh in the header).
#
# Each step writes to data/ ; the final step rebuilds download/AutoHire.html.
# If a step fails, the script stops and tells you which one.
set -e
cd "$(dirname "$0")/.."
PY="python3 -I"

echo "==> [1/7] Searching the web for fresh senior operations jobs…"
$PY scripts/01_search_jobs.py
$PY scripts/01b_search_bpo.py
$PY scripts/01c_search_broad.py

echo "==> [2/7] Fetching job descriptions for the new postings…"
$PY scripts/02_fetch_jds.py

echo "==> [3/7] Evaluating & ranking jobs against the resume…"
$PY scripts/03_evaluate.py

echo "==> [4/7] Tailoring resumes + AI cover letters for the top matches…"
$PY scripts/17_tailor_v5.py

echo "==> [5/7] Capping resume bullets per role (max 10)…"
$PY scripts/19_trim_bullets.py

echo "==> [6/7] Scrubbing match text (personal voice + accurate multi-sector career)…"
$PY scripts/16_scrub_data.py
$PY scripts/20_build_answers.py

echo "==> [7/7] Rebuilding the HTML tool…"
$PY scripts/08_build_v2.py

echo
echo "✅ Done. Open download/AutoHire.html (or click 🔄 Refresh in the header)."
echo "   Last refresh: $(date '+%Y-%m-%d %H:%M')"
