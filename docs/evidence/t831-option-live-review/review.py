"""Finite offline T828 success review, adapted from T814; no service calls.

Run python3 -B var/t831-review/review.py from any directory. Only its own
review-result.json is written. Source recovery uses local git show only.
"""
import json
import sys
import uuid
from collections import Counter
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway'), str(ROOT / 'tests/browser')]
from verify_enchant_live import require, sha, source_review, terminal, record
from gameplay import inventory_delta, inventory_entry
from entry import map_entry, pet_entry
from shop import shop_catalog, buy_request, gold_update
from equipment_enchant import enchant_result, enchant_request
from test_dye_item_live import assets
from test_fireball_live import differences
from test_pet_heal_live import complete, writes
from test_equipment_enchant_live import one_command, raw_proofs

directory = ROOT / 'docs/evidence/t828-option-upgrade-actual01'
data = (directory / 'report.json').read_bytes()
d = json.loads(data)
raw = (directory / 'packets.ndjson').read_bytes()
rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
require(sha(raw) == d['raw_sha256'], 'Raw hash mismatch')
require(d['source_commit'] == '0b830e80eb4b11c5df2dd5c6b893af78c75159c6', 'Source commit')
source = source_review(d)
require(d['actual_game_server'] is True and d['synthetic_events'] is False and not d['errors']
        and d['ended_offline'] and d['normal_close_verified'] and d['source_hashes_stable']
        and d['status'] == 'observed_option_upgrade_confirmed_requires_root_asset_review', 'Run flags')
steps = {x['step']: x['state'] for x in d['steps']}
require(len(steps) == len(d['steps']), 'Duplicate snapshot label')
initial = deepcopy(d['initial_assets'])
require(assets(steps['fresh_entry']['world']) == initial and initial['player']['gold'] == 771212, 'Initial assets')
protected = record(12, 201, True)
target = record(14, 201, True)
material = dict(record(18, 319), count=4)
remaining = dict(material, count=3)
upgraded = dict(target, option_level=2)
pocket = initial['inventory']['pocket']
require(pocket['12'] == d['protected_existing201'] == protected
        and pocket['14'] == d['upgrade_target'] == target and pocket['13'] == record(13, 311)
        and '18' not in pocket and not any(r['item'] == 319 for r in pocket.values()), 'Fresh protected/target/material sources')

requests = d['requests']; counts = Counter(r['path'] for r in requests)
require(counts == d['action_budget'] == {'/api/login': 2, '/api/characters/select': 2,
    '/api/logout': 2, '/api/move': 4, '/api/shop/open': 2, '/api/shop/close': 2,
    '/api/shop/buy': 1, '/api/inventory/enchant': 1, '/api/resync': 1}, 'Exact request budget')
require(all(r['http_status'] == 200 for r in requests), 'HTTP status')
ids = [r['body']['request_id'] for r in requests if 'request_id' in r['body'] and r['path'] != '/api/shop/close']
require(len(ids) == len(set(ids)) and all(str(uuid.UUID(x)) == x for x in ids), 'Canonical unique IDs')
require(all(r['body']['slot'] == 2 and r['body']['name'] == '1707120702' for r in requests
            if r['path'] == '/api/characters/select'), 'Owner selection')
require(d['historical_bank_reference']['freshly_observed'] is False
        and d['historical_bank_reference']['no_bank_requests'] is True
        and not any('/storage/' in r['path'] for r in requests), 'Historical-only bank scope')
require(len(d['random_attempts']) == 1 and d['random_attempt_limit'] == 4
        and d['observed_random_branches'] == [1] and d['missing_random_branches'] == [2, 3, 4]
        and d['stop_reason'] == 'target_upgraded_to_level2' and d['fully_accepted'] is False, 'Finite success scope')

economic = []
for i, r in enumerate(rows):
    b = bytes.fromhex(r['data'])
    require(r['epoch'] in (441, 442, 444), 'Unexpected receive epoch')
    if b[0] not in (0x85, 0xbe, 0xc4): continue
    require(r['epoch'] == 441, 'Economic event after recovery')
    value = inventory_delta(b) if b[0] == 0x85 else gold_update(b) if b[0] == 0xbe else enchant_result(b)
    economic.append((i, r, b[0], value))
