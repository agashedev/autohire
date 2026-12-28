#!/usr/bin/env python3
"""AutoHire Full QA — read-only diagnostics with legacy and candidate-specific schema support."""
from pathlib import Path
from datetime import datetime
import json,csv,sys,subprocess,socket,urllib.request,html,re
ROOT=Path(__file__).resolve().parent.parent; REPORT=ROOT/'reports'; REPORT.mkdir(exist_ok=True); VERSION='7.5.54'
def load(p):
 try:return json.loads(p.read_text(encoding='utf-8-sig')),None
 except Exception as e:return None,f'{type(e).__name__}: {e}'
def records(o):
 if isinstance(o,list):return [x for x in o if isinstance(x,dict)]
 if isinstance(o,dict):
  for k in ('jobs','results','data','evaluations','items'):
   if isinstance(o.get(k),list):return [x for x in o[k] if isinstance(x,dict)]
 return []
def val(d,*keys,default=''):
 for k in keys:
  v=d.get(k)
  if v is not None and v!='':return v
 return default
def csvout(name,rows,fields):
 with (REPORT/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
checks=[]
def ck(n,s,d):checks.append({'check':n,'status':s,'detail':str(d)[:1400]})
ck('Python runtime','PASS' if sys.version_info>=(3,8) else 'WARN',sys.version.split()[0])
for rel in ('download/AutoHire.html','scripts/server.py','scripts/source_health_check.py','scripts/evaluate_candidate.py','data/fetched_jobs.json','data/ranked_jobs.json','data/evaluations.json'):
 f=ROOT/rel;ck('File: '+rel,'PASS' if f.exists() else 'FAIL','present' if f.exists() else 'missing')
pyfiles=list((ROOT/'scripts').glob('*.py'));bad=[]
for f in pyfiles:
 try:compile(f.read_text(encoding='utf-8-sig'),str(f),'exec')
 except Exception as e:bad.append(f'{f.name}: {type(e).__name__}: {e}')
ck('Python syntax scan','PASS' if not bad else 'FAIL',f'{len(pyfiles)} scanned; '+('; '.join(bad[:8]) if bad else 'no syntax errors'))
runner=ROOT/'scripts'/'run_all_tests.py'
if runner.exists():
 try:
  r=subprocess.run([sys.executable,str(runner)],cwd=ROOT,capture_output=True,text=True,timeout=900)
  ck('Full regression suite (every test_*.py)','PASS' if r.returncode==0 else 'FAIL',(r.stdout+'\n'+r.stderr)[-4500:])
 except Exception as e:ck('Full regression suite (every test_*.py)','WARN',e)
data={};pipeline=[]
for fn,stage in [('fetched_jobs.json','retrieved'),('ranked_jobs.json','ranked'),('evaluations.json','evaluated'),('search_results.json','search_results')]:
 obj,err=load(ROOT/'data'/fn);arr=records(obj) if err is None else [];data[stage]=arr
 pipeline.append({'stage':stage,'file':fn,'records':len(arr),'status':'READ' if err is None else 'UNREADABLE','detail':err or type(obj).__name__})
assessment=[];scored=eligible=unscored=failed=0
for j in data['evaluated']:
 score=val(j,'matchScore','match_score','fitment_score','score',default=None); elig=val(j,'eligible','eligibility','eligibility_status',default='');reason=val(j,'eligibilityReason','eligibility_reason','reason')
 dims=j.get('scores') or (j.get('suitability') or {}).get('dimensions',{})
 status=val(j,'evaluation_status','status',default='stored assessment'); isfailed=str(status).lower() in ('failed','error')
 _blob=(str(j.get('summary',''))+' '+str(j.get('confidenceReason',''))+' '+str(j.get('eligibilityReason',''))).lower()
 if 'evaluator failed' in _blob or 'evaluation failed' in _blob or 'runtimeerror' in _blob:isfailed=True;score=None  # a failed call stored as 0 is NOT a score
 scored+=score is not None;unscored+=score is None;eligible+=(elig is True or str(elig).lower() in ('true','eligible','yes'));failed+=isfailed
 url=val(j,'url','job_url','final_url');host=val(j,'source','host',default='')
 if not host and url:
  from urllib.parse import urlparse
  host=urlparse(url).netloc
 assessment.append({'job':val(j,'title','job_title','role'),'company':val(j,'company','company_name'),'fitment':score if score is not None else 'NOT SCORED','eligibility':'Eligible' if elig is True else 'Not eligible' if elig is False else (elig or 'NOT SET'),'reason':reason or val(j,'summary','confidenceReason','confidence_reason'),'recommendation':val(j,'recommendation'),'confidence':val(j,'confidence'),'score_dimensions':json.dumps(dims,ensure_ascii=False) if dims else '', 'evaluation_status':status,'source':host,'url':url})
if data['evaluated'] and not any(('gates' in j) for j in data['evaluated']):ck('Stored assessment schema','WARN','Stored evaluations predate the gate-based evaluator (no gates/trajectory fields). They do not validate the current evaluator - re-run a search to refresh them.')
ck('Assessment records','PASS' if assessment and scored else 'WARN',f'{len(assessment)} stored; {scored} numeric scores; {eligible} eligible; {unscored} unscored; {failed} failed. Snapshot only, not a fresh evaluation.')
sets={k:{val(x,'url','job_url','final_url') for x in a if val(x,'url','job_url','final_url')} for k,a in data.items()}
for x in pipeline:x['url_count']=len(sets[x['stage']]);x['overlap_with_evaluated']=len(sets[x['stage']]&sets['evaluated'])
# Saved source-health report: never imply that it was freshly probed by this QA run.
src=[]
for f in sorted(REPORT.glob('source-health-*.csv')):
 try:
  with f.open(encoding='utf-8-sig',newline='') as h:src=list(csv.DictReader(h))
  if src:break
 except Exception:pass
if not src:
 o,e=load(ROOT/'SOURCE-INTEGRATION-AUDIT-v7.5.49.json');src=o if isinstance(o,list) else o.get('sources',[]) if isinstance(o,dict) else []
source=[{'source':x.get('source',''),'type':x.get('type',''),'endpoint':x.get('url',''),'status':x.get('status',''),'http_status':x.get('http_status',''),'jobs_returned':x.get('jobs_returned',''),'detail':x.get('detail',''),'checked_at':x.get('checked_at',''),'evidence':'saved local health snapshot — not freshly probed'} for x in src]
ports=[]
for port in (8000,8877,5000,3000):
 try:
  with socket.create_connection(('127.0.0.1',port),timeout=.3):ports.append(port)
 except OSError:pass
ck('Local AutoHire server','PASS' if ports else 'INFO',f'listening on {ports}' if ports else 'Not running; start AutoHire before live endpoint checks.')
for port in ports:
 try:
  with urllib.request.urlopen(f'http://127.0.0.1:{port}/ping',timeout=3) as r: ping=json.loads(r.read().decode('utf-8','replace'))
  if ping.get('server') != 'AutoHire companion':
   ck(f'HTTP {port}/ping','INFO','Port is occupied by another local service; skipped AutoHire route probes.'); continue
 except Exception as e:
  ck(f'HTTP {port}/ping','INFO',f'Not an AutoHire server; skipped route probes ({type(e).__name__}).'); continue
 for route in ('/ping','/AutoHire.html','/api/search-sources','/api/portals/status'):
  try:
   with urllib.request.urlopen(f'http://127.0.0.1:{port}{route}',timeout=4) as r:body=r.read(100000).decode('utf-8','replace');code=r.status
   if route=='/ping':
    actual=json.loads(body).get('version','unknown');ck(f'HTTP {port}{route}','PASS' if actual==VERSION else 'WARN',f'HTTP {code}; server={actual}; package={VERSION}')
   else:ck(f'HTTP {port}{route}','PASS' if code==200 else 'WARN',f'HTTP {code}; bytes sampled={len(body)}')
  except Exception as e:ck(f'HTTP {port}{route}','FAIL',f'{type(e).__name__}: {e}')
reachable=sum('jobs returned' in str(x.get('status','')).lower() for x in source);errors=sum('error' in str(x.get('status','')).lower() for x in source);notint=sum('not integrated' in str(x.get('status','')).lower() for x in source);keyreq=sum('key required' in str(x.get('status','')).lower() for x in source);rawsum=sum(int(x.get('jobs_returned') or 0) for x in source if str(x.get('jobs_returned') or '').isdigit())
actions=[]
if unscored:actions.append(('Review unscored evaluations',f'{unscored} stored records have no numeric matchScore. Keep them NOT SCORED; inspect error/status and run a fresh evaluation.'))
if errors:actions.append(('Repair unstable public feeds',f'{errors} sources failed in the saved source-health snapshot; investigate large Greenhouse responses and Lever timeouts.'))
if notint:actions.append(('Expand authorised source connectors',f'{notint} portal destinations are not integrated. Login status is not equivalent to job-search connectivity.'))
if keyreq:actions.append(('Aggregator API access',f'{keyreq} sources require API keys; keep credentials in local .env and never in a shared ZIP.'))
if not ports:actions.append(('Run live endpoint checks','Start AutoHire using start.bat, then rerun RUN_FULL_AUTOHIRE_QA.bat.'))
if not actions:actions.append(('Review report','No additional actions inferred from available snapshots.'))
csvout('SOURCE_COVERAGE.csv',source,['source','type','endpoint','status','http_status','jobs_returned','detail','checked_at','evidence'])
csvout('JOB_PIPELINE_QA.csv',pipeline,['stage','file','records','status','detail','url_count','overlap_with_evaluated'])
csvout('ASSESSMENT_QA.csv',assessment,['job','company','fitment','eligibility','reason','recommendation','confidence','score_dimensions','evaluation_status','source','url'])
csvout('QA_CHECKS.csv',checks,['check','status','detail'])
with (REPORT/'REPAIR_ACTIONS.html').open('w',encoding='utf-8') as f:
 f.write('<!doctype html><meta charset="utf-8"><h1>AutoHire repair actions</h1><ol>');[f.write(f'<li><b>{html.escape(a)}</b><p>{html.escape(b)}</p></li>') for a,b in actions];f.write('</ol>')
passed=sum(x['status']=='PASS' for x in checks);fails=sum(x['status']=='FAIL' for x in checks);warns=sum(x['status'] in ('WARN','INFO') for x in checks)
with (REPORT/'FULL_QA_REPORT.html').open('w',encoding='utf-8') as f:
 f.write('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>AutoHire Full QA</title><style>body{font:15px Arial;max-width:1100px;margin:32px auto;padding:0 18px;color:#202938}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:8px;text-align:left}th{background:#f2f4f7}</style>')
 f.write(f'<h1>AutoHire Full QA Report</h1><p>Generated {datetime.now().isoformat(timespec="seconds")} | Package v{VERSION}</p><h2>{passed} PASS · {fails} FAIL · {warns} INFO/WARN</h2>')
 f.write(f'<h2>Assessments</h2><p>{len(assessment)} stored assessments; {scored} numeric scores; {eligible} eligible; {unscored} unscored; {failed} failed. Fields mapped from the actual stored schema. This is a saved snapshot, not a fresh evaluation.</p>')
 f.write(f'<h2>Source snapshot</h2><p>{reachable} reachable with jobs; {errors} errors; {notint} not integrated; {keyreq} API key required; {rawsum} raw source records. Saved snapshot only, not a live probe.</p><h2>Checks</h2><table><tr><th>Check</th><th>Status</th><th>Details</th></tr>')
 for x in checks:f.write('<tr>'+''.join('<td>'+html.escape(str(x[k]))+'</td>' for k in ('check','status','detail'))+'</tr>')
 f.write('</table><h2>Next actions</h2><ol>');[f.write(f'<li><b>{html.escape(a)}</b> — {html.escape(b)}</li>') for a,b in actions];f.write('</ol><p>Read-only diagnostic. No credentials, browser profiles or job data were modified.</p>')
print(f'AutoHire v{VERSION} QA completed. Reports: {REPORT}')
print(f'{passed} PASS | {fails} FAIL | {warns} INFO/WARN; assessments {len(assessment)} total / {scored} scored / {eligible} eligible / {unscored} unscored')
