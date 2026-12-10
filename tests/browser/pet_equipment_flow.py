"""T1137/T1146 normal pocket equip or unequip for an authenticated OwnedSession.

Importable composition only: root owns authentication, lease, all protected
assets and close. No CLI, transport, retry, purchase, movement or compensation.
"""
from copy import copy, deepcopy
import hashlib
import time
import sys

from live_owned_session import ROOT, require, source_hashes
from quickbar_member_item_flow import packet_rows
from test_pet_heal_live import complete, writes
from test_pet_target_live import snapshot_rx_prefix

sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from entry import map_entry, pet_entry
    from equipment import equipment_event
    from gameplay import inventory_delta, inventory_entry
    from owner_pet_session import _rows
    from pet_equipment import parse_pet_equipment, parse_pocket_pet_stats
    from pet_equipment_intent import PetEquipmentIntent
    from pet_unequip_intent import PetUnequipIntent
    from pet_equipment_profiles import profile
    from pet_lifecycle import PetLifecycle
    from pet_revive_intent import _equal
    from pet_revive_scroll import _inventory, _put
    from pet_synthesis_technique import parse_synthesis_techniques
    from quest_state import parse_quest_snapshot
    from skills import skill_list, skill_points
finally:
    sys.path.pop(0)

PATH = '/api/pets/equipment/equip'
UNEQUIP_PATH = '/api/pets/equipment/unequip'
MAX_SECONDS, MAX_EVENTS = 600, 4096
BAG, POCKET, ITEM = 23, 5, 3709
EXTRA = (
    'tests/browser/pet_equipment_flow.py', 'tests/unit/test_pet_equipment_flow.py',
    'docs/tasks/T1137-pet-equipment-flow.md', 'docs/tasks/T1129-pet-equipment-shared-contract.md',
    'tests/browser/live_owned_session.py', 'tests/browser/quickbar_member_item_flow.py',
    'tests/browser/test_mp_consumable_live.py', 'tests/browser/test_pet_heal_live.py',
    'tests/browser/test_pet_target_live.py', 'tests/browser/test_map113_live.py',
    'tests/browser/test_fireball_live.py', 'tests/browser/test_self_effect_family_live.py',
    'tests/browser/owner_weaken_assets.py', 'tests/unit/test_pet_unequip_flow.py',
    'docs/tasks/T1146-pet-unequip-flow.md', 'docs/tasks/T1142-pet-unequip-shared-contract.md',
    'gateway/pet_unequip_intent.py', 'gateway/pet_equipment.py')


def current(s):
    """Fresh slot0 identity/complete eight-pocket shape, never a historical baseline."""
    require(complete(s) and s.get('connected') is True and s.get('mode') == 'standalone'
            and s.get('pending') is None, 'Complete idle root-owned entry required')
    w, owner = s['world'], s['world']['player']
    require(w['map'] == s['map'] == '111' and owner['name'] == 'arlen1707'
            and type(owner['type']) is int and owner['type'] == 0
            and type(owner['level']) is int and owner['level'] == 200
            and owner.get('status', 0) == 0 and not w['pickup_pending']
            and not w['combat']['target'], 'Fresh peaceful slot0 identity/map required')
    roster = [r for r in s['characters'] if r.get('name') == owner['name']]
    require(len(roster) == 1 and type(roster[0].get('slot')) is int and roster[0]['slot'] == 0
            and type(roster[0].get('type')) is int and roster[0]['type'] == 0,
            'Fresh exact slot0 roster identity required; root still owns selected character')
    require(type(s['epoch']) is int and s['epoch'] > 0
            and type(s['entry_generation']) is int and s['entry_generation'] > 0
            and w.get('synthesis_techniques_complete') is True
            and type(w.get('synthesis_techniques')) is list
            and type(w['initial_sections'].get('0x44')) is dict, 'Complete entry assets required')
    require(set(w['pets']) == {f'1:{i}' for i in range(8)} and len(s['latest']) == 1,
            'Exactly eight pocket pets and no active pets required')
    motion = s['latest'][0]
    require(type(motion['slot']) is int and motion['slot'] == 0
            and motion.get('position_valid') is True and not motion.get('position_requires_resync')
            and type(motion['cell']) is list and len(motion['cell']) == 2
            and all(type(v) is int and 0 <= v <= 255 for v in motion['cell'])
            and _equal(motion['cell'], motion['target']) and _equal(motion['cell'], owner['cell']),
            'Stationary authoritative owner required')
    _inventory(w['inventory'])
    for key, pet in [('owner', owner), *w['pets'].items()]:
        stats = pet['stats']
        require(type(stats) is list and len(stats) == 14
                and all(type(v) is int and 0 <= v <= 65535 for v in stats)
                and stats[10] == pet['hp'] <= stats[12] == pet['max_hp']
                and stats[11] <= stats[13], 'Complete bounded actual stats required')
        if key == 'owner':
            require(stats[10] > 0, 'Living owner required')
            continue
        raw = bytes.fromhex(pet['origin']['record_hex'])
        require(len(raw) == 120 and hashlib.sha256(raw).hexdigest() == pet['origin']['raw_hash']
                and pet_entry(b'\x67' + raw)['storage'] in (0, 1)
                and _equal(pet['origin'], dict(storage=raw[0], slot=raw[1], record_hex=raw.hex(),
                                               raw_hash=hashlib.sha256(raw).hexdigest()))
                and type(pet['storage']) is int and pet['storage'] == 1
                and type(pet['slot']) is int and key == f"1:{pet['slot']}"
                and type(pet['generation']) is int and pet['generation'] > 0
                and pet['stats_current'] is True, 'Complete current pocket source/original evidence required')
        # Derived current equipment/stats must not be equated to immutable67.
        if 'record_hex' in pet:
            require(pet['record_hex'] == raw.hex() and pet['raw_hash'] == pet['origin']['raw_hash'],
                    'Public original aliases differ')
    return motion


