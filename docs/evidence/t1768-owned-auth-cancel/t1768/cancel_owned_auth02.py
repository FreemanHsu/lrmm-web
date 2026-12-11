"""Close only this root's world-free auth session; never select/adopt a character.
Earlier complete-close evidence is NOT manufactured to satisfy the old adopter.
"""
from pathlib import Path
import hashlib,json,subprocess,urllib.request,importlib.util,datetime,time
R=Path.cwd();D=R/'var/t1768';OUT=D/'owned-auth-cancel02.json';assert not OUT.exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((R/'var/t1768-growth01/report.json').read_text());runtime=json.loads((R/'var/t1768-runtime01.json').read_text());lease=json.loads((R/'var/t1768-lease01-active.json').read_text());initial=runtime['offline_state']
assert lease['owner']=='root'and lease['status']=='active'and lease['before_offline_epoch']==initial['epoch']==975 and lease['gateway_pid']==runtime['gateway_pid']
assert [q['path']for q in r['requests']]==['/api/login']and r['requests'][0]['body']=={'select_character':True}and r['requests'][0]['http_status']==200
assert r['status']=='failed_cleanup'and not r['normal_close_verified']and not r.get('dispatch_business')and not r.get('dispatch_moves')
assert sha(R/'var/t1768-lease01-active.json')==r['root_lease_sha256']and sha(R/'var/t1768-runtime01.json')==r['root_runtime_sha256']
for p,h in runtime['source_sha256'].items():assert sha(R/p)==h
for p,item in runtime['assets'].items():assert sha(R/'web'/p)==item['sha256']and (R/'web'/p).stat().st_size==item['bytes']
assert sha(R/'assets-manifest.json')==runtime['manifest_sha256']
origin='http://127.0.0.1:18800'
for p,h in runtime['http_sha256'].items():assert hashlib.sha256(urllib.request.urlopen(origin+'/'+p,timeout=10).read()).hexdigest()==h
for key in ('gateway','ssh'):
 pid=str(runtime[key+'_pid']);assert subprocess.check_output(['ps','-p',pid,'-o','lstart='],text=True).strip()==runtime[key+'_lstart'];assert '\nn'+str(R)+'\n'in subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True)
listeners=subprocess.check_output(['lsof','-nP','-a','-p',str(runtime['gateway_pid']),'-iTCP','-sTCP:LISTEN'],text=True);assert len(listeners.splitlines())==2 and '127.0.0.1:18800 (LISTEN)'in listeners
assert subprocess.run(['lsof','-nP','-a','-p',str(runtime['gateway_pid']),'-iTCP:18800','-sTCP:ESTABLISHED'],capture_output=True).returncode==1
# Only our expected local forward ports, and no zone socket was opened.
for port in (33167,33168):assert subprocess.run(['lsof','-nP','-iTCP:'+str(port),'-sTCP:ESTABLISHED'],capture_output=True).returncode==1
get=lambda:json.load(urllib.request.urlopen(origin+'/api/state',timeout=10))
s=get();assert s['phase']=='selecting'and s['mode']=='standalone'and s['connected']is True and s['world']is None and s['pending']is None and not s['ready']and not s['latest']
assert s['epoch']>=976 and s['retry']==s['epoch']-976 and s['transport']['zone_connections']==0 and s['transport']['zone_port']is None and not s['transport']['handoffs']and s['transport']['manager_login_result']==1
selection=s['character_selection'];assert selection['epoch']==s['epoch']and selection['status']=='waiting'and type(selection['selection_id'])is int
# Existing redaction/parser accepts only authentication publications, with no
# world/action event. Exact prior close observations remain missing, not guessed.
def load(name,path):
 sp=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
auth=load('owned_cancel_auth','docs/evidence/t1033-subset-actual03/execution-script.py');filtered=load('owned_cancel_filter','docs/evidence/t1039-loading01/execution-script.py')
rows=filtered.root_auth_rows(auth,R/'var/standalone-events.ndjson',r['authentication_journal_offset'],initial,s)
protocol=[q for q in rows if q['type']=='protocol'];allowed={('login','send',10),('login','receive',11),('login','send',21),('login','receive',22),('login','send',27),('login','receive',28),('manager','send',0),('manager','receive',0),('manager','send',2),('manager','receive',2),('manager','receive',7),('manager','receive',9)}
assert protocol and all((q['role'],q['direction'],q['opcode'])in allowed for q in protocol)
phases=[q for q in rows if q['type']=='phase'and q['phase']=='login'];assert [q['epoch']for q in phases]==list(range(976,s['epoch']+1))and all(q['retry']==q['epoch']-976 for q in phases)
assert all(q.get('phase')in('login','characters','selecting','reconnecting')for q in rows if q['type']=='phase')
current=[q for q in protocol if q['epoch']==s['epoch']]
from collections import Counter
counts=Counter((q['role'],q['direction'],q['opcode'])for q in current);assert s['packet_counts']=={f'{role}:{direction}:{op}':n for (role,direction,op),n in counts.items()}
body=dict(epoch=s['epoch'],selection_id=selection['selection_id']);record=dict(status='before_owned_guarded_auth_cancel',before=s,body=body,auth_events=rows,original_report_sha256=sha(R/'var/t1768-growth01/report.json'),original_failure_preserved=True,earlier_close_observations_complete=False,game_world_entered=False)
OUT.write_text(json.dumps(record,indent=2)+'\n')
# Same local configuration endpoint used by LiveConnection.attach; keep token
# only in process memory and request header, never in evidence or output.
config=json.load(urllib.request.urlopen(origin+'/api/config',timeout=10))
assert config['epoch']==s['epoch'] and config['phase']=='selecting' and type(config['token'])is str
request=urllib.request.Request(origin+'/api/characters/cancel',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Bridge-Token':config['token'],'Origin':origin},method='POST')
with urllib.request.urlopen(request,timeout=20)as response:record.update(http_status=response.status,response=json.load(response))
after=get();record['after']=after;OUT.write_text(json.dumps(record,indent=2)+'\n')
assert record['http_status']==200 and record['response']=={'offline':True,'epoch':s['epoch']+1}
assert after['epoch']==s['epoch']+1 and after['phase']=='offline'and not after['connected']and not after['ready']and after['world']is None and after['pending']is None and not after['latest']
assert after['transport']==dict(last_close=dict(epoch=s['epoch'],complete=True,roles=['login','manager']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
record.update(status='verified_owned_auth_cancel_no_zone',cancel_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),normal_close_verified=True);OUT.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'status':record['status'],'closed_epoch':s['epoch'],'offline_epoch':after['epoch'],'http_status':record['http_status'],'game_world_entered':False}))
