"""One bounded numeric SELECT for875 (default) or explicit reviewed876/877/878/879/880/881.
Only configuration, no game connection, DB write or purchase permission.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'docs/evidence/t790-enchant-acquisition.json'
ORIGINAL=json.loads(SOURCE.read_text())
ITEMS=(201,875,5910)
ROWS={int(r['fields']['idx']):r['fields']for r in ORIGINAL['item_rows']}
FIELDS=tuple(k for k in ROWS[875]if k!='name')
assert len(FIELDS)==49 and set(ITEMS)<=ROWS.keys()
QUERY=('SELECT '+','.join('COALESCE(i.`'+f+'`,-1)'for f in FIELDS)+
 ',(SELECT COUNT(*) FROM S_Data.s_item d WHERE d.idx=i.idx)'+
 ',(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875)'+
 ',COALESCE((SELECT e.effective_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875 LIMIT 1),-1)'+
 ',COALESCE((SELECT e.effective_sub_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875 LIMIT 1),-1)'+
 ',COALESCE((SELECT e.effective_value FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875 LIMIT 1),-1)'+
 ' FROM S_Data.s_item i WHERE i.idx IN (201,875,5910) ORDER BY i.idx LIMIT 4;')
EXPECTED=[[int(ROWS[item][f])for f in FIELDS]+[1,1,3,1,0]for item in ITEMS]
RESULT_FIELDS=list(FIELDS)+['item_count','effect875_count','effect875_type','effect875_sub_type','effect875_value']
REFINED_SOURCE=ROOT/'docs/evidence/t1157-refined-attack-source/source-evidence03.json'
REFINED_SOURCE_SHA256='9e46a694145d36d3887c8a5b9e7590633692cf1ace17b574c9a1f997f53929a7'
EVASION_SOURCE=ROOT/'docs/evidence/t1182-evasion-source/source-evidence.json'
EVASION_SOURCE_SHA256='5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1'

STRENGTH_SOURCE=ROOT/'docs/evidence/t1182-evasion-source/source-evidence.json'
STRENGTH_SOURCE_SHA256='5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1'

AGILITY_SOURCE=ROOT/'docs/evidence/t1284-next-mechanism/evidence.json'
AGILITY_SOURCE_SHA256='4243f4a9819953456800c4ed93ab1cae484c60d5a1586c9f5fa81d7c14ebb5ae'

ACCURACY_SOURCE=ROOT/'docs/evidence/t1307-next-mechanism/evidence.json'
ACCURACY_SOURCE_SHA256='61ae180adbb1ca3a8ba3f3d6dbc0336debc237992cdd659a4d0fd9539b1f83b5'


WISDOM_SOURCE=ROOT/'docs/evidence/t1323-next-mechanism/evidence.json'
WISDOM_SOURCE_SHA256='68fdf9eb6f80f0a21360df4317f09ef929e2b52cc1dd675b4273de6efe34be4b'

def configuration(*,material876=False,material877=False,material878=False,material879=False,material880=False,material881=False):
 # Optional evidence must not become a dependency of default875 imports/runs.
 if any(type(mode)is not bool for mode in (material876,material877,material878,material879,material880,material881)) or sum((material876,material877,material878,material879,material880,material881))>1:
  raise ValueError('Explicit exclusive fixed material mode required')
 if material881:return _wisdom_configuration()
 if material880:return _accuracy_configuration()
 if material879:return _agility_configuration()
 if material878:return _strength_configuration()
 if material877:return _evasion_configuration()
 if not material876:return SOURCE,QUERY,RESULT_FIELDS,EXPECTED
 raw=REFINED_SOURCE.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=REFINED_SOURCE_SHA256:raise ValueError('Fixed876 original evidence changed')
 original=json.loads(raw)
 items=(201,876,5910)
 rows={}
 for row in original['item_rows']:
  if row['item'] not in items:continue
  fields=row['fields']
  if (row['item'] in rows or tuple(k for k in fields if k!='name')!=FIELDS
      or any(type(fields[f])is not str or not fields[f].isascii() or not fields[f].isdecimal() for f in FIELDS)):
   raise ValueError('Invalid complete876 original item fields')
  rows[row['item']]=[int(fields[f])for f in FIELDS]
 if set(rows)!=set(items) or any(rows[item][FIELDS.index('idx')]!=item for item in items):
  raise ValueError('Missing or mismatched876 original identities')
 effect=original['effect876']['row']
 if len(effect)!=6 or [effect[i]for i in (0,2,3,4)]!=['876','3','1','1']:
  raise ValueError('Invalid original876 effect')
 # Only these two literal replacements; never accept SQL/material parameters.
 query=QUERY.replace('e.item_idx=875','e.item_idx=876').replace('IN (201,875,5910)','IN (201,876,5910)')
 expected=[rows[item]+[1,1,3,1,1]for item in items]
 fields=list(FIELDS)+['item_count','effect876_count','effect876_type','effect876_sub_type','effect876_value']
 return REFINED_SOURCE,query,fields,expected


def _evasion_configuration():
 # Separate lazy evidence: old875/876 need no877 source package.
 raw=EVASION_SOURCE.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=EVASION_SOURCE_SHA256:raise ValueError('Fixed877 original evidence changed')
 original=json.loads(raw);items=(201,877,5910);rows={}
 for row in original['item_rows']:
  if row['item'] not in items:continue
  fields=row['fields']
  if (type(row['item'])is not int or row['item'] in rows or tuple(k for k in fields if k!='name')!=FIELDS
      or any(type(fields[f])is not str or not fields[f].isascii() or not fields[f].isdecimal() for f in FIELDS)):
   raise ValueError('Invalid complete877 original item fields')
  rows[row['item']]=[int(fields[f])for f in FIELDS]
 if set(rows)!=set(items) or any(rows[item][FIELDS.index('idx')]!=item for item in items):
  raise ValueError('Missing or mismatched877 original identities')
 effects=original['effects']['877']
 if type(effects)is not list or len(effects)!=1:raise ValueError('Invalid unique original877 effect')
 effect=effects[0][1]
 if type(effect)is not list or len(effect)!=6 or [effect[i]for i in (0,2,3,4)]!=['877','3','1','2']:
  raise ValueError('Invalid original877 effect')
 query=QUERY.replace('e.item_idx=875','e.item_idx=877').replace('IN (201,875,5910)','IN (201,877,5910)')
 expected=[rows[item]+[1,1,3,1,2]for item in items]
 fields=list(FIELDS)+['item_count','effect877_count','effect877_type','effect877_sub_type','effect877_value']
 return EVASION_SOURCE,query,fields,expected


def _strength_configuration():
 # Lazy fixed878 row/effect: no change to old875/876/877 evidence paths.
 raw=STRENGTH_SOURCE.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=STRENGTH_SOURCE_SHA256:raise ValueError('Fixed878 original evidence changed')
 original=json.loads(raw);items=(201,878,5910);rows={}
 for row in original['item_rows']:
  if row['item'] not in items:continue
  fields=row['fields']
  if (type(row['item'])is not int or row['item'] in rows or tuple(k for k in fields if k!='name')!=FIELDS
      or any(type(fields[f])is not str or not fields[f].isascii() or not fields[f].isdecimal() for f in FIELDS)):
   raise ValueError('Invalid complete878 original item fields')
  rows[row['item']]=[int(fields[f])for f in FIELDS]
 if set(rows)!=set(items) or any(rows[item][FIELDS.index('idx')]!=item for item in items):
  raise ValueError('Missing or mismatched878 original identities')
 effects=original['effects']['878']
 if type(effects)is not list or len(effects)!=1:raise ValueError('Invalid unique original878 effect')
 effect=effects[0][1]
 if type(effect)is not list or len(effect)!=6 or [effect[i]for i in (0,2,3,4)]!=['878','3','1','3']:
  raise ValueError('Invalid original878 effect')
 query=QUERY.replace('e.item_idx=875','e.item_idx=878').replace('IN (201,875,5910)','IN (201,878,5910)')
 expected=[rows[item]+[1,1,3,1,3]for item in items]
 fields=list(FIELDS)+['item_count','effect878_count','effect878_type','effect878_sub_type','effect878_value']
 return STRENGTH_SOURCE,query,fields,expected


def _agility_configuration():
 # Only879 reads this new evidence. Targets remain pinned to originalT1182.
 raw=AGILITY_SOURCE.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=AGILITY_SOURCE_SHA256:raise ValueError('Fixed879 original evidence changed')
 original=json.loads(raw)
 target_raw=EVASION_SOURCE.read_bytes()
 if hashlib.sha256(target_raw).hexdigest()!=EVASION_SOURCE_SHA256:raise ValueError('Fixed879 target evidence changed')
 targets=[r for r in json.loads(target_raw)['item_rows']if r['item']in (201,5910)]
 if original['original_targets']!=targets or original['inherited_windows_source']['sha256']!=EVASION_SOURCE_SHA256:
  raise ValueError('Invalid original879 target source binding')
 row=original['item_row']
 if row['offset']!=112275 or row['numeric_count']!=49:raise ValueError('Invalid original879 item source')
 items=(201,879,5910);rows={}
 for row in targets+[dict(item=879,fields=row['fields'])]:
  fields=row['fields']
  if (type(row['item'])is not int or row['item'] in rows or tuple(k for k in fields if k!='name')!=FIELDS
      or any(type(fields[f])is not str or not fields[f].isascii() or not fields[f].isdecimal() for f in FIELDS)):
   raise ValueError('Invalid complete879 original item fields')
  rows[row['item']]=[int(fields[f])for f in FIELDS]
 if set(rows)!=set(items) or any(rows[item][FIELDS.index('idx')]!=item for item in items):
  raise ValueError('Missing or mismatched879 original identities')
 effects=original['effect_rows']
 if type(effects)is not list or len(effects)!=1:raise ValueError('Invalid unique original879 effect')
 effect=effects[0]['values']
 if (effects[0]['offset']!=36388 or type(effect)is not list or len(effect)!=6
     or [effect[i]for i in (0,2,3,4)]!=['879','3','1','4']):
  raise ValueError('Invalid original879 effect')
 query=QUERY.replace('e.item_idx=875','e.item_idx=879').replace('IN (201,875,5910)','IN (201,879,5910)')
 expected=[rows[item]+[1,1,3,1,4]for item in items]
 fields=list(FIELDS)+['item_count','effect879_count','effect879_type','effect879_sub_type','effect879_value']
 return AGILITY_SOURCE,query,fields,expected


def _accuracy_configuration():
 # T1307 has only880; the two targets remain independently pinned to T1182.
 raw=ACCURACY_SOURCE.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=ACCURACY_SOURCE_SHA256:raise ValueError('Fixed880 original evidence changed')
 original=json.loads(raw)
 target_raw=EVASION_SOURCE.read_bytes()
 if hashlib.sha256(target_raw).hexdigest()!=EVASION_SOURCE_SHA256:raise ValueError('Fixed880 target evidence changed')
 targets=[r for r in json.loads(target_raw)['item_rows']if r['item']in (201,5910)]
 if original['inherited_windows_source']['sha256']!=EVASION_SOURCE_SHA256:
  raise ValueError('Invalid original880 target source binding')
 source_row=original['item_row'];numeric=source_row['numeric_fields']
 if (type(source_row['offset'])is not int or source_row['offset']!=112411
     or type(numeric)is not dict or set(numeric)!=set(FIELDS)
     or any(type(v)is not int for v in numeric.values())):
  raise ValueError('Invalid original880 item source')
 items=(201,880,5910);rows={}
 for row in targets+[dict(item=880,fields=source_row['fields'])]:
  fields=row['fields']
  if (type(row['item'])is not int or row['item'] in rows or tuple(k for k in fields if k!='name')!=FIELDS
      or any(type(fields[f])is not str or not fields[f].isascii() or not fields[f].isdecimal() for f in FIELDS)):
   raise ValueError('Invalid complete880 original item fields')
  rows[row['item']]=[int(fields[f])for f in FIELDS]
 if (set(rows)!=set(items) or any(rows[item][FIELDS.index('idx')]!=item for item in items)
     or [numeric[f]for f in FIELDS]!=rows[880]):
  raise ValueError('Missing or mismatched880 original identities/values')
 effects=original['effect_rows']
 if type(effects)is not list or len(effects)!=1:raise ValueError('Invalid unique original880 effect')
 effect=effects[0]['values']
 if (type(effects[0]['offset'])is not int or effects[0]['offset']!=36416 or type(effect)is not list or len(effect)!=6
     or [effect[i]for i in (0,2,3,4)]!=['880','3','1','5']):
  raise ValueError('Invalid original880 effect')
 query=QUERY.replace('e.item_idx=875','e.item_idx=880').replace('IN (201,875,5910)','IN (201,880,5910)')
 expected=[rows[item]+[1,1,3,1,5]for item in items]
 fields=list(FIELDS)+['item_count','effect880_count','effect880_type','effect880_sub_type','effect880_value']
 return ACCURACY_SOURCE,query,fields,expected


def _wisdom_configuration():
 # T1323 contains full targets; verify their exact fields/bytes against T1182.
 raw=WISDOM_SOURCE.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=WISDOM_SOURCE_SHA256:raise ValueError('Fixed881 original evidence changed')
 original=json.loads(raw)
 target_raw=EVASION_SOURCE.read_bytes()
 if hashlib.sha256(target_raw).hexdigest()!=EVASION_SOURCE_SHA256:raise ValueError('Fixed881 target evidence changed')
 targets=[r for r in json.loads(target_raw)['item_rows']if r['item']in (201,5910)]
 bound=[dict(item=r['item'],offset=r['offset'],fields=r['fields'],raw_hex=r['row_hex'])for r in targets]
 if (original['inherited_windows_source']['sha256']!=EVASION_SOURCE_SHA256
     or original['original_targets']!=bound
     or any(type(r['item'])is not int or type(r['offset'])is not int for r in original['original_targets'])):
  raise ValueError('Invalid original881 target source binding')
 source_row=original['item_row'];numeric=source_row['numeric_fields']
 if (type(source_row['offset'])is not int or source_row['offset']!=112547
     or type(numeric)is not dict or set(numeric)!=set(FIELDS)
     or any(type(v)is not int for v in numeric.values())):
  raise ValueError('Invalid original881 item source')
 items=(201,881,5910);rows={}
 for row in targets+[dict(item=881,fields=source_row['fields'])]:
  fields=row['fields']
  if (type(row['item'])is not int or row['item'] in rows or tuple(k for k in fields if k!='name')!=FIELDS
      or any(type(fields[f])is not str or not fields[f].isascii() or not fields[f].isdecimal() for f in FIELDS)):
   raise ValueError('Invalid complete881 original item fields')
  rows[row['item']]=[int(fields[f])for f in FIELDS]
 if (set(rows)!=set(items) or any(rows[item][FIELDS.index('idx')]!=item for item in items)
     or [numeric[f]for f in FIELDS]!=rows[881]):
  raise ValueError('Missing or mismatched881 original identities/values')
 effects=original['effect_rows']
 if type(effects)is not list or len(effects)!=1:raise ValueError('Invalid unique original881 effect')
 effect=effects[0]['values']
 if (type(effects[0]['offset'])is not int or effects[0]['offset']!=36444 or type(effect)is not list or len(effect)!=6
     or [effect[i]for i in (0,2,3,4)]!=['881','3','1','6']):
  raise ValueError('Invalid original881 effect')
 query=QUERY.replace('e.item_idx=875','e.item_idx=881').replace('IN (201,875,5910)','IN (201,881,5910)')
 expected=[rows[item]+[1,1,3,1,6]for item in items]
 fields=list(FIELDS)+['item_count','effect881_count','effect881_type','effect881_sub_type','effect881_value']
 return WISDOM_SOURCE,query,fields,expected


def classify_rows(rows,expected=EXPECTED):
 # s_item idx is ordered by the deployed column's text semantics. Identity,
 # uniqueness and every numeric value matter; SQL row order is not a rule.
 if type(rows)is not list or len(rows)!=len(ITEMS):return False
 if any(type(row)is not list or len(row)!=len(FIELDS)+5 or any(type(v)is not int for v in row)for row in rows):return False
 index=FIELDS.index('idx');by_id={row[index]:row for row in rows}
 items=tuple(row[index]for row in expected)
 return len(by_id)==len(ITEMS) and set(by_id)==set(items) and [by_id[item]for item in items]==expected

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);modes=p.add_mutually_exclusive_group();modes.add_argument('--material876',action='store_true',help='Check only reviewed201/876/5910 and exact876 effect');modes.add_argument('--material877',action='store_true',help='Check only reviewed201/877/5910 and exact877 effect');modes.add_argument('--material878',action='store_true',help='Check only reviewed201/878/5910 and exact878 effect');modes.add_argument('--material879',action='store_true',help='Check only reviewed201/879/5910 and exact879 effect');modes.add_argument('--material880',action='store_true',help='Check only reviewed201/880/5910 and exact880 effect');modes.add_argument('--material881',action='store_true',help='Check only reviewed201/881/5910 and exact881 effect');a=p.parse_args();out=a.output.resolve()
 if out.parent!=ROOT/'var' or out.exists():p.error('Fresh direct var output required')
 source,query,fields,expected=configuration(material876=a.material876,material877=getattr(a,'material877',False),material878=getattr(a,'material878',False),material879=getattr(a,'material879',False),material880=getattr(a,'material880',False),material881=getattr(a,'material881',False))
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py',SOURCE.relative_to(ROOT).as_posix(),'docs/evidence/t790-equipment-upgrade-source.json')
 if a.material876:
  paths+=(source.relative_to(ROOT).as_posix(),'docs/evidence/t1157-refined-attack-source/checks01.json',
          'docs/tasks/T1157-refined-attack-source.md','docs/tasks/T1158-refined-attack-shared-contract.md',
          'tests/unit/test_refined_attack_configuration.py','docs/tasks/T1161-refined-attack-config.md')
 if getattr(a,'material877',False):
  paths+=(source.relative_to(ROOT).as_posix(),'docs/evidence/t1182-evasion-source/finite-checks.json',
          'docs/tasks/T1186-refined-evasion-shared-contract.md',
          'tests/unit/test_refined_evasion_configuration.py','docs/tasks/T1187-refined-evasion-config.md')
 if getattr(a,'material878',False):
  paths+=(source.relative_to(ROOT).as_posix(),'docs/evidence/t1182-evasion-source/finite-checks.json',
          'docs/tasks/T1266-refined-strength-shared-contract.md',
          'tests/unit/test_refined_strength_configuration.py','docs/tasks/T1267-refined-strength-config.md')
 if getattr(a,'material879',False):
  paths+=(source.relative_to(ROOT).as_posix(),EVASION_SOURCE.relative_to(ROOT).as_posix(),
          'docs/evidence/t1284-next-mechanism/REVIEW.md','docs/tasks/T1293-refined-agility-shared-contract.md',
          'tests/unit/test_refined_agility_configuration.py','docs/tasks/T1294-refined-agility-configuration.md')
 if getattr(a,'material880',False):
  paths+=(source.relative_to(ROOT).as_posix(),EVASION_SOURCE.relative_to(ROOT).as_posix(),
          'docs/evidence/t1307-next-mechanism/REVIEW.md','docs/tasks/T1308-refined-accuracy-shared-contract.md',
          'tests/unit/test_refined_accuracy_configuration.py','docs/tasks/T1309-refined-accuracy-configuration.md')
 if getattr(a,'material881',False):
  paths+=(source.relative_to(ROOT).as_posix(),EVASION_SOURCE.relative_to(ROOT).as_posix(),
          'docs/evidence/t1323-next-mechanism/REVIEW.md','docs/tasks/T1327-refined-wisdom-shared-contract.md',
          'tests/unit/test_refined_wisdom_configuration.py','docs/tasks/T1328-refined-wisdom-configuration.md')
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
 r=dict(read_only=True,actual_game_server=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),query=query,fields=fields,expected_original=expected,complete=False,console_logged_out=False,limits=['Current configuration only, not loaded memory or actual stock/use.','No purchase, source acquisition, enchant or random sample.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),query,allowed_queries=(query,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
  r['complete']=r['console_logged_out']is True and classify_rows(r['rows'],expected)
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths};r['complete']=r['complete']and r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
