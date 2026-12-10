"""Only pure candidate/fixture functions; no checker main, wrapper or gameplay."""
import ast,copy,hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1616'
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'var/t1615'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
# Extract fixture setup/function only; stop before check.py starts writing results.
src=ast.parse((ROOT/'var/t1615/check.py').read_text());body=[]
for n in src.body:
 if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='results'for t in n.targets):break
 body.append(n)
ns={'__file__':str(ROOT/'var/t1615/check.py'),'__name__':'pure_fixture'}
exec(compile(ast.Module(body=body,type_ignores=[]),'<t1615-fixture-only>','exec'),ns)
g=ns['g'];fixture=ns['fixture'];checks=[]
def check(name,mutate=None,accepted=False,gate=True):
 v=list(fixture(gate))
 if mutate:mutate(*v)
 before=copy.deepcopy(v)
 try:p=(g.gate_proof if gate else g.move_proof)(*v)
 except (AssertionError,ValueError,TypeError,KeyError)as e:
  if accepted:raise
  checks.append({'name':name,'rejected':str(e)})
 else:
  assert accepted,name+' unexpectedly passed';checks.append({'name':name,'accepted_synthetic':True})
 assert g.c.raw_equal(v,before)
check('unchanged_synthetic_gate',accepted=True)
def inject78(b,a,body,requests,rows,geo):
 t=b['bridge_ms'];rows.extend([dict(epoch=a['epoch'],received_ms=t+40,data='6aae802200001dc0010000000000001100110004'),dict(epoch=a['epoch'],received_ms=t+41,data='781580021dc024bd7c100a1f')])
 for op in(0x6a,0x78):
  k='zone:receive:'+str(op);a['packet_counts'][k]=a['packet_counts'].get(k,0)+1
check('valid_monster78_rejected_current_candidate',inject78)
check('same_entry_owner_generation_rejected',lambda b,a,*rest:a['latest'][0].update(generation=999),gate=False)
check('cumulative_counter_reset_rejected',lambda b,a,*rest:a['packet_counts'].update({'zone:receive:102':1}))
def lower66(b,a,body,requests,rows,geo):
 for row in rows:
  if row['epoch']==a['epoch']and row['data'].startswith('66'):
   raw=bytearray.fromhex(row['data']);raw[80:82]=(8).to_bytes(2,'little');row['data']=raw.hex()
check('lower_new66_not_hidden_by_later_bd',lower66)
def sameclock(b,a,body,requests,rows,geo):
 p=next(r for r in rows if r['epoch']==b['epoch']and r['data'].startswith('75'))
 next(r for r in rows if r['data']=='b0')['received_ms']=p['received_ms']
check('same_clock75_b0_fails_closed',sameclock)
# Actual T1582: audit only remote visibility semantics; NOT a slot2 asset fixture.
from entry import entity_entry,entity_motion
from owner_pet_positive_assets import _remote_monster_tail
report=json.loads((ROOT/'var/t1582-exit01/report.json').read_text());state=next(q['state']for q in report['steps']if q['step']=='entered_003')
raw=[json.loads(x)for x in (ROOT/'var/t1582-exit01/packets.ndjson').read_text().splitlines()if x.strip()]
prefix=[r for r in raw if r['epoch']==state['epoch']and r['received_ms']<=state['bridge_ms']]
remote={};generation=0;events=[];others=[]
for row in prefix:
 b=bytes.fromhex(row['data']);op=b[0]
 if op in(0x6a,0x6b,0x6c):
  e=entity_entry(b)
  if e['kind']!=4:generation+=1;others.append(dict(kind=e['kind'],key=e['key'],raw=row));continue
 elif op not in(0x6d,0x78):continue
 if int.from_bytes(b[1:3],'little')>>13!=4:continue
 generation,event=_remote_monster_tail(remote,generation,state['epoch'],row);events.append(event)
assert generation==state['world']['entity_generation']==7
fields=set(next(iter(remote.values()))) # compare only actually derived fields per entity, no effect objects.
for key,e in remote.items():
 assert g.c.raw_equal(e,{k:state['world']['entities'][key][k]for k in e})
assert len(others)==2 and all(e['kind']==5 for e in others)
motions=[e for e in events if e['kind']=='remote_monster_motion'];assert len(motions)==1 and motions[0]['entity']['key']=='4:21'
proof=dict(status='actual903_remote_subprojection_replayed_only',snapshot_bridge_ms=state['bridge_ms'],snapshot_epoch=state['epoch'],full_slot2_assets_verified=False,global_generation=generation,npc_entries=others,monster_motion=motions[0],raw_sha256=hashlib.sha256((ROOT/'var/t1582-exit01/packets.ndjson').read_bytes()).hexdigest())
(OUT/'actual903-remote-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
checks.append({'name':'actual903_known_monster78_with_two_npc_generations','verified_remote_only':True})
(OUT/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print('PASS',len(checks),'bounded checks; current78 blocker reproduced; no original inputs changed.')
