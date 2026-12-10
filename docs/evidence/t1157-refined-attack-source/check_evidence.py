"""Finite offline876 evidence checks; no SQL, transport or product mutation."""
import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'gateway'))
from enchant_profiles import enchant_capability,ordinary_record,enchant_target
from equipment_enchant import enchant_request,enchant_result
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
epath=ROOT/'var/t1157/source-evidence03.json';e=json.loads(epath.read_text());rows={r['item']:r for r in e['item_rows']};checks=[]
def check(name,value):
 assert value,name
 checks.append(name)
check('five unique complete50field static rows',len(rows)==5 and all(len(r['fields'])==50 for r in rows.values()))
check('876 fixed original row offset',rows[876]['offset']==111867)
check('876 differs875 only idx/name/effectvalue',{k for k,v in rows[876]['fields'].items() if rows[875]['fields'][k]!=v}=={'idx','name','ech_x0'})
check('876 effective tuple and embedded item fields agree',e['effect876']['offset']==36304 and e['effect876']['row']==['876','物品名字','3','1','1','暂无'] and [rows[876]['fields'][k] for k in ('ech_type0','ech_typenum0','ech_x0')]==['3','1','1'])
check('restrict bit6 and exact option2 level1',int(rows[876]['fields']['restrict_type'])==326 and (326>>6)&1==1 and 1<<int(e['effect876']['row'][4])==2)
def native_target(item):
 f=rows[item]['fields'];return int(f['type'])==1 and all(0<=int(f['equip_part'+str(i)])<=10 for i in range(3))
check('201 and5910 original generic target eligibility',all(native_target(i) for i in (201,5910)))
check('170 expressly excluded by type and parts',rows[170]['offset']==22363 and rows[170]['fields']['type']=='0' and rows[170]['fields']['equip_part0']=='11' and rows[170]['fields']['equip_part1']=='12' and not native_target(170))
check('17 exact original window byte digests',len(e['reused_t790_windows'])==17 and all(hashlib.sha256(bytes.fromhex(w['bytes_hex'])).hexdigest()==w['bytes_sha256'] for w in e['reused_t790_windows']))
check('existing C3 target then source and C4 success',enchant_request(23,15)==bytes.fromhex('c300170f') and enchant_result(bytes.fromhex('c4010017'))=={'result':1,'target_slot':23})
try:enchant_capability(876)
except ValueError:unsupported=True
else:unsupported=False
record=dict(slot=15,item=876,count=10,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
check('current profile and ordinary source correctly still unsupported',unsupported and not ordinary_record(record,15,True))
report=Path('/Users/jun/Repos/lrmm-web/var/t1149-actual01/report.json');r=json.loads(report.read_text());s=r['steps'][10]['state'];p=s['world']['inventory']['pocket']
check('actual793 source ordinary876x10 exact eight fields',s['epoch']==793 and p['15']==record)
check('actual793 ring170 not target; no2015910',p['10']==dict(record,slot=10,item=170,count=1) and not any(x and x.get('item') in (201,5910) for x in p.values()))
# Static selected configuration expectation only: do not import/query an executor.
fields=[k for k in rows[876]['fields'] if k!='name'];expected=[[int(rows[i]['fields'][f]) for f in fields]+[1,1,3,1,1] for i in (201,876,5910)]
check('future fixed query expects3x54 exact numeric values',len(fields)==49 and len(expected)==3 and all(len(x)==54 and all(type(v)is int for v in x) for x in expected))
result=dict(status='passed',checks=checks,evidence_sha256=sha(epath),actual_report_sha256=sha(report),actual_snapshot_path='steps[10].state',actual_epoch=793,actual_source=p['15'],actual_excluded_ring=p['10'],actual_targets_present=[],configuration_expected=dict(items=[201,876,5910],fields=fields+['item_count','effect876_count','effect876_type','effect876_sub_type','effect876_value'],rows=expected),limits=['Original static evidence and historical local report only.','No configuration query, current live state, new876 operation, attribute gain or persistence proof.'])
print(json.dumps(result,ensure_ascii=False,indent=2))
