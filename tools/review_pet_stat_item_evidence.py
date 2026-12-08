"""Offline root audit of T747; preserve actual HP recovery discrepancy."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from live_owned_session import stable_assets
from test_fireball_live import differences
from gameplay import inventory_delta

def review():
 d=ROOT/'docs/evidence/t747-pet-item-actual01';r=json.loads((d/'report.json').read_text());s={x['step']:x['state'] for x in r['steps']}
 rows=[dict(json.loads(line),line=i+1) for i,line in enumerate((d/'packets.ndjson').read_text().splitlines())]
 assert r['status']=='observed_confirmed_requires_asset_review' and not r['errors']
 assert r['normal_close_verified'] and r['cancel_zero_POST'] and r['source_hashes_stable']
 assert r['completed_logouts'][0]['epoch']==371 and r['terminal_state']['epoch']==373 and r['terminal_state']['phase']=='offline'
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines());cache=[]
 for p,h in r['source_sha256'].items():
  if p in tracked:b=subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)
  else:b=(ROOT/p).read_bytes();cache.append(p)
  assert hashlib.sha256(b).hexdigest()==h,p
 assert hashlib.sha256((d/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
 before=s['before_use']['world'];after=s['final_assets']['world'];op=r['use_receipt'];item=before['inventory']['pocket']['18'];target=dict(slot=0,generation=1,resource=1318)
 assert op['status']=='confirmed' and op['kind']=='use_pet_stat' and op['target']==target and op['item']==item
 assert item['item']==3704 and item['count']==985 and op['observed']==dict(source=True,stat=True,value=60724)
 assert op['pet_before']==dict(status=0,hp=41301,mp=346,max_hp=60724,max_mp=705)
 actual=[]
 for row in rows:
  b=bytes.fromhex(row['data'])
  if row['epoch']==369 and b==bytes.fromhex('bd000a34ed'):actual.append(row)
  if row['epoch']==369 and b[0]==0x85 and inventory_delta(b)==(18,dict(item,count=984)):actual.append(row)
 assert len(actual)==2 and [x['data'][:2]for x in actual]==['bd','85']
 use=[q for q in r['requests'] if q['path']=='/api/inventory/use-pet-stat'];assert len(use)==1 and all(q['http_status']==200 for q in r['requests'])
 assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/inventory/use-pet-stat','/api/resync','/api/logout','/api/login','/api/characters/select','/api/logout']
 assert {k:v for k,v in s['use_result']['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:132':1}
 assert s['use_result']['world']['pets']['0:0']['hp']==60724
 used_diff=differences(stable_assets(before),stable_assets(s['use_result']['world']))
 expected_stats=list(before['pets']['0:0']['stats']);expected_stats[10]=60724
 assert {x['path']:(x['before'],x['after'])for x in used_diff}=={'/inventory/pocket/18/count':(985,984),'/pets/0:0/stats':(before['pets']['0:0']['stats'],expected_stats)}
 summaries=[];hp_raw=[]
 for label,epoch,eq_delta,bag_delta,report_key in [('recovered',370,1,3,'recovery_differences'),('relogged',372,2,4,'relogin_differences')]:
  state=s[label];w=state['world'];assert state['epoch']==epoch
  assert {k:v for k,v in state['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
  delta=differences(stable_assets(before),stable_assets(w));assert delta==r[report_key]
  expected={'/inventory/pocket/18/count':(985,984)}
  for section,bindings,amount in [('equipment',{1:9315,3:9001,11:9485},eq_delta),('pocket',{0:940,3:1411,4:1412,7:1050,8:4225,12:1051},bag_delta)]:
   for slot,item_id in bindings.items():
    a=before['inventory'][section][str(slot)];b=w['inventory'][section][str(slot)];assert a['item']==b['item']==item_id
    assert a['duration']-b['duration']==amount;expected[f'/inventory/{section}/{slot}/duration']=(a['duration'],b['duration'])
  assert {x['path']:(x['before'],x['after'])for x in delta}==expected
  assert w['pets']['0:0']['hp']==w['pets']['0:0']['stats'][10]==41301
  pet67=[];bd=[]
  for row in rows:
   b=bytes.fromhex(row['data'])
   if row['epoch']!=epoch:continue
   if len(b)==121 and b[:5]==bytes.fromhex('6700002605'):
    # Independent byte offsets: 1-byte opcode, stats at record62, HP index10.
    assert int.from_bytes(b[83:85],'little')==41289;pet67.append(row)
   if b==bytes.fromhex('bd000a55a1'):bd.append(row)
  assert len(pet67)==len(bd)==1 and pet67[0]['received_ms']<bd[0]['received_ms'];hp_raw.extend(pet67+bd)
  summaries.append(dict(label=label,epoch=epoch,source_count=984,observed_hp=41301,asset_differences=delta))
 p=after['player'];assert after['map']=='112' and p['cell']==[41,180] and p['gold']==4169224835
 packets68={x['epoch']:x for x in rows if x['data'].startswith('68')}
 out=dict(status='partial_live_use_confirmed_HP_recovery_discrepancy_open',source_commit=r['source_commit'],source_hashes_checked=len(r['source_sha256']),generated_cache=cache,actual_dual_proof=actual,use_asset_differences=used_diff,recovery_and_relogin=summaries,hp_recovery_raw=hp_raw,packet68_intervals_seconds={str(e):(packets68[e]['received_ms']-packets68[369]['received_ms'])/1000 for e in (370,372)},timed_rule_reference='T718: equipment type1, pocket type2; no exact SQL/save-clock claim',normal_close_epochs=[371,373],final_character=dict(name=p['name'],map=after['map'],cell=p['cell'],hp=p['stats'][10],mp=p['stats'][11],gold=p['gold']),final_pet=dict(slot=0,resource=1318,hp=41301,max_hp=60724,mp=346),final_source=dict(slot=18,item=3704,count=984),files={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in d.iterdir()if f.is_file()},limits=['One real ordinary3704 consumed; no MP item or other profile live sample.','HP60724 immediate result is real, but server sends41289 then41301 after recovery and relog; persistence NOT accepted. T751 investigates.','No direct normal-logout-before-resync sample: initial recovery abort happened before both normal exits. No rejection, pending-write disconnect, SQL or Windows comparison.','No asset operation repeated; old confirmed receipt is not rewritten as failed or reconciled with a fabricated current HP.'])
 (ROOT/'docs/evidence/t747-root-verification-01.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:out[k]for k in ('status','source_hashes_checked','final_character','final_pet','final_source')},ensure_ascii=False))
if __name__=='__main__':review()