def budget(s, *, equipped=False, unequipped=False):
    require(type(equipped) is bool and type(unequipped) is bool and not (equipped and unequipped),
            'Exact mutually exclusive equipment budget required')
    expected = {'zone:send:100': 1, 'zone:send:105': 1}
    if equipped:
        expected['zone:send:79'] = 1
    if unequipped:
        expected['zone:send:77'] = 1
    actual = writes(s)
    require(all(type(v) is int and v >= 0 for v in s['packet_counts'].values())
            and _equal(actual, expected), 'Only authentication and one selected equipment action; no other business')
    heartbeat = s['packet_counts'].get('zone:send:None', 0)
    require(type(heartbeat) is int and 0 <= heartbeat <= 24, 'Finite heartbeat budget exceeded')


def selection(s):
    current(s)
    trusted = profile(ITEM)
    cap = dict(items={'3709': dict(item=ITEM, profile_id=trusted['configuration_profile'],
        required_level=trusted['require_level'], source_count=1, duration_type=1)})
    require(_equal(s['pet_equipment_capabilities'], cap), 'Exact trusted current capability required')
    item = s['world']['inventory']['pocket'].get(str(BAG))
    require(item is not None and item['slot'] == BAG and item['item'] == ITEM and item['count'] == 1
            and 0 < item['duration'] <= 0xffffffff
            and all(item[k] == 0 for k in ('option', 'option_level', 'synergy', 'synergy_level')),
            'Current bag23 ordinary single3709 required; do not substitute or purchase')
    pet = s['world']['pets'][f'1:{POCKET}']
    require(type(pet['resource']) is int and pet['resource'] == 1318
            and type(pet['level']) is int and pet['level'] == 200
            and type(pet['variant']) is int and pet['variant'] == 0 and pet['hp'] > 0
            and type(pet['equipment_slots']) is int and 1 <= pet['equipment_slots'] <= 3,
            'Current living pocket5 resource1318/Lv200 required')
    empty = [i for i in range(pet['equipment_slots'])
             if type(pet['equipment_items'][i]) is int and pet['equipment_items'][i] == 0
             and type(pet['equipment_durations'][i]) is int and pet['equipment_durations'][i] == 0]
    require(empty, 'No opened empty equipment slot; stop')
    return dict(epoch=s['epoch'], entry_generation=s['entry_generation'], pocket_slot=POCKET,
                equipment_slot=empty[0], bag_slot=BAG, expected_pet=deepcopy(pet), expected_item=deepcopy(item))



def unequip_selection(s):
    """Current fixed pet/equipment, dynamic first free bag; never set up assets."""
    current(s)
    trusted = profile(ITEM)
    cap = dict(items={'3709': dict(item=ITEM, profile_id=trusted['configuration_profile'],
                                 source_count=1, duration_type=1)})
    require(_equal(s['pet_unequip_capabilities'], cap), 'Exact trusted current unequip capability required')
    pet = s['world']['pets'][f'1:{POCKET}']
    require(type(pet['resource']) is int and pet['resource'] == 1318
            and type(pet['level']) is int and pet['level'] == 200
            and type(pet['variant']) is int and pet['variant'] == 0 and pet['hp'] > 0
            and type(pet['equipment_slots']) is int and 1 <= pet['equipment_slots'] <= 3,
            'Current living pocket5 resource1318/Lv200 required')
    items, durations = pet['equipment_items'], pet['equipment_durations']
    require(type(items) is list and len(items) == 3
            and type(durations) is list and len(durations) == 3
            and all(type(v) is int and 0 <= v <= 0xffff for v in items)
            and all(type(v) is int and 0 <= v <= 0xffffffff for v in durations),
            'Complete actual equipment fields required')
    require(items[0] == ITEM and durations[0] > 0
            and all((item == 0) == (duration == 0) and item in (0, ITEM)
                    and (slot < pet['equipment_slots'] or item == 0)
                    for slot, (item, duration) in enumerate(zip(items, durations))),
            'Current equipment0 ordinary profile3709 and known dependencies required')
    first = next((slot for slot in range(80)
                  if str(slot) not in s['world']['inventory']['pocket']), None)
    require(first is not None, 'No free bag slot; stop without rearrangement')
    return dict(epoch=s['epoch'], entry_generation=s['entry_generation'], pocket_slot=POCKET,
                equipment_slot=0, expected_pet=deepcopy(pet), expected_bag_slot=first)


def _pet_packet(body):
    return (body[0] in (0x67, 0x53, 0x8e, 0x8f, 0x90, 0x91, 0xa4, 0x4b, 0x4c, 0x4e, 0x3d)
            or body[0] in (0xbc, 0xbd, 0xb6, 0xb8) and len(body) > 1
            and (body[1] < 3 or body[0] == 0xbc and 10 <= body[1] <= 29))


