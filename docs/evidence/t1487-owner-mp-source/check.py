"""T1487 finite original-binary windows + already captured owner MP. No execution/SQL."""
from pathlib import Path
import sys,json,hashlib,re,struct,math
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'));from research_inventory import virtual_read,HASHES
sys.path.insert(0,str(ROOT/'gateway'));from entry import map_entry
sha=lambda b:hashlib.sha256(b).hexdigest()
binpath=ROOT/'var/research-sources/ZoneServer';asmpath=ROOT/'var/research-sources/ZoneServer.asm'
binary=binpath.read_bytes();assembly=asmpath.read_bytes();assert sha(binary)==HASHES['server'];assert sha(assembly)==HASHES['server_asm']
lines=assembly.decode().splitlines()
ranges=[('owner_mp_recovery_formula',0x8090800,0x80908f8),('refresh_zero_recovery_fields',0x80b1dee,0x80b1e0a),
 ('refresh_compute_mp_increment',0x80b275a,0x80b279d),('owner_comstate_tick_and_add',0x809c910,0x809c9d8),
 ('owner_store_BD_enqueue_and_max_clamp',0x809c720,0x809c7fa),('send_queue',0x80e47c0,0x80e484d),
 ('sender_pop_and_connection_gate',0x80e6548,0x80e65f7),('sender_actual_send_and_error',0x80e6723,0x80e6796),
 ('save_hero_object_base',0x8056b95,0x8056bc2),('save_current_owner_HP_MP',0x8056c80,0x8056c90),
 ('save_query_owner_MP_argument',0x806a27e,0x806a296),('load_owner_HP_MP',0x80636c0,0x8063714)]
windows=[]
for label,lo,hi in ranges:
 excerpt=[]
 for lineno,line in enumerate(lines,1):
  match=re.match(r'^\s*([0-9a-f]+):',line)
  if match and lo<=int(match[1],16)<hi:excerpt.append({'line':lineno,'text':line})
 data=virtual_read(binary,lo,hi-lo);assert excerpt
 windows.append(dict(label=label,start=hex(lo),end_exclusive=hex(hi),hex=data.hex(),sha256=sha(data),assembly=excerpt))
constants={}
for a in (0x8127b70,0x8127b8c,0x812d608,0x8127bc0):
 b=virtual_read(binary,a,4);constants[hex(a)]=dict(hex=b.hex(),float32=struct.unpack('<f',b)[0],sha256=sha(b))
assert [x['float32']for x in constants.values()]==[40.,1.,50.,100.]
oldpath=ROOT/'docs/evidence/t870-hp-recovery-source/replay.json';old=json.loads(oldpath.read_bytes());reused=[]
for w in old['anchors']:
 if w['label'] in ('state 1 calls unregister before snapshot','unregister client sets state 2','snapshot enqueue and later state change','snapshot state 1 or 2 gate','snapshot allocation and copy','queue snapshots then enqueues','save consumer gate and result','separate hero and hench SQL calls'):
  b=virtual_read(binary,int(w['va'],16),int(w['end'],16)-int(w['va'],16));assert b.hex()==w['hex']and sha(b)==w['sha256'];reused.append(w)
assert len(reused)==8
sources={str(p.relative_to(ROOT)):sha(p.read_bytes())for p in (binpath,asmpath,oldpath,ROOT/'tools/research_inventory.py',ROOT/'gateway/entry.py')}
actual=[]
for directory in ('t1477-cast01','t1484-completed01'):
 d=ROOT/'var'/directory;report=json.loads((d/'report.json').read_bytes());raw=(d/'packets.ndjson').read_bytes();assert sha(raw)==report['raw_sha256']
 rows=[json.loads(l)for l in raw.splitlines()];events=[];pre=[];seen66=False
 for i,row in enumerate(rows,1):
  b=bytes.fromhex(row['data'])
  if b[0]==0x66:
   s=map_entry(b,row['received_ms'])['player'];events.append(dict(line=i,epoch=row['epoch'],received_ms=row['received_ms'],kind='66',mp=s['stats'][11],max_mp=s['stats'][13],stat4=s['stats'][4],level=s['level']));seen66=True
  elif b[:3]==b'\xbd\x03\x0b':events.append(dict(line=i,epoch=row['epoch'],received_ms=row['received_ms'],kind='BD03_MP',mp=int.from_bytes(b[3:5],'little')))
  if not seen66:pre.append(dict(line=i,opcode=b[0],actor=b[1]if len(b)>1 else None,received_ms=row['received_ms']))
 for name in ('report.json','packets.ndjson','root-audit.json'):sources[str((d/name).relative_to(ROOT))]=sha((d/name).read_bytes())
 actual.append(dict(directory=directory,status=report['status'],raw_count=len(rows),events=events,pre66=pre,clock_start=report['clock_start'],clock_end=report['clock_end'],paths=[r['path']for r in report['requests']],normal_close_verified=report['normal_close_verified']))
assert [v['mp']for v in actual[0]['events']]==[915,855,877]
assert [v['mp']for v in actual[1]['events']]==[899,915]
assert len(actual[1]['pre66'])==36 and all(r['opcode']==0xbc and r['actor']in(0,1,2)for r in actual[1]['pre66'])
base=math.trunc(705/40+1+200/50);assert base==22 and 877+base==899 and min(915,899+base)==915
last=actual[0]['events'][-1]['received_ms'];end=actual[0]['clock_end']['monotonic_ms']
result=dict(status='finite_static_and_capture_checks_passed_not_runtime_causality',sources=sources,windows=windows,reused_t870=reused,constants=constants,actual=actual,
 conditional_arithmetic=dict(branch_state=0,level=200,stat4=705,base_before_optional_percentage=base,last877_to_local_close_ms=end-last,next_nominal_3000ms_boundary_before_local_end_ms=end-(last+3000),not_server_tick_clock=True),
 boundaries=['No current server object +b4/state/percentage or tick instance sampled.','No server save snapshot/consumer result/load-input correlated to880/882.','No client RX899 before66; no invented natural update.','T1482 remains unchanged; original882 failed retained.'])
(OUT/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(OUT/'windows.txt').write_text('\n\n'.join(w['label']+' '+w['start']+'..'+w['end_exclusive']+' SHA256 '+w['sha256']+'\n'+'\n'.join(str(x['line'])+': '+x['text']for x in w['assembly'])for w in windows)+'\n')
(OUT/'source-sha256.json').write_text(json.dumps(sources,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],new_windows=len(windows),reused_windows=len(reused),base_mp_tick=base,actual_values=[[e['mp']for e in a['events']]for a in actual],timing=result['conditional_arithmetic']),indent=2))
