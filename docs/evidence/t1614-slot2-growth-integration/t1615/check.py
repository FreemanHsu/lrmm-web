"""Pure candidate checks: actual877 baseline; all movement/gate packets synthetic."""
from copy import deepcopy
from pathlib import Path
import importlib.util,json,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).parent;sys.path.insert(0,str(HERE))
import slot2_exit_assets as g
spec=importlib.util.spec_from_file_location('reference',HERE.parent/'t1613/reentry_assets.py');refmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(refmod)
ref=refmod.load_reference();original=ref['state'];originalrows=ref['rows']

def fixture(gating=True):
 b=deepcopy(original);rs=[deepcopy(r)for r in originalrows if r['epoch']==877]
 start=[179,82] if gating else [88,111];target=[180,84]if gating else[89,111]
 b['world']['player']['cell']=start;b['latest'][0]['cell']=start;b['latest'][0]['target']=start
 for r in rs:
  raw=bytearray.fromhex(r['data'])
  if raw[0]==0x66:raw[23:25]=bytes(start);r['data']=raw.hex()
 body=dict(epoch=877,actors=[dict(slot=0,generation=b['latest'][0]['generation'],target=target)])
 path=[start,[180,83],target]if gating else[start,target]
 geo=dict(local_start=start,local_path=path,reported_path=path)
 a=deepcopy(b);t=b['bridge_ms']
 update=bytes([0x75,*start,*target])+int(b['latest'][0]['deadline']+100).to_bytes(4,'little')
 rs.append(dict(epoch=877,received_ms=t+1,data=update.hex()));a['packet_counts']['zone:receive:117']=a['packet_counts'].get('zone:receive:117',0)+1
 a['packet_counts']['zone:send:114']=a['packet_counts'].get('zone:send:114',0)+1
 req=[dict(path='/api/move',body=deepcopy(body),http_status=200)]
 if not gating:
  a['bridge_ms']=t+2;a['latest'][0].update(g.c.decode_update(update));a['latest'][0]['budget']=b['latest'][0]['budget']
  return b,a,body,req,rs,geo
 rs.append(dict(epoch=877,received_ms=t+2,data='b0'));a['packet_counts']['zone:receive:176']=a['packet_counts'].get('zone:receive:176',0)+1
 a['epoch']=878;a['entry_generation']+=1;a['world']['map']='003';a['world']['player']['cell']=[24,182];a['world']['player']['entity_id']=32
 a['world']['skill_effects'].update(epoch=878,entity=32)
 new=[]
 for i,r in enumerate([r for r in rs if r['received_ms']<=t]):
  q=deepcopy(r);q['epoch']=878;q['received_ms']=t+10+i
  raw=bytearray.fromhex(q['data'])
  if raw[0]==0x66:
   raw[5:7]=(32).to_bytes(2,'little');raw[21:23]=(3).to_bytes(2,'little');raw[23:25]=bytes([24,182]);raw[80:82]=(9).to_bytes(2,'little')
  q['data']=raw.hex();new.append(q)
 # Preserve the real46 dual capture same timestamp contract.
 for i,q in enumerate(new):
  if q['data'].startswith('46')and 'redactions'not in q:q['received_ms']=new[i-1]['received_ms']
 for q in g.c.logical_rows(new):
  k='zone:receive:'+str(bytes.fromhex(q['data'])[0]);a['packet_counts'][k]=a['packet_counts'].get(k,0)+1
 a['packet_counts']['zone:send:105']+=1;rs+=new;a['bridge_ms']=t+50
 a['latest'][0]['cell']=[24,182];a['latest'][0]['target']=[24,182]
 a['transitions'].append(dict(epoch=878,previous_epoch=877,from_map='057',to_map='003',cell=[24,182]))
 return b,a,body,req,rs,geo

