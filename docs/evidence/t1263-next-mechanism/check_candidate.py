"""Read-only finite candidate cross-check; no configuration/transport import."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'gateway'))
from enchant_profiles import enchant_capabilities,enchant_capability
from enchant_purchase_profiles import profiles
r=json.loads((ROOT/'docs/evidence/t1182-evasion-source/source-evidence.json').read_text())
g=json.loads((ROOT/'docs/evidence/t1182-evasion-source/generation-and-catalog.json').read_text())
checks=[]
def check(name,value):
 assert value,name
 checks.append(name)
item=next(x for x in r['item_rows']if x['item']==878);fields=item['fields'];nums={k:int(v)for k,v in fields.items()if k!='name'}
check('full49 numeric original878',len(nums)==49 and nums['idx']==878)
nonzero={k:v for k,v in nums.items()if v}
check('exact ordinary fixed878 row',nonzero==dict(idx=878,price=10000000,type=4,maxCnt=999,equip_type=1,ech_type0=3,ech_typenum0=1,ech_x0=3,restrict_type=326))
check('unique original effect3/1/3',len(r['effects']['878'])==1 and [r['effects']['878'][0][1][i]for i in (0,2,3,4)]==['878','3','1','3'])
check('original sale57 and77',[(x['npc'],x['kind'],x['buy_ratio'])for x in r['sale_rows']if x['item']==878]==[(57,2,50),(77,2,50)])
for c in g['historical_catalogs']:
 c=c['catalog'];check('historical real57 catalog878',c['resource']==57 and c['tax_ratio']==100 and c['items'][25]==dict(slot=25,kind=2,resource=878,base_price=5000000))
check('current five enchant profiles only',[x['material_item']for x in enchant_capabilities()['profiles']]==[875,311,319,876,877])
try:enchant_capability(878)
except ValueError:checks.append('current878 capability rejected')
else:raise AssertionError('878 already implemented')
check('current ordinary878 purchase absent','878'not in profiles())
report=ROOT/'var/t1255-actual01/report.json';actual=json.loads(report.read_text())
s=next(x['state']for x in actual['steps']if x['step']=='root_failed_current');p=s['world']['inventory']['pocket']
check('historical819 no878 or ordinary201',not any(x['item']==878 or x['item']==201 and all(x[k]==0 for k in ('option','option_level','duration','synergy','synergy_level'))for x in p.values()))
check('historical819 two prior enhanced201',[(x['slot'],x['option'],x['option_level'])for x in p.values()if x['item']==201]==[(19,2,1),(20,4,1)])
check('historical819 bounded acquisition resources',s['world']['player']['gold']>=5002500 and len(p)<=78)
windows=[]
for w in r['reused_t790_windows']:
 check('archived window bytes '+w['start'],hashlib.sha256(bytes.fromhex(w['bytes_hex'])).hexdigest()==w['bytes_sha256'])
 windows.append({k:v for k,v in w.items()if k!='assembly'})
(OUT/'source-index.json').write_text(json.dumps(dict(original_sources=r['sources'],tables=r['tables'],source_item=item,effect=r['effects']['878'],sale=[x for x in r['sale_rows']if x['item']==878],windows=windows,historical_catalog_refs=[dict(step=x['step'],step_index=x['step_index'],catalog_resource=x['catalog']['resource'],item=x['catalog']['items'][25])for x in g['historical_catalogs']],historical_actual=dict(report=str(report.relative_to(ROOT)),report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),epoch=s['epoch'],step='root_failed_current',gold=s['world']['player']['gold'],pocket_count=len(p),not_fresh_instruction=True)),ensure_ascii=False,indent=2)+'\n')
(OUT/'finite-checks.json').write_text(json.dumps(dict(checks=checks,all_passed=True,actual_game_server=False,current_configuration_verified=False,new_product_implemented=False),indent=2)+'\n')
# Index every A-I matrix row; all original columns are retained, not just selected E12.
lines=(ROOT/'docs/FEATURES.md').read_text().splitlines()
rows=[line.strip('|').split('|')for line in lines if line.startswith('|') and len(line)>2 and line[1]in'ABCDEFGHI' and line[2].isdigit()]
(OUT/'matrix-index.json').write_text(json.dumps(dict(source='docs/FEATURES.md',rows=rows,row_count=len(rows)),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(checks=len(checks),matrix_rows=len(rows),recommendation='878 fixed option8/1',current_configuration_verified=False)))
