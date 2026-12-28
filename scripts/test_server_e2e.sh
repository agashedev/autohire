#!/usr/bin/env bash
# Phase 1 — server HTTP end-to-end test.
# Starts the server, POSTs Shruti's resume (pool mode, 10 JDs), polls status,
# verifies the full HTTP flow (multipart upload → async worker → ranked results).
# Cache hits from the regression make this fast (no new z-ai calls for cached evals).
set -u
cd /home/z/my-project
PORT=8765
python3 -I scripts/server.py $PORT >/tmp/srv_e2e.log 2>&1 &
SRV=$!
trap "kill $SRV 2>/dev/null" EXIT
sleep 2.5

echo "=== 1) POST /api/evaluate (multipart: resume + mode=pool + jd_set=test10) ==="
RESP=$(curl -s -X POST "http://localhost:$PORT/api/evaluate" \
  -F "resume=@data/resume_shruti.txt" \
  -F "mode=pool" \
  -F "jd_set=test10" \
  -F 'preferences={"targetTitles":[],"locations":[],"workModes":[],"excludeRoles":[],"salaryFloor":null}')
echo "$RESP"
EVAL_ID=$(echo "$RESP" | python3 -I -c "import sys,json;print(json.load(sys.stdin).get('evaluation_id',''))")
if [ -z "$EVAL_ID" ]; then echo "FAIL: no evaluation_id"; exit 1; fi

echo "=== 2) poll /api/evaluate/status/$EVAL_ID (until completed/partial/failed, max 60s) ==="
for i in $(seq 1 30); do
  sleep 2
  S=$(curl -s "http://localhost:$PORT/api/evaluate/status/$EVAL_ID")
  STATUS=$(echo "$S" | python3 -I -c "import sys,json;d=json.load(sys.stdin);print(d.get('status','?'),d.get('jobsEvaluated',0),'/',d.get('jobsFound',0),'res=',len(d.get('results',[])))")
  echo "  poll $i: $STATUS"
  case "$STATUS" in
    completed*|partial*|failed*|cancelled*) break ;;
  esac
done

echo "=== 3) final results summary ==="
curl -s "http://localhost:$PORT/api/evaluate/status/$EVAL_ID" | python3 -I -c "
import sys,json
d=json.load(sys.stdin)
print('status:', d['status'], '| jobsFound:', d['jobsFound'], '| evaluated:', d['jobsEvaluated'])
r=d['results']
elig=[x for x in r if x.get('eligible')]
print('eligible:', len(elig), '/', len(r))
for x in r[:4]:
    s=x.get('suitability',{}).get('weightedScore',0)
    print(f\"  [{s:>3}] {'elig' if x.get('eligible') else 'inel'} {str(x.get('recommendation')):>16}  gates={len(x.get('gates',[]))}  conf={x.get('confidence')}  {x.get('job',{}).get('title','')[:40]}\")
"
echo "=== 4) static file serving check ==="
curl -s -o /dev/null -w "AutoHire_auto.html: HTTP %{http_code}\n" "http://localhost:$PORT/AutoHire_auto.html"
echo "DONE"
