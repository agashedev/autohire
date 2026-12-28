#!/usr/bin/env bash
# Build AutoHire-v7.5.21.zip = v7.5.20 + the API-key diagnostics (validate-key
# endpoint + button, key fingerprint) + the _load_env setdefault→override fix.
# Baseline = v7.5.20 (preserves: force-restart launcher, version stamp, header
# badge, concurrent search, 25s timeout, fail-fast, searchDetail progress).
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7521"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.20.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.21.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# Overlay the fixed engine + launcher + HTML + build source + patch notes.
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
cp "$ROOT/scripts/PATCH-NOTES-v7.5.21.md" "$PKG/PATCH-NOTES-v7.5.21.md"

# Bump the README banner.
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.21 (API-key diagnostics: Validate-key button + endpoint, key fingerprint; _load_env now overrides stale system env vars; E2E-verified)\n\n> v7.5.21 = your ZAI_API_KEY is expired (HTTP 401 "token expired or incorrect"). The deployment fix from v7.5.20 worked (Deep Match now searches + finds jobs), but evaluations fail because the key Z.ai receives is rejected. This build (a) makes .env always override a stale system env var that was silently sending an old key, (b) adds a one-click "Validate key" button (auto-runs on page load) that tests the key against Z.ai and shows ✓ valid / ✗ expired(401) / ✗ not-set, and (c) shows the key fingerprint (last 4 chars) in /api/config. You still need a VALID key from https://docs.z.ai. See PATCH-NOTES-v7.5.21.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.20/d;}' "$README" | sed '1{/^> v7\.5\.20/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" \
      "$PKG/server.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
