from pathlib import Path
import json,urllib.request,hashlib,datetime,subprocess
R=Path.cwd();o=R/'var/t1033-subset-actual02';p=o/'auth-close.json';initial=json.loads(p.read_text());assert initial['status']=='before_owned_cancel';p.rename(o/'auth-close-missing-local-token.json')
def get(path='state'):return json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/'+path,timeout=10))
config=get('config');token=config.pop('token');s=get();e=s['epoch'];retry=s['retry']
assert 713<=e<=716 and retry==e-710 and s['phase']=='selecting'and s['connected']and s['world']is None and s['pending']is None
assert s['transport']==dict(last_close=dict(epoch=e-1,complete=True,roles=['login','manager']),manager_login_result=1,zone_port=None,zone_connections=0,handoffs=[])
p=R/'var/standalone-events.ndjson'
with p.open('rb')as f:f.seek(max(0,p.stat().st_size-300000));lines=f.read().splitlines()[1:]
ev=[json.loads(x)for x in lines];ev=[x for x in ev if 711<=x.get('epoch',0)<=e and x.get('type')in('phase','login_status','protocol')]
assert [(x['epoch'],x['retry'])for x in ev if x['type']=='phase'and x['phase']=='login']==[(n,n-710)for n in range(711,e+1)]
assert not any(x.get('role')=='zone'for x in ev)
assert all(x['phase']in('login','characters','selecting','reconnecting')for x in ev if x['type']=='phase')
assert '\nn'+str(R)+'\n'in subprocess.check_output(['lsof','-a','-p','88817','-d','cwd','-Fn'],text=True)
c=s['character_selection'];assert c['epoch']==e and c['status']=='waiting';body=dict(epoch=e,selection_id=c['selection_id'])
record=dict(status='before_owned_cancel',before=s,body=body,event_proof=ev,previous_403='Missing local token rejected before api dispatch; no game action',original_report_sha256=hashlib.sha256((o/'report.json').read_bytes()).hexdigest())
(o/'auth-close.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
req=urllib.request.Request('http://127.0.0.1:18800/api/characters/cancel',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Bridge-Token':token},method='POST')
with urllib.request.urlopen(req,timeout=20)as resp:record.update(http_status=resp.status,response=json.load(resp))
a=get();record['after']=a
assert(a['epoch'],a['retry'],a['phase'],a['connected'],a['world'],a['pending'])==(e+1,retry,'offline',False,None,None)
assert a['transport']['last_close']==dict(epoch=e,complete=True,roles=['login','manager'])and a['transport']['zone_connections']==0
record['status']='verified_owned_auth_retry_cancel_no_zone';(o/'auth-close.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
l=json.load(open(R/'var/t1033-root-lease02.json'));assert l['status']=='active'
l.update(status='released',released_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),release_proof=str(o/'auth-close.json'),end_offline_epoch=e+1,no_zone_or_character_selected=True);(R/'var/t1033-root-lease02.json').write_text(json.dumps(l,ensure_ascii=False,indent=2)+'\n')
print('Owned authentication chain verified; guarded normal cancel; offline',e+1,'no character/zone/business action;lease02 released')
