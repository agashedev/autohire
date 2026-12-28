#!/usr/bin/env bash
# Build AutoHire-v7.5.12-Corrected-Source.zip — continues the Python+HTML line
# from v7.5.11. The CLI->HTTP-API migration: Deep Match no longer needs Node.js /
# npm / the z-ai CLI. Baseline = the v7.5.11 package (preserves README/START_HERE/
# launchers/data/jd + the v7.5.11 security hardening); overlays the migrated
# engine + regenerated HTML (failed-eval card) + .env.example + PATCH-NOTES.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7512"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.11-Corrected-Source.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.12-Corrected-Source.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# overlay the migrated engine modules (zai_chat + rerouted _call_llm + failed-eval markers)
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
[ -f "$ROOT/scripts/refresh.sh" ] && cp "$ROOT/scripts/refresh.sh" "$PKG/scripts/refresh.sh"

# overlay the regenerated HTML (failed-eval card + CSS)
HTML_REL=$(find "$PKG" -name 'AutoHire.html' | head -1)
if [ -n "$HTML_REL" ]; then cp "$ROOT/download/AutoHire.html" "$HTML_REL"; fi

# overlay requirements.txt + the new .env.example (ZAI_API_KEY / ZAI_API_URL / ZAI_MODEL)
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"

# add the v7.5.12 patch notes
cp "$ROOT/scripts/PATCH-NOTES-v7.5.12.md" "$PKG/PATCH-NOTES-v7.5.12.md"

# replace the README banner so the latest version is obvious on open
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.12 Corrective Source (Python + single-file HTML line)\n\n> v7.5.12 = v7.5.11 + the CLI->HTTP-API migration. Deep Match no longer needs Node.js/npm/z-ai CLI — set ZAI_API_KEY in .env (see .env.example + PATCH-NOTES-v7.5.12.md). Failed AI evals now show "Not evaluated", never a fake 0.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.11/d;}' "$README" | sed '1{/^> v7\.5\.11/d;}' | sed '1{/^> v7\.5\.10/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

# strip runtime artifacts so the shipped package is clean
find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" 2>/dev/null || true

# re-zip under the sequenced name
rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
