#!/usr/bin/env bash
# Build AutoHire-v7.5.20.zip = v7.5.19 + the force-restart launcher + version stamp.
# Baseline = v7.5.19 (preserves: concurrent job search, 25s timeout, fail-fast,
# searchDetail progress, Python launcher, 4-line .bat, diagnose.bat, .env.example).
# Overlays: server.py (VERSION+/ping+/shutdown+banner), start.py (force-restart),
# AutoHire.html + 08_build_v2.py (version badge), engine carried forward.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7520"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.19.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.20.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# Overlay the fixed engine + launcher + HTML + build source + patch notes.
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py 08_build_v2.py start.py \
         run-server.bat start-windows.bat; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f" 2>/dev/null || true
done
# start.py + the .bats live at the package ROOT (not in scripts/) in the delivered layout.
cp "$ROOT/scripts/start.py"          "$PKG/start.py"
cp "$ROOT/scripts/start-windows.bat" "$PKG/start-windows.bat"
cp "$ROOT/scripts/run-server.bat"    "$PKG/run-server.bat"
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/download/AutoHire.html" "$PKG/download/AutoHire.html"
cp "$ROOT/scripts/PATCH-NOTES-v7.5.20.md" "$PKG/PATCH-NOTES-v7.5.20.md"

# Bump the README banner.
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.20 (launcher now force-restarts the old server on upgrade + visible version badge; E2E-verified)\n\n> v7.5.20 = the real reason every previous update seemed to do nothing: the launcher was silently reusing your OLD server on port 8000 (start.py said "a server is already running" and just opened the browser to it). Now the server reports its version, the launcher force-kills + restarts when the running server is older, and a green v7.5.20 badge in the header + a banner in the server window let you verify at a glance. This is what lets the v7.5.19 search fix actually take effect. See PATCH-NOTES-v7.5.20.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.19/d;}' "$README" | sed '1{/^> v7\.5\.19/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" \
      "$PKG/server.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
