#!/usr/bin/env bash
# Build AutoHire-v7.5.22.zip = v7.5.21 + the self-diagnosing Validate-key badge
# (checks /ping for the server version, distinguishes old-server/file:///
#  expired-key/network). Baseline = v7.5.21 (preserves: validate-key endpoint,
#  _load_env override, key fingerprint, force-restart launcher, version stamp,
#  concurrent search, 25s timeout, fail-fast).
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7522"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.21.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.22.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py 08_build_v2.py start.py \
         run-server.bat start-windows.bat; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f" 2>/dev/null || true
done
cp "$ROOT/scripts/start.py"          "$PKG/start.py"
cp "$ROOT/scripts/start-windows.bat" "$PKG/start-windows.bat"
cp "$ROOT/scripts/run-server.bat"    "$PKG/run-server.bat"
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/download/AutoHire.html" "$PKG/download/AutoHire.html"
cp "$ROOT/scripts/PATCH-NOTES-v7.5.22.md" "$PKG/PATCH-NOTES-v7.5.22.md"

README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.22 (self-diagnosing Validate-key badge: shows the server version + tells you exactly why validation failed — old server / file:// / expired key / network; E2E-verified)\n\n> v7.5.22 = if the "Validate key" badge said "request failed", it now tells you the real cause: "no endpoint (HTTP 404, server v7.5.20)" means your running server is still the old v7.5.20 — extract this build + run start-windows.bat to force-restart; "server not running" means you opened the HTML via file:// instead of http://localhost:8000; "key expired (401)" means validation IS working and your key is bad. See PATCH-NOTES-v7.5.22.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.21/d;}' "$README" | sed '1{/^> v7\.5\.21/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" \
      "$PKG/server.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
