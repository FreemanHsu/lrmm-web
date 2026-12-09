from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import importlib.util,json,hashlib,datetime as dt,sys
from unittest.mock import patch
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1105-root-review')
sys.dont_write_bytecode=True

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
with patch('urllib.request.urlopen',side_effect=AssertionError('NO HTTP')),patch('subprocess.run',side_effect=AssertionError('NO PROCESS')),patch('subprocess.check_output',side_effect=AssertionError('NO PROCESS')):
 root=load('review_t1103',ROOT/'var/t1103_root_runner.py')
 flow=load('review_flow',Path('/Users/jun/.codex/worktrees/t1103/lrmm-web/tests/browser/quickbar_member_item_flow.py'))
root.flow=flow
for f in ['var/t1103_root_runner.py','var/t1103_deployment.py']:
 (OUT/(Path(f).name+'.review02')).write_bytes((ROOT/f).read_bytes())
root.LEASE=OUT/'lease.synthetic.json';root.RUNTIME=OUT/'runtime.synthetic.json'
root.LEASE.write_text('{}');root.RUNTIME.write_text('{}')
lease={'wrapper_sha256':root.sha(ROOT/root.SELF),'script_sha256':root.sha(ROOT/root.loading.ENVELOPE),'expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5)).isoformat()}
Cls=root.build_session({},lease)
old=root.prior();s=deepcopy(old);s['epoch']+=2;s['bridge_ms']+=1000;s['world']['map_collision']['epoch']=s['epoch'];s['world']['consumable_delay_state']['epoch']=s['epoch'];s['transport']['zone_connections']=1;s['transport']['handoffs']=[]
# Synthetic owned authentication context, no runtime/lease or gateway operations.
def make(state=s):
 x=object.__new__(Cls);x.save=lambda:None;x.report={'requests':[{'path':'/api/login','body':{}},{'path':'/api/characters/select','body':{}}],'errors':[],'steps':[]};x.context=None;x.initial=x.previous=None;x.item=None;x.purchase_allowed=False;x.bought=x.spent=0;x.consumed=False;x.recovery=None;x.resync_stages=set();x.owned=True;x.armed=None;x.last_move=x.last_move_before=x.last_npc=x.last_npc_before=None
 x.selections=[{'context':{k:deepcopy(state[k]) for k in ('epoch','retry')}}];x.selections[0]['context']['last_close']=deepcopy(state['transport']['last_close']);return x
results=[]
def case(name,fn):
 try:results.append({'case':name,**fn()})
 except Exception as e:results.append({'case':name,'probe_error':type(e).__name__+': '+str(e)})
def raw_drift():
 q=deepcopy(s);pet=q['world']['pets']['1:0'];raw=bytearray.fromhex(pet['record_hex']);raw[100]^=1;pet['record_hex']=raw.hex();pet['raw_hash']=hashlib.sha256(raw).hexdigest();pet['origin']['record_hex']=pet['record_hex'];pet['origin']['raw_hash']=pet['raw_hash'];x=make(q)
 try:x.quick_item_boundary('fresh',None,q);accepted=True;error=None
 except Exception as e:accepted=False;error=str(e)
 return {'accepted':accepted,'error':error,'raw_offset':100,'expected':'reject unknown historical raw delta'}
case('fresh historical opaque raw drift',raw_drift)
def normal_fresh():
 x=make();x.quick_item_boundary('fresh',None,s);return {'accepted':True,'context_adopted':x.context is not None}
case('fresh unchanged positive',normal_fresh)
def cleanup_fresh_mismatch():
 q=deepcopy(s);q['world']['player']['gold']+=1;x=make(q);x.state=lambda:deepcopy(q);calls=[]
 def write(path,body,action,**kw):
  calls.append(path);x.closing={'public':q['epoch'],'attempt':x.context['attempt'],'retry':q['retry'],'roles':['login','manager','zone']}
 x.write=write
 terminal=deepcopy(q);terminal.update(epoch=q['epoch']+1,phase='offline',ready=False,connected=False,world=None,pending=None,latest=[]);terminal['transport'].update(zone_connections=0,handoffs=[],last_close={'epoch':q['epoch'],'complete':True,'roles':['login','manager','zone']})
 x.wait=lambda fn:terminal
 try:x.close();error=None
 except Exception as e:error=str(e)
 return {'error':error,'context_adopted':x.context is not None,'logout_calls':calls,'expected':'owned auth proved; preserve asset failure and still logout once'}
case('Base.close adoption then historical asset failure',cleanup_fresh_mismatch)
def regular_failure_cleanup():
 q=deepcopy(s);q['world']['player']['gold']+=1;x=make(q)
 try:x.quick_item_boundary('fresh',None,q)
 except AssertionError:pass
 x.state=lambda:deepcopy(q);calls=[]
 def write(path,body,action,**kw):
  calls.append(path);x.closing={'public':q['epoch'],'attempt':x.context['attempt'],'retry':q['retry'],'roles':['login','manager','zone']}
 x.write=write
 terminal=deepcopy(q);terminal.update(epoch=q['epoch']+1,phase='offline',ready=False,connected=False,world=None,pending=None,latest=[]);terminal['transport'].update(zone_connections=0,handoffs=[],last_close={'epoch':q['epoch'],'complete':True,'roles':['login','manager','zone']})
 x.wait=lambda fn:terminal;x.close();return {'logout_calls':calls,'normal_close':x.report.get('normal_close_verified')}
case('flow fresh asset failure then separate close positive',regular_failure_cleanup)
def early_state():
 x=make();x.quick_item_boundary('fresh',None,s)
 before=deepcopy(s);before['bridge_ms']+=1;x.asset_gate(before,'before_buy')
 after=deepcopy(before);after['bridge_ms']+=1;item=dict(slot=13,item=4376,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0);assert '13' not in after['world']['inventory']['pocket'];after['world']['inventory']['pocket']['13']=item;after['world']['player']['gold']-=50
 x.report['purchase_proof']={'receipt':{'status':'confirmed','quantity':1,'total_price':50}};x.quick_item_boundary('after_buy',before,after)
 return {'bought':x.bought,'spent':x.spent,'item':x.item,'accepted':True}
case('post-buy state updated before root asset gate',early_state)
def raw96():
 q=deepcopy(s);pet=q['world']['pets']['1:0'];raw=bytearray.fromhex(pet['record_hex']);raw[96]^=1;pet['record_hex']=raw.hex();pet['raw_hash']=hashlib.sha256(raw).hexdigest();pet['origin']['record_hex']=pet['record_hex'];pet['origin']['raw_hash']=pet['raw_hash'];x=make(q);x.quick_item_boundary('fresh',None,q);return {'accepted':True,'expected':'existing cross-entry 96..99 exception only'}
case('fresh raw96 positive',raw96)
def move_guard():
 x=make();x.quick_item_boundary('fresh',None,s);x.asset_gate=lambda *a:None
 root.navigation=lambda *a,**kw:{'target':[89,113],'remaining_ms':0}
 body={'epoch':s['epoch'],'actors':[{'slot':0,'generation':s['latest'][0]['generation'],'target':[89,113]}]}
 x.prewrite('/api/move',body,s,dispatch=True)
 x.report['requests'].extend({'path':'/api/move','body':body} for i in range(12))
 try:x.prewrite('/api/move',body,s,dispatch=True);blocked=False
 except AssertionError:blocked=True
 return {'without_client_uuid_accepted':True,'thirteenth_blocked':blocked}
case('ordinary move and max12',move_guard)
(OUT/'probe-02.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
