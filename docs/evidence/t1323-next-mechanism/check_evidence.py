"""Finite881 evidence assertions, no actions; retains all recorded original bytes."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1323'
p=json.loads((OUT/'evidence.json').read_text());prior=json.loads((ROOT/'docs/evidence/t1307-next-mechanism/evidence.json').read_text());checks=[]
def check(label,condition):
 assert condition,label
 checks.append(label)
n=p['item_row']['numeric_fields']
check('complete49numeric unique881 excerpt',len(n)==49 and n['idx']==881 and p['item_row']['offset']==112547)
check('exact nine nonzero fields', {k:v for k,v in n.items() if v}==dict(idx=881,price=10000000,type=4,maxCnt=999,equip_type=1,ech_type0=3,ech_typenum0=1,ech_x0=6,restrict_type=326))
check('unique effective3/1/6 offset36444',len(p['effect_rows'])==1 and p['effect_rows'][0]['values'][0]=='881' and p['effect_rows'][0]['values'][2:5]==['3','1','6'] and p['effect_rows'][0]['offset']==36444)
check('only idx/name/value differ from880',set(p['comparison_to880'])=={'idx','name','ech_x0'})
check('fixed bit6 mask64 level1 fits u8',n['restrict_type']&(1<<6)!=0 and 1<<n['ech_x0']==64 and 0<64<256)
check('ordinary generating aux/duration zero',all(n[k]==0 for k in ('duration','duration_type','make_synergy_type','make_synergy_level','roll_spell_idx','roll_spell_level','rarity','barter_price')))
check('only original NPC57/77 sale rows',[(r['offset'],r['npc'],r['kind'],r['item'],r['buy_ratio']) for r in p['sale_rows']]==[(7870,57,2,881,50),(11150,77,2,881,50)])
c=p['historical_catalog']['entries'];unique={(r['catalog']['npc'],r['catalog']['revision'],r['catalog']['request_id']) for r in c}
check('two historical catalogs six retained projections',len(c)==6 and len(unique)==2 and {r['catalog']['revision'] for r in c}=={3,7} and all(r['catalog']['resource']==57 and r['catalog']['tax_ratio']==100 and r['item']==dict(slot=28,kind=2,resource=881,base_price=5000000) for r in c))
check('same pinned17 protocol and6 generation windows',len(p['original_windows_reverified'])==17 and p['original_windows_reverified']==prior['original_windows_reverified'] and len(p['ordinary_generation']['windows_reverified'])==6)
check('current product unsupported881',p['current_product']['item881_capability'] is None and p['current_product']['ordinary881_purchase'] is None and [q['material_item'] for q in p['current_product']['capabilities']['profiles']]==[875,311,319,876,877,878,879,880])
# Target original configuration remains inherited pinned evidence, not a new current query.
for target in p['original_targets']:
 f=target['fields'];check('original target type1/equip-part finite '+str(target['item']),int(f['type'])==1 and all(int(f['equip_part'+str(i)])<=10 for i in range(3)))
check('original name exact and description distinction',p['item_row']['fields']['name']=='精炼的智慧石' and p['client_catalog']['row'][1]=='精炼的智慧石' and '幸运+1' in p['client_catalog']['row'][23])
check('64 representable not last u8 bit; no family-end claim',1<<6==64 and 1<<7==128 and (1<<7)<=255)
(OUT/'finite-checks.json').write_text(json.dumps(dict(status='passed',count=len(checks),checks=checks,actual_game_server=False,current_configuration_881_verified=False),ensure_ascii=False,indent=2)+'\n')
# Preserve a small relevant existing disassembly excerpt; no new disassembly execution.
ancestor_path=ROOT/'docs/evidence/t1284-next-mechanism/evidence.json';ancestor_bytes=ancestor_path.read_bytes();assert hashlib.sha256(ancestor_bytes).hexdigest()=='4243f4a9819953456800c4ed93ab1cae484c60d5a1586c9f5fa81d7c14ebb5ae';ancestor=json.loads(ancestor_bytes)
asm=Path(ancestor['sources']['server_asm']['path']);data=asm.read_bytes();assert hashlib.sha256(data).hexdigest()==ancestor['sources']['server_asm']['sha256']
lines=data.decode().splitlines();ranges=[(101840,101883),(101934,101974)]
(OUT/'server-windows.txt').write_text('\n\n'.join(f'{asm} lines {lo}..{hi}\n'+'\n'.join(lines[lo-1:hi]) for lo,hi in ranges)+'\n')
print(len(checks),'finite original checks passed; no current query or actual operation')
