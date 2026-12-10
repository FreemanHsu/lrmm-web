"""One fixed static3709 SELECT through the existing owned-console transport."""
from pathlib import Path
import datetime as dt
import hashlib,json,re,subprocess,sys,urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
SOURCE='docs/evidence/t1120-pocket-equipment-source/item3709.json'
OUT=ROOT/'var/t1128-current3709-01'
DEPLOY=ROOT/'var/t1123-deployment01.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):
 assert not p.exists();p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def query():
 old=read(ROOT/SOURCE)['fields'];fields=tuple(k for k in old if k!='name')
 assert fields[0]=='idx' and all(re.fullmatch('[a-zA-Z0-9_]+',k) and re.fullmatch('[0-9]+',old[k]) for k in fields)
 values=[int(old[k]) for k in fields];assert values[0]==3709
 sql=('SELECT 11280,'+','.join('COALESCE(`'+k+'`,-1)' for k in fields)
      +' FROM S_Data.s_item WHERE idx=3709 UNION ALL SELECT 11281,'
      +'(SELECT COUNT(*) FROM (SELECT idx FROM S_Data.s_item WHERE idx=3709 LIMIT 2) bounded_item)'
      +',0'*(len(fields)-1)+' LIMIT 3;')
 return fields,sql,[[11280]+values,[11281,1]+[0]*(len(fields)-1)]
def state():
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 s=json.load(opener.open('http://127.0.0.1:18800/api/state',timeout=5))
 prior=read(ROOT/'var/t1114-offline-after03.json')
 assert all(s[k]==prior[k] for k in ('epoch','retry','phase','ready','connected','world','pending','transport','latest'))
 assert s['epoch']==786 and s['phase']=='offline' and s['world'] is None and not s['latest'] and s['transport']['last_close']['complete'] is True
 return {k:s[k] for k in ('epoch','retry','phase','ready','connected','world','pending','transport','latest')}
def main():
 assert sys.argv[1:] in (['--describe'],['--execute'])
 fields,sql,expected=query()
 if sys.argv[1:]==['--describe']:
  print(json.dumps({'read_only':True,'sql':sql,'fields':fields,'expected_historical_rows':expected},ensure_ascii=False));return
 assert not OUT.exists()
 deployment=read(DEPLOY)
 for kind in ('gateway','ssh'):
  pid=str(deployment[kind+'_pid'])
  assert subprocess.check_output(['ps','-p',pid,'-o','lstart='],text=True).strip()==deployment[kind+'_lstart']
  assert '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
 assert subprocess.run(['lsof','-nP','-a','-p',str(deployment['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
 before=state();OUT.mkdir()
 paths=('var/t1128_read_configuration.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py',SOURCE)
 sources={p:sha(ROOT/p) for p in paths}
 started=dt.datetime.now(dt.timezone.utc).isoformat()
 lease=dict(owner='root',status='active',purpose='one fixed read-only3709 configuration query',game_actions=False,maximum_console_sessions=1,retries=0,before=before,gateway_pid=deployment['gateway_pid'],source_sha256=sources,started_utc=started,expected_end='owned console logged out; same offline786; no game actions')
 put(OUT/'lease-active.json',lease)
 result=dict(status='running',read_only=True,actual_game_server=False,query=sql,fields=fields,expected_historical_rows=expected,source_sha256=sources,deployment_sha256=sha(DEPLOY),loaded_commit=deployment['source_commit'],observed_start_utc=started,console_logged_out=False)
 credentials={}
 try:
  credentials=load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc'))
  assert state()==before and sources=={p:sha(ROOT/p) for p in paths}
  reply=run_fixed_query(credentials,sql,allowed_queries=(sql,))
  result.update(console_logged_out=reply.get('console_logged_out'),rows=reply.get('tabular_rows'),diagnostic=reply.get('diagnostic'))
  rows=result['rows'];assert result['console_logged_out'] is True and type(rows) is list and len(rows)==2
  assert all(type(row) is list and len(row)==len(fields)+1 and all(type(v) is int and 0<=v<=0xffffffff for v in row) for row in rows)
  assert sorted(row[0] for row in rows)==[11280,11281]
  rows=sorted(rows,key=lambda row:row[0]);assert rows[1]==expected[1]
  result.update(status='configuration_observed',matches_historical=rows==expected,current=dict(zip(fields,rows[0][1:])))
 except Exception as error:
  result.update(status='failed',error_type=type(error).__name__)
 finally:
  credentials.clear()
  try:result['offline_after']=state();result['offline_unchanged']=result['offline_after']==before
  except Exception as error:result.update(offline_unchanged=False,offline_error_type=type(error).__name__)
  result['source_hashes_stable']=sources=={p:sha(ROOT/p) for p in paths}
  result['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
  if result['console_logged_out'] is True and result['offline_unchanged'] and result['source_hashes_stable']:
   lease.update(status='released',ended_utc=result['observed_end_utc'])
  put(OUT/'report.json',result);put(OUT/'lease.json',lease)
 print(json.dumps({k:result.get(k) for k in ('status','matches_historical','console_logged_out','offline_unchanged','source_hashes_stable')}))
 return 0 if result['status']=='configuration_observed' and lease['status']=='released' else 1
if __name__=='__main__':raise SystemExit(main())
