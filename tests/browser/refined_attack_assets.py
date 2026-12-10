"""T1167/T1197/T1276/T1298/T1315/T1334 assets for fixed876/877/878/879/880/881 flows.

Receipt validation is structural/postcondition validation, not raw RX or SSE
attribution. Root must verify those originals before supplying completed records.
No IO, transport, synthetic acknowledgement, retry, or source-state mutation.
"""
from copy import deepcopy
from math import isfinite

from tree_handoff_flow import asset_observation as protected_assets
from tree_handoff_flow import assets, require
from test_self_effect_family_live import EXISTING_TIMERS
from equipment_enchant import EquipmentEnchant
from enchant_profiles import ordinary_record
from pet_revive_scroll import _inventory
from return_scroll import ReturnScrollUse, valid_request_id
from shop_catalog_session import _catalog
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile

EXTRA = ('tests/browser/refined_attack_assets.py',
         'tests/browser/tree_handoff_flow.py', 'tests/browser/test_map113_live.py',
         'tests/browser/live_owned_session.py', 'tests/browser/test_quest2_017_live.py',
         'tests/browser/test_self_effect_family_live.py',
         'gateway/equipment_enchant.py', 'gateway/enchant_profiles.py',
         'gateway/return_scroll.py', 'gateway/return_scroll_profiles.py',
         'gateway/shop_purchase.py', 'gateway/shop_purchase_profile.py',
         'gateway/enchant_purchase_profiles.py',
         'gateway/shop_catalog_session.py', 'gateway/pet_revive_scroll.py',
         'gateway/storage_pet.py', 'tests/unit/test_refined_attack_assets.py',
         'docs/tasks/T1167-refined-attack-assets.md',
         'docs/tasks/T1174-refined-attack-prewrite-snapshot.md',
         'docs/tasks/T1165-refined-attack-live-contract.md',
         'docs/tasks/T1158-refined-attack-shared-contract.md',
         'docs/evidence/t1162-target-acquisition-review/REVIEW.md',
         'docs/evidence/t1149-unequip-actual01/actual/report.json.gz',
         'tests/unit/test_refined_evasion_assets.py',
         'docs/tasks/T1197-refined-evasion-assets.md',
         'docs/tasks/T1196-refined-evasion-live-contract.md',
         'docs/tasks/T1186-refined-evasion-shared-contract.md',
         'docs/tasks/T1192-refined-evasion-backend.md',
         'docs/evidence/t1194-evasion-flow-review/REVIEW.md',
         'docs/evidence/t1182-evasion-source/source-evidence.json',
         'docs/evidence/t1182-evasion-source/generation-and-catalog.json',
         'docs/evidence/t1191-current877-01/t1191-current877-01.json',
         'tests/unit/test_refined_strength_assets.py',
         'docs/tasks/T1276-refined-strength-assets.md',
         'docs/tasks/T1275-refined-strength-live-contract.md',
         'docs/tasks/T1266-refined-strength-shared-contract.md',
         'docs/evidence/t1269-current-configuration01/t1269-current-configuration01.json',
         'tests/unit/test_refined_agility_assets.py',
         'docs/tasks/T1298-refined-agility-assets.md',
         'docs/tasks/T1298-refined-agility-assets-contract.md',
         'docs/tasks/T1293-refined-agility-shared-contract.md',
         'docs/tasks/T1297-refined-agility-backend-contract.md',
         'docs/evidence/t1284-next-mechanism/evidence.json',
         'docs/evidence/t1296-current-configuration01/t1296-current-configuration01.json',
         'tests/unit/test_refined_accuracy_assets.py',
         'docs/tasks/T1315-refined-accuracy-assets.md',
         'docs/tasks/T1315-refined-accuracy-assets-contract.md',
         'docs/tasks/T1308-refined-accuracy-shared-contract.md',
         'docs/tasks/T1314-refined-accuracy-backend-contract.md',
         'docs/evidence/t1307-next-mechanism/evidence.json',
         'docs/evidence/t1313-current-configuration01/t1313-current-configuration01.json',
         'tests/unit/test_refined_wisdom_assets.py',
         'docs/tasks/T1334-refined-wisdom-assets.md',
         'docs/tasks/T1334-refined-wisdom-assets-contract.md',
         'docs/tasks/T1327-refined-wisdom-shared-contract.md',
         'docs/tasks/T1333-refined-wisdom-backend-contract.md',
         'docs/evidence/t1323-next-mechanism/evidence.json',
         'docs/evidence/t1331-current-configuration01/t1331-current-configuration01.json')