def lifecycle(s, rows):
    """Existing strict raw cutoff, extended only for the evidenced new pet events.

    Local replay ordinals are not actual RX sequence evidence. Preserve every
    original capture row; never deduplicate equal packets or synthesize67.
    """
    prefix = snapshot_rx_prefix(s, rows)
    boundaries = [i for i, r in enumerate(prefix) if bytes.fromhex(r['data'])[0] == 0x66]
    require(len(boundaries) == 1, 'One current original66 boundary required')
    life = PetLifecycle(s['epoch'])
    seq = 0
    for row in prefix[boundaries[0] + 1:]:
        body = bytes.fromhex(row['data']); op = body[0]
        if _pet_packet(body):
            seq += 1; life.apply(body, s['epoch'], seq)
        elif op == 0x6e:
            require(len(body) == 11, 'Exact entity state required')
            identity = int.from_bytes(body[1:3], 'little')
            require(identity & 8191 != s['world']['player']['entity_id'] or identity >> 13 > 2,
                    'Unexpected active owner pet state; root review required')
    snap = life.snapshot()
    require(not snap['retired'] and _equal(_rows(snap['records']), s['world']['pets'])
            and snap['revision'] == s['world']['pet_roster_revision'], 'Complete actual pet replay differs')
    return life


def entry_proof(rows, s):
    """Actual new66/eight67/68/43/44/4A/46; no old-ACK recovery inference."""
    current(s); budget(s)
    prefix = snapshot_rx_prefix(s, rows)
    bodies = [bytes.fromhex(r['data']) for r in prefix]
    one = lambda op: [b for b in bodies if b[0] == op]
    require(len(one(0x66)) == 1 and len(one(0x67)) == 8 and len(one(0x68)) == 1,
            'One actual66, eight complete67 and one68 required')
    owner = map_entry(one(0x66)[0], 0)
    require(owner['map'] == s['map'] and all(_equal(v, s['world']['player'].get(k))
                for k, v in owner['player'].items() if k not in ('stats', 'hp', 'max_hp', 'mp')),
            'Actual66 owner identity/protected fields differ')
    owner_stats = list(owner['player']['stats'])
    for body in bodies[bodies.index(one(0x66)[0])+1:]:
        if body[0] in (0xbc, 0xbd) and len(body) > 1 and body[1] == 3:
            if body[0] == 0xbc:
                require(len(body) == 33, 'Exact owner BC required')
                owner_stats = [int.from_bytes(body[i:i+2], 'little') for i in range(2, 30, 2)]
            else:
                require(len(body) == 5 and body[2] < 14, 'Exact owner BD required')
                owner_stats[body[2]] = int.from_bytes(body[3:5], 'little')
    require(_equal(owner_stats, s['world']['player']['stats']), 'Original66/owner-stat prefix differs')
    inv = inventory_entry(one(0x68)[0])
    after68 = False
    for body in bodies:
        if body[0] == 0x68:
            after68 = True
        elif after68 and body[0] == 0x85:
            slot, item = inventory_delta(body); _put(inv, 'pocket', slot, item)
        elif after68 and body[0] in (0x8a, 0x8b):
            event = equipment_event(body)
            if event['actor'] == s['world']['player']['entity_id']:
                _put(inv, 'equipment', event['slot'], event['item'])
    require(_equal(inv, s['world']['inventory']), 'Complete entry inventory replay differs')
    for op, parser, key in ((0x43, parse_quest_snapshot, 'quests'),
                            (0x44, parse_synthesis_techniques, 'synthesis_techniques'),
                            (0x4a, skill_list, 'skills'), (0x46, skill_points, 'skill_points')):
        captured = [r for r in prefix if bytes.fromhex(r['data'])[0] == op]
        if op == 0x46 and len(captured) == 2:
            require(captured[0]['data'] == captured[1]['data']
                    and captured[0]['received_ms'] == captured[1]['received_ms']
                    and sum('redactions' in r for r in captured) == 1,
                    'Only existing dual46 capture shape accepted')
        else:
            require(len(captured) == 1, 'One exact original entry section required')
        require(all(_equal(parser(bytes.fromhex(r['data'])), s['world'][key]) for r in captured),
                'Original section does not match current decoded assets')
    require(_equal(dict(bytes=len(one(0x44)[0])-1, payload_hex=one(0x44)[0][1:].hex()),
                   s['world']['initial_sections']['0x44']), 'Original44 bytes differ')
    life = lifecycle(s, rows)
    return dict(epoch=s['epoch'], owner66=owner['player'], pets67=8, full68=True,
                sections=[0x66, 0x67, 0x68, 0x43, 0x44, 0x4a, 0x46],
                lifecycle_revision=life.snapshot()['revision'], raw_prefix=deepcopy(prefix))


