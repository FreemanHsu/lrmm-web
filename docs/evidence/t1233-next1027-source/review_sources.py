"""T1233 bounded read-only reuse: archived1027 row and reviewed original windows."""
import hashlib,json,sys,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1233'
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import virtual_read
from research_hp_item import SCT,crypt,TABLE
from synergy_upgrade import synergy_capability,synergy_material
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads((ROOT/p).read_text())
source=load('docs/evidence/t1213-synergy-source/source-evidence.json')
candidates=load('docs/evidence/t1209-next-mechanism-review/candidate-rows.json')
row=next(r for r in candidates['rows']if r['item']==1027)
assert len(row['fields'])==50 and len([k for k in row['fields']if k!='name'])==49
assert {k:int(row['fields'][k])for k in ('idx','price','type','maxCnt','equip_type','restrict_type')}==dict(idx=1027,price=30000000,type=4,maxCnt=999,equip_type=7,restrict_type=326)
assert row['effects']==[] and 326&(1<<6)
blobs={}
for p,digest in source['source_sha256'].items():
 b=Path(p).read_bytes();assert sha(b)==digest;blobs['client'if p.endswith('MixMaster.exe')else'server'if p.endswith('ZoneServer')else p]=b
starts={0x48400f,0x487533,0x80dd300,0x80bc6c0,0x80bc8f5,0x80a8070,0x80a1440,0x8064560,0x806b010,0x8064330,0x809f940,0x80a7240}
windows=[w for w in source['windows']if int(w['start'],16)in starts]
assert len(windows)==12
for w in windows:
 lo,hi=int(w['start'],16),int(w['end_exclusive'],16);b=virtual_read(blobs[w['source']],lo,hi-lo)
 assert b.hex()==w['hex'] and sha(b)==w['sha256']
sct=SCT.read_bytes();assert sha(sct)==source['client_catalog_sha256']
rows=[line.split('\t')for line in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines()]
client=[r for r in rows if r and r[0]=='1027'];assert len(client)==1
history=load('docs/evidence/t1209-next-mechanism-review/dependency-facts.json')['current_evidence']
p=ROOT/history['path'];assert sha(p.read_bytes())==history['sha256']
s=next(r['state']for r in json.loads(p.read_text())['steps']if r['step']==history['step'])
material=next(r for r in s['world']['inventory']['pocket'].values()if r['item']==1027)
assert material==history['excluded1027'] and not synergy_material(material,material['slot'])
assert synergy_capability()['material_item']==1018 and synergy_capability()['random']is True
result=dict(task='T1233',kind='offline_candidate_review_not_new_game_or_configuration',head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
 source_sha256=source['source_sha256'],archived_table_sha256=candidates['table_sha256'],item_row=row,client_sct=dict(path=str(SCT),sha256=sha(sct),row=client[0]),windows=windows,
 historical_candidate=dict(report=history['path'],sha256=history['sha256'],step=history['step'],epoch=s['epoch'],material=material,equipment=s['world']['inventory']['equipment']['6']),
 checks=dict(original_file_hashes=4,exact_binary_windows=12,complete_numeric_item_fields=49,restrict_bit6=True,live_configuration_read=False,existing_model_rejects1027=True,ordinary1018_capability_unchanged=True),
 branch=dict(target_domain='item pocket, not pet',request='c3 00 target:u8 material:u8',legal_level=[1,24],positive_parameter=10000,random_called=False,legal_result=0,level_delta=1,refusal_zero=5,refusal_at_or_above25=6,success_packets=['c4 00 02 target','85 source -1 or empty','85 target only synergy_level +1']))
(OUT/'source-index.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('PASS 4 full source hashes, 12 exact existing windows, 49 numeric1027 fields, one original client row, historical candidate and current model exclusion')
print('Original client description:',client[0][23])
