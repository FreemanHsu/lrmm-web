"""Text-only finite candidate derivation; never imports either root wrapper."""
from pathlib import Path
import difflib
root=Path(__file__).resolve().parents[2];out=root/'var/t1505';old=(root/'var/t1477_cast.py').read_text();s=old
s=s.replace('existing one-shot owner2->pet mode','existing one-shot owner7lv5->pet mode; candidate only')
s=s.replace("SELF='var/t1477_cast.py';HELPER='var/t1436/continuation.py';ASSET='var/t1475/owner_pet_positive_assets.py'", "SELF='var/t1509_cast.py';HELPER='var/t1505/predecessor.py';BRIDGE='var/t1482/completed_assets.py';ASSET='tests/browser/owner_pet_positive_assets.py'")
s=s.replace('t1477','t1509').replace('T1477','T1509').replace('var/t1478-deployment01.json','var/t1507-deployment01.json')
s=s.replace('T1478 reviewed owner2 level7 to own active pet; own loopback only','T1507 reviewed owner7 level5 to own active pet; own loopback only')
s=s.replace('one owner2lv7 cast','one owner7lv5 cast').replace('slot0-owner2-own-active-pet','slot0-owner7-own-active-pet')
s=s.replace('max_seconds=240','max_seconds=180').replace('max_owner_mp=60','max_owner_mp=50').replace('seconds=240','seconds=180').replace('total_seconds()==240','total_seconds()==180').replace('<=240000','<=180000')
a=s.index('def predecessor():');b=s.index('\ndef sources():',a)
s=s[:a]+'''def predecessor():
 pins=read(PINS)
 required={HELPER,BRIDGE,ASSET,'tests/browser/test_self_effect_family_live.py','docs/tasks/T1499-owner-pet-shield-contract.md',
  'var/t1489-completed01/report.json','var/t1489-completed01/packets.ndjson','var/t1489-completed01/root-audit.json',
  'var/t1489-completed01/execution-sources.tar.gz','var/t1489-lease01.json','var/t1494/audit.json','var/t1477-cast01/report.json',
  'var/t1507-deployment01.json','var/t1507-stop-after.json','var/t1507-stop-before.json'}
 require(type(pins)is dict and required<=set(pins) and all(type(p)is str and type(h)is str and len(h)==64 and sha(ROOT/p)==h for p,h in pins.items()),'Exact frozen current source and885 evidence pins')
 reference_module=module('t1509_pure_predecessor',HELPER)
 require(set(reference_module.EVIDENCE_PINS)<=set(pins),'Complete accepted reference pins')
 bridge=module('t1509_unchanged_completed_bridge',BRIDGE)
 return reference_module.load_reference(ROOT,bridge)
''' + s[b:]
a=s.index('def sources():');b=s.index('\ndef attest(',a)
s=s[:a]+'''def sources():
 extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,ASSET,HELPER,BRIDGE,
  'var/t1475/owner_pet_positive_assets.py','var/t1411_web.py',str(PINS.relative_to(ROOT)),ENVELOPE,META,
  base.loading.ENVELOPE,'var/t1082_observe_slot2.py',base.m.AUTH,base.m.FILTER,'var/t1201_cross_entry.py',
  'var/t1413/asset_guard.py','var/t1416/stationarity_scope.py','var/t1417/partial_assets_budget_bridge.py',
  'docs/tasks/T1468-owner-pet-positive-contract.md','docs/tasks/T1499-owner-pet-shield-contract.md',*read(PINS))
 return extra,source_hashes(extra)
''' + s[b:]
s=s.replace("predecessor();return base.loading.local(runtime,expected_purpose=DEPLOY_PURPOSE)","reference=predecessor();helper=module('t1509_deployment_boundary',HELPER);deployment=read(DEPLOY)\n helper.deployment_boundary(deployment,read(ROOT/'var/t1507-stop-before.json'),read(ROOT/'var/t1507-stop-after.json'),before_sha256=sha(ROOT/'var/t1507-stop-before.json'),after_sha256=sha(ROOT/'var/t1507-stop-after.json'),reference=reference)\n require(runtime['predecessor_stop_sha256']==deployment['predecessor_stop_sha256'],'Runtime must retain exact deployment predecessor')\n s=base.loading.local(runtime,expected_purpose=DEPLOY_PURPOSE)\n require(all(base.equal(s[k],deployment['offline_state'][k])for k in helper.OFFLINE_KEYS),'Exact new deployment startup offline; no intervening entry')\n return s")
s=s.replace("Parent=base.build(runtime,lease,cfg,legacy_asset)","reference=predecessor();Parent=base.build(runtime,lease,cfg,legacy_asset)")
s=s.replace("      if isinstance(op,dict) and op.get('kind')=='owner_pet_positive' and op.get('status')=='result_observed':", "      if op is not None and base.equal(op,dict(reference['receipt'],prior_session=True)):\n          candidate=deepcopy(s);candidate['world']['skill_operation']=None\n      elif isinstance(op,dict) and op.get('kind')=='owner_pet_positive' and op.get('status')=='result_observed':")
s=s.replace("expected=dict(skill=2,level=7,mp=s['world']['player']['stats'][11]),target=flow.owner_pet_positive_target(s)","expected=dict(skill=7,level=5,mp=s['world']['player']['stats'][11]),target=flow.owner_pet_positive_target(s,skill=7,level=5)")
s=s.replace(" x.report['historical_three_active_mapping']=helper.historical_fresh(fresh,x.rows(),current_start=x.report['clock_start'],current_fresh=clock);x.save()", " reference=predecessor();bridge=module('t1509_fresh_compare',BRIDGE)\n x.report['accepted885_fresh_mapping']=helper.bridge_fresh(reference,fresh,x.rows(),current_start=x.report['clock_start'],current_fresh=clock,bridge=bridge);x.save()")
s=s.replace('asset.OwnerPetPositiveAssets(fresh,x.rows())','asset.OwnerPetPositiveAssets(fresh,x.rows(),skill=7,level=5)')
s=s.replace('flow.run_owner_pet_positive(x,raw,assets=x.assets)','flow.run_owner_pet_positive(x,raw,assets=x.assets,skill=7,level=5)')
s=s.replace('flow.owner_pet_positive_proof(x.dispatch_before,final,request,x.rows())','flow.owner_pet_positive_proof(x.dispatch_before,final,request,x.rows(),skill=7,level=5)')
# Prior history may also have result_observed; bind the real one-shot request in UI before snapshot.
s=s.replace("p.wait_for_function('() => window.worldPreview?.live.ready && window.ownerPetPositiveUI?.operation?.status===\"result_observed\"')", "p.wait_for_function('(rid) => window.worldPreview?.live.ready && window.ownerPetPositiveUI?.operation?.status===\"result_observed\" && !window.ownerPetPositiveUI.operation.prior_session && window.ownerPetPositiveUI.operation.request_id===rid',arg=request['request_id'])")
s=s.replace("effect_observed=False,completed_recovery_verified=False,persistence_verified=False", "effect_observed=False,completed_recovery_verified=False,persistence_verified=False,vital_rollback_resolved=False,old_owner_mp_gap_retained=True")
s=s.replace(" helper=module('t1509_historical_bridge',HELPER);extra,source=sources();"," predecessor();helper=module('t1509_historical_bridge',HELPER);extra,source=sources();")
assert 'historical_fresh' not in s and 'var/t1436/' not in s and '240' not in s
(out/'owner7_cast.py').write_text(s)
(out/'wrapper.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='var/t1477_cast.py',tofile='var/t1509_cast.py')))