def receipt_proof(before, after, request, raw_rows, events):
    """Bind exact raw85/4E/BC to actual complete receipt/SSE, not log ordinals."""
    expected = selection(before)
    require(type(request) is dict and set(request) == set(expected) | {'request_id'}
            and _equal({k: v for k, v in request.items() if k != 'request_id'}, expected),
            'Exact guarded normal request required')
    current(after)
    require(before['epoch'] == after['epoch'] == request['epoch']
            and before['entry_generation'] == after['entry_generation'] == request['entry_generation'],
            'New entry cannot backfill a receipt')
    budget(before); budget(after, equipped=True)
    prefix = snapshot_rx_prefix(after, raw_rows)
    require(before['bridge_ms'] <= after['bridge_ms'], 'Ordered snapshot interval required')
    frames = [r for r in prefix if r['received_ms'] > before['bridge_ms']]
    packets = [bytes.fromhex(r['data']) for r in frames]
    require(not any(b[0] in (0x66, 0x67, 0x68, 0xbe, 0x4b, 0x4c) for b in packets),
            'Refresh/rejection/removal/economic change cannot supply success')
    indices = [i for i, b in enumerate(packets) if b[0] == 0x4e
               or b[0] == 0x85 and b[1] == BAG
               or b[0] == 0xbc and b[1] == 10 + POCKET]
    require(len(indices) == 3 and [packets[i][0] for i in indices] == [0x85, 0x4e, 0xbc],
            'Exactly ordered target85/4E/BC required')
    raw = [frames[i] for i in indices]
    require(packets[indices[0]] == bytes((0x85, BAG, 0)), 'Exact source deletion required')
    equipped = parse_pet_equipment(packets[indices[1]])
    stats = parse_pocket_pet_stats(packets[indices[2]])
    require(_equal(equipped, dict(opcode=0x4e, pocket_slot=POCKET, equipment_slot=request['equipment_slot'],
                                 item=ITEM, duration=request['expected_item']['duration'])),
            '4E must retain actual source duration and selected target')
    require(not any(b[0] == 0x85 and b[1] != BAG or b[0] == 0x3d
                    and b[1:3] == bytes((1, POCKET)) for b in packets[:indices[2]]),
            'Other inventory/target timer before terminal breaks attribution')
    for op in (0x85, 0x4e, 0xbc):
        key = f'zone:receive:{op}'
        a, b = before['packet_counts'].get(key, 0), after['packet_counts'].get(key, 0)
        require(type(a) is int and type(b) is int and b-a == sum(p[0] == op for p in packets),
                'Actual receive counter/capture count differs')
    actual = after['pet_equipment_operation']
    require(type(actual) is dict and actual.get('status') == 'confirmed'
            and actual.get('request_id') == request['request_id'], 'Only current confirmed receipt may continue')
    sequences = [actual['observations'][key]['sequence'] for key in ('inventory', 'equipment', 'stats')]
    require(all(type(n) is int and 0 < n <= 2**53-1 for n in sequences)
            and sequences[0] < sequences[1] < sequences[2], 'Actual ordered RX sequences required')
    life = lifecycle(before, raw_rows)
    inv = deepcopy(before['world']['inventory']); gold = before['world']['player']['gold']
    tracker = PetEquipmentIntent(request['request_id'], POCKET, request['equipment_slot'], BAG, life,
        expected_pet=request['expected_pet'], expected_item=request['expected_item'], inventory=inv,
        gold=gold, sequence=sequences[0]-1, entry_generation=before['entry_generation'],
        profile_id=profile(ITEM)['configuration_profile'])
    stages = [tracker.public()]
    # Full owner SSE includes unrelated legal passive projections too. Replay
    # them in raw order on the real lifecycle; these ordinals are local only.
    full_life = copy(life); local_seq = full_life.snapshot()['last_sequence']; owner_stages = []
    for index, packet in enumerate(packets[:indices[-1]+1]):
        if _pet_packet(packet):
            local_seq += 1; full_life.apply(packet, before['epoch'], local_seq)
        if index in indices[1:]:
            owner_stages.append(_rows(full_life.snapshot()['records']))
    for packet, seq in zip((packets[i] for i in indices), sequences):
        prior, oldinv = copy(life), deepcopy(inv)
        if packet[0] == 0x85:
            slot, item = inventory_delta(packet); _put(inv, 'pocket', slot, item)
        else:
            life.apply(packet, before['epoch'], seq)
        tracker.observe(packet, prior, life, before['epoch'], seq, inventory_before=oldinv,
                        inventory_after=inv, gold_before=gold, gold_after=gold)
        stages.append(tracker.public())
    require(_equal(tracker.public(), actual), 'Full current receipt does not match real three proofs')
    final = after['world']['pets'][f'1:{POCKET}']
    require(final['generation'] == request['expected_pet']['generation']
            and _equal(final['origin'], request['expected_pet']['origin'])
            and _equal(final['stats'], list(stats['stats'])) and final['synergy'] == stats['synergy']
            and final['equipment_items'][request['equipment_slot']] == ITEM
            and str(BAG) not in after['world']['inventory']['pocket']
            and after['world']['player']['gold'] == gold, 'Current target/source/gold differs from received proof')
    lifecycle(after, raw_rows)  # Entire prefix includes all passive packets, not only success evidence.
    ev = [e for e in events if e.get('epoch') == before['epoch'] and type(e.get('id')) is int
          and before['last_event_id'] < e['id'] <= after['last_event_id']]
    require(all(a['id'] < b['id'] for a, b in zip(ev, ev[1:])), 'Actual unique ordered SSE required')
    progress = [e for e in ev if e['type'] == 'pet_equipment_operation'
                and (e.get('operation') or {}).get('request_id') == request['request_id']]
    previous = -1
    for event in progress:
        found = [i for i, stage in enumerate(stages) if _equal(stage, event['operation'])]
        require(len(found) == 1 and found[0] >= previous, 'Unexpected/regressing complete progress SSE')
        previous = found[0]
    require(all(any(_equal(stage, e['operation']) for e in progress) for stage in stages[1:]),
            'All three actual progress receipts required')
    inventory_events = [e for e in ev if e['type'] == 'inventory_delta' and e.get('slot') == BAG]
    require(len(inventory_events) == 1 and inventory_events[0].get('item') is None
            and _equal(inventory_events[0].get('before'), request['expected_item']), 'Actual source85 SSE required')
    cursor = inventory_events[0]['id']; bindings = [inventory_events[0]]
    for i, op in enumerate((0x4e, 0xbc)):
        preceding = [e for e in progress if e['id'] > cursor and _equal(e['operation'], stages[i+1])]
        owner = [e for e in ev if e['type'] == 'owner_pets' and e.get('opcode') == op
                 and e.get('sequence') == sequences[i+1] and e.get('received_ms') == raw[i+1]['received_ms']
                 and _equal(e.get('pets'), owner_stages[i])]
        require(len(owner) == 1 and preceding and any(cursor < e['id'] < owner[0]['id'] for e in preceding),
                'Real owner event time/sequence/pets must follow prior complete receipt')
        cursor = owner[0]['id']; bindings.append(owner[0])
    final_events = [e for e in progress if e['id'] > cursor and _equal(e['operation'], actual)]
    require(final_events, 'Final matching confirmed SSE required')
    return dict(receipt=deepcopy(actual), raw_packets=deepcopy(raw), sse_bindings=deepcopy(bindings),
                final_sse=deepcopy(final_events[-1]), ordered_raw_verified=True,
                absolute_rx_sequences_evidence='actual progress SSE and owner_pets.sequence; not raw ordinals',
                send_4F_evidence='guarded exact request + zone:send:79 delta1',
                raw_outbound_4F_captured=False, wire_transaction_id=False)



