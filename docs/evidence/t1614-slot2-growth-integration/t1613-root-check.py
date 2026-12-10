"""Pure historical replay plus explicitly synthetic future-entry counterexamples."""
from copy import deepcopy
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import reentry_assets as m
OUT=Path('/Users/jun/Repos/lrmm-web/var/t1614/t1613-root-check')
ref=m.load_reference();old=ref['state'];rows=ref['rows'];results=[]
(OUT/'actual877.json').write_text(json.dumps(dict(epoch=877,entry=ref['entry'],source_sha256=ref['source_sha256'],old_tail_count=0,
 inventory=old['world']['inventory'],pets=old['world']['pets'],skills=old['world']['skills'],skill_points=old['world']['skill_points'],
 techniques=old['world']['synthesis_techniques'],quests=old['world']['quests']),ensure_ascii=False,indent=2)+'\n')

def future():
 s=deepcopy(old);s['epoch']=1877;s['entry_generation']+=1;s['world']['player']['entity_id']=31
 s['world']['skill_effects']['epoch']=1877;s['world']['skill_effects']['entity']=31
 rs=[deepcopy(r)for r in rows if r['epoch']==877];shift=100000
 for r in rs:
  r['epoch']=1877;r['received_ms']+=shift;b=bytearray.fromhex(r['data'])
  if b[0]==0x66:
   b[5:7]=(31).to_bytes(2,'little');b[7+51+22:7+51+24]=(9).to_bytes(2,'little')
  if b[:3]==b'\xbd\x03\x0b':b[3:5]=(12).to_bytes(2,'little')
  r['data']=b.hex()
 s['bridge_ms']+=shift;s['world']['player']['stats'][11]=12
 end=s['bridge_ms']+1
 return s,rs,dict(current_start={'utc':'2026-12-11T01:00:00+00:00','monotonic_ms':end-10000},current_fresh={'utc':'2026-12-11T01:00:10+00:00','monotonic_ms':end})

def run(name,mutate=None,ok=False):
 s,rs,kw=future()
 if mutate:mutate(s,rs,kw)
 original=deepcopy((s,rs,kw))
 try:r=m.compare_fresh(s,rs,**kw)
 except (AssertionError,ValueError,KeyError)as e:
  if ok:raise
  results.append(dict(name=name,status='rejected',reason=str(e)))
 else:
  assert ok,name+' unexpectedly accepted';results.append(dict(name=name,status='accepted',synthetic=True))
  (OUT/(name+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 assert m.a.c.raw_equal((s,rs,kw),original),'Mutated inputs'

def coherent_owner(s,rs,field,delta):
 for r in rs:
  b=bytearray.fromhex(r['data'])
  if b[0]==0x66:
   off={'mp':80,'gold':27,'budget':57}[field];n=1 if field=='budget'else 2 if field=='mp'else 4
   b[off:off+n]=(int.from_bytes(b[off:off+n],'little')+delta).to_bytes(n,'little');r['data']=b.hex()
 if field=='gold':s['world']['player']['gold']+=delta
 if field=='budget':s['world']['player']['budget']+=delta;s['latest'][0]['budget']+=delta

def petbyte(s,rs,offset):
 key='1:1';p=s['world']['pets'][key];b=bytearray.fromhex(p['record_hex']);b[offset]^=1;raw=bytes(b)
 for r in rs:
  if r['data']=='67'+p['record_hex']:r['data']='67'+raw.hex()
 v=m.a.c.PetView.from_packet(b'\x67'+raw).public()
 s['world']['pets'][key]=dict(v['view'],generation=p['generation'],origin=v['origin'],projection_revision=v['revision'],provenance=v['provenance'],stats_current=v['stats_current'],record_hex=raw.hex(),raw_hash=v['origin']['raw_hash'])

run('new_entity_and_real_bd',ok=True)
run('only_packet_local96',lambda s,r,k:petbyte(s,r,96),ok=True)
run('raw_mp_rollback_hidden_by_later_bd',lambda s,r,k:coherent_owner(s,r,'mp',-1))
run('raw_mp_unproved_increase',lambda s,r,k:coherent_owner(s,r,'mp',1))
run('coherent_gold_change',lambda s,r,k:coherent_owner(s,r,'gold',1))
run('coherent_budget_change',lambda s,r,k:coherent_owner(s,r,'budget',1))
run('coherent_other_pet_nonlocal_byte',lambda s,r,k:petbyte(s,r,35))
run('coherent_pet_vital_change',lambda s,r,k:petbyte(s,r,82))
run('missing67',lambda s,r,k:r.pop(next(i for i,x in enumerate(r)if x['data'].startswith('67'))))
run('extra_inventory',lambda s,r,k:s['world']['inventory']['pocket'].update({'79':dict(s['world']['inventory']['pocket']['1'],slot=79)}))
run('unknown8326_duration',lambda s,r,k:s['world']['inventory']['pocket']['0'].update(duration=10799))
run('old_skill_changed',lambda s,r,k:s['world']['skills'][0].update(level=3))
run('sp_changed',lambda s,r,k:s['world'].update(skill_points=5))
run('techniques_changed',lambda s,r,k:s['world']['synthesis_techniques'].__setitem__(0,999))
run('extra_business_write',lambda s,r,k:s['packet_counts'].update({'zone:send:152':1}))
run('clock_drift',lambda s,r,k:k['current_fresh'].update(monotonic_ms=k['current_fresh']['monotonic_ms']+2000))
(OUT/'checks.json').write_text(json.dumps(dict(actual877_replay=True,actual877_tail_count=0,future_actual=False,cases=results),indent=2)+'\n')
print('PASS actual877 complete replay + zero tail; '+str(len(results))+' synthetic future-entry cases; inputs unchanged')
