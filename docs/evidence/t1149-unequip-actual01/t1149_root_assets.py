"""Finite root-only 4D asset comparison; no sender, I/O, retry or compensation.

The caller pins the T1137 report SHA and proves the new receipt against raw/SSE.
Reconstructed observations below verify projections, never pretend to be raw RX.
Normalization affects comparison copies only. Original 67 stays immutable.
"""
from copy import deepcopy
import hashlib

from owner_pet_session import _rows
from pet_view import PetView
from pet_equipment_profiles import profile
from pet_revive_scroll import _inventory
from pet_revive_intent import _request_id
from pet_summon_session import strict_equal
from live_owned_session import require
from pet_equipment_flow import current
from tree_handoff_flow import asset_observation as protected_assets
from npc300_recall_preparation import TIMERS

KEY = '1:5'
AUX = ('option', 'option_level', 'synergy', 'synergy_level')
FLAGS = ('inventory_observed', 'stats_before_observed', 'removal_observed', 'stats_after_observed')
FIELDS = {'kind', 'request_id', 'epoch', 'entry_generation', 'pocket_slot', 'equipment_slot',
          'source_generation', 'profile_id', 'expected_pet', 'expected_bag_slot', 'item',
          'duration', 'status', *FLAGS, 'partial_observed', 'hidden_source_fields_verified', 'observations'}
META = ('generation', 'origin', 'projection_revision', 'provenance', 'stats_current', 'record_hex', 'raw_hash')


def integer(value, high=2**53-1):
    return type(value) is int and 0 <= value <= high


def shape(value, fields):
    return type(value) is dict and set(value) == set(fields)


def original_row(pet):
    require(type(pet['generation']) is int and pet['generation'] > 0, 'Exact positive pet generation required')
    raw = bytes.fromhex(pet['record_hex'])
    pv = PetView.from_packet(b'\x67' + raw)
    key = f"{pet['storage']}:{pet['slot']}"
    require(strict_equal(_rows({key: dict(generation=pet['generation'], projection=pv.public())})[key], pet),
            'Complete actual original67 public projection required')
    return pv


def validate_initial(initial, known_equip_receipt):
    """Fresh only: slot0/111/eight original pockets, occupied 5:0 and first free bag."""
    current(initial)
    w = initial['world']
    for pet in w['pets'].values():
        original_row(pet)
    p = w['pets'][KEY]
    require(p['storage'] == 1 and p['slot'] == 5 and p['resource'] == 1318 and p['level'] == 200
            and p['variant'] == 0 and p['hp'] > 0 and p['stats_current'] is True
            and integer(p['equipment_slots'], 3) and p['equipment_slots'] > 0,
            'Fresh living pocket5/1318/200 source required')
    for slot, (item, duration) in enumerate(zip(p['equipment_items'], p['equipment_durations'])):
        require(integer(item, 65535) and integer(duration, 0xffffffff)
                and (item == 0) == (duration == 0) and item in (0, 3709)
                and (slot < p['equipment_slots'] or item == 0), 'Unverified equipped dependency/capacity')
    require(p['equipment_items'][0] == 3709 and p['equipment_durations'][0] > 0,
            'Fresh target slot0 must contain current3709 with positive actual duration')
    trusted = profile(3709)
    require(trusted is not None and strict_equal(initial.get('pet_unequip_capabilities'),
        dict(items={'3709': dict(item=3709, profile_id=trusted['configuration_profile'], source_count=1, duration_type=1)})),
        'Current trusted unequip capability required')
    bag = next((i for i in range(80) if str(i) not in w['inventory']['pocket']), None)
    require(bag is not None, 'Fresh complete bag must have a server-first empty slot')
    # This is an additional first-actual audit anchor, never the product's admission rule.
    old = known_equip_receipt
    require(type(old) is dict and old.get('kind') == 'pet_equipment' and old.get('status') == 'confirmed'
            and old.get('pocket_slot') == 5 and old.get('equipment_slot') == 0
            and old.get('bag_slot') == 23 and old.get('partial_observed') is False
            and all(old.get(k) is True for k in ('inventory_observed', 'equipment_observed', 'stats_observed')),
            'Pinned T1137 confirmed source receipt required')
    known = old['expected_item']
    _inventory(dict(pocket={str(known['slot']): known}, equipment={}))
    require(known['slot'] == 23 and known['item'] == 3709 and known['count'] == 1
            and known['duration'] > 0 and all(known[k] == 0 for k in AUX)
            and old['expected_pet']['resource'] == 1318 and old['expected_pet']['level'] == 200
            and old['observations']['inventory']['source_after'] is None
            and old['observations']['equipment']['item'] == 3709
            and old['observations']['equipment']['duration'] == known['duration']
            and old['observations']['rejection'] is None,
            'T1137 ordinary source evidence differs')
    return bag