ATTACK_PROFILE = 'refined-attack-stone-876-v1'
EVASION_PROFILE = 'refined-evasion-stone-877-v1'
STRENGTH_PROFILE = 'refined-strength-stone-878-v1'
AGILITY_PROFILE = 'refined-agility-stone-879-v1'
ACCURACY_PROFILE = 'refined-accuracy-stone-880-v1'
WISDOM_PROFILE = 'refined-wisdom-stone-881-v1'


def equal(a, b):
    """JSON value equality without bool/int or float/int aliases."""
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if type(a) is list:
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def _integer(value, low=0, high=2**53-1):
    require(type(value) is int and low <= value <= high, 'Exact bounded integer required')
    return value


def _stamp(s):
    value = s['bridge_ms']
    require(type(value) in (int, float) and isfinite(value), 'Finite snapshot clock required')
    return value


def _pocket(s):
    return s['world']['inventory']['pocket']


def _gold(s):
    return _integer(s['world']['player']['gold'], high=0xffffffff)


def _unique(s, item):
    rows = [r for r in _pocket(s).values() if r['item'] == item]
    require(len(rows) == 1, 'Unique selected item required')
    return rows[0]


def _ordinary_targets(s):
    return [r for r in _pocket(s).values() if r['item'] == 201 and ordinary_record(r, r['slot'])]

def _snapshot(s):
    _stamp(s); _integer(s['epoch']); _integer(s['entry_generation']); _gold(s)
    require(s['ready'] is True and s['connected'] is True and s['phase'] == 'online',
            'Complete online snapshot required')
    w = s['world']; p = w['player']
    characters = [c for c in s['characters'] if c['name'] == 'arlen1707']
    require(len(characters) == 1 and equal(characters[0]['slot'], 0), 'Exact slot0 roster identity required')
    require(equal([p['name'], p['type'], p['level']], ['arlen1707', 0, 200])
            and w['pets_snapshot_complete'] is True and w['skills_snapshot_complete'] is True
            and w['quests_snapshot_complete'] is True and '0x68' in w['initial_sections']
            and set(w['pets']) == {f'1:{i}' for i in range(8)}
            and all(pet['storage'] == 1 for pet in w['pets'].values())
            and w['combat']['target'] is None, 'Complete peaceful slot0 eight-pocket owner required')
    _inventory(w['inventory'])


