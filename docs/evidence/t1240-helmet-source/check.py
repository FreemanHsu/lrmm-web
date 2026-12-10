"""T1240 bounded original9003 + archived815 dependency check; no live IO."""
import copy, hashlib, json, re, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_hp_item import RawExt,ROOT_IMAGE,TABLE_HASHES,SCT,crypt,TABLE
from research_ordinary_consumables import matching_rows,SCT_HASH
from research_inventory import virtual_read
from equipment_intent import EquipmentIntent
from equipment_profiles import profile,hero_mask
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads((ROOT/p).read_text())
fs=RawExt(ROOT_IMAGE)
try: tabs={n:fs.static_table(n) for n in ('s_item.frm','s_item.MYD')}
finally: fs.f.close()
assert all(sha(b)==TABLE_HASHES[n] for n,b in tabs.items())
names=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tabs['s_item.frm']); names=[s.decode() for s in names[names.index(b'idx'):][:50]]
found=matching_rows(tabs['s_item.MYD'],9003,50); assert len(found)==1
offset,values,raw=found[0]; fields=dict(zip(names,values))
sct=SCT.read_bytes(); assert sha(sct)==SCT_HASH
catalog=[l.split('\t') for l in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines()]
client=[r for r in catalog if r and r[0]=='9003']; assert len(client)==1
source=load('docs/evidence/t1213-synergy-source/source-evidence.json')
blobs={}
for p,digest in source['source_sha256'].items():
 b=Path(p).read_bytes(); assert sha(b)==digest
 if p.endswith('MixMaster.exe'): blobs['client']=b
 elif p.endswith('ZoneServer'): blobs['server']=b
windows=load('docs/evidence/t385-root-static.json')['windows']
for w in windows:
 b=virtual_read(blobs[w['source']],int(w['start'],16),int(w['end'],16)-int(w['start'],16)); assert sha(b)==w['sha256']
branch=load('docs/evidence/t1233-next1027-source/source-index.json')
for w in branch['windows']:
 b=virtual_read(blobs[w['source']],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16)); assert sha(b)==w['sha256']
p=ROOT/'var/t1227-actual01/report.json'; report=load(str(p.relative_to(ROOT)))
assert sha(p.read_bytes())=='1cc49355b9f2d6320d62a530879e3297c619e76439f5a634e94812fb79348874'
s=next(x['state'] for x in report['steps'] if x['step']=='synergy_recovered'); assert s['epoch']==815
inv=s['world']['inventory']; item=inv['equipment']['2']
assert item==dict(slot=2,item=9003,count=1,option=8,option_level=10,duration=0,synergy=194,synergy_level=24)
assert len([r for c in ('equipment','pocket') for r in inv[c].values() if r['item']==9003])==1
assert profile(9003) is None
intent=EquipmentIntent('unequip','e22f182a-cb9d-47d3-a7c0-f3ce390f969e',815,actor=22,equipment_slot=2,inventory=inv,sequence=0)
destination=intent.public()['pocket_slot']; moved=copy.deepcopy(inv); del moved['equipment']['2']; moved['pocket'][str(destination)]=dict(item,slot=destination)
back=EquipmentIntent('equip','f22f182a-cb9d-47d3-a7c0-f3ce390f969e',815,actor=22,pocket_slot=destination,equipment_slot=2,inventory=moved,sequence=0)
assert intent._payload==bytes([0x89,2]) and back._payload==bytes([0x88,destination,2])
numeric={k:int(v) for k,v in fields.items() if k!='name'}
assert numeric['type']==1 and all(0<=numeric[f'equip_part{i}']<=10 for i in range(3))
assert hero_mask(0)&(1<<numeric['equip_type'])
result=dict(task='T1240',kind='offline_original_and_archived815_only',table_sha256={n:sha(b) for n,b in tabs.items()},
 item9003=dict(offset=offset,length=len(bytes.fromhex(raw)),row_sha256=sha(bytes.fromhex(raw)),fields=fields,hex=raw,client_sct=client[0],client_catalog_sha256=sha(sct)),
 historical=dict(report=str(p.relative_to(ROOT)),sha256=sha(p.read_bytes()),step='synergy_recovered',epoch=815,player={k:s['world']['player'].get(k) for k in ('name','type','level')},equipment=item,material1027=inv['pocket']['13'],unique9003=True),
 original_sources=source['source_sha256'],equipment_windows=windows,synergy_windows=branch['windows'],
 checks=dict(original_equipment_windows=len(windows),original_synergy_windows=len(branch['windows']),hero_mask=hero_mask(0),equip_type_bit=True,current9003_provider_absent=True,model_slot2_constructed=True,synthetic_unequip_hex=intent._payload.hex(),synthetic_equip_hex=back._payload.hex(),historical_first_empty=destination,actual_request_sent=False,current_configuration_verified=False))
(OUT/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('PASS: fixed9003 row, original client row, 8 wear + 12 synergy binary windows, archived815 full9003/1027, real pure model slot2 constructors (no packet sent)')
print(json.dumps(dict(item9003=numeric,name=fields['name'],client=client[0],checks=result['checks']),ensure_ascii=False))
