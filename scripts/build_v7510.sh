#!/usr/bin/env bash
# Build AutoHire-v7.5.10-Corrected-Source.zip — the Python+HTML line, sequenced
# after v7.5.9 (which was the Next.js/TS dashboard). Same content as
# AutoHire-app.zip plus a PATCH-NOTES-v7.5.10.md and a README version banner.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7510"
PKG="$STAGE/AutoHire"
SRC_ZIP="$ROOT/download/AutoHire-app.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.10-Corrected-Source.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$SRC_ZIP" -d "$STAGE"

# overlay rebuilt engine modules (the fixes live here)
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
[ -f "$ROOT/scripts/refresh.sh" ] && cp "$ROOT/scripts/refresh.sh" "$PKG/scripts/refresh.sh"

# overlay updated AutoHire.html wherever it lives in the package
HTML_REL=$(find "$PKG" -name 'AutoHire.html' | head -1)
if [ -n "$HTML_REL" ]; then cp "$ROOT/download/AutoHire.html" "$HTML_REL"; fi

# overlay requirements.txt
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"

# add the v7.5.10 patch notes (authoritative changelog + stack note)
cp "$ROOT/scripts/PATCH-NOTES-v7.5.10.md" "$PKG/PATCH-NOTES-v7.5.10.md"

# prepend a one-line version banner to README.md so the version is obvious on open
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.10 Corrective Source (Python + single-file HTML line)\n\n> See PATCH-NOTES-v7.5.10.md for the stack note (v7.5.9 was Next.js/TypeScript; v7.5.10 is Python+HTML) and what changed.\n\n' > "$tmp"
  cat "$README" >> "$tmp"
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