def _transaction(record, *, material_item=876):
    """Return exact inventory replacements and GP debit, after full receipt checks."""
    require(type(record) is dict and set(record) == {'kind', 'before', 'after', 'receipt'},
            'Complete transaction record required')
    acquisition_pair = material_item in (877, 878, 879, 880, 881)
    kind, before, after, receipt = [record[k] for k in ('kind', 'before', 'after', 'receipt')]
    require(type(receipt) is dict and valid_request_id(receipt.get('request_id')),
            'Complete actual operation receipt required')
    require(_stamp(before) < _stamp(after), 'Strict transaction observation order required')
    require(receipt.get('status') == 'confirmed' and 'prior_session' not in receipt,
            'Only completed current receipts may normalize assets')
    old, new = _pocket(before), _pocket(after)
    changes, debit = {}, 0
    if kind == 'return_scroll':
        slot = _integer(receipt.get('source_slot'), high=79); item = old.get(str(slot))
        require(before['world']['map'] == '111' and after['world']['map'] in ('003', '057')
                and after['epoch'] > before['epoch']
                and after['entry_generation'] > before['entry_generation'], 'Bounded actual return entry required')
        model = ReturnScrollUse(receipt['request_id'], before['epoch'], slot, item,
            before['world']['player']['name'], before['world']['map'], before['world']['player']['cell'])
        expected = model.public()
        source85 = receipt.get('observed', {}).get('source85')
        require(type(source85) is bool, 'Actual return source evidence flag required')
        expected.update(status='confirmed', observed=dict(source85=source85, transition=True, entry_inventory=True),
            to=dict(epoch=after['epoch'], map=after['world']['map'], cell=after['world']['player']['cell']),
            consumption_evidence='source85_and_entry_inventory' if source85 else 'normal_entry_inventory')
        require(equal(receipt, expected) and equal(after['return_scroll_operation'], receipt),
                'Return full receipt/actual projection mismatch')
        changes[slot] = (item, expected['expected_after']['source'])
    elif kind == 'purchase':
        item_id = receipt.get('item') if acquisition_pair else 201
        require(type(item_id) is int and item_id in ((201, material_item) if acquisition_pair else (201,)),
                'Only fixed acquisition items allowed')
        require(before['world']['map'] == after['world']['map'] == '057', 'Purchase057 required')
        if acquisition_pair:
            require(not any(r['item'] == material_item for r in old.values())
                    and len(_ordinary_targets(before)) == (0 if item_id == 201 else 1),
                    f'Purchase requires the exact201 then{material_item} preimage')
        else:
            require(not any(r['item'] == 201 for r in old.values()), 'Purchase requires no existing201 in057')
        resource, maximum = (57, 5000000) if item_id == material_item else (33, 2500)
        catalog = before['shop_session']['catalog']
        require(type(catalog) is dict, 'Actual before-purchase catalog required')
        _catalog({k: catalog[k] for k in ('npc', 'mode', 'tax_ratio', 'items')})
        _integer(catalog['revision'], 1)
        require(equal(catalog['resource'], resource) and equal(catalog['tax_ratio'], 100), 'Fixed merchant tax100 required')
        rows = [r for r in catalog['items'] if r['kind'] == 2 and r['resource'] == item_id]
        require(len(rows) == 1, 'Unique current item quote required')
        row = rows[0]; price = _integer(row['base_price'], 1, maximum)
        npc_key = f"5:{catalog['npc']}"
        npc = before['world']['entities'].get(npc_key)
        require(type(npc) is dict and equal([npc['kind'], npc['id'], npc['resource']], [5, catalog['npc'], resource]),
                'Actual merchant identity required')
        model = OrdinaryPurchase(receipt['request_id'], old, _gold(before), 0,
            profile=ordinary_purchase_profile(item_id), quantity=1, unit_price=price)
        slot = next((i for i in range(80) if str(i) not in old), None)
        require(slot is not None, 'First empty purchase slot required')
        expected = model.public()
        expected.update(status='confirmed', inventory_observed=True, gold_observed=True, gold_received=True,
            slot=slot, epoch=before['epoch'], npc_key=npc_key, npc_resource=resource,
            catalog_revision=catalog['revision'], catalog_slot=row['slot'])
        require(equal(receipt, expected) and equal(after['world']['shop_operation'], receipt),
                'Purchase full receipt/actual projection mismatch')
        changes[slot] = (None, dict(slot=slot, item=item_id, count=1, option=0,
            option_level=0, duration=0, synergy=0, synergy_level=0))
        debit = price
    elif kind == 'enchant':
        require(before['world']['map'] == after['world']['map'] == '057', 'Prepared057 required')
        material = _unique(before, material_item)
        if acquisition_pair:
            targets = _ordinary_targets(before)
            require(len(targets) == 1, 'Unique ordinary201 enchant target required')
            target = targets[0]
        else:
            target = _unique(before, 201)
        model = EquipmentEnchant(receipt['request_id'], material['slot'], material, target['slot'], target)
        expected = model.public()
        expected.update(status='confirmed', observed=dict(material=True, target=True,
            result=dict(result=1, target_slot=target['slot'])))
        require(equal(receipt, expected) and equal(after['world']['inventory_operation'], receipt),
                'Enchant full three-proof receipt/actual projection mismatch')
        changes = {material['slot']: (material, expected['expected_after']['material']),
                   target['slot']: (target, expected['expected_after']['target'])}
    else:
        raise AssertionError('Unknown transaction kind')
    if kind != 'return_scroll':
        require(equal(before['epoch'], after['epoch'])
                and equal(before['entry_generation'], after['entry_generation']),
                'A recovered snapshot cannot complete a transaction')
    require(_gold(after) == _gold(before) - debit, 'Exact transaction GP postimage required')
    for slot, (left, right) in changes.items():
        require(equal(old.get(str(slot)), left) and equal(new.get(str(slot)), right),
                'Exact eight-field source/target postimage required')
    return changes, debit