require([(code, v) for _, _, code, v in economic] == [
    (0x85, (18, material)), (0xbe, 771212), (0x85, (18, remaining)),
    (0xc4, dict(result=1, target_slot=14)), (0x85, (14, upgraded))], 'Exact economic receive sequence')

buy = next(r['body'] for r in requests if r['path'] == '/api/shop/buy')
before, after = steps['before_buy_319_batch4'], steps['buy_result_319_batch4']
op = d['receipts']['buy_result_319_batch4']; cat = before['shop_session']['catalog']
quote = dict(kind=2, resource=319, base_price=0, tax_ratio=100, quantity=4, total=0, profile_id='ordinary-319-v1')
require(buy == dict(epoch=441, request_id=op['request_id'], npc_key='5:13', expected_resource=77,
    revision=cat['revision'], slot=8, expected=quote), 'Exact buy intent')
require(cat['npc'] == 13 and cat['resource'] == 77 and cat['mode'] == 0 and cat['tax_ratio'] == 100
        and cat['items'][8] == dict(slot=8, kind=2, resource=319, base_price=0)
        and sum(r['kind'] == 2 and r['resource'] == 319 for r in cat['items']) == 1, 'Current unique319 catalog')
old = steps['initial_quote_319']['shop_session']['catalog']
require(all(cat[k] == old[k] for k in ('npc', 'resource', 'mode', 'tax_ratio', 'items')), 'Reopened full catalog')
require(next(i for i in range(80) if str(i) not in before['world']['inventory']['pocket']) == 18, 'First free purchase slot')
require(op['status'] == 'confirmed' and not op.get('prior_session') and op['kind'] == 'shop_purchase'
        and op['item'] == 319 and op['quantity'] == 4 and op['slot'] == 18
        and op['profile_id'] == 'ordinary-319-v1' and op['epoch'] == 441
        and op['npc_key'] == '5:13' and op['npc_resource'] == 77 and op['catalog_slot'] == 8
        and op['catalog_revision'] == cat['revision'] and op['unit_price'] == op['total_price'] == 0
        and op['gold_before'] == op['expected_gold_after'] == 771212
        and all(op[k] is True for k in ('inventory_observed', 'gold_observed', 'gold_received')), 'Purchase receipt')
one_command(before, after, 157)
require(after['world']['shop_operation'] == op, 'Purchase snapshot receipt differs')
operations = [dict(path='/api/shop/buy', request_id=op['request_id'], intent_codec_hex=buy_request(13, 100, 8, 4).hex())]

body = next(r['body'] for r in requests if r['path'] == '/api/inventory/enchant')
before, after = steps['before_upgrade_1'], steps['upgrade_1_result']
op = d['receipts']['upgrade_1_result']; result = dict(result=1, target_slot=14)
require(body == dict(epoch=441, request_id=op['request_id'], material_slot=18, expected_material=material,
    target_slot=14, expected_target=target), 'Exact upgrade intent')
require(op == dict(kind='enchant_item', request_id=body['request_id'], profile_id='ordinary-option-upgrade-319-v1',
    material_slot=18, material=material, target_slot=14, target=target, status='confirmed',
    expected_after=dict(material=remaining, target=upgraded), observed=dict(material=True, target=True, result=result)),
    'Exact attributed three-proof receipt')
one_command(before, after, 195)
require(after['world']['inventory_operation'] == op, 'Upgrade snapshot receipt differs')
require(before['epoch'] == after['epoch'] == 441, 'Original economic epoch')
require(writes(steps['upgrade_1_confirmed']) == {'zone:send:100': 1, 'zone:send:105': 1,
    'zone:send:114': 4, 'zone:send:155': 2, 'zone:send:157': 1, 'zone:send:195': 1}, 'Unexplained original-session send')
