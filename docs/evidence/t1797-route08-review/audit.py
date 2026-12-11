from pathlib import Path
from collections import Counter
import sys,json,hashlib,struct,base64
sys.path.insert(0,str(Path('gateway').resolve()))
from entry import map_entry,entity_entry
from protocol import decode_update
from map_collision import load_collision
from map_regions import NativeCounterOperation,parse_region_update
out=Path('docs/evidence/t1797-route08-review');base=Path('var/daily-loop')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
def scan(raw):
 result=[];epoch=None;current=None
 for index,row in enumerate(raw,1):
  b=bytes.fromhex(row['data']);op=b[0];e=row['epoch'];t=row['received_ms']
  if e!=epoch:
   epoch=e;current={'epoch':e,'opcodes':Counter(),'events':[],'npc_inputs':[],'revision':0,'updates':[]};result.append(current)
  current['opcodes'][f'{op:02x}']+=1
  rec={'row':index,'received_ms':t,'opcode':f'{op:02x}'}
  if op==0x66:
   d=map_entry(b,t);current.update(map=d['map'],entry_cell=d['player']['cell'],start_ms=t)
   rec.update(map=d['map'],cell=d['player']['cell']);current['events'].append(rec)
  elif op in (0x75,0x76):
   u=decode_update(b);assert u is not None;rec.update(u,collision_input_revision=current['revision'])
   current['updates'].append(rec);current['events'].append(rec)
  elif op==0x6a:
   entity=entity_entry(b)
   if entity['kind']==5:
    current['revision']+=1;rec.update(kind=5,id=entity['id'],resource=entity['resource'],cell=entity['cell'],inferred_revision=current['revision'])
    current['npc_inputs'].append(rec);current['events'].append(rec)
  elif op==0xee:
   parse_region_update(b);current['revision']+=1;rec['inferred_revision']=current['revision'];current['events'].append(rec)
  elif op in (0xb0,0xb1):current['events'].append(rec)
  current['end_ms']=t
 for e in result:
  owners=[u for u in e['updates'] if u['slot']==0]
  e['owner75_count']=len(owners);e['duration_ms']=e['end_ms']-e['start_ms']
  e['npc_inputs_after_first75']=[]
  for n in e['npc_inputs']:
   prior=[u for u in owners if u['row']<n['row']];later=[u for u in owners if u['row']>n['row']]
   if prior:
    e['npc_inputs_after_first75'].append({**n,'previous75':prior[-1],'next75':later[0] if later else None,
     'after_previous75_ms':n['received_ms']-prior[-1]['received_ms'],'before_next75_ms':later[0]['received_ms']-n['received_ms'] if later else None})
 return result
closed=base/'outbound08-1038-through-1040.ndjson';manifest=base/'outbound08-packets-manifest.json';m=json.loads(manifest.read_text());raw=rows(closed)
assert len(raw)==m['rows'] and sha(closed)==m['sha256'];assert sorted(set(r['epoch'] for r in raw))==m['epochs']
assert all(a['received_ms']<=b['received_ms'] for a,b in zip(raw,raw[1:]))
result={'scope':'frozen RX only; no HTTP/TX/RAF or frontend guard branch inferred','closed_sha256':sha(closed),'closed':scan(raw),'snapshots':[],'assets':[]}
for name in ['entry08','outbound08','bridge08','practice-transit08']:
 folder=base/name;man=json.loads((folder/'manifest.json').read_text())
 for n,h in man['files'].items():assert sha(folder/n)==h
 state=json.loads((folder/'state.json').read_text());rs=rows(folder/'packets.ndjson');mp=state['map'];asset=Path('web/world.json' if mp=='057' else f'web/maps/{mp}/world.json');data=json.loads(asset.read_text())
 grid,baseflags,mapsha=load_collision(data,mp);rev=0;observed=False
 for row in rs:
  assert row['epoch']==state['epoch'];body=bytes.fromhex(row['data'])
  if body[0]==0x6a:
   e=entity_entry(body)
   if e['kind']==5:grid.apply_native(NativeCounterOperation('npc_place',*e['cell']));rev+=1
  elif body[0]==0xee:
   packet=parse_region_update(body);grid.apply(packet);rev+=1;observed|=packet.mode==0
 snap=grid.snapshot();flags=bytes((v&248)|int(bool(a))|(int(bool(b))<<1)|(int(bool(c))<<2) for v,a,b,c in zip(baseflags,snap.primary_1,snap.primary_2,snap.primary_4));attrs=struct.pack('<65536H',*snap.attributes)
 projection=state['world']['map_collision'];matches={'revision':rev==projection['revision'],'flags':flags==base64.b64decode(projection['flags_b64']),'metadata':attrs==base64.b64decode(projection['metadata_b64']),'initial_list':observed==projection['initial_list_observed'],'map_sha':mapsha==projection['map_sha256']}
 assert all(matches.values()),(name,matches)
 result['snapshots'].append({'name':name,'epoch':state['epoch'],'map':mp,'entry_generation':state['entry_generation'],'packet_rows':len(rs),'revision':rev,'state_sha256':sha(folder/'state.json'),'packets_sha256':sha(folder/'packets.ndjson'),'collision_replay_matches':matches,'owner_latest':state['latest'][0],'owner75_after_state_latest':[{'received_ms':r['received_ms'],**decode_update(bytes.fromhex(r['data']))} for r in rs if r['data'].startswith('75') and r['received_ms']>state['latest'][0]['received_ms']],'partial_epoch':name=='practice-transit08'})
 if name=='practice-transit08':result['partial_1041']=scan(rs)
for mp in ['057','003','006','023']:
 asset=Path('web/world.json' if mp=='057' else f'web/maps/{mp}/world.json');d=json.loads(asset.read_text());load_collision(d,mp)
 paths=[asset,asset.with_name('world-data.js'),Path('web')/d['ground_atlas'],Path('web')/d['objects_atlas']]
 result['assets'].append({'map':mp,'map_source_sha256':d['region_metadata']['source_sha256'][f'map/{mp}.xmp'],'files':{str(p):sha(p) for p in paths}})
(out/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
for e in result['closed']+result['partial_1041']:
 print(e['epoch'],e['map'],'entry',e['entry_cell'],'75',e['owner75_count'],'B0',e['opcodes'].get('b0',0),'NPC',len(e['npc_inputs']),'EE',e['opcodes'].get('ee',0),'newNPCafter75',len(e['npc_inputs_after_first75']))
 print('owner path',[(u['cell'],u['target'],u['collision_input_revision']) for u in e['updates'] if u['slot']==0])
 print('newNPC timings',[(r['cell'],round(r['after_previous75_ms'],3),round(r['before_next75_ms'],3) if r['before_next75_ms'] is not None else None) for r in e['npc_inputs_after_first75']])
print('snapshot collision byte comparisons:',[s['name'] for s in result['snapshots']])
