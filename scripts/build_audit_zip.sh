#!/usr/bin/env bash
# Build AutoHire-QA-Audit-v7.5.23.zip — the complete source + QA artefacts package.
# Contents: all engine source + tests + 14 patch notes + 14 build scripts, the live
# AutoHire.html, the latest build zip (for the E2E), sample data, the audit docx+pdf,
# the issues xlsx, README-QA, .env.example, requirements.txt, launchers, + a patched
# E2E runner pointing at v7.5.23.zip.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_audit_v7523"
PKG="$STAGE/AutoHire-QA-Audit-v7.5.23"
OUT_ZIP="$ROOT/download/AutoHire-QA-Audit-v7.5.23.zip"

rm -rf "$STAGE"; mkdir -p "$PKG/scripts" "$PKG/download" "$PKG/data"

# --- scripts/ (all source + tests + patch notes + build scripts) ---
cp "$ROOT/scripts/server.py" "$ROOT/scripts/candidate_profile.py" \
   "$ROOT/scripts/evaluate_candidate.py" "$ROOT/scripts/job_search.py" \
   "$ROOT/scripts/jd_fetch.py" "$ROOT/scripts/candidate_profile_manager.py" \
   "$ROOT/scripts/start.py" "$ROOT/scripts/start-windows.bat" \
   "$ROOT/scripts/run-server.bat" "$ROOT/scripts/run_e2e_v7513.py" \
   "$ROOT/scripts/mock_zai_server.py" "$ROOT/scripts/_fake_old_server.py" \
   "$ROOT/scripts/test_validate_v7523.py" "$ROOT/scripts/test_validate_key.py" \
   "$ROOT/scripts/test_force_restart.py" "$ROOT/scripts/test_search_concurrency.py" \
   "$ROOT/scripts/test_selfheal.py" "$ROOT/scripts/test_zai_base.py" \
   "$ROOT/scripts/issues_data.py" "$ROOT/scripts/gen_issues_xlsx.py" \
   "$ROOT/scripts/gen_audit_docx.py" \
   "$PKG/scripts/"
# patch notes + build scripts
cp "$ROOT"/scripts/PATCH-NOTES-v7.5.*.md "$PKG/scripts/"
cp "$ROOT"/scripts/build_v75*.sh "$ROOT/scripts/build_package.sh" "$ROOT/scripts/refresh.sh" \
   "$ROOT/scripts/smoke_test.sh" "$ROOT/scripts/test_server_e2e.sh" "$PKG/scripts/" 2>/dev/null || true
# the v2 HTML/JS builder (the source that generates AutoHire.html)
[ -f "$ROOT/scripts/08_build_v2.py" ] && cp "$ROOT/scripts/08_build_v2.py" "$PKG/scripts/"
# strip any caches from scripts/
find "$PKG/scripts" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" 2>/dev/null || true

# --- download/ (live HTML + latest build) ---
cp "$ROOT/download/AutoHire.html" "$PKG/download/"
cp "$ROOT/download/AutoHire-v7.5.23.zip" "$PKG/download/"

# --- data/ (sample resumes + JDs for the E2E pool mode) ---
[ -d "$ROOT/data" ] && cp -r "$ROOT/data/." "$PKG/data/" 2>/dev/null || true

# --- root essentials ---
cp "$ROOT/.env.example" "$ROOT/requirements.txt" "$PKG/"
[ -f "$ROOT/start.sh" ] && cp "$ROOT/start.sh" "$PKG/"
[ -f "$ROOT/start.bat" ] && cp "$ROOT/start.bat" "$PKG/"

# --- the audit artefacts ---
cp "$ROOT/download/AutoHire-QA-Audit-v7.5.23.docx" "$PKG/"
cp "$ROOT/download/AutoHire-QA-Audit-v7.5.23.pdf" "$PKG/"
cp "$ROOT/download/AutoHire-Issues-Log-v7.5.23.xlsx" "$PKG/"
cp "$ROOT/download/README-QA.md" "$PKG/"

# --- patched E2E runner pointing at v7.5.23.zip ---
sed 's#AutoHire-v7.5.12-Corrected-Source.zip#AutoHire-v7.5.23.zip#g' \
    "$ROOT/scripts/run_e2e_v7513.py" > "$PKG/run_e2e_v7523.py"

# --- zip ---
rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire-QA-Audit-v7.5.23 )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
echo ""
echo "=== top-level contents ==="
unzip -l "$OUT_ZIP" | awk 'NR>3 && $4 ~ /AutoHire-QA-Audit-v7.5.23\/[^/]+$/ {print "  ", $4}' | head -20
