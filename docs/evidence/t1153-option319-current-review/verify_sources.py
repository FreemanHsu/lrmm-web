"""T1153 bounded existing319 native windows; no config/DB/network IO."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read,HASHES,CLIENT,CLIENT_ASM
h=lambda b:hashlib.sha256(b).hexdigest()
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
blobs={k:p.read_bytes() for k,p in paths.items()}
assert all(h(blobs[k])==v for k,v in HASHES.items())
p=ROOT/'docs/evidence/t822-option-upgrade-source.json'; x=json.loads(p.read_text())
for w in x['windows']:
 raw=virtual_read(blobs[w['source']],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16))
 assert raw.hex()==w['raw_hex'] and h(raw)==w['sha256']
config=json.loads((ROOT/'docs/evidence/t825-option-config-01.json').read_text())
assert config['complete'] and config['console_logged_out'] and config['source_hashes_stable']
assert config['rows']==config['expected_original'] and len(config['rows'][0])==60
result={'classification':'static_read_only_not_new_live_or_configuration_evidence','sources':{str(paths[k]):h(v) for k,v in blobs.items()},'prior_evidence_sha256':h(p.read_bytes()),'windows':x['windows'],'archived_table_sha256_not_reread':x['table_sha256'],'archived_item_rows':x['item_rows'],'archived_rank3':x['rank3'],'archived_next_level2':x['next_level2'],'archived_client_rows':x['client_rows'],'archived_messages':x['messages'],'historical_configuration':{'observed_at_utc':config['observed_at_utc'],'complete':True,'columns':60,'current_deployment_rechecked':False}}
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
inputs=['docs/FEATURES.md','docs/tasks/T790-equipment-upgrade-scope.md','docs/tasks/T806-random-enchant-integration.md','docs/tasks/T811-random-enchant-live.md','docs/tasks/T891-enchanted-equipment-root.md','docs/tasks/T822-option-upgrade.md','docs/tasks/T823-option-model.md','docs/tasks/T825-option-config.md','docs/tasks/T827-option-review.md','docs/tasks/T828-option-live.md','docs/evidence/t790-equipment-upgrade-source.json','docs/evidence/t822-option-upgrade-source.json','docs/evidence/t825-option-config-01.json','docs/evidence/t828-root-acceptance.json','gateway/enchant_profiles.py','gateway/equipment_enchant.py','gateway/equipment_enchant_session.py','web/equipment-enchant-ui.js','tools/research_option_upgrade.py']
(OUT/'input-sha256.json').write_text(json.dumps({str(ROOT/f):h((ROOT/f).read_bytes()) for f in inputs},indent=2)+'\n')
print(json.dumps({'status':'pass','native_windows':len(x['windows']),'native_source_hashes_match':True,'historical_60_columns_equal':True,'current_configuration_queried':False,'production_changed':False}))
