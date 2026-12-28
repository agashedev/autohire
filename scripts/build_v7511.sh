#!/usr/bin/env bash
# Build AutoHire-v7.5.11-Corrected-Source.zip — continues the Python+HTML line
# from v7.5.10. Baseline = the v7.5.10 package (preserves README/START_HERE/
# launchers/data/jd); overlays the security-hardened engine + regenerated HTML
# (POST refresh) + PATCH-NOTES-v7.5.11.md + a README version banner.
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7511"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.10-Corrected-Source.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.11-Corrected-Source.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# overlay the security-hardened engine modules (+ refresh.sh)
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
[ -f "$ROOT/scripts/refresh.sh" ] && cp "$ROOT/scripts/refresh.sh" "$PKG/scripts/refresh.sh"

# overlay the regenerated HTML (refresh button now POSTs)
HTML_REL=$(find "$PKG" -name 'AutoHire.html' | head -1)
if [ -n "$HTML_REL" ]; then cp "$ROOT/download/AutoHire.html" "$HTML_REL"; fi

# overlay requirements.txt
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"

# add the v7.5.11 patch notes (security hardening changelog)
cp "$ROOT/scripts/PATCH-NOTES-v7.5.11.md" "$PKG/PATCH-NOTES-v7.5.11.md"

# replace the v7.5.10 patch notes banner so the latest is obvious on open
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.11 Corrective Source (Python + single-file HTML line)\n\n> v7.5.11 = v7.5.10 + local-server security hardening (loopback bind, no wildcard CORS, Host/Origin validation, POST-only refresh). See PATCH-NOTES-v7.5.11.md. v7.5.9 was the Next.js/TypeScript line — different stack, same features.\n\n' > "$tmp"
  # drop the prior v7.5.10 banner lines if present, keep the rest of the README
  sed '1{/^# AutoHire — v7\.5\.10/d;}' "$README" | sed '1{/^> See PATCH-NOTES-v7\.5\.10/d;}' | sed '1{/^$/d;}' >> "$tmp"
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