def _normalize(snapshot, records):
    result = deepcopy(snapshot)
    for record, changes, debit in reversed(records):
        if _stamp(snapshot) < _stamp(record['after']):
            if _stamp(snapshot) > _stamp(record['before']):
                # Root's fresh arm/dispatch observation can be later than the
                # flow's saved before. It supplies no ACK: only the same-entry
                # complete preimage may remain untouched in this time window.
                before = record['before']
                require(equal(snapshot['epoch'], before['epoch'])
                        and equal(snapshot['entry_generation'], before['entry_generation'])
                        and _gold(snapshot) == _gold(before)
                        and all(equal(_pocket(snapshot).get(str(slot)), left)
                                for slot, (left, _) in changes.items()),
                        'Partial transaction snapshot cannot normalize')
            continue
        for slot, (before, after) in changes.items():
            require(equal(_pocket(result).get(str(slot)), after), 'Completed transaction changed again')
            if before is None:
                del _pocket(result)[str(slot)]
            else:
                _pocket(result)[str(slot)] = deepcopy(before)
        result['world']['player']['gold'] += debit
    return result


def _types(a, b):
    require(type(a) is type(b), 'Protected asset type changed')
    if type(a) is dict:
        require(a.keys() == b.keys(), 'Protected asset fields changed')
        for k in a: _types(a[k], b[k])
    elif type(a) is list:
        require(len(a) == len(b), 'Protected asset list changed')
        for x, y in zip(a, b): _types(x, y)


