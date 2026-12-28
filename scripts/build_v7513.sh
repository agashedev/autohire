#!/usr/bin/env bash
# Build AutoHire-v7.5.13-Corrected-Source.zip — E2E-verified continuation of the
# CLI->HTTP-API line. Baseline = the v7.5.12 package (preserves README/START_HERE/
# launchers/data/jd + the v7.5.11 security hardening + v7.5.12 zai_chat + failed-eval
# card); overlays the v7.5.13 engine fixes: evaluate() early-return (the critical
# fake-zero-clobber bug), worker except-block fix, zai_function + web_search migration
# (live mode now CLI-free too).
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7513"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.12-Corrected-Source.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.13-Corrected-Source.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# overlay the v7.5.13 engine modules
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
[ -f "$ROOT/scripts/refresh.sh" ] && cp "$ROOT/scripts/refresh.sh" "$PKG/scripts/refresh.sh"

# overlay requirements.txt + .env.example (unchanged from v7.5.12; same key powers eval + web_search)
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"

# add the v7.5.13 patch notes
cp "$ROOT/scripts/PATCH-NOTES-v7.5.13.md" "$PKG/PATCH-NOTES-v7.5.13.md"

# replace the README banner so the latest version is obvious on open
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.13 Corrective Source (Python + single-file HTML line, E2E-verified)\n\n> v7.5.13 = v7.5.12 + the critical fake-zero-clobber fix (evaluate() early-return) + worker except fix + web_search migrated to HTTP (live mode CLI-free too). Verified end-to-end: 27/27 checkpoints. Set ZAI_API_KEY in .env (see .env.example + PATCH-NOTES-v7.5.13.md). No Node.js/npm/z-ai CLI required.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.12/d;}' "$README" | sed '1{/^> v7\.5\.12/d;}' | sed '1{/^$/d;}' >> "$tmp"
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