a = d['random_attempts'][0]
require(a['attempt'] == 1 and a['branch'] == 1 and a['outcome'] == 'success'
        and a['request_id'] == op['request_id'] and a['target_before'] == target and a['target_after'] == upgraded
        and a['material_before'] == material and a['material_after'] == remaining
        and a['raw_proof_label'] == 'upgrade_1', 'Attempt summary')
operations.append(dict(path='/api/inventory/enchant', request_id=op['request_id'], intent_codec_hex=enchant_request(14, 18).hex()))

# Replay only these two checked mutations through every full snapshot, including movement.
expected = deepcopy(initial); phases = []
for step in d['steps']:
    label, s = step['step'], step['state']; w = s['world']
    if w is None: continue
    if label == 'buy_result_319_batch4': expected['inventory']['pocket']['18'] = deepcopy(material)
    if label == 'upgrade_1_result':
        expected['inventory']['pocket']['18'] = deepcopy(remaining)
        expected['inventory']['pocket']['14'] = deepcopy(upgraded)
    require(complete(s) and w['synthesis_techniques_complete'] and w['map'] == '057'
        and w['player']['name'] == '1707120702' and w['player']['type'] == 0
        and len(w['pets']) == 6 and all(p['storage'] == 1 for p in w['pets'].values())
        and not w['inventory']['equipment'] and len(s['latest']) == 1 and s['latest'][0]['slot'] == 0,
        'Incomplete/different owner ' + label)
    actual = assets(w)
    require(actual == expected, 'Full stable assets ' + label + ': ' + str(differences(expected, actual)))
    require(w['pets'] == steps['fresh_entry']['world']['pets'], 'Full pet provenance ' + label)
    require(actual['inventory']['pocket']['12'] == protected and actual['inventory']['pocket']['13'] == record(13, 311), 'Protected12/untouched31113 ' + label)
    if label in d['asset_differences']:
        require(d['asset_differences'][label] == differences(initial, actual), 'Reported diff ' + label)
    phases.append(dict(phase=label, epoch=s['epoch'], gold=actual['player']['gold'], pocket_count=len(actual['inventory']['pocket'])))
for line in d['carried_gold_ledger']:
    phase = next(p for p in phases if p['phase'] == line['phase'])
    require(line['initial'] == line['carried'] == line['expected'] == phase['gold'] == 771212
        and line['purchase_cost'] == 0 and line['epoch'] == phase['epoch'], 'Carried gold ledger')

proof_indices = []; catalogs = []
for label, groups in d['raw_proofs'].items():
    for kind, proof in groups.items():
        require(len(proof) == 1, 'Nonunique proof ' + label + '/' + kind)
        r = proof[0]; require(rows.count(r) == 1 and r['epoch'] == 441, 'Proof missing or wrong epoch')
        proof_indices.append(rows.index(r))
        if kind == 'catalog9C':
            c = steps[label]['shop_session']['catalog']
            require(shop_catalog(bytes.fromhex(r['data'])) == {k: c[k] for k in ('npc', 'mode', 'tax_ratio', 'items')}, 'Raw current catalog')
            catalogs.append(dict(phase=label, raw_index=rows.index(r), revision=c['revision'], npc_resource=c['resource']))
require(len(proof_indices) == len(set(proof_indices)) and set(proof_indices) == {
    i for i, r in enumerate(rows) if r['data'][:2] in ('9c', '85', 'be', 'c4')}, 'Unexplained/reused catalog/economic proof')
require(raw_proofs([r for _, r, _, _ in economic[:2]], gold=771212, slots={18: material}) == d['raw_proofs']['buy_319_batch4'], 'Buy proof attribution')
require(raw_proofs([r for _, r, _, _ in economic[2:]], slots={18: remaining, 14: upgraded}, target=14, branch=1) == d['raw_proofs']['upgrade_1'], 'Upgrade proof attribution')