results=[]
def case(name,mutate=None,accept=False,gating=True):
 v=list(fixture(gating))
 if mutate:mutate(*v)
 frozen=deepcopy(v)
 try:r=(g.gate_proof if gating else g.move_proof)(*v)
 except (AssertionError,ValueError,KeyError,TypeError)as e:
  if accept:raise
  results.append(dict(name=name,rejected=str(e)))
 else:
  assert accept,name+' unexpectedly accepted';results.append(dict(name=name,synthetic_accepted=True));(HERE/(name+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 assert g.c.raw_equal(v,frozen)

case('normal_owner_move',accept=True,gating=False)
case('synthetic_slot2_gate',accept=True)
case('wrong_generation',lambda b,a,body,r,raw,geo:body['actors'][0].update(generation=999))
case('extra_actor',lambda b,a,body,r,raw,geo:body['actors'].append(dict(slot=1,generation=1,target=[179,84])))
case('no_http',lambda b,a,body,r,raw,geo:r.clear())
case('duplicate_http',lambda b,a,body,r,raw,geo:r.append(deepcopy(r[0])))
case('extra_resync_write',lambda b,a,body,r,raw,geo:a['packet_counts'].update({'zone:send:100':2}))
case('missing_b0',lambda b,a,body,r,raw,geo:raw.remove(next(x for x in raw if x['data']=='b0')))
case('wrong_transport',lambda b,a,body,r,raw,geo:a['transport'].update(zone_connections=2))

def rollback(b,a,body,r,raw,geo):
 for x in raw:
  if x['epoch']==878 and x['data'].startswith('66'):
   q=bytearray.fromhex(x['data']);q[80:82]=(8).to_bytes(2,'little');x['data']=q.hex()
case('new66_mp_rollback_later_bd_restores9',rollback)
case('pet_raw_changed',lambda b,a,body,r,raw,geo:a['world']['pets']['1:1']['stats'].__setitem__(10,1))
case('unknown8326_timer_changed',lambda b,a,body,r,raw,geo:a['world']['inventory']['pocket']['0'].update(duration=1))
case('different_exit',lambda b,a,body,r,raw,geo:body['actors'][0].update(target=[180,85]) ,gating=False)
# Old API remains explicitly057 and rejects actual synthetic003 even before counters.
v=fixture();
try:g.c.current(v[1])
except AssertionError:results.append(dict(name='old_default057_remains_closed',rejected=True))
else:raise AssertionError('old default widened')
g.c.current(v[1],map_id='003')
# Pure ledger accepts one synthetic gate and then only zero-write003 observations.
b,a,body,req,rs,geo=fixture();ledger=g.Slot2ExitAssets(b,rs);ledger.accept_move(a,body,req,rs,geo,final_gate=True);ledger.observe(a,rs)
results.append(dict(name='ledger_gate_then003_idle',synthetic_accepted=True))
try:ledger.accept_move(a,body,req,rs,geo,final_gate=True)
except AssertionError:results.append(dict(name='ledger_gate_not_repeated',rejected=True))
else:raise AssertionError('repeated gate')
# Actual1582 confirms cumulative count contract; not a slot2 fixture or asset pass.
actual=json.load(open(HERE.parents[1]/'var/t1582-exit01/report.json'))
old=next(q['state']for q in reversed(actual['steps'])if q['step']=='before_walk_segment')
new=next(q['state']for q in actual['steps']if q['step']=='entered_003')
assert new['packet_counts']['zone:receive:102']==old['packet_counts']['zone:receive:102']+1
assert new['packet_counts']['zone:receive:103']==old['packet_counts']['zone:receive:103']+8
results.append(dict(name='actual1582_cumulative66_67_mechanism_only',verified=True))
(HERE/'checks.json').write_text(json.dumps(dict(actual877_baseline_replayed=True,future_actual=False,cases=results),indent=2)+'\n')
print('PASS',len(results),'finite cases, actual877 baseline; all movement/gate success fixtures synthetic; original inputs unchanged')
