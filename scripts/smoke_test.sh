#!/usr/bin/env bash
# Smoke-test the PACKAGED app end-to-end: extract AutoHire-app.zip, start its
# server, POST a 2-JD pool evaluation via the real HTTP API, poll to completion,
# and assert the rebuilt engine surfaces trajectoryVerdict + new dimension names.
set -e
ROOT="/home/z/my-project"
PKG="/tmp/ah_smoke/AutoHire"
PORT=8011

rm -rf /tmp/ah_smoke; mkdir -p /tmp/ah_smoke
unzip -q "$ROOT/download/AutoHire-app.zip" -d /tmp/ah_smoke

cd "$PKG"
python3 scripts/server.py "$PORT" --no-browser > /tmp/ah_smoke/server.log 2>&1 &
SRV=$!
echo "server pid $SRV (log: /tmp/ah_smoke/server.log)"

READY=0
for i in $(seq 1 40); do
  if curl -s -o /dev/null "http://localhost:$PORT/ping"; then READY=1; break; fi
  sleep 0.5
done
if [ "$READY" != "1" ]; then echo "✗ server not ready"; cat /tmp/ah_smoke/server.log | tail -20; kill $SRV; exit 1; fi
echo "✓ server ready"

JD1="$PKG/data/jd/https_in_linkedin_com_jobs_view_head_of_call_center_operations_at_finkraft_4433454788.txt"
JD2="$PKG/data/jd/https_in_linkedin_com_jobs_view_associate_director_business_transformation_at_firstsource_.txt"
RESP=$(curl -s -X POST "http://localhost:$PORT/api/evaluate" \
  -F "resume=@$ROOT/data/resume_shruti.txt" \
  -F 'preferences={"targetTitles":[],"locations":[],"workModes":[],"excludeRoles":[],"salaryFloor":null}' \
  -F "mode=pool" \
  -F "jd_set=$JD1,$JD2")
EVAL_ID=$(echo "$RESP" | python3 -c "import sys,json; print(json.load(sys.stdin).get('evaluation_id',''))")
echo "eval_id: $EVAL_ID"

for i in $(seq 1 80); do
  S=$(curl -s "http://localhost:$PORT/api/evaluate/status/$EVAL_ID")
  ST=$(echo "$S" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['status'], d.get('jobsEvaluated',0),'/',d.get('jobsFound',0))" 2>/dev/null)
  echo "  poll $i: $ST"
  echo "$S" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d['status'] in ('completed','failed','cancelled','partial') else 1)" 2>/dev/null && break
  sleep 3
done

curl -s "http://localhost:$PORT/api/evaluate/status/$EVAL_ID" | python3 -c "
import sys,json
d=json.load(sys.stdin)
print('final status:', d['status'])
res=d.get('results',[])
print('results:', len(res))
for r in res:
    dims=list((r.get('suitability',{}).get('dimensions') or {}).keys())
    print('  -', (r.get('job',{}).get('title','') or '')[:38], '| score', r.get('suitability',{}).get('weightedScore'),
          '| traj:', r.get('trajectoryVerdict'), '| rec:', r.get('recommendation'), '| conf:', r.get('confidence'))
    print('     dims:', dims)
has_traj = all(r.get('trajectoryVerdict') for r in res)
has_newdims = any('trajectoryFit' in (r.get('suitability',{}).get('dimensions') or {}) and 'coreFunctionFit' in (r.get('suitability',{}).get('dimensions') or {}) for r in res)
print()
print('ASSERT trajectoryVerdict on every result:', 'PASS' if has_traj else 'FAIL')
print('ASSERT new domain-agnostic dimensions present:', 'PASS' if has_newdims else 'FAIL')
print('SMOKE:', 'PASS ✅' if (has_traj and has_newdims) else 'FAIL ❌')
"
kill $SRV 2>/dev/null