def target_after(initial, receipt, known_equip_receipt):
    bag = validate_initial(initial, known_equip_receipt)
    p = initial['world']['pets'][KEY]
    _request_id(receipt['request_id'])
    require(shape(receipt, FIELDS) and receipt['kind'] == 'pet_equipment_unequip'
            and receipt['status'] == 'confirmed' and type(receipt['request_id']) is str
            and 0 < len(receipt['request_id']) <= 80
            and strict_equal({k: receipt[k] for k in ('epoch', 'entry_generation', 'pocket_slot',
                'equipment_slot', 'source_generation', 'profile_id', 'expected_pet', 'expected_bag_slot', 'item', 'duration')},
                dict(epoch=initial['epoch'], entry_generation=initial['entry_generation'], pocket_slot=5,
                     equipment_slot=0, source_generation=p['generation'], profile_id=profile(3709)['configuration_profile'],
                     expected_pet=p, expected_bag_slot=bag, item=3709, duration=p['equipment_durations'][0]))
            and all(receipt[k] is True for k in FLAGS) and receipt['partial_observed'] is False
            and receipt['hidden_source_fields_verified'] is False,
            'Exact current completed four-stage unequip receipt required')
    o = receipt['observations']
    require(shape(o, ('inventory', 'stats_before', 'removal', 'stats_after', 'rejection'))
            and o['rejection'] is None, 'Exact success observations required')
    i, b, m, a = [o[k] for k in ('inventory', 'stats_before', 'removal', 'stats_after')]
    require(shape(i, ('sequence', 'item')) and shape(m, ('sequence', 'storage', 'slot', 'equipment_slot', 'reason'))
            and strict_equal({k: m[k] for k in ('storage', 'slot', 'equipment_slot', 'reason')},
                             dict(storage=1, slot=5, equipment_slot=0, reason=0)), 'Exact returned item/removal evidence required')
    for stats in (b, a):
        require(shape(stats, ('sequence', 'stats', 'synergy')) and type(stats['stats']) is list
                and len(stats['stats']) == 14 and all(integer(v, 65535) for v in stats['stats'])
                and integer(stats['synergy'], 255), 'Two full actual stats observations required')
    sequences = [row['sequence'] for row in (i, b, m, a)]
    require(all(integer(seq) for seq in sequences) and all(x < y for x, y in zip(sequences, sequences[1:])),
            'Four strictly ordered independent observations required; equal BC values are not duplicate proof')
    returned = i['item']
    _inventory(dict(pocket={str(bag): returned}, equipment={}))
    require(returned['slot'] == bag and returned['item'] == 3709 and returned['count'] == 1
            and returned['duration'] == p['equipment_durations'][0]
            and all(returned[k] == known_equip_receipt['expected_item'][k] for k in AUX),
            'Actual return differs from fresh duration/first slot or this run known ordinary auxiliary fields')
    pv = original_row(p)
    pv = pv.updated_pocket_stats(b['stats'], b['synergy'])
    before_removal = _rows({KEY: dict(generation=p['generation'], projection=pv.public())})[KEY]
    pv = pv.removed_equipment(0)
    removed = _rows({KEY: dict(generation=p['generation'], projection=pv.public())})[KEY]
    pv = pv.updated_pocket_stats(a['stats'], a['synergy'])
    final = _rows({KEY: dict(generation=p['generation'], projection=pv.public())})[KEY]
    return final, dict(actual_return=deepcopy(returned), stats_before_removal=before_removal,
        removal_projection=removed, sequences=sequences, hidden_source_fields_verified=False,
        known_aux_comparison='first_run_T1137_source_only_not_product_rule')


def vitality(initial_pet, b, a):
    vectors = [initial_pet['stats'], b['stats'], a['stats']]
    return dict(initial_stats=deepcopy(vectors[0]), stats_before_removal=deepcopy(vectors[1]),
        final_stats=deepcopy(vectors[2]), initial_synergy=initial_pet['synergy'],
        before_removal_synergy=b['synergy'], final_synergy=a['synergy'],
        transitions=[dict(stage=stage, changed_stats=[dict(index=i, before=x, after=y)
            for i, (x, y) in enumerate(zip(before, after)) if x != y],
            hp_decreased=after[10] < before[10], mp_decreased=after[11] < before[11])
            for stage, before, after in (('first_stats', vectors[0], vectors[1]), ('final_stats', vectors[1], vectors[2]))],
        vital_rollback_resolved=False, benefit_verified=False, complete_persistence_verified=False)