def asset_observation(initial, previous, state, receipts, *, mode=None, profile_id=ATTACK_PROFILE):
    """Validate each complete business once, then compare isolated normalized copies.

    Legacy876 infers its mode. Fixed877/878/879/880/881 require an explicit mode.
    Every intermediate receipt snapshot is also checked against the initial full
    assets, so later reversal cannot hide a protected change or timer rebound.
    """
    require(type(receipts) is list and len(receipts) <= 2, 'Bounded ordered receipt list required')
    for s in (initial, previous, state): _snapshot(s)
    require(type(profile_id) is str and profile_id in (ATTACK_PROFILE, EVASION_PROFILE, STRENGTH_PROFILE, AGILITY_PROFILE, ACCURACY_PROFILE, WISDOM_PROFILE),
            'Only fixed876/877/878/879/880/881 profiles allowed')
    require(mode is None or type(mode) is str and mode in ('acquisition', 'prepared'), 'Explicit valid mode required')
    material_item = {ATTACK_PROFILE: 876, EVASION_PROFILE: 877, STRENGTH_PROFILE: 878,
                     AGILITY_PROFILE: 879, ACCURACY_PROFILE: 880, WISDOM_PROFILE: 881}[profile_id]
    acquisition_pair = material_item in (877, 878, 879, 880, 881)
    if acquisition_pair:
        require(mode is not None, f'Fixed{material_item} requires explicit mode')
        prepared = mode == 'prepared'
        targets = _ordinary_targets(initial)
        materials = [r for r in _pocket(initial).values() if r['item'] == material_item]
        if prepared:
            require(len(targets) == len(materials) == 1
                    and ordinary_record(materials[0], materials[0]['slot'], material=True),
                    f'Prepared{material_item} requires unique ordinary201 and{material_item}')
        else:
            require(not targets and not materials and len(_pocket(initial)) <= 78
                    and _gold(initial) >= 5002500, f'Acquisition{material_item} requires no sources, two empty slots and full budget')
    else:
        material = _unique(initial, 876)
        require(ordinary_record(material, material['slot'], material=True), 'Ordinary876 baseline required')
        targets = [r for r in _pocket(initial).values() if r['item'] == 201]
        prepared = bool(targets)
        require(not prepared or len(targets) == 1 and ordinary_record(targets[0], targets[0]['slot']),
                'Prepared requires one ordinary201 baseline')
        require(mode is None or mode == ('prepared' if prepared else 'acquisition'), 'Legacy mode contradicts baseline')
    protected_existing = {slot: deepcopy(row) for slot, row in _pocket(initial).items()
                          if row['item'] in (876, 8593) or row['item'] == 201
                          and not ordinary_record(row, row['slot'])} if acquisition_pair else {}
    timers = [(group, row['item']) for group, rows in initial['world']['inventory'].items()
              for row in rows.values() if (group, row['item']) in EXISTING_TIMERS and row['duration'] > 0]
    require(len(timers) == 9 and set(timers) == EXISTING_TIMERS, 'All nine existing timers required')
    require(initial['world']['map'] in (('057',) if prepared or acquisition_pair else ('111', '003', '057')),
            'Initial map outside explicit mode')
    require(_stamp(initial) <= _stamp(previous) <= _stamp(state)
            and _stamp(state) - _stamp(initial) <= (600 if prepared or acquisition_pair else 900) * 1000,
            'Finite monotonic mode observation window required')
    records, snapshots, kinds, ids = [], [initial, previous, state], [], set()
    end = _stamp(initial)
    for record in receipts:
        require(type(record) is dict and set(record) == {'kind', 'before', 'after', 'receipt'}, 'Complete record required')
        for s in (record['before'], record['after']): _snapshot(s)
        kind = record['kind']
        if acquisition_pair and not prepared:
            require(kind == 'purchase' and type(record['receipt']) is dict
                    and equal(record['receipt'].get('item'), (201, material_item)[len(kinds)]),
                    f'Only ordered single201 then{material_item} purchases allowed')
        else:
            require(kind not in kinds and kind in (('enchant',) if prepared else ('return_scroll', 'purchase'))
                    and not (kind == 'return_scroll' and kinds), 'At most one correctly ordered business of each kind')
        require(end <= _stamp(record['before']) < _stamp(record['after']) <= _stamp(state),
                'Receipt outside current observation window')
        changes, debit = _transaction(record, material_item=material_item)
        rid = record['receipt']['request_id']
        require(rid not in ids, 'Business request ID reused')
        ids.add(rid); kinds.append(kind); end = _stamp(record['after'])
        records.append((record, changes, debit)); snapshots += [record['before'], record['after']]
    snapshots.sort(key=_stamp)
    baseline = _normalize(initial, records); prior = baseline; evidence = []
    for s in snapshots:
        require(s['world']['map'] in (('057',) if acquisition_pair else ('111', '003', '057')), 'Unexpected travel destination')
        if acquisition_pair:
            require(all(equal(_pocket(s).get(slot), row) for slot, row in protected_existing.items()),
                    'Existing enhanced201/876/8593 full records changed')
            if not prepared:
                require(equal(s['epoch'], initial['epoch'])
                        and equal(s['entry_generation'], initial['entry_generation']), 'Acquisition forbids new entry')
                start_moves = _integer(initial['packet_counts'].get('zone:send:114', 0))
                moves = _integer(s['packet_counts'].get('zone:send:114', 0))
                require(0 <= moves-start_moves <= 24, 'Acquisition movement budget exceeded')
        if acquisition_pair and prepared:
            require(_integer(s['world']['player']['budget'], high=255)
                    == _integer(initial['world']['player']['budget'], high=255),
                    f'Prepared{material_item} owner budget changed; root packet review required')
        if prepared:
            require(s['world']['map'] == '057'
                    and equal(s['world']['player']['cell'], initial['world']['player']['cell'])
                    and equal(s['packet_counts'].get('zone:send:114', 0),
                              initial['packet_counts'].get('zone:send:114', 0)), 'Prepared forbids travel')
        elif initial['world']['map'] == '111' and s['world']['map'] != '111':
            require(any(r['kind'] == 'return_scroll' and _stamp(r['after']) <= _stamp(s)
                        for r, _, _ in records), 'Travel from111 requires confirmed return receipt')
        normalized = _normalize(s, records)
        require(prior['epoch'] <= normalized['epoch'] and prior['entry_generation'] <= normalized['entry_generation'],
                'Snapshot entry history moved backwards')
        _types(assets(baseline['world']), assets(normalized['world']))
        evidence.append(protected_assets(baseline, prior, normalized))
        prior = normalized
    result = dict(mode='prepared' if prepared else 'acquisition', receipts=kinds,
        request_ids=[r['receipt']['request_id'] for r, _, _ in records],
        observations=evidence, raw_rx_sse_verified_by_this_helper=False,
        selected_sql_verified=False)
    if acquisition_pair:
        result.update(profile_id=profile_id, protected_existing=protected_existing)
    return result
