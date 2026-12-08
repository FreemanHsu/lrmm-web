"""T832 bounded offline source/profile review; explicit source allowlist only."""
from pathlib import Path
import sys, json, hashlib, re
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import SERVER, SERVER_ASM, HASHES, virtual_read
from shop_purchase_profile import ordinary_purchase_profiles
from consumable_profiles import consumable_profiles
sha = lambda b: hashlib.sha256(b).hexdigest()
server = SERVER.read_bytes(); asm_raw = SERVER_ASM.read_bytes()
assert sha(server) == HASHES['server'] and sha(asm_raw) == HASHES['server_asm']
asm = asm_raw.decode()
ranges = [
 ('source_guards', 0x80a6940, 0x80a69c5),
 ('item_bounds_max_and_duration', 0x80a69c5, 0x80a6a2d),
 ('empty_target_full_record_copy', 0x80a6a3e, 0x80a6aba),
 ('dual_refresh', 0x80a6b15, 0x80a6b4d),
 ('same_item_or_swap', 0x80a6b7d, 0x80a6baf),
 ('max_capacity_merge_counts', 0x80a6d57, 0x80a6dc7),
 ('stack_make_new_zero_serial', 0x8064df7, 0x8064e25),
 ('save_serial_count', 0x80565a5, 0x80565bc),
]
windows=[]
for label,lo,hi in ranges:
 raw=virtual_read(server,lo,hi-lo)
 lines=[line for line in asm.splitlines() if (m:=re.match(r'^\s*([0-9a-f]+):',line)) and lo<=int(m[1],16)<hi]
 windows.append(dict(label=label,start=hex(lo),end_exclusive=hex(hi),raw_hex=raw.hex(),sha256=sha(raw),assembly=lines))
profiles=ordinary_purchase_profiles()
ids=[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391]
zero=('option','option_level','duration','synergy','synergy_level')
assert set(ids)=={int(k) for k,p in profiles.items() if p['max_count']>1}
assert {p['item'] for p in consumable_profiles()}==set(ids)-{311,319,875}
full22=json.loads((ROOT/'docs/evidence/t690-current-config-01.json').read_text())
assert full22['read_only'] is True and full22['matches'] is True and full22['console_logged_out'] is True
approved=[]
for item in ids:
 p=profiles[str(item)]
 assert p['item']==p['configuration']['idx']==item
 assert p['raw_max_count']==p['max_count']==p['configuration']['maxCnt']==999
 assert p['expected_new_fields']==dict.fromkeys(zero,0)
 assert all(p[f]==p['configuration'][f]==0 for f in ('duration','duration_type','make_synergy_type','make_synergy_level'))
 assert p['generation']=='ordinary-zero-v1'
 if item not in (311,319,875): assert p['configuration']==full22['comparisons']['configuration_by_item'][str(item)]
 current=p.get('current_configuration_evidence')
 if current: assert sha((ROOT/current).read_bytes())==p['current_configuration_sha256']
 approved.append(p)
files=['docs/research/inventory-split-merge.md','docs/tasks/T102-inventory-split-merge.md',
 'docs/tasks/T113-transfer-live.md','docs/tasks/T128-live-history-view.md',
 'gateway/inventory_transfer.py','gateway/inventory_transfer_session.py','gateway/inventory_history.py',
 'gateway/shop_purchase_profile.py','gateway/enchant_purchase_profiles.py','gateway/ordinary_purchase_family.py',
 'gateway/consumable_profiles.py','web/inventory-transfer-ui.js','web/inventory-drag-ui.js',
 'docs/evidence/t690-current-config-01.json','docs/evidence/t690-ordinary-purchase-family.json',
 'docs/evidence/t683-current-config-01.json','docs/evidence/t792-config-root-verification.json',
 'docs/evidence/t792-enchant-config-01.json','docs/evidence/t806-random-enchant-config-02.json',
 'docs/evidence/t825-option-config-01.json']
# Record only explicit known source files; unavailable optional UI filename is reported, not guessed/read elsewhere.
result=dict(task='T832',scope='static_only_not_live',baseline='0b830e8',
 source_sha256={'server':sha(server),'server_asm':sha(asm_raw)},windows=windows,
 approved_ids=ids,approved_profiles=approved,excluded_purchase_ids=[int(k)for k,p in profiles.items()if p['max_count']<=1],
 configuration_match=True,files_sha256={n:sha((ROOT/n).read_bytes())for n in files if (ROOT/n).is_file()},
 unavailable_named_sources=[n for n in files if not (ROOT/n).is_file()],
 limits=['No query, network, game, credential, browser or production edit.',
 'Prior configuration evidence reused; no new deployment/configuration/live acceptance.',
 'Only selected13 ordinary zero-field stack identities; not generic sale/use grants.'])
print(json.dumps(result,ensure_ascii=False,indent=2))
