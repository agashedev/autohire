#!/usr/bin/env bash
# Build AutoHire-v7.5.19.zip = v7.5.18 + concurrent/fail-fast job search + progress.
# Baseline = v7.5.18 (preserves: Python launcher, 4-line .bat, diagnose.bat, .env.example,
# data/jd, engine). Overlays: candidate_profile.py (25s timeout), job_search.py (concurrent),
# server.py (progress callback), AutoHire.html + 08_build_v2.py (searchDetail in status).
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7519"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.18.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.19.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# Overlay the fixed engine + HTML + build source + patch notes.
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py 08_build_v2.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/download/AutoHire.html" "$PKG/download/AutoHire.html"
cp "$ROOT/scripts/start.py"          "$PKG/start.py"
cp "$ROOT/scripts/start-windows.bat" "$PKG/start-windows.bat"
cp "$ROOT/scripts/run-server.bat"    "$PKG/run-server.bat"
cp "$ROOT/scripts/PATCH-NOTES-v7.5.19.md" "$PKG/PATCH-NOTES-v7.5.19.md"

# Bump the README banner.
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.19 (job search no longer hangs: concurrent + fail-fast + live progress; E2E-verified)\n\n> v7.5.19 = the live job search now runs 5 web_search calls in parallel (was 30 sequential, each up to 120s — that is what hung for 15+ min), with a 25s per-call cap, fail-fast on broken web_search, and a live "searching 7/30…" counter in the UI. Jobs appear in ~10-60s instead of never. See PATCH-NOTES-v7.5.19.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.18/d;}' "$README" | sed '1{/^> v7\.5\.18/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" \
      "$PKG/server.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
