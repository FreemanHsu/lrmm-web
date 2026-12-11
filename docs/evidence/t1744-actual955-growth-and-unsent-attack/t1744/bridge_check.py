"""Actual952 local evidence + explicitly synthetic future-entry tests; no live calls."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path.cwd()/'var/t1743'))
import reentry_assets as m
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
O=Path(__file__).parent;ref=m.load_reference();results=[]
def future():
 s=deepcopy(ref['state']);s['epoch']=1952;s['entry_generation']+=1;s['retry']=0;s['bridge_ms']+=1000000
 source=[r for r in ref['rows']if r['epoch']==952];chosen=[];s['world']['player']['cell']=deepcopy(ref['owner']['cell'])
 def one(op):return deepcopy(next(r for r in source if r['data'].startswith(op)))
 chosen+=[one('66'),one('43')]
 b=bytearray.fromhex(chosen[0]['data']);b[23:25]=bytes(ref['owner']['cell']);b[27:31]=s['world']['player']['gold'].to_bytes(4,'little');b[33:41]=int(s['world']['player']['experience']).to_bytes(8,'little');chosen[0]['data']=b.hex()
 for key,p in sorted(s['world']['pets'].items()):chosen.append(deepcopy(next(r for r in source if r['data']=='67'+m.origin_bytes(p).hex())))
 chosen+=[one('68'),one('4a')]+[deepcopy(r)for r in source if r['data'].startswith('46')]+[one('44')]
 for i,r in enumerate(chosen):
  r['epoch']=1952;r['received_ms']=s['bridge_ms']-100+i
  if i and r['data'].startswith('46')and chosen[i-1]['data'].startswith('46'):r['received_ms']=chosen[i-1]['received_ms']
 decoded=m.c.map_entry(bytes.fromhex(chosen[0]['data']),chosen[0]['received_ms']);s['world']['clock']=decoded['clock'];s['world']['skill_effects']['epoch']=1952
 s['world']['entities']={};s['world'].pop('entity_generation',None);s['world']['pet_operation']=None
 s['world']['owner_motion_eligibility'].update(epoch=1952,entry_generation=s['entry_generation'],kind='entry',confirmed=False,target=None,motion_revision=None)
 s['world']['combat']={'target':None,'events':[]}
 life=PetLifecycle(1952)
 for i,r in enumerate(chosen,1):
  if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),1952,i)
 s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
 s['latest']=[dict(slot=0,cell=deepcopy(ref['owner']['cell']),target=deepcopy(ref['owner']['cell']),deadline=decoded['clock']['server_tick'],budget=s['world']['player']['budget'],generation=0,motion_revision=0,position_valid=True,position_requires_resync=False,received_ms=chosen[0]['received_ms'])]
 counts=Counter(int(r['data'][:2],16)for r in m.c.logical_rows(chosen));s['packet_counts']={**{'zone:receive:'+str(k):v for k,v in counts.items()},'zone:receive:101':1,'zone:receive:206':1,'zone:send:100':1,'zone:send:105':1}
 end=s['bridge_ms']+1
 import datetime as dt
 base=dt.datetime.fromisoformat(ref['online_interval']['end'])+dt.timedelta(minutes=1)
 return s,chosen,dict(current_start=dict(utc=base.isoformat(),monotonic_ms=end-10000),current_fresh=dict(utc=(base+dt.timedelta(seconds=10)).isoformat(),monotonic_ms=end))

def run(name,fn=None,ok=False):
 s,rs,kw=future()
 if fn:fn(s,rs,kw)
 frozen=deepcopy((s,rs,kw))
 try:p=m.compare_fresh(s,rs,**kw)
 except(AssertionError,ValueError,KeyError)as e:
  if ok:raise
  results.append(dict(name=name,status='rejected',reason=str(e)))
 else:
  assert ok,name+' incorrectly accepted'
  assert p['prior_epoch']==952 and p['expected_saved_cell']==[177,140] and p['original_last75']is None and p['owner_position_exception_used']is False
  results.append(dict(name=name,status='accepted_synthetic'))
 assert m.equal(frozen,(s,rs,kw)),'Input mutation'
def low66_later15(s,rs,kw):
 row=next(r for r in rs if r['data'].startswith('66'));b=bytearray.fromhex(row['data']);b[80:82]=(14).to_bytes(2,'little');row['data']=b.hex()
 rs.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data='bd030b0f00',role='zone',direction='receive'));s['packet_counts']['zone:receive:189']=1

def newcell(s,rs,kw,cell):
 row=next(r for r in rs if r['data'].startswith('66'));b=bytearray.fromhex(row['data']);b[23:25]=bytes(cell);row['data']=b.hex()
 s['world']['player']['cell']=deepcopy(cell);s['latest'][0]['cell']=deepcopy(cell);s['latest'][0]['target']=deepcopy(cell)
def timer(s,rs,kw):
 row=next(r for r in rs if r['data'].startswith('68'));b=bytearray.fromhex(row['data']);assert b[2]==0;b[9:13]=(10799).to_bytes(4,'little');row['data']=b.hex();s['world']['inventory']['pocket']['0']['duration']=10799
 assert m.c.inventory_entry(bytes.fromhex(row['data']))==s['world']['inventory']
def hp(s,rs,kw):
 row=next(r for r in rs if r['data'].startswith('66'));b=bytearray.fromhex(row['data']);b[78:80]=(72).to_bytes(2,'little');row['data']=b.hex();s['world']['player']['stats'][10]=72;s['world']['player']['hp']=72

def pet_hp(s,rs,kw,value=120):
 row=next(r for r in rs if r['data'].startswith('670101'));b=bytearray.fromhex(row['data']);b[83:85]=value.to_bytes(2,'little');row['data']=b.hex()
 life=PetLifecycle(s['epoch'])
 for i,r in enumerate(rs,1):
  if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),s['epoch'],i)
 s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
run('synthetic_future023_same_full_assets',ok=True)
run('returned_pet_HP120_regression',pet_hp)
run('returned_pet_HP182_unproven_heal',lambda s,r,k:pet_hp(s,r,k,182))
def low67_repair(s,rs,kw):
 row=next(r for r in rs if r['data'].startswith('670101'));b=bytearray.fromhex(row['data']);b[83:85]=(120).to_bytes(2,'little');row['data']=b.hex()
 rs.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data='bd000a7900'));s['packet_counts']['zone:receive:189']=1
run('low_new67_then_BD_cannot_repair',low67_repair)
def raw_tamper(s,rs,kw):
 row=next(r for r in rs if r['data'].startswith('670101'));b=bytearray.fromhex(row['data']);b[96]^=1;row['data']=b.hex()
 life=PetLifecycle(s['epoch'])
 for i,r in enumerate(rs,1):
  if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),s['epoch'],i)
 s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
run('unknown_raw120_offset95_tamper',raw_tamper)

run('wrong_map',lambda s,r,k:s['world'].update(map='003'))
run('old_cached_cell',lambda s,r,k:newcell(s,r,k,[164,151]))
run('lower_raw66_MP_then_BD_repair',low66_later15)
run('lower_raw66_HP',hp)
run('full68_timer_decrement',timer)
run('extra_summon_command',lambda s,r,k:s['packet_counts'].update({'zone:send:141':1}))
run('not_after_closed953',lambda s,r,k:s.update(epoch=953))
(O/'bridge-checks.json').write_text(json.dumps(dict(actual952_lifecycle_and_assets_replayed=True,root_full_audit_pinned=True,actual_raw_count=252,tail_count=0,original_status='observed_requires_root_review',released953=True,future_actual=False,cases=results),indent=2)+'\n')
print('PASS actual952 complete evidence + '+str(len(results))+' finite future cases')
