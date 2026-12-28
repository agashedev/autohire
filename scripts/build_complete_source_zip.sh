#!/usr/bin/env bash
# Build AutoHire-QA-Audit-v7.5.23.zip as the COMPLETE project source.
# Includes EVERY file under the project root, excluding ONLY non-source:
#   .git/ (VCS), skills/ (agent skills, gitignored), __pycache__/*.pyc (bytecode),
#   .eval_cache/ + .taskstore/ (runtime cache + SQLite, not source), *.log (runtime logs),
#   and the output zip itself (no self-inclusion).
# Uses find + zip -@ so exclusions are reliable (no cherry-picking).
set -e
ROOT="/home/z/my-project"
OUT="$ROOT/download/AutoHire-QA-Audit-v7.5.23.zip"

rm -f "$OUT"
cd "$ROOT"

# list every file to include (robust path-based exclusions via find)
find . -type f \
  ! -path './.git/*' \
  ! -path '*/__pycache__/*' \
  ! -name '*.pyc' \
  ! -path '*/.eval_cache/*' \
  ! -path '*/.taskstore/*' \
  ! -path './skills/*' \
  ! -name '*.log' \
  ! -path './download/AutoHire-QA-Audit-v7.5.23.zip' \
  -print | sed 's|^\./||' > /tmp/ah_complete_filelist.txt

echo "files to include: $(wc -l < /tmp/ah_complete_filelist.txt)"
cat /tmp/ah_complete_filelist.txt | zip -q "$OUT" -@

echo ""
echo "built: $OUT ($(du -h "$OUT" | cut -f1))"
echo "entries: $(unzip -l "$OUT" | tail -1 | awk '{print $2}')"
