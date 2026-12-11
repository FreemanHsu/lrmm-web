"""Explicit synthetic future fixtures; no actual future entry or game operation."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from types import SimpleNamespace
import datetime as dt,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
D=Path('/Users/jun/Repos/lrmm-web/var/t1735');sys.path.insert(0,str(D));import reentry_assets as m
import entry_after_fresh as continuation
ref=m.load_reference();results=[]
def rebuild(s,rows):
 life=m.PetLifecycle(s['epoch'])
 for i,r in enumerate(m.c.logical_rows(rows),1):
  if r['data'][:2]in('67','bc','bd','b8','b6'):life.apply(bytes.fromhex(r['data']),s['epoch'],i)
 s['world']['pets']=m._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
 active=next(r for r in rows if r['data'].startswith('670000'));own=s['latest'][0]
 seed=m.OwnerPetSession._owner_pet_seed(SimpleNamespace(latest={0:own},pending=None,world=s['world'],motion_proof=True,motion_attack_tainted=False),1,life.snapshot()['records']['0:0'],active['received_ms'],True)
 s['latest']=[own,seed]
 counts=Counter(int(r['data'][:2],16)for r in m.c.logical_rows(rows));s['packet_counts']={**{'zone:receive:'+str(k):v for k,v in counts.items()},'zone:receive:101':1,'zone:receive:206':1,'zone:send:100':1,'zone:send:105':1}
def future():
 s=deepcopy(ref['state']);s['epoch']=1948;s['entry_generation']+=1;s['retry']=0;s['bridge_ms']+=1000000
 src=ref['rows'];one=lambda op:deepcopy(next(r for r in src if r['data'].startswith(op)))
 rows=[one('66'),one('43')]
 b=bytearray.fromhex(rows[0]['data']);b[27:31]=(10925871).to_bytes(4,'little');b[33:41]=(75039).to_bytes(8,'little');rows[0]['data']=b.hex()
 for key,p in sorted(ref['state']['world']['pets'].items()):
  raw=ref['active_origin_mapping']['expected_hex']if key=='0:0'else m.origin_bytes(p).hex()
  rows.append(dict(epoch=s['epoch'],received_ms=0,data='67'+raw))
 rows+=[one('68'),one('4a')]+[deepcopy(r)for r in src if r['data'].startswith('46')]+[one('44')]
 for i,r in enumerate(rows):
  r['epoch']=s['epoch'];r['received_ms']=s['bridge_ms']-100+i
  if i and r['data'].startswith('46')and rows[i-1]['data'].startswith('46'):r['received_ms']=rows[i-1]['received_ms']
 decoded=m.c.map_entry(bytes.fromhex(rows[0]['data']),rows[0]['received_ms']);s['world']['clock']=decoded['clock'];s['world']['skill_effects']['epoch']=s['epoch'];s['world']['entities']={};s['world'].pop('entity_generation',None)
 s['world']['combat']={'target':None,'events':[]};s['world']['pet_operation']=None;s['pending']=None;s['world']['pickup_pending']=None
 s['world']['owner_motion_eligibility'].update(epoch=s['epoch'],entry_generation=s['entry_generation'],kind='entry',confirmed=False,target=None,motion_revision=None)
 s['latest']=[dict(slot=0,cell=[177,140],target=[177,140],budget=s['world']['player']['budget'],deadline=decoded['clock']['server_tick'],received_ms=rows[0]['received_ms'],delay_ms=0,position_valid=True,generation=0)]
 rebuild(s,rows)
 end=s['bridge_ms']+1;utc=dt.datetime.fromisoformat(ref['online_interval']['end'])+dt.timedelta(minutes=1)
 return s,rows,dict(current_start=dict(utc=utc.isoformat(),monotonic_ms=end-10000),current_fresh=dict(utc=(utc+dt.timedelta(seconds=10)).isoformat(),monotonic_ms=end))
def mutate_pet(s,rows,offset,value,width=1):
 r=next(r for r in rows if r['data'].startswith('670000'));b=bytearray.fromhex(r['data']);b[1+offset:1+offset+width]=value.to_bytes(width,'little');r['data']=b.hex();rebuild(s,rows)
def masking(s,rows,index,old,new):
 mutate_pet(s,rows,62+2*index,old,2)
 rows.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms']-.1,data=(bytes([0xbd,0,index])+new.to_bytes(2,'little')).hex()));rebuild(s,rows)
def timer(s,rows):
 r=next(r for r in rows if r['data'].startswith('68'));b=bytearray.fromhex(r['data']);b[9:13]=(10799).to_bytes(4,'little');r['data']=b.hex();s['world']['inventory']=m.c.inventory_entry(bytes(b))
def run(name,mutation=None,ok=False):
 s,rows,kw=future()
 if mutation:mutation(s,rows)
 prior=deepcopy((s,rows,kw))
 try:proof=m.compare_fresh(s,rows,**kw)
 except(AssertionError,ValueError,KeyError)as e:
  if ok:raise
  results.append(dict(name=name,status='rejected',reason=str(e)))
 else:
  assert ok,name+' unexpectedly accepted';assert proof['prior_epoch']==948 and proof['full_assets_verified']is True and proof['authorization_granted']is False
  results.append(dict(name=name,status='synthetic_accepted'));(Path(__file__).parent/'bridge-synthetic-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
 assert m.equal(prior,(s,rows,kw))
run('strict_new67_Lv21_HP75_MP17',ok=True)
run('HP73_then_BD75_cannot_mask_saved_preimage',lambda s,r:masking(s,r,10,73,75))
run('MP15_then_BD17_cannot_mask_saved_preimage',lambda s,r:masking(s,r,11,15,17))
run('full_health_normalization_refused',lambda s,r:mutate_pet(s,r,82,196,2))
run('old_Lv20',lambda s,r:mutate_pet(s,r,35,20,2))
run('old_XP81569',lambda s,r:mutate_pet(s,r,37,81569,8))
run('unapproved_raw95',lambda s,r:mutate_pet(s,r,95,1))
run('newactive_budget3',lambda s,r:mutate_pet(s,r,61,3))
run('inventory_timer_change',timer)
run('new_attack_command',lambda s,r:s['packet_counts'].update({'zone:send:122':1}))
run('inherited_old_combat',lambda s,r:s['world'].update(combat=deepcopy(ref['state']['world']['combat'])))
run('unknown_map',lambda s,r:s['world'].update(map='003'))
# Exact clock bound and released epoch rejections.
s,rows,kw=future();kw['current_fresh']['monotonic_ms']+=2000
try:m.compare_fresh(s,rows,**kw)
except AssertionError:results.append(dict(name='dual_clock_mismatch',status='rejected'))
else:raise AssertionError('Bad clock accepted')
s,rows,kw=future();s['epoch']=949
for r in rows:r['epoch']=949
try:m.compare_fresh(s,rows,**kw)
except AssertionError:results.append(dict(name='not_after_released949',status='rejected'))
else:raise AssertionError('Old epoch accepted')
# Future same-entry natural BD is explicitly synthetic and cannot repair original entry.
s,rows,kw=future();m.compare_fresh(s,rows,**kw);fresh=deepcopy(s);original=deepcopy(rows)
s['bridge_ms']+=10;s['last_event_id']+=1
rows.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms']-1,data='bd000a4d00'));rebuild(s,rows)
p=continuation.entry_after_fresh(fresh,original,s,rows);assert p['current_active_stats'][10:12]==[77,17]
results.append(dict(name='same_entry_original75_then_syntheticBD77',status='synthetic_accepted'))
rows[-1]['data']='bd000a4900';rebuild(s,rows)
try:continuation.entry_after_fresh(fresh,original,s,rows)
except AssertionError:results.append(dict(name='same_entry_BD_decrease',status='rejected'))
else:raise AssertionError('Health decrease accepted')
(Path(__file__).parent/'bridge-checks.json').write_text(json.dumps(dict(actual948_reference_verified=True,actual_future=False,second_settlement_accepted=False,cases=results),indent=2)+'\n')
print('PASS fixed948 and',len(results),'finite synthetic cases')
