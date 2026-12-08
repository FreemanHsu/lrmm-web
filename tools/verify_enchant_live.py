"""Read-only T802 review of two archived T800 runs; never connects to services.

Only --output writes a derived report. Raw archives contain received packets,
not outbound bytes or 9C; those are checked via HTTP intents/state counters and
fresh decoded catalogs. This is finite evidence review, not full acceptance.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'gateway'), str(ROOT / 'tests/browser')]
from gameplay import inventory_delta, inventory_entry
from entry import map_entry, pet_entry
from shop import buy_request, gold_update
from storage import storage_event, storage_gold_request
from equipment_enchant import enchant_request
from test_dye_item_live import assets
from test_fireball_live import differences
from test_pet_heal_live import complete, writes


def require(value, message):
    if not value:
        raise AssertionError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_review(report):
    restored = []
    for name, expected in report['source_sha256'].items():
        path = ROOT / name
        if path.is_file() and sha(path.read_bytes()) == expected:
            continue
        data = subprocess.check_output(['git', 'show', report['source_commit'] + ':' + name], cwd=ROOT)
        require(sha(data) == expected, 'Unrecoverable source fingerprint: ' + name)
        restored.append(name)
    return {'count': len(report['source_sha256']), 'commit': report['source_commit'],
            'resolved_from_commit': restored}


def terminal(state):
    require(state['phase'] == 'offline' and not state['ready'] and not state['connected']
            and state['world'] is None and state['latest'] == [], 'Terminal is not offline')
    t = state['transport']; c = t['last_close']
    require(t['zone_connections'] == 0 and c['complete'] and set(c['roles']) == {'login', 'manager', 'zone'}
            and state['epoch'] == c['epoch'] + 1, 'Normal close evidence differs')
    return {'closed_epoch': c['epoch'], 'offline_epoch': state['epoch']}


def record(slot, item, enhanced=False):
    return dict(slot=slot, item=item, count=1, option=int(enhanced), option_level=int(enhanced),
                duration=0, synergy=0, synergy_level=0)


def review(directory, second):
    report_bytes = (directory / 'report.json').read_bytes()
    d = json.loads(report_bytes)
    raw = (directory / 'packets.ndjson').read_bytes()
    require(sha(raw) == d['raw_sha256'], 'Raw archive hash differs')
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    source = source_review(d)
    require(d['actual_game_server'] is True and d['synthetic_events'] is False and not d['errors']
            and d['ended_offline'] and d['normal_close_verified'], 'Run flags differ')
    require(d['status'] == ('observed_confirmed_requires_root_asset_review' if second else 'failed'), 'Status differs')
    if not second:
        require(d['failure']['type'] == 'TimeoutError', 'Unexpected first-run failure')
    steps = {x['step']: x['state'] for x in d['steps']}
    require(len(steps) == len(d['steps']), 'Duplicate snapshot label')
    epoch = steps['fresh_entry']['epoch']
    require(epoch == (418 if second else 416), 'Entry epoch differs')
    expected = deepcopy(d['initial_assets']); initial = deepcopy(expected)
    require(assets(steps['fresh_entry']['world']) == initial, 'Initial assets mismatch')
    require(initial['player']['gold'] == (5786212 if second else 2786212), 'Fresh GP differs')
    bank = deepcopy(steps['initial_bank']['storage_session']['state']['catalog'])
    require(bank == dict(unowned=0, pet_capacity=60, pets={}, item_capacity=60, items={},
                         stored_gold=4196989900 if second else 4199989900), 'Full bank differs')
    require(initial['player']['gold'] + bank['stored_gold'] == d['initial_total_wealth'] == 4202776112,
            'Initial wealth differs')
    requests = d['requests']; counts = Counter(r['path'] for r in requests)
    expected_counts = ({'/api/login':2,'/api/characters/select':2,'/api/shop/open':4,
        '/api/shop/close':4,'/api/storage/open':2,'/api/storage/close':2,'/api/shop/buy':2,
        '/api/inventory/enchant':1,'/api/resync':1,'/api/logout':2} if second else
        {'/api/login':1,'/api/characters/select':1,'/api/shop/open':3,'/api/shop/close':2,
         '/api/move':2,'/api/storage/open':1,'/api/storage/gold':1,'/api/storage/close':1,'/api/logout':1})
    require(counts == expected_counts and all(r['http_status'] == 200 for r in requests), 'HTTP counts/status differ')
    ids = [r['body']['request_id'] for r in requests if 'request_id' in r['body'] and r['path'] != '/api/shop/close']
    require(len(ids) == len(set(ids)) and all(str(uuid.UUID(x)) == x for x in ids), 'Intent IDs invalid/reused')
    for r in requests:
        if r['path'] == '/api/characters/select':
            require(r['body']['slot'] == 2 and r['body']['name'] == '1707120702', 'Owner selection differs')
    economic = [r for r in requests if r['path'] in ('/api/shop/buy','/api/storage/gold','/api/inventory/enchant')]
    decoded = []; slots = {}; spent = 0; mutations = {}
    for r in economic:
        body = r['body']; require(body['epoch'] == epoch, 'Economic epoch differs')
        if r['path'] == '/api/storage/gold':
            op = d['receipts']['withdraw_result']; before = steps['before_withdraw']; after = steps['withdraw_result']
            require(body == dict(epoch=epoch, request_id=op['request_id'], session_id=op['session_id'],
                generation=1, revision=1, direction='withdraw', amount=3000000,
                expected_gold=2786212, expected_stored_gold=4199989900), 'Withdrawal HTTP differs')
            require(op['gold_observed'] and op['stored_gold_observed'] and op['transfer_possible']
                and op['expected_gold_after'] == 5786212 and op['expected_stored_gold_after'] == 4196989900,
                'Withdrawal receipt differs')
            flow = deepcopy(before['storage_session']); flow['state']['revision'] += 1
            flow['state']['catalog']['stored_gold'] -= 3000000
            require(after['storage_session'] == flow, 'Withdrawal changed other bank state')
            mutations['withdraw_result'] = ('withdraw', None)
            wire = storage_gold_request(15, 2, 3000000); opcode = 247
        elif r['path'] == '/api/shop/buy':
            item = body['expected']['resource']; require(item in (201,875) and item not in slots, 'Repeated/wrong item')
            op = d['receipts']['buy_result_' + str(item)]; before = steps['before_buy_' + str(item)]; after = steps['buy_result_' + str(item)]
            cat = before['shop_session']['catalog']; quote = body['expected']; price = 2500 if item == 201 else 5000000
            require(quote == dict(kind=2, resource=item, base_price=price, tax_ratio=100, quantity=1,
                                 total=price, profile_id=f'ordinary-{item}-v1'), 'Quote differs')
            row = cat['items'][body['slot']]
            require(row == dict(slot=body['slot'],kind=2,resource=item,base_price=price)
                and cat['tax_ratio'] == 100 and cat['revision'] == body['revision']
                and cat['resource'] == body['expected_resource'] == (33 if item == 201 else 57)
                and body['npc_key'] == '5:' + str(cat['npc']), 'Current catalog binding differs')
            old = steps['initial_quote_' + str(item)]['shop_session']['catalog']
            require(all(cat[k] == old[k] for k in ('npc','mode','tax_ratio','items','resource')), 'Reopened catalog differs')
            require(before['packet_counts']['zone:receive:156'] >= 3, 'No current 9C counter')
            slot = next(i for i in range(80) if str(i) not in before['world']['inventory']['pocket'])
            require(op['slot'] == slot and op['item'] == item and op['quantity'] == 1
                and op['total_price'] == op['unit_price'] == price
                and op['gold_before'] == before['world']['player']['gold']
                and op['expected_gold_after'] == op['gold_before'] - price
                and all(op[k] for k in ('inventory_observed','gold_observed','gold_received')), 'Purchase receipt differs')
            slots[item] = slot; mutations['buy_result_' + str(item)] = ('buy', (item,slot,price))
            wire = buy_request(cat['npc'],100,body['slot'],1); opcode = 157
        else:
            op = d['receipts']['enchant_result']; before = steps['before_enchant']; after = steps['enchant_result']
            require(body['material_slot'] == slots[875] and body['target_slot'] == slots[201]
                and body['expected_material'] == op['material'] == record(slots[875],875)
                and body['expected_target'] == op['target'] == record(slots[201],201)
                and op['expected_after'] == dict(material=None,target=record(slots[201],201,True))
                and op['observed'] == dict(material=True,target=True,result=dict(result=1,target_slot=slots[201])),
                'Enchant three-proof intent differs')
            mutations['enchant_result'] = ('enchant',None)
            wire = enchant_request(slots[201],slots[875]); opcode = 195
        require(op['request_id'] == body['request_id'] and op['status'] == 'confirmed' and not op.get('prior_session'), 'Receipt attribution differs')
        counters = writes(before); key = 'zone:send:' + str(opcode); counters[key] = counters.get(key,0) + 1
        require(after['epoch'] == before['epoch'] == epoch and writes(after) == counters, 'Not exactly one economic command')
        decoded.append(dict(path=r['path'],epoch=epoch,encoded_intent_hex=wire.hex(),receipt_request_id=op['request_id']))
    # Replay only the explicit, independently checked economic changes through every full snapshot.
    phases = []
    pet_reference = steps['fresh_entry']['world']['pets']
    for step in d['steps']:
        name,s = step['step'],step['state']; w = s['world']
        if w is None: continue
        if name in mutations:
            kind, value = mutations[name]
            if kind == 'withdraw': expected['player']['gold'] += 3000000; bank['stored_gold'] -= 3000000
            if kind == 'buy':
                item,slot,price = value; expected['inventory']['pocket'][str(slot)] = record(slot,item)
                expected['player']['gold'] -= price; spent += price
            if kind == 'enchant':
                del expected['inventory']['pocket'][str(slots[875])]
                expected['inventory']['pocket'][str(slots[201])] = record(slots[201],201,True)
        require(complete(s) and w['synthesis_techniques_complete'] and w['map'] == '057'
            and w['player']['name'] == '1707120702' and w['player']['type'] == 0
            and len(w['pets']) == 6 and all(p['storage'] == 1 for p in w['pets'].values())
            and not w['inventory']['equipment'] and len(s['latest']) == 1 and s['latest'][0]['slot'] == 0,
            'Incomplete or different owner/assets: ' + name)
        actual = assets(w)
        # This sample has no MP change: require exact equality, rather than hide recovery differences.
        require(actual == expected, 'Unexplained stable assets: ' + name + ' ' + str(differences(expected,actual)))
        require(w['pets'] == pet_reference, 'Full pet record/provenance differs: ' + name)
        state = s['storage_session'].get('state')
        if state is not None and state.get('complete'):
            require(state['catalog'] == bank, 'Full bank catalog differs: ' + name)
        if name in d['asset_differences']:
            require(d['asset_differences'][name] == differences(initial,actual), 'Reported diff differs: ' + name)
        phases.append(dict(phase=name,epoch=s['epoch'],gold=actual['player']['gold'],stored=bank['stored_gold'],
                           pocket_count=len(actual['inventory']['pocket']),purchase_cost=spent))
    for line in d['wealth_ledger']:
        phase = next(x for x in phases if x['phase'] == line['phase'])
        require(line['carried'] == phase['gold'] and line['stored'] == phase['stored']
                and line['purchase_cost'] == phase['purchase_cost']
                and line['total'] == line['carried'] + line['stored'] == 4202776112 - line['purchase_cost'], 'Wealth ledger differs')
    raw_entries = []
    for name in (('fresh_entry','recovered','relogged') if second else ('fresh_entry',)):
        s = steps[name]; entry_rows = [r for r in rows if r['epoch'] == s['epoch']]
        for opcode in ('66','68'):
            selected = [r for r in entry_rows if r['data'].startswith(opcode)]
            require(len(selected) == 1, 'Missing/duplicate raw entry '+name+'/'+opcode)
            r = selected[0]; payload = bytes.fromhex(r['data'])
            if opcode == '68':
                require(inventory_entry(payload) == s['world']['inventory'], 'Raw68 inventory differs '+name)
            else:
                parsed = map_entry(payload,r['received_ms'])
                require(parsed['map'] == s['world']['map'] and all(s['world']['player'][k] == v
                    for k,v in parsed['player'].items()), 'Raw66 owner differs '+name)
        pets = [pet_entry(bytes.fromhex(r['data'])) for r in entry_rows if r['data'].startswith('67')]
        require(len(pets) == 6 and all(any(all(p[k] == v for k,v in raw_pet.items())
            for p in s['world']['pets'].values()) for raw_pet in pets), 'Raw67 pets differ '+name)
        raw_entries.append(dict(phase=name,epoch=s['epoch'],owner66=1,inventory68=1,pets67=6))
    bank_rows = [r for r in rows if r['data'].startswith('f809')]
    bank_phases = ['initial_bank','relogged_bank_wealth'] if second else ['initial_bank']
    require(len(bank_rows) == len(bank_phases), 'Raw bank list count differs')
    for r,name in zip(bank_rows,bank_phases):
        parsed = storage_event(bytes.fromhex(r['data']))
        require(parsed.pop('action') == 9 and parsed.pop('kind') == 'list'
            and r['epoch'] == steps[name]['epoch']
            and parsed == steps[name]['storage_session']['state']['catalog'], 'Raw full F8 bank differs')
    cancel_pairs = ([('purchase_catalog_201','buy_201_cancel'),('purchase_catalog_875','buy_875_cancel'),
                     ('buy_confirmed_875','enchant_cancel')] if second else [('initial_bank','withdraw_cancel')])
    for before,after in cancel_pairs:
        require(writes(steps[before]) == writes(steps[after]) and assets(steps[before]['world']) == assets(steps[after]['world']), 'Cancel changed commands/assets')
    # Proof rows must belong verbatim to the hash-bound received archive, with exact decode.
    proofs = []
    for label,groups in d['raw_proofs'].items():
        for kind,proof in groups.items():
            require(len(proof) == 1, 'Nonunique proof: '+label+'/'+kind)
            r = proof[0]; require(rows.count(r) == 1 and r['epoch'] == epoch, 'Proof missing/wrong epoch')
            b = bytes.fromhex(r['data'])
            if kind == 'goldBE':
                expected_gold = 5786212 if label == 'withdraw' else (5783712 if label == 'buy_201' else 783712)
                require(gold_update(b) == expected_gold, 'BE decode differs')
            elif kind == 'storedF8': require(storage_event(b) == dict(action=11,kind='gold_update',mode=1,stored_gold=4196989900), 'F8 decode differs')
            elif kind == 'enchantC4': require(b == bytes((0xc4,1,0,slots[201])), 'C4 differs')
            else:
                slot = int(kind.split('_')[1]); expected_record = None if label == 'enchant' and slot == slots[875] else record(slot,201 if slot == slots.get(201) else 875,label=='enchant')
                require(inventory_delta(b) == (slot,expected_record), '85 decode differs')
            proofs.append(dict(phase=label,kind=kind,epoch=epoch,data=r['data']))
    economic_raw = [r for r in rows if r['data'][:2] in ('85','be','c4') or r['data'].startswith('f80b')]
    require(len(economic_raw) == (7 if second else 2), 'Extra/missing received economic event')
    require({(r['epoch'],r['data']) for r in economic_raw} == {(r['epoch'],r['data']) for r in proofs}, 'Economic event not explained by proof')
    endings = [terminal(s) for s in d.get('completed_logouts',[])] + [terminal(d['terminal_state'])]
    if second:
        require(slots == {201:12,875:13} and d['source_hashes_stable'], 'Slots/source stability differs')
        for name in ('fresh_entry','recovered','relogged'):
            require(writes(steps[name]) == {'zone:send:100':1,'zone:send:105':1}, 'Recovery/relogin action replay')
        require([steps[x]['epoch'] for x in ('fresh_entry','recovered','relogged')] == [418,419,421], 'Recovery epochs differ')
        require(d['final_wealth'] == dict(carried=783712,stored=4196989900,total=4197773612,purchase_cost=5002500), 'Final wealth differs')
    return dict(report_sha256=sha(report_bytes),raw_sha256=sha(raw),source=source,http_count=len(requests),
                http_paths=dict(counts),economic_intents=decoded,received_proofs=proofs,phases=phases,
                raw_entries=raw_entries,raw_full_bank_catalogs=len(bank_rows),
                cancel_no_command_or_asset_change=[b for _,b in cancel_pairs],normal_closes=endings,
                initial_assets=initial,final_assets=expected)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--first',type=Path,default=ROOT/'var/t800-enchant-actual01')
    p.add_argument('--second',type=Path,default=ROOT/'var/t800-enchant-actual02')
    p.add_argument('--output',type=Path)
    args = p.parse_args()
    first,second = review(args.first,False),review(args.second,True)
    require(first['final_assets'] == second['initial_assets'], 'Cross-run assets do not join')
    for r in (first,second): r.pop('initial_assets'); r.pop('final_assets')
    result = dict(status='finite_offline_evidence_consistent_root_review_pending',unexplained_differences=[],
        first=first,second=second,final_wealth=dict(carried=783712,stored=4196989900,total=4197773612),
        limits=['Not a full acceptance or new live test; actual01 remains failed after confirmed withdrawal.',
            '9C catalogs checked as fresh decoded state plus receive counters; 9C absent from received raw archive.',
            'Outbound hex reconstructs HTTP intent with codecs; outbound packets are not archived.',
            'Cancel zero POST relies on exact total HTTP ledger and hash-bound driver guard, plus unchanged command counters/assets.',
            'Item serial is absent from 85 wire/decoded inventory; original serial rule is static T798 evidence; SQL remains root-owned.',
            'Screenshots, selected SQL, refusals, random outcomes and partial cut points remain outside this review.'])
    encoded=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output: args.output.write_text(encoded)
    print(json.dumps(dict(status=result['status'],unexplained_differences=[],http_counts=[first['http_count'],second['http_count']],
                         final_wealth=result['final_wealth']),ensure_ascii=False))


if __name__ == '__main__':
    main()
