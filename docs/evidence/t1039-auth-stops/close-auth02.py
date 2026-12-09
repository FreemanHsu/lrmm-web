import json,urllib.request,importlib.util,datetime as dt,hashlib
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');o=R/'var/t1039-moving-actual02';r=json.loads((o/'report.json').read_text());initial=json.loads((R/'var/t1039-runtime02.json').read_text())['offline_state']
spec=importlib.util.spec_from_file_location('envelope',R/'var/t1039_root_runner.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);d,auth=m.modules()
def get(path='state'):return json.load(urllib.request.urlopen(d.ORIGIN+'/api/'+path,timeout=10))
s=get();j=R/'var/standalone-events.ndjson'
with j.open('rb')as f:f.seek(r['authentication_journal_offset']);data=f.read(2*1024*1024+1)
assert len(data)<=2*1024*1024
filtered=[];idle=[]
for line in data.splitlines():
 q=json.loads(line)
 if not initial['last_event_id']<q['id']<=s['last_event_id']:continue
 if q['type']=='hero_revival':
  assert q['state']=={'eligible':False,'death_revision':0,'operation':None} and q['epoch']==initial['epoch']+1
  idle.append(q)
 else:filtered.append(line)
assert len(idle)==1 and idle[0]['id']==6 and idle[0]['bridge_ms']<=s['bridge_ms']
tmp=o/'auth-filtered-private.tmp';tmp.write_bytes(b'\n'.join(filtered)+b'\n');tmp.chmod(0o600)
try:rows=auth.auth_journal_rows(tmp,0,initial,s)
finally:tmp.unlink()
proof=auth.auth_boundary(initial,s,r['requests'],rows,cleanup=True,known=[])
body={'epoch':s['epoch'],'selection_id':proof['selection_id']};assert not (o/'auth-close.json').exists()
rec=dict(status='before_owned_cancel',before=s,body=body,proof=proof,strict_idle_hero_notification=idle,original_report_sha256=hashlib.sha256((o/'report.json').read_bytes()).hexdigest())
p=o/'auth-close.json';p.write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
token=get('config')['token'];fresh=get();assert all(fresh[k]==s[k]for k in ('epoch','phase','retry','world','pending','character_selection','transport'))
req=urllib.request.Request(d.ORIGIN+'/api/characters/cancel',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Bridge-Token':token},method='POST')
rec['cancel_attempted']=True;p.write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
with urllib.request.urlopen(req,timeout=15)as resp:rec['response']=json.load(resp)
a=get();assert a['phase']=='offline'and a['epoch']==s['epoch']+1 and a['retry']==s['retry']and a['world']is None and a['pending']is None and not a['connected']and not a['ready']and a['latest']==[]and a['transport']==dict(last_close=dict(epoch=s['epoch'],complete=True,roles=['login','manager']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
rec.update(status='verified_auth_only_cancel',after=a);p.write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
lp=R/'var/t1039-lease02.json';lease=json.loads(lp.read_text());lease.update(status='released',released_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),terminal_epoch=a['epoch'],reason='Auth-only stop; exact no-zone selection cancel; no gameplay');lp.write_text(json.dumps(lease,indent=2)+'\n')
print({'closed_auth_epoch':s['epoch'],'offline':a['epoch'],'no_character_selection':True,'no_gameplay':True})
