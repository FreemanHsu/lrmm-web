"""T1164 local artifact/static review only; do not import/run browser main."""
import ast,json,hashlib,sys,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
MAIN=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
script=MAIN/'tests/browser/test_equipment_enchant_offline.py';report=MAIN/'var/t797-enchant-browser-t1158-01/report.json'
r=json.loads(report.read_text());before={str(script):sha(script),str(report):sha(report)}
sources={name:sha(MAIN/name)==digest for name,digest in r['source_sha256'].items()}
images={name:sha(report.parent/name)==digest for name,digest in r['screenshots'].items()}
# Execute only the isolated pure-model function, without browser/helper imports.
sys.path.insert(0,str(MAIN/'gateway'))
from equipment_enchant import EquipmentEnchant,enchant_result
source=script.read_text();fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='attack_receipts')
namespace={'EquipmentEnchant':EquipmentEnchant,'enchant_result':enchant_result};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(script),'exec'),namespace)
stages=namespace['attack_receipts']()
assert [s['status'] for s in stages]==['pending','pending','pending','confirmed']
assert [s['observed'] for s in stages]==[
 {'material':False,'target':False,'result':None},
 {'material':True,'target':False,'result':None},
 {'material':True,'target':False,'result':{'result':1,'target_slot':21}},
 {'material':True,'target':True,'result':{'result':1,'target_slot':21}}]
assert all(s['expected_after']['target']['option']==2 and s['expected_after']['target']['option_level']==1 for s in stages)
old=subprocess.check_output(['git','show','HEAD:tests/browser/test_equipment_enchant_offline.py'],cwd=MAIN,text=True)
oldprefix=old.split('def verify(page, out, report):',1)[1].split("    report['synthetic_posts']",1)[0]
newprefix=source.split('def verify(page, out, report):',1)[1].split('    # Reuse the normal page',1)[0]
assert newprefix.replace('875, 311, 319, 876, 201, 5910','875, 311, 319, 201, 5910')==oldprefix
posts=r['synthetic_posts'];counts={str(i):sum(p['body']['expected_material']['item']==i for p in posts) for i in (875,311,319,876)}
assert counts=={'875':3,'311':3,'319':5,'876':1}
assert len(r['checks'])==99 and len(posts)==12 and r['status']=='passed'
assert r['actual_game_server'] is False and r['actual_browser'] is True
assert not r['blocked'] and not r['forbidden'] and not r['errors']
assert all(v=='closed' for v in r['cleanup'].values()) and all(sources.values()) and all(images.values())
assert all(p['path']=='/api/inventory/enchant' for p in posts)
assert before=={str(script):sha(script),str(report):sha(report)}
result=dict(status='passed_finite_read_only_review',source_commit=r['source_commit'],review_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=MAIN,text=True).strip(),source_sha256=before,report_source_count=len(sources),all_current_source_hashes_match=True,screenshot_count=len(images),all_screenshot_hashes_match=True,legacy_verify_prefix_preserved_except_explicit_synthetic876_label=True,checks=99,synthetic_posts_by_material=counts,cleanup=r['cleanup'],model_stages=stages,blockers=[],boundaries=['Only actual pure model and UI public events, no85 wire parser or session/write authorization coverage.','New876 browser case201 count2->1 only;5910/count1/conflict/unknown covered elsewhere, not this new browser case.','Synthetic request_id is rebound to captured UI request; actual model authority fields unchanged.','Source-change case proves invalidated preview and disabled control plus unchangedPOSTcount, not forced direct invocation.','430px screenshot and selector bounds observed; no complete device accessibility claim.','No actualgame/configuration/acquisition/persistence/Windows evidence.'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('status','source_commit','review_head','report_source_count','all_current_source_hashes_match','screenshot_count','checks','synthetic_posts_by_material','blockers')},indent=2))
