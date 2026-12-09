from pathlib import Path
import json,urllib.request,hashlib,datetime,subprocess
R=Path.cwd();out=R/'var/t1033-subset-actual02';assert not(out/'auth-close.json').exists()
def get():return json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=10))
l=json.load(open(R/'var/t1033-root-lease02.json'));assert l['owner']=='root'and l['status']=='active'
r=json.load(open(out/'report.json'));assert [q['path']for q in r['requests']]==['/api/login']and not r['ended_offline']
p=R/'var/standalone-events.ndjson'
with p.open('rb')as f:f.seek(max(0,p.stat().st_size-200000));lines=f.read().splitlines()[1:]
ev=[json.loads(x)for x in lines];ev=[x for x in ev if x.get('epoch') in (711,712,713)and x.get('type')in('phase','login_status','protocol')]
assert [(x['epoch'],x['result'])for x in ev if x['type']=='login_status']==[(711,0),(712,1),(713,1)]
assert not any(x.get('role')=='zone'for x in ev)
assert [(x['epoch'],x['retry'])for x in ev if x['type']=='phase'and x['phase']=='login']==[(711,1),(712,2),(713,3)]
assert '\nn'+str(R)+'\n'in subprocess.check_output(['lsof','-a','-p','88817','-d','cwd','-Fn'],text=True)
s=get();assert(s['epoch'],s['retry'],s['phase'],s['connected'],s['world'],s['pending'])==(713,3,'selecting',True,None,None)
assert s['transport']==dict(last_close=dict(epoch=712,complete=True,roles=['login','manager']),manager_login_result=1,zone_port=None,zone_connections=0,handoffs=[])
c=s['character_selection'];assert c['epoch']==713 and c['status']=='waiting'
body=dict(epoch=713,selection_id=c['selection_id'])
record=dict(status='before_owned_cancel',before=s,body=body,event_proof=ev,original_report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest())
(out/'auth-close.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
req=urllib.request.Request('http://127.0.0.1:18800/api/characters/cancel',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'},method='POST')
with urllib.request.urlopen(req,timeout=20)as resp:record.update(http_status=resp.status,response=json.load(resp))
a=get();record['after']=a
assert(a['epoch'],a['retry'],a['phase'],a['connected'],a['world'],a['pending'])==(714,3,'offline',False,None,None)
assert a['transport']['last_close']==dict(epoch=713,complete=True,roles=['login','manager'])and a['transport']['zone_connections']==0
record['status']='verified_owned_auth_retry_cancel_no_zone';(out/'auth-close.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
l.update(status='released',released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),release_proof=str(out/'auth-close.json'),end_offline_epoch=714,no_zone_or_character_selected=True)
(R/'var/t1033-root-lease02.json').write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
print('Owned711 rejection→712 select timeout→713 verified; guarded normal cancel→offline714; no character/zone/business action; lease02 released')