entries = []
for name, epoch in (('fresh_entry', 441), ('recovered', 442), ('relogged', 444)):
    s = steps[name]; require(s['epoch'] == epoch, 'Entry epoch')
    rr = [r for r in rows if r['epoch'] == epoch]
    for code in ('66', '68'):
        selected = [r for r in rr if r['data'].startswith(code)]; require(len(selected) == 1, 'Raw entry count')
        r = selected[0]; b = bytes.fromhex(r['data'])
        if code == '68': require(inventory_entry(b) == s['world']['inventory'], 'Raw inventory68')
        else:
            parsed = map_entry(b, r['received_ms'])
            require(parsed['map'] == s['world']['map'] and all(s['world']['player'][k] == v for k, v in parsed['player'].items()), 'Raw owner66')
    pets = [pet_entry(bytes.fromhex(r['data'])) for r in rr if r['data'].startswith('67')]
    require(len(pets) == 6 and len({(p['storage'], p['slot']) for p in pets}) == 6
        and all(any(all(p[k] == v for k, v in rawpet.items()) for p in s['world']['pets'].values()) for rawpet in pets), 'Raw pets67')
    require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Entry replayed an action')
    entries.append(dict(phase=name, epoch=epoch, owner66=1, inventory68=1, pets67=6))

cancel_pairs = [('purchase_catalog_319_batch4', 'buy_319_batch4_cancel'), ('upgrade_trial_1_full_before', 'upgrade_1_cancel')]
for before, after in cancel_pairs:
    require(writes(steps[before]) == writes(steps[after]) and assets(steps[before]['world']) == assets(steps[after]['world']), 'Cancel commands/assets')
preview = d['random_previews']['upgrade_1']
require(all(t in preview for t in ('等级 1 升级至 1 / 等级 2', '4 件 → 3 件', '保留装备', '清除附加属性', '永久销毁', '无论结果均消耗材料')) and '%' not in preview, 'Normal upgrade risk preview')
require('成功升级至 1 / 等级 2' in a['feedback'], 'Actual upgrade feedback')
views = {x['step']: x['text'] for x in d['views']}
require('数量4 · 单价0 GP · 总价0 GP' in views['buy_confirmed_319_batch4']['shop-purchase-status']
        and '消耗 1 件材料并升级装备附加属性' in views['upgrade_1_confirmed']['inventory-status'], 'Normal shared feedback')
endings = [terminal(s) for s in d['completed_logouts']] + [terminal(d['terminal_state'])]
require(endings == [dict(closed_epoch=442, offline_epoch=443), dict(closed_epoch=444, offline_epoch=445)], 'Normal terminal closes')
require(d['remaining319'] == expected['inventory']['pocket']['18'] == remaining, 'Final319 remainder')
require((directory / 'report.json').read_bytes() == data and (directory / 'packets.ndjson').read_bytes() == raw, 'Input archive changed during review')

result = dict(status='finite_archive_review_consistent', report_sha256=sha(data), raw_sha256=sha(raw), source=source,
    script_sha256=sha(Path(__file__).read_bytes()), raw_packet_count=len(rows), http_count=len(requests), http_paths=dict(counts),
    branches=[1], missing_branches=[2, 3, 4], operations=operations, economic_packet_count=len(economic),
    economic_sequence=[dict(raw_index=i, epoch=r['epoch'], data=r['data']) for i, r, _, _ in economic],
    raw_catalogs=catalogs, entries=entries, phases=phases, cancel_pairs=cancel_pairs, normal_closes=endings,
    initial_assets=initial, final_assets=expected, unexplained_differences=[],
    limits=['One observed successful319 upgrade only; no inferred failure2/3/4 or probabilities.',
        'RX bytes plus HTTP log/send counters; intent codec bytes are reconstructed, not outbound capture.',
        'Cancel zero POST uses hash-bound driver assertion and exact lifetime request log; independent snapshots prove unchanged writes/assets.',
        'Full stable assets include player MP/stats and full six pet records; movement and owner entity/budget are excluded by existing asset helper.',
        'No SQL query or fresh bank evidence, pending-cut/refusal, Windows or screenshot visual acceptance; root owns final review.'])
(Path(__file__).parent / 'review-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ('status', 'raw_packet_count', 'http_count', 'economic_packet_count', 'branches', 'normal_closes', 'unexplained_differences')}, ensure_ascii=False))
