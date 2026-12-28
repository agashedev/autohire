#!/usr/bin/env bash
# Build AutoHire-v7.5.23.zip = v7.5.22 + the retired-model fix (default glm-4.6 →
# glm-5.4), the stale VERSION bump (7.5.20 → 7.5.23), and the key-vs-model
# isolation in validate_zai_key() (retries glm-5.4/glm-5.2/glm-5.3-flash →
# status 'bad-model' with the exact suggestion). Baseline = v7.5.22.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7523"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.22.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.23.zip"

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
cp "$ROOT/scripts/PATCH-NOTES-v7.5.23.md" "$PKG/PATCH-NOTES-v7.5.23.md"

README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.23 (retired-model fix: default model glm-4.6 → glm-5.4; validate-key now isolates key-vs-model and says "model glm-4.6 → use glm-5.4"; VERSION bumped to 7.5.23 so the badge stops lying; E2E-verified)\n\n> v7.5.23 = the "✗ http (server v7.5.20)" badge meant two things: (1) VERSION was never bumped past 7.5.20 — the server was actually v7.5.22 all along; (2) your key is now VALID (no more 401) but the default model glm-4.6 is RETIRED, so Z.ai rejects it. This build changes the default to glm-5.4 (current flagship per docs.z.ai) + makes the Validate-key badge say exactly "✗ model glm-4.6 → use glm-5.4" with the precise .env fix. You must also edit your .env: change ZAI_MODEL=glm-4.6 → ZAI_MODEL=glm-5.4, then restart. See PATCH-NOTES-v7.5.23.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.22/d;}' "$README" | sed '1{/^> v7\.5\.22/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" \
      "$PKG/server.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