def unequip_receipt_proof(before, after, request, raw_rows, events):
    """Actual 85/BC/4C/BC plus real receipt/SSE; equal BC bodies are not deduped."""
    expected = unequip_selection(before)
    require(type(request) is dict and set(request) == set(expected) | {'request_id'}
            and _equal({k: v for k, v in request.items() if k != 'request_id'}, expected),
            'Exact guarded normal unequip request required')
    current(after)
    require(before['epoch'] == after['epoch'] == request['epoch']
            and before['entry_generation'] == after['entry_generation'] == request['entry_generation'],
            'New entry cannot backfill an unequip receipt')
    budget(before); budget(after, unequipped=True)
    bag = request['expected_bag_slot']
    prefix = snapshot_rx_prefix(after, raw_rows)
    require(before['bridge_ms'] <= after['bridge_ms'], 'Ordered snapshot interval required')
    frames = [r for r in prefix if r['received_ms'] > before['bridge_ms']]
    packets = [bytes.fromhex(r['data']) for r in frames]
    require(not any(b[0] in (0x66, 0x67, 0x68, 0xbe, 0x4b, 0x4e) for b in packets),
            'Refresh/rejection/equip/economic change cannot supply unequip success')
    indices = [i for i, b in enumerate(packets) if b[0] == 0x85 and b[1] == bag
               or b[0] == 0xbc and b[1] == 10 + POCKET
               or b[0] == 0x4c and b[1:3] == bytes((1, POCKET))]
    require(len(indices) == 4 and [packets[i][0] for i in indices] == [0x85, 0xbc, 0x4c, 0xbc],
            'Exactly ordered target85/BC/4C/BC required, including both actual BC packets')
    raw = [frames[i] for i in indices]
    destination, returned = inventory_delta(packets[indices[0]])
    require(destination == bag and packets[indices[0]][2] == 1 and returned is not None
            and returned['item'] == ITEM and returned['count'] == 1
            and returned['duration'] == request['expected_pet']['equipment_durations'][0],
            'Exact first-free actual item/count/source duration required')
    removal = parse_pet_equipment(packets[indices[2]])
    require(_equal(removal, dict(opcode=0x4c, storage=1, slot=POCKET, equipment_slot=0, reason=0)),
            'Only the selected current pocket equipment removal is proof')
    stats = parse_pocket_pet_stats(packets[indices[3]])
    require(not any(b[0] == 0x85 and b[1] != bag or b[0] == 0x3d
                    and b[1:3] == bytes((1, POCKET)) for b in packets[:indices[3]]),
            'Other inventory/target timer before terminal breaks attribution')
    for op in (0x85, 0x4c, 0xbc):
        key = f'zone:receive:{op}'
        a, b = before['packet_counts'].get(key, 0), after['packet_counts'].get(key, 0)
        require(type(a) is int and type(b) is int and b-a == sum(p[0] == op for p in packets),
                'Actual receive counter/capture count differs')
    actual = after['pet_unequip_operation']
    require(type(actual) is dict and actual.get('status') == 'confirmed'
            and actual.get('request_id') == request['request_id'], 'Only current confirmed receipt may continue')
    names = ('inventory', 'stats_before', 'removal', 'stats_after')
    sequences = [actual['observations'][key]['sequence'] for key in names]
    require(all(type(n) is int and 0 < n <= 2**53-1 for n in sequences)
            and all(a < b for a, b in zip(sequences, sequences[1:])), 'Actual ordered RX sequences required')
    life = lifecycle(before, raw_rows)
    inv = deepcopy(before['world']['inventory']); gold = before['world']['player']['gold']
    tracker = PetUnequipIntent(request['request_id'], POCKET, 0, life,
        expected_pet=request['expected_pet'], expected_bag_slot=bag, inventory=inv,
        gold=gold, sequence=sequences[0]-1, entry_generation=before['entry_generation'],
        profile_id=profile(ITEM)['configuration_profile'])
    stages = [tracker.public()]
    full_life = copy(life); local_seq = full_life.snapshot()['last_sequence']; owner_stages = []
    for index, packet in enumerate(packets[:indices[-1]+1]):
        if _pet_packet(packet):
            local_seq += 1; full_life.apply(packet, before['epoch'], local_seq)
        if index in indices[1:]:
            owner_stages.append(_rows(full_life.snapshot()['records']))
    for packet, seq in zip((packets[i] for i in indices), sequences):
        prior, oldinv = copy(life), deepcopy(inv)
        if packet[0] == 0x85:
            slot, item = inventory_delta(packet); _put(inv, 'pocket', slot, item)
        else:
            life.apply(packet, before['epoch'], seq)
        tracker.observe(packet, prior, life, before['epoch'], seq, inventory_before=oldinv,
                        inventory_after=inv, gold_before=gold, gold_after=gold)
        stages.append(tracker.public())
    require(_equal(tracker.public(), actual), 'Full current receipt does not match real four proofs')
    final = after['world']['pets'][f'1:{POCKET}']
    require(final['generation'] == request['expected_pet']['generation']
            and _equal(final['origin'], request['expected_pet']['origin'])
            and _equal(final['stats'], list(stats['stats'])) and final['synergy'] == stats['synergy']
            and final['equipment_items'][0] == final['equipment_durations'][0] == 0
            and _equal(after['world']['inventory']['pocket'].get(str(bag)), returned)
            and after['world']['player']['gold'] == gold, 'Current target/returned item/gold differs')
    lifecycle(after, raw_rows)
    require(type(events) is list and len(events) <= MAX_EVENTS, 'Finite actual event capture required')
    ev = [e for e in events if e.get('epoch') == before['epoch'] and type(e.get('id')) is int
          and before['last_event_id'] < e['id'] <= after['last_event_id']]
    require(all(a['id'] < b['id'] for a, b in zip(ev, ev[1:])), 'Actual unique ordered SSE required')
    progress = [e for e in ev if e['type'] == 'pet_equipment_operation'
                and (e.get('operation') or {}).get('request_id') == request['request_id']]
    previous = -1
    for event in progress:
        found = [i for i, stage in enumerate(stages) if _equal(stage, event['operation'])]
        require(len(found) == 1 and found[0] >= previous, 'Unexpected/regressing complete unequip progress SSE')
        previous = found[0]
    require(all(any(_equal(stage, e['operation']) for e in progress) for stage in stages[1:]),
            'All four actual progress receipts required')
    inventory_events = [e for e in ev if e['type'] == 'inventory_delta' and e.get('slot') == bag]
    require(len(inventory_events) == 1 and 'before' in inventory_events[0]
            and inventory_events[0]['before'] is None
            and _equal(inventory_events[0].get('item'), returned), 'Actual first-free returned85 SSE required')
    cursor = inventory_events[0]['id']; bindings = [inventory_events[0]]
    for i, op in enumerate((0xbc, 0x4c, 0xbc)):
        preceding = [e for e in progress if e['id'] > cursor and _equal(e['operation'], stages[i+1])]
        owner = [e for e in ev if e['type'] == 'owner_pets' and e.get('opcode') == op
                 and e.get('sequence') == sequences[i+1] and e.get('received_ms') == raw[i+1]['received_ms']
                 and _equal(e.get('pets'), owner_stages[i])]
        require(len(owner) == 1 and preceding and any(cursor < e['id'] < owner[0]['id'] for e in preceding),
                'Real owner event time/sequence/pets must follow prior complete receipt')
        cursor = owner[0]['id']; bindings.append(owner[0])
    final_events = [e for e in progress if e['id'] > cursor and _equal(e['operation'], actual)]
    require(final_events, 'Final matching confirmed unequip SSE required')
    return dict(receipt=deepcopy(actual), raw_packets=deepcopy(raw), sse_bindings=deepcopy(bindings),
                final_sse=deepcopy(final_events[-1]), ordered_raw_verified=True,
                absolute_rx_sequences_evidence='actual progress SSE and owner_pets.sequence; not raw ordinals',
                send_4D_evidence='guarded exact request + zone:send:77 delta1',
                raw_outbound_4D_captured=False, wire_transaction_id=False)


