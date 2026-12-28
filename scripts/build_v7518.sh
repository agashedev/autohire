#!/usr/bin/env bash
# Build AutoHire-v7.5.18.zip = v7.5.17 + Python launcher (replaces the fragile .bat logic).
# Baseline = v7.5.17 (preserves: E2E-verified engine, diagnostics, data/jd, HTML, .env.example).
# Adds start.py (Python launcher) + run-server.bat (4-line visible server window) + rewrites
# start-windows.bat to a 4-line minimal form (cd + python start.py + unconditional pause).
set -e
ROOT="/home/z/my-project"
STAGE="/tmp/ah_pkg_v7518"
PKG="$STAGE/AutoHire"
BASE="$ROOT/download/AutoHire-v7.5.17.zip"
OUT_ZIP="$ROOT/download/AutoHire-v7.5.18.zip"

rm -rf "$STAGE"; mkdir -p "$STAGE"
unzip -q "$BASE" -d "$STAGE"

# Re-overlay the engine (defensive) + the new launcher trio + patch notes.
for f in server.py candidate_profile.py evaluate_candidate.py job_search.py \
         jd_fetch.py candidate_profile_manager.py; do
  cp "$ROOT/scripts/$f" "$PKG/scripts/$f"
done
cp "$ROOT/requirements.txt" "$PKG/requirements.txt"
cp "$ROOT/.env.example" "$PKG/.env.example"
cp "$ROOT/scripts/start.py"         "$PKG/start.py"
cp "$ROOT/scripts/start-windows.bat" "$PKG/start-windows.bat"
cp "$ROOT/scripts/run-server.bat"    "$PKG/run-server.bat"
# diagnose.bat from v7.5.16 is carried in the base; keep it as a standalone re-check.
cp "$ROOT/scripts/PATCH-NOTES-v7.5.18.md" "$PKG/PATCH-NOTES-v7.5.18.md"

# Bump the README banner.
README="$PKG/README.md"
if [ -f "$README" ]; then
  tmp=$(mktemp)
  printf '# AutoHire — v7.5.18 (Python launcher; .bat can no longer flash-and-die; E2E-verified)\n\n> v7.5.18 = the launcher logic moved to Python (start.py). start-windows.bat is now 4 lines (cd + python start.py + pause) so the window can NEVER flash-and-die. Double-click start-windows.bat -> it starts the server in its own window, polls, prints [OK]/[FAIL], and the server opens AutoHire.html. See PATCH-NOTES-v7.5.18.md.\n\n' > "$tmp"
  sed '1{/^# AutoHire — v7\.5\.17/d;}' "$README" | sed '1{/^> v7\.5\.17/d;}' | sed '1{/^$/d;}' >> "$tmp"
  mv "$tmp" "$README"
fi

find "$PKG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$PKG/scripts/.eval_cache" "$PKG/scripts/.taskstore" "$PKG/scripts/.refresh.log" \
      "$PKG/server.log" 2>/dev/null || true

rm -f "$OUT_ZIP"
( cd "$STAGE" && zip -rq "$OUT_ZIP" AutoHire )
echo "built: $OUT_ZIP ($(du -h "$OUT_ZIP" | cut -f1))"
echo "total files: $(unzip -l "$OUT_ZIP" | tail -1 | awk '{print $2}')"
