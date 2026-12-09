from pathlib import Path
import ast,json,hashlib,subprocess
root=Path('/Users/jun/Repos/lrmm-web');out=Path('/private/tmp/t1095-next-mechanism')
def load(p):return json.loads((root/p).read_text())
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
s='docs/evidence/t846-delayed-source/delayed-consumables-source.json';d=load(s)
rows=d['accepted'];assert len(rows)==56 and len({r['item'] for r in rows})==56
assert all(r['client_row'][8]=='1' and int(r['client_row'][26])==r['client_delay_ms'] for r in rows)
assert all(hashlib.sha256(bytes.fromhex(r['hex'])).hexdigest()==r['sha256'] for r in d['machine'].values())
f='docs/evidence/t849-current-config-01.json';assert sha(f)=='dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902'
c=load(f); assert c['complete'] and c['console_logged_out']; assert len(c['comparisons'])==56 and all(r['matches'] is True for r in c['comparisons'])
print('config comparison',json.dumps(c['comparisons'],ensure_ascii=False)[:1300])
source=(root/'web/quickbar-integration.js').read_text();assert 'directItems.has(binding.id)' in source
paths=[s,f,'docs/tasks/T1085-next-pet-contract-review.md','docs/tasks/T708-shortcut-behavior.md','docs/tasks/T1047-next-mechanism.md','docs/FEATURES.md','docs/CONTRACTS.md','web/quickbar-integration.js','web/gameplay-ui.js','web/pet-stat-item-ui.js','gateway/consumable_delay.py','gateway/stat_item_delay_session.py','gateway/stat_item_session.py','gateway/pet_stat_session.py','gateway/delayed_consumable_provider.py','gateway/delayed_consumable_profiles.py','tests/browser/quickbar_member_item_flow.py','tests/browser/test_delayed_consumable_recovery_live.py','tests/browser/test_pet_stat_item_live.py','docs/evidence/t852-root-acceptance.json','docs/evidence/t857-root-acceptance.json']
a={'head':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),'scope':'read-only local screening, no live evidence added','candidate_count':1,'recommended':'F-key single-current-member delayed ordinary HP/MP consumption','source_rows':56,'all_original_target_column8_equal_1':True,'machine_windows_hash_verified':len(d['machine']),'current_config_archive_sha_pinned':True,'current_config_complete':c['complete'],'current_config_console_logged_out':c['console_logged_out'],'representative':next({k:r[k] for k in ['item','client_name','client_delay_ms','configuration','effect']} for r in rows if r['item']==4376),'input_sha256':{p:sha(p) for p in paths},'limits':['Archive machine hex hash verified; original external ELF/EXE not reread','Historical approved configuration is not fresh loaded-server attestation','No current inventory or future success claim; root fresh capability/source required','No other18 active reports read']}
(out/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in a.items() if k!='input_sha256'},ensure_ascii=False,indent=2))