_TAP = '''binding=>{
 const live=worldPreview.live;if(window.t1137Tap)throw Error('Duplicate finite observer');
 const state={live,original:live.onEvent,epoch:binding.epoch,stream:live.generation,events:[],last:0,overflow:false};
 state.callback=function(e){
  if(live.epoch===state.epoch&&live.generation===state.stream){
   if(Number.isSafeInteger(e?.id))state.last=Math.max(state.last,e.id);
   if(e?.epoch===state.epoch&&['inventory_delta','owner_pets','pet_equipment_operation'].includes(e.type)){
    if(state.events.length>=4096)state.overflow=true;else state.events.push(JSON.parse(JSON.stringify(e)));
   }
  }
  return state.original.call(this,e);
 };window.t1137Tap=state;live.onEvent=state.callback;
}'''
_UNTAP = '''()=>{const s=window.t1137Tap;if(s&&s.live.onEvent===s.callback)s.live.onEvent=s.original;delete window.t1137Tap}'''


def run(owned, raw_path, raw_offset):
    """Return recovered before-close state; root performs normal/failed close."""
    x = owned
    require(callable(getattr(x, 'pet_equipment_boundary', None)), 'Root asset/identity/lease boundary required')
    require(not x.report.get('pet_equipment_started'), 'Already attempted; never replay finite flow')
    x.report['pet_equipment_started'] = True; x.save()
    start = time.monotonic(); p = x.page; posted = len(x.report['requests'])
    capture = lambda: packet_rows(raw_path, raw_offset, raw_path.stat().st_size)
    def boundary(stage, before, after):
        x.snapshot('pet_equipment_' + stage, after)
        require(time.monotonic()-start <= MAX_SECONDS and not x.report['errors'], 'Deadline/error; root cleanup only')
        require(x.pet_equipment_boundary(stage, before, after) is True, 'Root boundary rejected: ' + stage)
        require(time.monotonic()-start <= MAX_SECONDS and not x.report['errors'], 'Boundary expired; root cleanup only')
    def same(s, reference):
        current(s)
        require(all(_equal(s[k], reference[k]) for k in ('epoch', 'entry_generation', 'retry', 'transport'))
                and s['world']['player']['entity_id'] == reference['world']['player']['entity_id'],
                'Entry changed; no inferred business recovery')
    fresh = x.state(); boundary('fresh', None, fresh); selection(fresh); budget(fresh)
    x.report['pet_equipment_fresh_raw'] = entry_proof(capture(), fresh); x.save()
    x.panel('bag')
    def choose():
        p.locator('#pet-equipment-source').select_option(str(BAG))
        p.locator('#pet-equipment-target').select_option(str(POCKET))
        p.wait_for_function('()=>!document.getElementById("pet-equipment-confirm").disabled', timeout=5000)
    choose(); x.shot('pet-equipment-preview')
    p.locator('#pet-equipment-cancel').click()
    cancelled = x.state(); same(cancelled, fresh); budget(cancelled)
    require(len(x.report['requests']) == posted, 'Cancel must send zero POST')
    require(_equal(selection(cancelled), selection(fresh)), 'Cancel source/target changed')
    x.report['pet_equipment_cancel_zero_POST'] = True; boundary('cancelled', fresh, cancelled)
    p.evaluate(_TAP, {'epoch': fresh['epoch']})
    try:
        choose()
        before = x.state(); same(before, fresh); budget(before); body = selection(before)
        boundary('before_confirm', cancelled, before)
        x.click('#pet-equipment-confirm', PATH, body, fresh=True)
        require(len(x.report['requests']) == posted+1 and x.report['requests'][-1]['path'] == PATH,
                'Exactly one guarded equip POST required')
        body = deepcopy(x.report['requests'][-1]['body']); x.report['pet_equipment_body'] = body; x.save()
        result = x.wait(lambda s: s['epoch'] != before['epoch'] or
            (s.get('pet_equipment_operation') or {}).get('request_id') == body['request_id']
            and s['pet_equipment_operation']['status'] != 'pending', timeout=10)
        x.snapshot('pet_equipment_result', result); same(result, before)
        require((result.get('pet_equipment_operation') or {}).get('status') == 'confirmed',
                'Unknown/partial/rejected is not retryable and cannot use recovery as ACK')
        p.wait_for_function('rid=>window.t1137Tap?.events.some(e=>e.type==="pet_equipment_operation"&&e.operation?.request_id===rid&&e.operation.status==="confirmed")', arg=body['request_id'], timeout=5000)
        observed = p.evaluate('()=>{const s=window.t1137Tap;return {events:s.events,overflow:s.overflow,bound:s.live.onEvent===s.callback&&s.live.epoch===s.epoch&&s.live.generation===s.stream}}')
        require(observed['bound'] is True and observed['overflow'] is False
                and len(observed['events']) <= MAX_EVENTS, 'Observer changed or overflowed')
        x.report['pet_equipment_events'] = observed['events']; x.save()
        x.report['pet_equipment_proof'] = receipt_proof(before, result, body, capture(), observed['events']); x.save()
        boundary('confirmed', before, result); x.shot('pet-equipment-confirmed')
    finally:
        p.evaluate(_UNTAP)
    posted_reload = len(x.report['requests'])
    p.reload(wait_until='domcontentloaded')
    p.wait_for_function('()=>window.worldPreview?.live?.ready&&window.petEquipmentUI', timeout=20000)
    reloaded = x.state(); same(reloaded, result); budget(reloaded, equipped=True)
    require(len(x.report['requests']) == posted_reload
            and _equal(reloaded['pet_equipment_operation'], result['pet_equipment_operation']),
            'Hard reload must send zero POST and retain sealed receipt')
    x.report['pet_equipment_hard_reload_zero_POST'] = True; boundary('reloaded', result, reloaded)
    before_resync = x.state(); same(before_resync, reloaded); budget(before_resync, equipped=True)
    boundary('before_resync', reloaded, before_resync)
    offset = raw_path.stat().st_size
    x.write('/api/resync', dict(epoch=before_resync['epoch']),
            lambda: p.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})', before_resync['epoch']))
    recovered = x.wait(lambda s: complete(s) and s['epoch'] > before_resync['epoch'], timeout=60)
    current(recovered); budget(recovered)
    require(recovered['entry_generation'] > before_resync['entry_generation']
            and _equal(recovered['pet_equipment_operation'], dict(result['pet_equipment_operation'], prior_session=True))
            and recovered['pet_equipment_operations'] == [], 'Recovery is new entry/history only')
    x.report['pet_equipment_recovery_raw'] = entry_proof(packet_rows(raw_path, offset, raw_path.stat().st_size), recovered)
    boundary('recovered', before_resync, recovered)
    final = x.state(); same(final, recovered); budget(final)
    boundary('before_close', recovered, final)
    require([r['path'] for r in x.report['requests'][posted:]] == [PATH, '/api/resync'],
            'Exact one equip and one completed recovery path required')
    require(source_hashes(x.extra_sources) == x.source, 'Frozen execution source changed')
    x.report.update(pet_equipment_observed=True, selected_sql_verified=False,
                    normal_logout_owned_by_root=True); x.save()
    return final


