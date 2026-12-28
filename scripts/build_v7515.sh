#!/usr/bin/env bash
# Build AutoHire-v7.5.15.zip = v7.5.14 (diagnostics) + start-windows.bat launcher.
# Baseline = v7.5.14 (preserves everything: E2E-verified engine, diagnostics,
# data/jd, HTML, .env.example). Adds the Windows double-click launcher.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7515"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.14.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.15.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# Re-overlay the diagnostics engine (in case the base drifted) + add the launcher.
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/scripts/start-windows.bat" "$PKG/start-windows.bat"
cp "$ROOT/scripts/PATCH-NOTES-v7.5.15.md" "$PKG/PATCH-NOTES-v7.5.15.md"

# Bump the README banner.
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.15 (Windows double-click launcher; E2E-verified)\n\n> v7.5.15 = v7.5.14 + start-windows.bat: double-click to create .env, paste your ZAI_API_KEY in Notepad, and start the server — no cmd paths or # comments to fight with. Windows users: just double-click start-windows.bat inside the AutoHire folder. See PATCH-NOTES-v7.5.15.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.14/d;}' "$README" | sed '1{/^> v7\.5\.14/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
