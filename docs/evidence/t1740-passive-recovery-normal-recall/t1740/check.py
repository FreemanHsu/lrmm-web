"""Actual950 inspectors plus explicitly synthetic mutations/future; no game operations."""
from pathlib import Path
from copy import deepcopy
import importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path.cwd();D=R/'var/t1738';OUT=Path(__file__).parent
sys.path.insert(0,str(D));import saved948_entry as m;import entry_after_saved948 as continuation
r=json.loads((R/'var/t1736-growth01/report.json').read_text());raw=[json.loads(x)for x in(R/'var/t1736-growth01/packets.ndjson').read_text().splitlines()]
s0=deepcopy(next(x['state']for x in r['steps']if x['step']=='fresh_entry_candidate_unvalidated'));kw=dict(current_start=r['clock_start'],current_fresh=r['fresh_clock']);results=[]
def rebuild(s,rows):
 life=m.PetLifecycle(s['epoch'])
 for seq,row in enumerate(m.c.logical_rows(rows),1):
  if row['data'][:2]in('67','bd'):life.apply(bytes.fromhex(row['data']),s['epoch'],seq)
 s['world']['pets']=m._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
 from collections import Counter
 count=Counter(int(x['data'][:2],16)for x in m.c.logical_rows(rows));s['packet_counts']={**{k:v for k,v in s['packet_counts'].items()if not k.startswith('zone:receive:')},**{'zone:receive:'+str(k):v for k,v in count.items()},'zone:receive:101':1,'zone:receive:206':1}
def initial_value(s,rows,index,value):
 row=next(x for x in rows if x['data'].startswith('670000'));b=bytearray.fromhex(row['data']);off=1+62+2*index;b[off:off+2]=value.to_bytes(2,'little');row['data']=b.hex();rebuild(s,rows)
def delta_value(s,rows,index,value):
 row=next(x for x in rows if x['data'].startswith('bd00'+f'{index:02x}'));b=bytearray.fromhex(row['data']);b[3:5]=value.to_bytes(2,'little');row['data']=b.hex();rebuild(s,rows)
def run(name,mutate=None,ok=False):
 s=deepcopy(s0);rows=deepcopy(raw)
 if mutate:mutate(s,rows)
 before=deepcopy((s,rows))
 try:proof=m.compare_fresh(s,rows,**kw)
 except(AssertionError,KeyError,ValueError)as e:
  assert not ok;results.append(dict(name=name,status='rejected',reason=str(e)))
 else:
  assert ok;assert proof['entry_proof']['initial_pets']['0:0']['stats'][10:12]==[75,17] and proof['entry_proof']['owner']==s['world']['player'];results.append(dict(name=name,status='accepted_actual950'if not mutate else'synthetic_accepted'))
 assert m.equal(before,(s,rows))
run('actual950_untrimmed_full_fresh75_17_to77_19',ok=True)
run('rawHP73_then_actualBD77_cannot_mask',lambda s,rows:initial_value(s,rows,10,73))
run('rawMP15_then_actualBD19_cannot_mask',lambda s,rows:initial_value(s,rows,11,15))
run('rawHP77_is_not_saved948_75',lambda s,rows:initial_value(s,rows,10,77))
run('BD_HP_decrease',lambda s,rows:delta_value(s,rows,10,74))
run('BD_MP_overflow',lambda s,rows:delta_value(s,rows,11,61))
def bc_sub(s,rows):
 row=next(x for x in rows if x['data'].startswith('bd000a'));p=s['world']['pets']['0:0'];import struct
 row['data']=(b'\xbc\x00'+struct.pack('<14H',*p['stats'])+bytes([p['synergy']])).hex();rebuild(s,rows)
run('BC_after67_not_naturalBD',bc_sub)
def unknownraw(s,rows):
 row=next(x for x in rows if x['data'].startswith('670000'));b=bytearray.fromhex(row['data']);b[96]^=1;row['data']=b.hex();rebuild(s,rows)
run('nonexcepted_origin95',unknownraw)
run('new_business_count',lambda s,rows:s['packet_counts'].update({'zone:send:140':1}))
# Same-entry continuation starts at actual complete77/19, not a synthetic trimmed75/17 snapshot.
anchor=deepcopy(next(x['state']for x in r['steps']if x['step']=='root_failed_current_candidate_unvalidated'));s=deepcopy(anchor);rows=deepcopy(raw);s['bridge_ms']+=10;s['last_event_id']+=1
rows.append(dict(epoch=950,received_ms=s['bridge_ms']-1,data='bd000a4f00'));rebuild(s,rows)
p=continuation.entry_after_fresh(anchor,raw,s,rows);assert p['initial_active_stats'][10:12]==[77,19]and p['current_active_stats'][10:12]==[79,19]
results.append(dict(name='actual_full77_19_anchor_then_syntheticBD79',status='synthetic_accepted'))
(OUT/'bridge-checks.json').write_text(json.dumps(dict(actual950_observation=True,actual_future=False,cases=results),indent=2)+'\n');print('PASS actual950 and',len(results),'finite cases')
