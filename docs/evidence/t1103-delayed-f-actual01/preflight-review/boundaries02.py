# Pure-memory root main validation / actual inherited guard; no service or browser.
import runpy,json,datetime as dt
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
ns=runpy.run_path('/private/tmp/t1105-root-review/probe03.py');root=ns['root'];make=ns['make'];s=ns['s'];OUT=ns['OUT'];results=[]
class Reached(Exception):pass
class OutputStop:
 def exists(self):return False
 def mkdir(self):raise Reached('passed all execution preflight; stopped before creating output/browser')
now=dt.datetime.now(dt.timezone.utc)
offline=deepcopy(s);offline.update(phase='offline',ready=False,connected=False,world=None,pending=None,latest=[]);offline['transport'].update(zone_connections=0,handoffs=[])
runtime=dict(execution_source_commit='head',driver_source_sha256={},deployment_sha256='sha',attested_at_utc=now.isoformat(),offline_state=offline,gateway_pid=123)
lease=dict(owner='root',status='active',purpose=root.PURPOSE,character=root.m.CHARACTER,slot=2,max_logins=1,max_use=1,max_moves=12,max_buy=1,max_gp=500,max_resync=1,max_seconds=600,source_commit='head',wrapper_sha256='sha',script_sha256='sha',runtime_sha256='sha',issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),gateway_pid=123,before_offline_epoch=offline['epoch'],before_last_close=offline['transport']['last_close'])
def main_case(name,change):
 l=deepcopy(lease);change(l)
 def read(p):return l if p==root.LEASE else runtime
 with patch.object(root.sys,'argv',['probe','--execute']),patch.object(root,'OUT',OutputStop()),patch.object(root,'sources',lambda:((),{})),patch.object(root,'sha',lambda p:'sha'),patch.object(root,'read',read),patch.object(root.loading,'local',lambda *a,**k:deepcopy(offline)),patch.object(root.subprocess,'check_output',return_value='head\n'),patch.object(root.m,'complete_offset',return_value=0):
  try:root.main();accepted=False;reason='unexpected return'
  except Reached as e:accepted=True;reason=str(e)
  except AssertionError as e:accepted=False;reason=str(e)
 results.append(dict(case=name,preflight_accepted=accepted,reason=reason))
main_case('normal600 lease positive',lambda l:None)
main_case('issued attestation mismatch',lambda l:l.update(issued_at_utc=(now-dt.timedelta(seconds=1)).isoformat()))
main_case('boolean gateway pid',lambda l:l.update(gateway_pid=True))
main_case('wrong lease gateway_pid',lambda l:l.update(gateway_pid=456))
main_case('expiry one day despite600 budget',lambda l:l.update(expires_at_utc=(now+dt.timedelta(days=1)).isoformat()))

def guard_case(kind):
 x=make();x.adopt(s,s['epoch']);x.initial=deepcopy(s);x.previous=deepcopy(s);x.consumed=True;x.asset_gate=lambda *a:None;x.source={};x.extra_sources=();x.journal=OUT/'empty-journal';x.journal.write_text('');x.state=lambda:deepcopy(s)
 op={'status':'confirmed','request_id':'12345678-1234-4234-8234-123456789012'};state=deepcopy(s);state['world']['inventory_operation']=op;x.state=lambda:deepcopy(state)
 x.report['requests'].append({'path':root.flow.PATH,'body':{'request_id':op['request_id']}});x.report['quick_item_proof']={'receipt':deepcopy(op)}
 body={'epoch':s['epoch']};x.armed=('/api/resync',body if kind!='inherited_abort' else {'epoch':s['epoch']+1},False)
 route=SimpleNamespace(request=SimpleNamespace(method='POST',url=root.ORIGIN+'/api/resync',post_data_json=body));events=[]
 def continued():
  events.append('continue')
  if kind=='continue_raises':raise OSError('synthetic dispatch uncertain')
 route.continue_=continued;route.abort=lambda:events.append('abort')
 with patch('live_owned_session.source_hashes',return_value={}):x.guard(route)
 return dict(case='guard '+kind,events=events,recovery_retained=x.recovery is not None,resync_stages=sorted(x.resync_stages),resync_recorded=sum(q['path']=='/api/resync' for q in x.report['requests']),errors=x.report['errors'])
for kind in ('inherited_abort','continue_raises','normal_continue'):results.append(guard_case(kind))
(OUT/'boundaries-02.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
