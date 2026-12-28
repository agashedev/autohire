#!/usr/bin/env bash
# Re-package AutoHire-app.zip with the rebuilt engine (Tier 1 + Tier 2).
# Starts from the existing package (preserves README, START_HERE, .env.example,
# launchers, data/jd) and overlays the updated engine modules + AutoHire.html +
# requirements.txt, then strips runtime caches before zipping.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg"
PKG="$STAGE/AutoHire"
ZIP="$ROOT/download/AutoHire-app.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$ZIP" -d "$STAGE"

# overlay rebuilt engine modules (and add the new jd_fetch.py)
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
[ -f "$ROOT/scripts/refresh.sh" ] && cp "$ROOT/scripts/refresh.sh" "$PKG/scripts/refresh.sh"

# overlay updated AutoHire.html wherever it lives in the package
HTML_REL=$(find "$PKG" -name 'AutoHire.html' | head -1)
if [ -n "$HTML_REL" ]; then cp "$ROOT/download/AutoHire.html" "$HTML_REL"; fi

# overlay requirements.txt
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"

# strip runtime artifacts so the shipped package is clean
find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" 2>/dev/null || true

# re-zip
rm -f "$ZIP"
( cd "$STAGE" && zip -rq "$ZIP" AutoHire )
echo "built: $ZIP ($(du -h "$ZIP" | cut -f1))"
echo "total files: $(unzip -l "$ZIP" | tail -1 | awk '{print $2}')"