def run_unequip(owned, raw_path, raw_offset):
    """Return recovered before-close state; root performs normal/failed close."""
    x = owned
    require(callable(getattr(x, 'pet_unequip_boundary', None)), 'Root asset/identity/lease boundary required')
    require(not x.report.get('pet_unequip_started'), 'Already attempted; never replay finite flow')
    x.report['pet_unequip_started'] = True; x.save()
    start = time.monotonic(); p = x.page; posted = len(x.report['requests'])
    capture = lambda: packet_rows(raw_path, raw_offset, raw_path.stat().st_size)
    def boundary(stage, before, after):
        x.snapshot('pet_unequip_' + stage, after)
        require(time.monotonic()-start <= MAX_SECONDS and not x.report['errors'], 'Deadline/error; root cleanup only')
        require(x.pet_unequip_boundary(stage, before, after) is True, 'Root boundary rejected: ' + stage)
        require(time.monotonic()-start <= MAX_SECONDS and not x.report['errors'], 'Boundary expired; root cleanup only')
    def same(s, reference):
        current(s)
        require(all(_equal(s[k], reference[k]) for k in ('epoch', 'entry_generation', 'retry', 'transport'))
                and s['world']['player']['entity_id'] == reference['world']['player']['entity_id'],
                'Entry changed; no inferred business recovery')
    fresh = x.state(); boundary('fresh', None, fresh); unequip_selection(fresh); budget(fresh)
    x.report['pet_unequip_fresh_raw'] = entry_proof(capture(), fresh); x.save()
    x.panel('bag')
    def choose():
        p.locator('#pet-unequip-source').select_option('5:0')
        p.wait_for_function('()=>!document.getElementById("pet-unequip-confirm").disabled', timeout=5000)
    choose(); x.shot('pet-unequip-preview')
    p.locator('#pet-unequip-cancel').click()
    cancelled = x.state(); same(cancelled, fresh); budget(cancelled)
    require(len(x.report['requests']) == posted, 'Cancel must send zero POST')
    require(_equal(unequip_selection(cancelled), unequip_selection(fresh)), 'Cancel source/target changed')
    x.report['pet_unequip_cancel_zero_POST'] = True; boundary('cancelled', fresh, cancelled)
    p.evaluate(_TAP, {'epoch': fresh['epoch']})
    try:
        choose()
        before = x.state(); same(before, fresh); budget(before); body = unequip_selection(before)
        boundary('before_confirm', cancelled, before)
        x.click('#pet-unequip-confirm', UNEQUIP_PATH, body, fresh=True)
        require(len(x.report['requests']) == posted+1 and x.report['requests'][-1]['path'] == UNEQUIP_PATH,
                'Exactly one guarded unequip POST required')
        body = deepcopy(x.report['requests'][-1]['body']); x.report['pet_unequip_body'] = body; x.save()
        result = x.wait(lambda s: s['epoch'] != before['epoch'] or
            (s.get('pet_unequip_operation') or {}).get('request_id') == body['request_id']
            and s['pet_unequip_operation']['status'] != 'pending', timeout=10)
        x.snapshot('pet_unequip_result', result); same(result, before)
        require((result.get('pet_unequip_operation') or {}).get('status') == 'confirmed',
                'Unknown/partial/rejected is not retryable and cannot use recovery as ACK')
        p.wait_for_function('rid=>window.t1137Tap?.events.some(e=>e.type==="pet_equipment_operation"&&e.operation?.request_id===rid&&e.operation.status==="confirmed")', arg=body['request_id'], timeout=5000)
        observed = p.evaluate('()=>{const s=window.t1137Tap;return {events:s.events,overflow:s.overflow,bound:s.live.onEvent===s.callback&&s.live.epoch===s.epoch&&s.live.generation===s.stream}}')
        require(observed['bound'] is True and observed['overflow'] is False
                and len(observed['events']) <= MAX_EVENTS, 'Observer changed or overflowed')
        x.report['pet_unequip_events'] = observed['events']; x.save()
        x.report['pet_unequip_proof'] = unequip_receipt_proof(before, result, body, capture(), observed['events']); x.save()
        boundary('confirmed', before, result); x.shot('pet-unequip-confirmed')
    finally:
        p.evaluate(_UNTAP)
    posted_reload = len(x.report['requests'])
    p.reload(wait_until='domcontentloaded')
    p.wait_for_function('()=>window.worldPreview?.live?.ready&&window.petUnequipUI', timeout=20000)
    reloaded = x.state(); same(reloaded, result); budget(reloaded, unequipped=True)
    require(len(x.report['requests']) == posted_reload
            and _equal(reloaded['pet_unequip_operation'], result['pet_unequip_operation']),
            'Hard reload must send zero POST and retain sealed receipt')
    x.report['pet_unequip_hard_reload_zero_POST'] = True; boundary('reloaded', result, reloaded)
    before_resync = x.state(); same(before_resync, reloaded); budget(before_resync, unequipped=True)
    boundary('before_resync', reloaded, before_resync)
    offset = raw_path.stat().st_size
    x.write('/api/resync', dict(epoch=before_resync['epoch']),
            lambda: p.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})', before_resync['epoch']))
    recovered = x.wait(lambda s: complete(s) and s['epoch'] > before_resync['epoch'], timeout=60)
    current(recovered); budget(recovered)
    require(recovered['entry_generation'] > before_resync['entry_generation']
            and _equal(recovered['pet_unequip_operation'], dict(result['pet_unequip_operation'], prior_session=True))
            and recovered['pet_unequip_operations'] == [], 'Recovery is new entry/history only')
    x.report['pet_unequip_recovery_raw'] = entry_proof(packet_rows(raw_path, offset, raw_path.stat().st_size), recovered)
    boundary('recovered', before_resync, recovered)
    final = x.state(); same(final, recovered); budget(final)
    boundary('before_close', recovered, final)
    require([r['path'] for r in x.report['requests'][posted:]] == [UNEQUIP_PATH, '/api/resync'],
            'Exact one unequip and one completed recovery path required')
    require(source_hashes(x.extra_sources) == x.source, 'Frozen execution source changed')
    x.report.update(pet_unequip_observed=True, selected_sql_verified=False,
                    normal_logout_owned_by_root=True); x.save()
    return final
