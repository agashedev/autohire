#!/usr/bin/env bash
# Build AutoHire-v7.5.17.zip = v7.5.16 + inline self-test in the launcher window.
# Baseline = v7.5.16 (preserves: E2E-verified engine, diagnostics, launcher, diagnose.bat,
# .env.example, data/jd, HTML). Overlays the redesigned start-windows.bat (server in a
# background window; self-test polls + prints [OK]/[FAIL] inline; opens browser on success).
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7517"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.16.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.17.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# Re-overlay the engine (defensive) + the redesigned launcher + diagnose.bat + patch notes.
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/scripts/start-windows.bat" "$PKG/start-windows.bat"
cp "$ROOT/scripts/diagnose.bat"        "$PKG/diagnose.bat"
cp "$ROOT/scripts/PATCH-NOTES-v7.5.17.md" "$PKG/PATCH-NOTES-v7.5.17.md"

# Bump the README banner.
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.17 (self-test runs in the launcher window; E2E-verified)\n\n> v7.5.17 = v7.5.16 redesigned: double-click start-windows.bat and the [OK]/[FAIL] verdict prints IN that same window (server runs in a background window). No second window to vanish. diagnose.bat kept as a standalone re-check. See PATCH-NOTES-v7.5.17.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.16/d;}' "$README" | sed '1{/^> v7\.5\.16/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
