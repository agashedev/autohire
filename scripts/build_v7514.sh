#!/usr/bin/env bash
# Build AutoHire-v7.5.14.zip — diagnostics build on top of v7.5.13 (E2E-verified).
# Baseline = v7.5.13 (preserves the evaluate() early-return fix, worker except fix,
# web_search HTTP migration, v7.5.11 security, data/jd, HTML). Overlays the v7.5.14
# diagnostics: startup key-status log, /api/config endpoint, precise error messages.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7514"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.13-Corrected-Source.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.14.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/scripts/PATCH-NOTES-v7.5.14.md" "$PKG/PATCH-NOTES-v7.5.14.md"

README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.14 (diagnostics for the ZAI_API_KEY config step; E2E-verified)\n\n> v7.5.14 = v7.5.13 + self-diagnosing key config: startup console log, GET /api/config, and precise failed-eval errors naming the exact .env path. No engine logic change (still 27/27 E2E PASS). If Deep Match shows "ZAI_API_KEY is not set", check the server console or /api/config — see PATCH-NOTES-v7.5.14.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.13/d;}' "$README" | sed '1{/^> v7\.5\.13/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
