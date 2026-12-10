import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=Path('/private/tmp/t1182-review')
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tools')]
from research_inventory import virtual_read
from enchant_profiles import enchant_capability
from shop_purchase_profile import ordinary_purchase_profile
x=json.loads((OUT/'source-evidence.json').read_text());rows={v['item']:v for v in x['item_rows']};checks=[]
def check(name,ok):
 assert ok,name
 checks.append(name)
for item,value,option in ((877,2,4),(878,3,8)):
 f=rows[item]['fields'];n={k:int(v)for k,v in f.items()if k!='name'}
 check(f'{item}: all49 exact ordinary fields',len(n)==49 and {k:v for k,v in n.items()if v}==dict(idx=item,price=10000000,type=4,maxCnt=999,equip_type=1,ech_type0=3,ech_typenum0=1,ech_x0=value,restrict_type=326))
 check(f'{item}: unique effect and fixed option',x['effects'][str(item)][0][1][2:5]==['3','1',str(value)] and n['restrict_type']&64!=0 and 1<<value==option)
 check(f'{item}: only idx/name/effect differ from876',[k for k in f if f[k]!=rows[876]['fields'][k]]==['idx','name','ech_x0'])
 check(f'{item}: ordinary original57/77 sale',[(r['npc'],r['kind'],r['buy_ratio'])for r in x['sale_rows']if r['item']==item]==[(57,2,50),(77,2,50)])
 try:enchant_capability(item)
 except ValueError:pass
 else:raise AssertionError('already enabled')
 check(f'{item}: unsupported enchant and purchase',ordinary_purchase_profile(item)is None)
for item in (201,5910):
 f=rows[item]['fields'];check(f'{item}: original target type/parts',f['type']=='1' and all(0<=int(f['equip_part'+str(i)])<=10 for i in range(3)))
r=json.loads((ROOT/'docs/evidence/t800-enchant-actual02/report.json').read_text());catalogs=[]
for i in (4,11):
 c=r['steps'][i]['state']['shop_session']['catalog'];check(f'T800 step{i}: real57 catalog two candidates',c['resource']==57 and c['tax_ratio']==100 and all(c['items'][slot]==dict(slot=slot,kind=2,resource=item,base_price=5000000)for slot,item in ((24,877),(25,878))))
 catalogs.append(dict(step_index=i,step=r['steps'][i]['step'],catalog=c))
prior=ROOT/'docs/evidence/t798-enchant-shop-generation.json';g=json.loads(prior.read_text());binary=(ROOT/'var/research-sources/ZoneServer').read_bytes()
for w in g['windows']:
 raw=virtual_read(binary,int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16));check('T798 generation '+w['start'],hashlib.sha256(raw).hexdigest()==w['bytes_sha256'] and raw.hex()==w['raw_hex'])
(OUT/'generation-and-catalog.json').write_text(json.dumps(dict(generation_source=str(prior),generation_sha256=hashlib.sha256(prior.read_bytes()).hexdigest(),windows=g['windows'],historical_catalogs=catalogs),ensure_ascii=False,indent=2)+'\n')
(OUT/'finite-checks.json').write_text(json.dumps(dict(status='passed',scope='static_not_live',checks=checks),ensure_ascii=False,indent=2)+'\n')
print(f'{len(checks)} bounded static checks passed; no product or live actions')