def verify_target(initial, state, receipt, known_equip_receipt):
    expected, evidence = target_after(initial, receipt, known_equip_receipt)
    actual = state['world']['pets'][KEY]
    evidence['vitals'] = vitality(initial['world']['pets'][KEY], receipt['observations']['stats_before'], receipt['observations']['stats_after'])
    if state['epoch'] == initial['epoch']:
        require(strict_equal(actual, expected), 'Current target differs from full independently replayed BC/4C/BC projection')
        evidence.update(kind='same_entry_actual_projection', origin_unchanged=True)
    else:
        pv = original_row(actual)
        view = deepcopy(expected)
        for field in META:
            view.pop(field)
        require(strict_equal(pv.public()['view'], view), 'Actual new67 decoded target differs from observed result')
        before = bytes.fromhex(initial['world']['pets'][KEY]['record_hex'])
        after = bytes.fromhex(actual['record_hex'])
        changed = [i for i in range(120) if before[i] != after[i]]
        allowed = set(range(62, 90)) | {100} | set(range(102, 108)) | set(range(96, 100))
        require(set(changed) <= allowed, 'New67 target changed outside proved stats/synergy/equipment0 and packet-local96..99')
        evidence.update(kind='recovered_actual_original67', changed_offsets=changed,
                        before_raw_hash=hashlib.sha256(before).hexdigest(), after_raw_hash=hashlib.sha256(after).hexdigest(),
                        complete_persistence_verified=False, sql_verified=False)
    bag = str(receipt['expected_bag_slot'])
    require(strict_equal(state['world']['inventory']['pocket'].get(bag), evidence['actual_return']),
            'Current returned bag record differs from actual eight-field85')
    return evidence


def asset_observation(initial, previous, state, receipt=None, *, known_equip_receipt):
    """Only completed receipt permits normalization; raw/SSE binding is caller-owned."""
    validate_initial(initial, known_equip_receipt)
    for sample in (previous, state):
        current(sample)  # Generic only: allows the selected equipment slot to be empty after removal.
        require(integer(sample['epoch']) and sample['epoch'] >= initial['epoch']
                and (sample['entry_generation'] == initial['entry_generation'] if sample['epoch'] == initial['epoch']
                     else sample['entry_generation'] > initial['entry_generation']), 'Entry progression changed')
    require(previous['epoch'] <= state['epoch'] and previous['entry_generation'] <= state['entry_generation'], 'Previous entry is newer than current')
    samples = [deepcopy(s) for s in (initial, previous, state)]
    target = None
    previous_target = None
    if receipt is not None:
        target = verify_target(initial, state, receipt, known_equip_receipt)
        if previous['epoch'] == state['epoch']:
            require(previous['world']['pets'][KEY]['generation'] == state['world']['pets'][KEY]['generation'], 'Same-entry target generation changed')
        bag = str(receipt['expected_bag_slot'])
        for index, original in ((1, previous), (2, state)):
            if bag in original['world']['inventory']['pocket']:
                checked = verify_target(initial, original, receipt, known_equip_receipt)
                if index == 1:
                    previous_target = checked
                    if previous['epoch'] == state['epoch']:
                        require(strict_equal(original['world']['pets'][KEY], state['world']['pets'][KEY]), 'Completed target changed within one entry')
                del samples[index]['world']['inventory']['pocket'][bag]
            else:
                require(index == 1 and original['epoch'] == initial['epoch']
                        and strict_equal(original['world']['pets'][KEY], initial['world']['pets'][KEY]),
                        'Previous source is neither exact before-image nor independently verified completed result')
            samples[index]['world']['pets'][KEY] = deepcopy(initial['world']['pets'][KEY])
    # Check previous independently too: a transient unexplained debit cannot be hidden by a later reversal.
    prior_evidence = protected_assets(samples[0], samples[0], samples[1])
    evidence = protected_assets(*samples)
    for check in (prior_evidence, evidence):
        for row in check['timers']:
            require(TIMERS.get((row['group'], str(row['slot']))) == initial['world']['inventory'][row['group']][str(row['slot'])]['item'],
                    'Timer is not one of the nine known original item/address pairs')
    if target is not None:
        evidence.update(target=target, previous_target=previous_target,
            comparison_only_normalized=['remove actual unique returned bag record', 'restore independently verified target'],
            original_snapshots_unchanged=True)
    evidence.update(previous_independently_checked=True, vital_rollback_resolved=False)
    return evidence
