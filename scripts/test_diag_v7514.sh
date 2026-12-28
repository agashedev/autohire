#!/usr/bin/env bash
# Verify the v7.5.14 diagnostics: startup log + /api/config reflect the key state.
set -e
ROOT=/home/z/my-project
T=/tmp/ah_diag
rm -rf "$T"; mkdir -p "$T/AutoHire/scripts" "$T/AutoHire/data/jd"
for f in server candidate_profile evaluate_candidate job_search jd_fetch candidate_profile_manager; do
  cp "$ROOT/scripts/$f.py" "$T/AutoHire/scripts/$f.py"
done
touch "$T/AutoHire/data/jd/.keep"

echo "=== compile check ==="
python3 -m py_compile "$T/AutoHire/scripts/server.py" "$T/AutoHire/scripts/candidate_profile.py" && echo "  OK"

echo ""
echo "=== CASE 1: NO .env (the user's current situation) ==="
( cd "$T/AutoHire" && python3 scripts/server.py 8125 --no-browser > "$T/no_env.log" 2>&1 & )
sleep 2
echo "--- startup log ---"; grep -E "ZAI_API_KEY" "$T/no_env.log" || echo "  (no ZAI_API_KEY line in log)"
echo "--- GET /api/config ---"; curl -s http://127.0.0.1:8125/api/config || echo "  (curl failed)"
echo ""
pkill -f "server.py 8125" 2>/dev/null || true; sleep 1

echo "=== CASE 2: .env with a real key ==="
printf 'ZAI_API_KEY=test-key-1234567890abcdef\nZAI_MODEL=glm-4.6\n' > "$T/AutoHire/.env"
( cd "$T/AutoHire" && python3 scripts/server.py 8126 --no-browser > "$T/with_env.log" 2>&1 & )
sleep 2
echo "--- startup log ---"; grep -E "ZAI_API_KEY" "$T/with_env.log" || echo "  (no ZAI_API_KEY line in log)"
echo "--- GET /api/config ---"; curl -s http://127.0.0.1:8126/api/config || echo "  (curl failed)"
echo ""
pkill -f "server.py 8126" 2>/dev/null || true

echo ""
echo "=== CASE 3: .env with EMPTY key (copied .env.example, not filled in) ==="
printf 'ZAI_API_KEY=\n' > "$T/AutoHire/.env"
( cd "$T/AutoHire" && python3 scripts/server.py 8127 --no-browser > "$T/empty_env.log" 2>&1 & )
sleep 2
echo "--- startup log ---"; grep -E "ZAI_API_KEY" "$T/empty_env.log" || echo "  (no ZAI_API_KEY line in log)"
echo "--- GET /api/config ---"; curl -s http://127.0.0.1:8127/api/config || echo "  (curl failed)"
pkill -f "server.py 8127" 2>/dev/null || true
