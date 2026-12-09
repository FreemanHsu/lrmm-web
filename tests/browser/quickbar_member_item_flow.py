"""T1052/T1103: bounded owner F1 potion for a root-authenticated OwnedSession.

Default slot0-owner3704 stays purchase-free. Explicit slot2-owner4376 may buy
one current NPC90 item for <=500GP, then uses one F1 and one confirmed recovery.

No CLI, browser, login, credentials, cleanup or retry. Root owns authentication,
lease/dispatch guards, RX archive and normal close, including all failure paths.
Required hook: quick_item_boundary(stage, before, after) must return True.
"""
from copy import deepcopy
import hashlib
import json
from math import isfinite

from live_owned_session import require, source_hashes, navigation, npc
from test_mp_consumable_live import complete, delayed_state, delayed_budget
from test_pet_heal_live import writes
from test_map113_live import assets
from test_fireball_live import differences
from test_self_effect_family_live import EXISTING_TIMERS

CHARACTER, SLOT, ITEM = 'arlen1707', 0, 3704
PATH = '/api/inventory/use-stat'
PROFILE = 'ordinary-character-stat-zero-delay-v1'
MAX_SECONDS = 180
FIELDS = {'slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'}
DEFAULT_MODE, DELAYED_MODE = 'slot0-owner3704', 'slot2-owner4376'


def mode_profile(mode):
    require(mode in (DEFAULT_MODE, DELAYED_MODE), 'Explicit reviewed owner-item mode required')
    delayed = mode == DELAYED_MODE
    return dict(profile_id='ordinary-character-stat-delayed-v1' if delayed else PROFILE,
                item=4376 if delayed else ITEM, target=3, quantity=1, stat_index=11 if delayed else 10,
                stat='mp' if delayed else 'hp', maximum_stat='max_mp' if delayed else 'max_hp',
                amount=20 if delayed else 65535, client_delay_ms=231 if delayed else 0)


def current(s, *, mode=DEFAULT_MODE):
    mode_profile(mode)
    require(complete(s) and s['connected'] and s['pending'] is None, 'Complete idle owned entry required')
    w, owner = s['world'], s['world']['player']
    require(owner['name'] == ('1707120702' if mode == DELAYED_MODE else CHARACTER)
            and type(owner['type']) is int and owner['type'] == 0 and owner.get('status', 0) == 0,
            'Fresh mode-specific owned identity required')
    require(not w['pickup_pending'] and not w['combat']['target'], 'Peaceful idle required')
    require(w.get('synthesis_techniques_complete') is True and isinstance(w.get('synthesis_techniques'), list)
            and isinstance(w['initial_sections'].get('0x44'), dict), 'Complete technique assets required')
    rows = [m for m in s['latest'] if m['slot'] == 0]
    require(len(rows) == 1 and rows[0]['position_valid'] is True and not rows[0].get('position_requires_resync')
            and (mode == DELAYED_MODE or rows[0]['cell'] == rows[0]['target']), 'Current authoritative owner required')
    if mode == DELAYED_MODE:
        delayed_state(s)
        require(len(s['latest']) == 1 and type(rows[0]['slot']) is int
                and type(rows[0]['generation']) is int and rows[0]['generation'] >= 0
                and len(w['pets']) == 6 and all(type(p['storage']) is int and p['storage'] == 1 for p in w['pets'].values()),
                'Only current owner actor0 and six pocket pets allowed')
    for key, p in [('owner', owner), *w['pets'].items()]:
        stats = p['stats']
        require(len(stats) == 14 and all(type(n) is int and 0 <= n <= 65535 for n in stats)
                and 0 <= stats[10] == p['hp'] <= stats[12] == p['max_hp'] and stats[11] <= stats[13],
                'Complete bounded owner/pet vitals required')
        if key == 'owner':
            require(stats[10] > 0, 'Living owner required')
        else:
            require(key == f"{p['storage']}:{p['slot']}" and p['stats_current'] is True
                    and type(p['generation']) is int and p['generation'] > 0, 'Current complete pet roster required')
    return rows[0]


def choose(s, *, mode=DEFAULT_MODE):
    current(s, mode=mode)
    expected = mode_profile(mode)
    profiles = [p for p in s['world'].get('consumable_capabilities', {}).get('profiles', []) if p.get('item') == expected['item']]
    require(len(profiles) == 1 and all(type(profiles[0].get(k)) is type(v) and profiles[0][k] == v
                                     for k, v in expected.items()), 'Exact current mode capability required')
    pocket = s['world']['inventory']['pocket']
    matches = [(k, r) for k, r in pocket.items() if r.get('item') == expected['item']]
    require(matches, 'No current source; stop without purchase or substitute')
    require(all(type(k) is str and k.isascii() and k.isdigit() and str(int(k)) == k for k, _ in matches),
            'Canonical pocket addresses required')
    key, item = min(matches, key=lambda pair: int(pair[0]))  # Never skip an ineligible first stack.
    require(set(item) == FIELDS and all(type(v) is int for v in item.values())
            and item['slot'] == int(key) and 0 <= item['slot'] < 80 and 1 <= item['count'] <= 999
            and all(item[k] == 0 for k in FIELDS - {'slot', 'item', 'count'}), 'First source stack is not ordinary; stop')
    return deepcopy(item)


def after_item(item):
    return dict(item, count=item['count'] - 1) if item['count'] > 1 else None


def packet_rows(raw, offset, end):
    require(raw.is_file() and not raw.is_symlink() and type(offset) is int and type(end) is int
            and 0 <= offset <= end <= raw.stat().st_size and end - offset <= 8 * 1024 * 1024,
            'Bounded untruncated RX capture required')
    with raw.open('rb') as f:
        f.seek(offset); data = f.read(end - offset)
    require(not data or data.endswith(b'\n'), 'RX observation boundary incomplete; sampling failure, not product proof')
    return [json.loads(line) for line in data.splitlines()]


def entry_proof(rows, s, *, mode=DEFAULT_MODE):
    mode_profile(mode)
    from entry import map_entry
    from gameplay import inventory_entry
    packets = [bytes.fromhex(r['data']) for r in rows if r['epoch'] == s['epoch'] and 'data' in r
               and r['received_ms'] <= s['bridge_ms']]
    entries = [map_entry(p, 0) for p in packets if p[0] == 0x66]
    require(len(entries) == 1, 'One fresh actual66 required')
    p, w = entries[0]['player'], s['world']
    require(entries[0]['map'] == w['map'] and p['name'] == ('1707120702' if mode == DELAYED_MODE else CHARACTER) and p['type'] == 0
            and p['entity_id'] == w['player']['entity_id'], 'Actual66 identity differs')
    require([inventory_entry(p) for p in packets if p[0] == 0x68] == [w['inventory']], 'Fresh full68 differs')
    observed = sorted(p[1:].hex() for p in packets if p[0] == 0x67)
    require(observed == sorted(p['record_hex'] for p in w['pets'].values()), 'Every fresh full67 required')
    if mode == DELAYED_MODE:
        from quest_state import parse_quest_snapshot
        require([parse_quest_snapshot(v) for v in packets if v[0] == 0x43] == [w['quests']], 'Fresh actual43 quests differ')
        require([dict(bytes=len(v)-1, payload_hex=v[1:].hex()) for v in packets if v[0] == 0x44]
                == [w['initial_sections']['0x44']], 'Fresh actual44 section differs')
    require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Entry sent unexpected business')
    return dict(epoch=s['epoch'], owner66=p, pets67=len(observed), full68=True)


def asset_observation(initial, previous, s, item, *, consumed, max_seconds=MAX_SECONDS,
                      mode=DEFAULT_MODE, bought=0, spent=0):
    """Reuse the complete stable asset projection; separately retain all vitals.

    Pet HP/MP changes are observations, never a persistence pass. Cross-entry
    active-pet decreases are known unresolved debt, not a new F-key defect.
    All non-vital assets, raw opaque pet bytes and pocket pet vitals stay exact;
    only evidenced inventory/packet timers and active543 three3709 may vary.
    """
    current(s, mode=mode)
    require(type(bought) is int and type(spent) is int and
            ((bought == spent == 0) or (mode == DELAYED_MODE and bought == 1 and 0 < spent <= 500)),
            'Only one bounded delayed-item purchase allowed')
    require(type(max_seconds) is int and 0 < max_seconds <= 3600, 'Finite explicit observation cap required')
    stamps = [q['bridge_ms'] for q in (initial, previous, s)]
    require(all(type(v) in (int, float) and isfinite(v) for v in stamps)
            and stamps[0] <= stamps[1] <= stamps[2] and stamps[2] - stamps[0] <= max_seconds * 1000,
            'Finite monotonic observation window required')
    a, b = assets(initial['world']), assets(s['world'])
    if bought:
        require(item['item'] == 4376 and item['count'] == 1
                and str(item['slot']) not in a['inventory']['pocket'], 'New single item must occupy original empty slot')
        a['inventory']['pocket'][str(item['slot'])] = deepcopy(item)
        a['player']['gold'] -= spent
    evidence = dict(vitals=[], pet_raw_changes=[], timers=[], pet_equipment_timers=[],
                    protected_differences=[], vital_persistence_verified=False)
    if consumed:
        if after_item(item) is None: del a['inventory']['pocket'][str(item['slot'])]
        else: a['inventory']['pocket'][str(item['slot'])] = after_item(item)
    for group, rows in b['inventory'].items():
        for slot, row in rows.items():
            old = a['inventory'][group].get(slot)
            if old is None or old['duration'] == row['duration']: continue
            prior = previous['world']['inventory'][group].get(slot)
            require(prior is not None and (group, old['item']) in EXISTING_TIMERS
                    and type(row['duration']) is int and 0 < row['duration'] <= prior['duration'] <= old['duration']
                    and old['duration'] - row['duration'] <= (stamps[2] - stamps[0]) / 1000 + 5,
                    'Unknown or unbounded inventory timer change')
            evidence['timers'].append(dict(group=group, slot=slot, before=old['duration'], after=row['duration']))
            row['duration'] = old['duration']
    require(a['pets'].keys() == b['pets'].keys(), 'Pet roster changed')
    for key in ['owner', *a['pets']]:
        old = initial['world']['player'] if key == 'owner' else initial['world']['pets'][key]
        prev = previous['world']['player'] if key == 'owner' else previous['world']['pets'][key]
        now = s['world']['player'] if key == 'owner' else s['world']['pets'][key]
        evidence['vitals'].append(dict(actor=key, initial=old['stats'][10:14], previous=prev['stats'][10:14],
            current=now['stats'][10:14], cross_entry=previous['epoch'] != s['epoch'],
            decreased=any(now['stats'][i] < prev['stats'][i] for i in (10, 11))))
        if key == 'owner' or old['storage'] == 0:
            left = a['player'] if key == 'owner' else a['pets'][key]
            right = b['player'] if key == 'owner' else b['pets'][key]
            right['stats'][10:12] = left['stats'][10:12]
            for alias in ('hp', 'mp'):
                if alias in left: right[alias] = left[alias]
        if key == 'owner':
            require(all(now['stats'][i] >= prev['stats'][i] for i in (10, 11)), 'Owner vitals unexpectedly decreased')
            continue
        if previous['epoch'] == s['epoch']:
            require(prev['generation'] == now['generation'] and prev['record_hex'] == now['record_hex'],
                    'Same-entry pet generation or origin changed')
        oldraw, newraw = bytes.fromhex(old['record_hex']), bytes.fromhex(now['record_hex'])
        require(len(oldraw) == len(newraw) == 120 and hashlib.sha256(newraw).hexdigest() == now['raw_hash'],
                'Complete original pet record/hash required')
        changed = [i for i, pair in enumerate(zip(oldraw, newraw)) if pair[0] != pair[1]]
        allowed = set(range(96, 100)) | (set(range(82, 86)) if old['storage'] == 0 else set())
        # T930/T937 existing narrow profile: fresh67 may expose elapsed seconds
        # for active slot0/resource543's three3709. This is not a save assertion.
        durations = [pet['equipment_durations'] for pet in (old, prev, now)]
        if not durations[0] == durations[1] == durations[2]:
            raws = [bytes.fromhex(pet['record_hex']) for pet in (old, prev, now)]
            require(key == '0:0' and all(pet['storage'] == 0 and pet['slot'] == 0
                    and type(pet['resource']) is int and pet['resource'] == 543
                    and type(pet['equipment_slots']) is int and pet['equipment_slots'] == 3
                    and pet['equipment_items'] == [3709, 3709, 3709]
                    and all(type(v) is int for v in pet['equipment_items'])
                    and len(pet['equipment_durations']) == 3 for pet in (old, prev, now))
                    and (previous['epoch'] != s['epoch'] or (s['epoch'] != initial['epoch']
                         and durations[1] == durations[2] and raws[1] == raws[2])),
                    'Unreviewed pet equipment clock profile')
            for pet, raw in zip((old, prev, now), raws):
                require(len(raw) == 120 and raw[:2] == b'\x00\x00' and raw[101] == 3
                        and hashlib.sha256(raw).hexdigest() == pet['raw_hash']
                        and pet['origin']['record_hex'] == pet['record_hex']
                        and pet['origin']['raw_hash'] == pet['raw_hash'], 'Pet equipment origin differs')
            for slot, (start, recent, value) in enumerate(zip(*durations)):
                offset = 104 + 6 * slot
                require(all(type(v) is int for v in (start, recent, value))
                        and 0 < value <= recent <= start <= 0xffffffff
                        and start - value <= (stamps[2] - stamps[0]) / 1000 + 5
                        and recent - value <= (stamps[2] - stamps[1]) / 1000 + 5
                        and all(int.from_bytes(raw[offset-2:offset], 'little') == 3709
                                and int.from_bytes(raw[offset:offset+4], 'little') == duration
                                for raw, duration in zip(raws, (start, recent, value))),
                        'Unexpected pet equipment duration or complete67 mismatch')
                if value != start:
                    allowed.update(range(offset, offset + 4))
                    evidence['pet_equipment_timers'].append(dict(actor=key, slot=slot, item=3709,
                        initial=start, previous=recent, current=value, raw_offset=offset,
                        initial_raw_hash=old['raw_hash'], current_raw_hash=now['raw_hash'],
                        classification='cross_entry_pet_equipment_seconds_observed_not_save_verified'))
            b['pets'][key]['equipment_durations'] = deepcopy(old['equipment_durations'])
        require(set(changed) <= allowed, 'Non-vital opaque pet bytes changed')
        if changed: evidence['pet_raw_changes'].append(dict(actor=key, offsets=changed,
            before=old['record_hex'], after=now['record_hex'], classification='observed_not_save_verified'))
    evidence['protected_differences'] = differences(a, b)
    return evidence


def receipt_proof(before, s, body, rows, *, mode=DEFAULT_MODE):
    from gameplay import inventory_delta
    profile = mode_profile(mode); index = profile['stat_index']
    item = body['expected']; stats = before['world']['player']['stats']
    maximum = min(stats[index] + profile['amount'], stats[index + 2]) if mode == DELAYED_MODE else stats[12]
    op = s['world'].get('inventory_operation') or {}
    require(s['epoch'] == before['epoch'] == body['epoch'] and op.get('status') == 'confirmed'
            and not op.get('prior_session') and op.get('kind') == 'use_stat'
            and op.get('request_id') == body['request_id'] and op.get('source_slot') == item['slot']
            and op.get('item') == item and op.get('profile_id') == profile['profile_id'] and op.get('stat_index') == index
            and op.get('stat') == profile['stat'] and op.get('observed') == dict(source=True, stat=True, value=maximum),
            'Current exact source85/ownerBD two-evidence receipt required')
    packets = [bytes.fromhex(r['data']) for r in rows if r['epoch'] == before['epoch'] and 'data' in r
               and before['bridge_ms'] <= r['received_ms'] <= s['bridge_ms']]
    updates = [inventory_delta(p) for p in packets if p[0] == 0x85]
    require(updates == [(item['slot'], after_item(item))], 'Unique complete source85 decrement required')
    bd = bytes((0xbd, 3, index)) + maximum.to_bytes(2, 'little')
    require(bd in packets and s['world']['player']['stats'][index] == maximum, 'Actual matching ownerBD required')
    expected = writes(before); expected['zone:send:132'] = expected.get('zone:send:132', 0) + 1
    require(writes(s) == expected, 'Exactly one84; no other business writes')
    return dict(receipt=deepcopy(op), source85=[p.hex() for p in packets if p[0] == 0x85],
        owner_bd=[p.hex() for p in packets if len(p) == 5 and p[:3] == bytes((0xbd, 3, index))],
        send84=dict(evidence='guarded exact HTTP intent plus zone:send:132 count delta=1',
                    raw84_captured=False, source_slot=item['slot'], target=3),
        causal_transaction_id_on_wire=False)


def delayed_ready(s):
    """Backend projection is sampled fresh; absence of an item key means no entry."""
    current(s, mode=DELAYED_MODE)
    delay = delayed_state(s)
    require(max(delay['blocked_ms'], delay['capacity_remaining_ms'],
                delay['remaining_ms'].get('4376', 0)) == 0, 'Current shared delay is not zero')


def owner_vital_window(rows, initial, final):
    """Keep every actual owner vital transition, including after the receipt froze."""
    from entry import map_entry
    values = list(initial['world']['player']['stats'][10:12]); observations = []
    for row in rows:
        if not (initial['epoch'] <= row['epoch'] <= final['epoch'] and
                initial['bridge_ms'] < row['received_ms'] <= final['bridge_ms']):
            continue
        packet = bytes.fromhex(row['data']); changes = []
        if len(packet) == 5 and packet[:2] == b'\xbd\x03' and packet[2] in (10, 11):
            changes = [(packet[2]-10, int.from_bytes(packet[3:], 'little'))]
        elif packet[0] == 0x66:
            owner = map_entry(packet, 0)['player']
            require(owner['name'] == '1707120702' and owner['type'] == 0, 'Recovered actual66 owner changed')
            changes = list(enumerate(owner['stats'][10:12]))
        for index, value in changes:
            observations.append(dict(epoch=row['epoch'], received_ms=row['received_ms'], stat=index+10,
                                     before=values[index], after=value, decreased=value < values[index]))
            values[index] = value
    end = final['world']['player']['stats'][10:12]
    require(values == end, 'Final owner vitals lack complete actual raw projection')
    return dict(observations=observations, decreases=[r for r in observations if r['decreased']])


def purchase_plan(s):
    current(s, mode=DELAYED_MODE)
    c = s['shop_session']['catalog']; pocket = s['world']['inventory']['pocket']
    require(not any(r.get('item') == 4376 for r in pocket.values()), 'Existing source forbids purchase')
    require(type(c['mode']) is int and c['mode'] == 0 and type(c['tax_ratio']) is int and c['tax_ratio'] == 100
            and type(c['revision']) is int and c['revision'] > 0 and c['resource'] == 90
            and type(c['npc']) is int and 0 <= c['npc'] < 64 and type(c['request_id']) is str and c['request_id'],
            'Fresh ordinary catalog identity required')
    rows = [r for r in c['items'] if r.get('kind') == 2 and r.get('resource') == 4376]
    require(len(rows) == 1, 'Unique fresh4376 shop row required')
    row = rows[0]
    require(set(row) == {'slot', 'kind', 'resource', 'base_price'} and all(type(v) is int for v in row.values())
            and 0 <= row['slot'] < len(c['items']) and c['items'][row['slot']] == row
            and 0 < row['base_price'] <= 500 and type(s['world']['player']['gold']) is int
            and s['world']['player']['gold'] >= row['base_price'], 'Single purchase exceeds current price/balance budget')
    profile = s['shop_capabilities']['90']['purchase_profiles']['4376']
    require(profile['item'] == 4376 and type(profile['item']) is int and profile['profile_id'] == 'ordinary-4376-v1'
            and type(profile['max_count']) is int and profile['max_count'] == 999
            and profile['generation'] == 'ordinary-zero-v1', 'Fresh ordinary purchase capability required')
    require(all(type(k) is str and k == str(r['slot']) and type(r['slot']) is int
                and 0 <= r['slot'] < 80 for k, r in pocket.items()), 'Complete canonical pocket required')
    slots = [i for i in range(80) if str(i) not in pocket]
    require(slots, 'Fresh empty pocket slot required')
    item = dict(slot=slots[0], item=4376, count=1, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
    expected = dict(kind=2, resource=4376, base_price=row['base_price'], tax_ratio=100,
                    quantity=1, total=row['base_price'], profile_id=profile['profile_id'])
    return deepcopy(row), item, expected


def window_packets(rows, before, after):
    require(before['epoch'] == after['epoch'], 'No old-entry evidence adoption')
    return [bytes.fromhex(r['data']) for r in rows if r['epoch'] == before['epoch'] and 'data' in r
            and before['bridge_ms'] <= r['received_ms'] <= after['bridge_ms']]


def purchase_proof(before, after, body, rows, item):
    from gameplay import inventory_delta
    from shop import gold_update
    row, expected_item, expected = purchase_plan(before)
    require(item == expected_item and body['epoch'] == before['epoch'] == after['epoch']
            and body['expected'] == expected and body['slot'] == row['slot']
            and body['revision'] == before['shop_session']['catalog']['revision']
            and body['npc_key'] == '5:' + str(before['shop_session']['catalog']['npc'])
            and body['expected_resource'] == 90, 'Exact fresh single-row purchase intent required')
    op = after['world'].get('shop_operation') or {}; gold = before['world']['player']['gold']
    fields = dict(kind='shop_purchase', request_id=body['request_id'], epoch=before['epoch'], status='confirmed',
                  item=4376, quantity=1, unit_price=expected['base_price'], total_price=expected['total'],
                  profile_id=expected['profile_id'], gold_before=gold, expected_gold_after=gold-expected['total'],
                  inventory_observed=True, gold_observed=True, gold_received=True, slot=item['slot'],
                  npc_key=body['npc_key'], npc_resource=90, catalog_revision=body['revision'], catalog_slot=body['slot'])
    require(not op.get('prior_session') and all(type(op.get(k)) is type(v) and op[k] == v for k, v in fields.items()),
            'Current exact purchase85/BE confirmed receipt required')
    packets = window_packets(rows, before, after)
    require([inventory_delta(p) for p in packets if p[0] == 0x85] == [(item['slot'], item)]
            and [gold_update(p) for p in packets if p[0] == 0xbe] == [gold-expected['total']],
            'Unique actual purchase85 and absoluteBE required')
    require(after['world']['inventory']['pocket'].get(str(item['slot'])) == item
            and after['world']['player']['gold'] == gold-expected['total'], 'Purchase projection differs')
    counts = writes(before); counts['zone:send:157'] = counts.get('zone:send:157', 0) + 1
    require(writes(after) == counts, 'Only one9D purchase write permitted')
    return dict(receipt=deepcopy(op), source85=[p.hex() for p in packets if p[0] == 0x85],
                goldBE=[p.hex() for p in packets if p[0] == 0xbe], raw9D_captured=False)


def normal_selection(p):
    return p.evaluate('()=>({selection:memberSelectionUI.snapshot(),binding:quickbarIntegration.ui.bindings[0],page:quickbarIntegration.ui.page})')


def check_selection(selection, s, *, mode=DEFAULT_MODE, frozen=None):
    owner = current(s, mode=mode)
    value = selection['selection']
    require(value['actors'] == [dict(slot=0, generation=owner['generation'])]
            and value['epoch'] == s['epoch'] and value['entry_generation'] == s['entry_generation']
            and selection['binding'] == dict(kind='item', id=mode_profile(mode)['item'], caster=0)
            and selection['page'] == 0, 'Normal Digit1 must select unique current owner and F1 binding')
    if mode == DELAYED_MODE:
        require(type(value['revision']) is int and value['revision'] >= 0
                and value['mode'] in ('single', 'subset', 'all') and type(value['epoch']) is int
                and type(value['entry_generation']) is int and all(type(v) is int for v in value['actors'][0].values())
                and (frozen is None or frozen == selection), 'Selected member revision or binding changed')


def acquire_delayed(x, raw, fresh, observe, same_entry):
    """Optional buy-one bridge using the existing navigation and ordinary shop UI."""
    from shop import shop_catalog
    p = x.page; moves = 0; counts = fresh['packet_counts']
    p.wait_for_function('()=>worldPreview.live.ready&&window.shopUI&&shopUI.world===gameplay.world')
    x.panel('minimap')
    for attempt in range(13):
        s = x.state(); same_entry(s); observe('quick_item_approach_' + str(attempt), s, False)
        try:
            merchant = npc(s, 90, near=True)
        except AssertionError:
            require(attempt < 12, 'Approach limit reached; no thirteenth move')
        else:
            break
        visible = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == 90]
        require(len(visible) <= 1, 'Ambiguous current merchant')
        target = npc(s, 90) if visible else {'cell': [100, 104]}  # Hint only; opening requires fresh npc().
        pacing = navigation(s, target, pacing=True)
        if pacing['remaining_ms']:
            p.wait_for_timeout(pacing['remaining_ms'] + 250)
            s = x.state(); same_entry(s); observe('quick_item_paced_' + str(attempt), s, False)
            visible = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == 90]
            require(len(visible) <= 1, 'Ambiguous current merchant after pacing')
            target = npc(s, 90) if visible else target
        plan = navigation(s, target)
        require(x.quick_item_boundary('before_move', fresh, s) is True, 'Root move boundary rejected')
        body = dict(epoch=s['epoch'], actors=[dict(slot=0, generation=current(s, mode=DELAYED_MODE)['generation'], target=plan['target'])])
        # Original move body has no UI UUID; request_id is returned by the gateway.
        reply = x.write('/api/move', body, lambda: p.evaluate('t=>worldPreview.live.move([t])', plan['target']))
        after = x.wait(lambda q: q['epoch'] != fresh['epoch'] or q['pending'] is None
                       and q['latest'][0].get('request_id') == reply['request_id'], timeout=8)
        same_entry(after); observe('quick_item_move_' + str(attempt), after, False)
        require(after['latest'][0]['target'] == plan['target'] and after['latest'][0]['position_valid'], 'Actual motion response missing')
        moves += 1; delayed_budget(counts, after, moves=moves)
        require(x.quick_item_boundary('after_move', s, after) is True, 'Root movement result rejected')
    x.panel('shop'); s = x.state(); same_entry(s); observe('quick_item_before_open', s, False)
    merchant = npc(s, 90, near=True)
    p.locator('#shop-list').select_option(merchant['key'])
    require(x.quick_item_boundary('before_open', fresh, s) is True, 'Root shop boundary rejected')
    offset = raw.stat().st_size
    x.click('#shop-open', '/api/shop/open', dict(epoch=s['epoch'], npc_key=merchant['key'], expected_resource=90), fresh=True)
    catalog_state = x.wait(lambda q: q['epoch'] != fresh['epoch'] or (q.get('shop_session') or {}).get('catalog') is not None)
    same_entry(catalog_state); observe('quick_item_catalog', catalog_state, False)
    c = catalog_state['shop_session']['catalog']; row, item, expected = purchase_plan(catalog_state)
    require(c['npc'] == merchant['id'], 'Catalog merchant changed')
    packets = window_packets(packet_rows(raw, offset, raw.stat().st_size), s, catalog_state)
    require([shop_catalog(v) for v in packets if v[0] == 0x9c] == [{k: c[k] for k in ('npc', 'mode', 'tax_ratio', 'items')}],
            'Fresh actual9C catalog differs')
    delayed_budget(counts, catalog_state, moves=moves, opened=1)
    require(x.quick_item_boundary('after_open', s, catalog_state) is True, 'Root catalog boundary rejected')
    p.wait_for_function('()=>!!shopUI.flow.catalog&&!shopUI.busy')
    def select():
        p.locator('#shop-items > div').nth(row['slot']).get_by_role('button', name='选择购买', exact=True).click()
        p.locator('#shop-buy-quantity').fill('1')
    select(); posted = len(x.report['requests']); x.shot('quick-item-purchase-preview')
    p.locator('#shop-buy-cancel').click()
    require(len(x.report['requests']) == posted, 'Purchase cancel issued POST')
    x.report['purchase_cancel_zero_POST'] = True; select()
    offset = raw.stat().st_size
    before = x.state(); same_entry(before); observe('quick_item_before_buy', before, False)
    require(before['shop_session']['catalog'] == c and purchase_plan(before) == (row, item, expected)
            and npc(before, 90, near=True)['key'] == merchant['key'], 'Catalog/source/empty slot changed before buy')
    require(x.quick_item_boundary('before_buy', catalog_state, before) is True, 'Root purchase boundary rejected')
    intent = dict(epoch=before['epoch'], npc_key=merchant['key'], expected_resource=90, revision=c['revision'], slot=row['slot'], expected=expected)
    x.click('#shop-buy-confirm', '/api/shop/buy', intent, fresh=True)
    body = deepcopy(x.report['requests'][-1]['body'])
    after = x.wait(lambda q: q['epoch'] != before['epoch'] or
                   ((q.get('world') or {}).get('shop_operation') or {}).get('request_id') == body['request_id']
                   and ((q.get('world') or {}).get('shop_operation') or {}).get('status') != 'pending')
    x.snapshot('quick_item_purchase_result', after); same_entry(after)
    x.report['purchase_proof'] = purchase_proof(before, after, body, packet_rows(raw, offset, raw.stat().st_size), item); x.save()
    observe('quick_item_purchased_assets', after, False, purchase=(item, expected['total']))
    delayed_budget(counts, after, moves=moves, opened=1, bought=1)
    require(x.quick_item_boundary('after_buy', before, after) is True, 'Root purchase result rejected')
    p.wait_for_function('()=>shopUI.purchase?.status==="confirmed"')
    x.click('#shop-close', '/api/shop/close', dict(epoch=after['epoch'], request_id=c['request_id']))
    closed = x.state(); same_entry(closed); observe('quick_item_shop_closed', closed, False)
    require(writes(closed) == writes(after), 'Shop close sent unexpected zone write')
    require(x.quick_item_boundary('after_shop_close', after, closed) is True, 'Root shop close boundary rejected')
    return moves


def run(x, raw, entry_offset, *, mode=DEFAULT_MODE):
    """Called after root's mode-specific authenticated selection; root owns close.

    entry_offset is captured by root BEFORE login. One post-confirmation resync
    observes restored assets and zero replay; it is not used to retry an action.
    """
    require(callable(getattr(x, 'quick_item_boundary', None)), 'Root ownership/lease boundary hook required')
    profile = mode_profile(mode); delayed = mode == DELAYED_MODE
    require(not x.report.get('quick_item_started'), 'Finite flow already started; no retry')
    x.report['quick_item_started'] = True; x.save()
    p = x.page
    fresh = x.snapshot('quick_item_fresh')
    require(x.quick_item_boundary('fresh', None, fresh) is True, 'Root fresh boundary rejected')
    current(fresh, mode=mode)
    have_source = any(r.get('item') == profile['item'] for r in fresh['world']['inventory']['pocket'].values())
    item = choose(fresh, mode=mode) if have_source or not delayed else None
    bought = spent = moves = 0
    x.report.update(target_item=deepcopy(item), quantity_used_budget=1, quantity_bought=0,
        quick_item_mode=mode, maximum_gp=500 if delayed and not have_source else 0,
        raw_capture_rx_only=True, vital_persistence_verified=False)
    x.report['fresh_raw'] = entry_proof(packet_rows(raw, entry_offset, raw.stat().st_size), fresh, mode=mode)
    start_requests = len(x.report['requests']); previous = fresh
    def observe(label, s, consumed, *, purchase=None):
        nonlocal previous, item, bought, spent
        if purchase is not None:
            require(delayed and item is None and bought == spent == 0, 'One purchase adoption only')
            item, spent = deepcopy(purchase); bought = 1
            x.report.update(target_item=deepcopy(item), quantity_bought=1, total_price=spent)
        x.snapshot(label, s)
        observation = asset_observation(fresh, previous, s, item, consumed=consumed,
            mode=mode, bought=bought, spent=spent, max_seconds=600 if delayed else MAX_SECONDS)
        if delayed:
            observation['owner_wire_vitals'] = owner_vital_window(packet_rows(raw, entry_offset, raw.stat().st_size), fresh, s)
        x.report.setdefault('quick_item_asset_observations', []).append(dict(label=label, **observation)); x.save()
        require(not observation['protected_differences'], 'Protected non-vital asset change; inspect saved differences')
        require(not delayed or not observation['owner_wire_vitals']['decreases'], 'Actual owner vitals decreased; stop without retry')
        previous = s
    def same_entry(s):
        require(s['epoch'] == fresh['epoch'] and s['entry_generation'] == fresh['entry_generation']
                and s['world']['player']['entity_id'] == fresh['world']['player']['entity_id']
                and (not delayed or all(s[k] == fresh[k] for k in ('retry', 'transport'))), 'Unexpected entry change')
    p.wait_for_function('()=>worldPreview.live.ready&&window.memberSelectionUI&&window.quickbarIntegration&&gameplay.world===worldPreview.liveWorld')
    if delayed and item is None:
        moves = acquire_delayed(x, raw, fresh, observe, same_entry)
    p.locator('#quickbar-source').select_option(f"item:{profile['item']}:0")
    p.locator('#quickbar-target').select_option('0')
    p.locator('#quickbar-bind').click(); p.locator('#quickbar-bind').blur()
    p.keyboard.press('1')  # Normal Digit1 selection, not a direct member model mutation.
    selection = normal_selection(p)
    selected_state = x.state() if delayed else fresh
    check_selection(selection, selected_state, mode=mode)
    x.report['normal_selection'] = selection; x.save()
    if delayed:
        same_entry(selected_state); observe('quick_item_selected_assets', selected_state, False)
        posted = len(x.report['requests'])
        p.locator('[data-quickbar-slot="0"]').click()
        x.shot('quick-item-pointer-preview'); p.locator('#inventory-cancel').click()
        require(len(x.report['requests']) == posted, 'Pointer preview/cancel issued POST')
        x.report['pointer_cancel_zero_POST'] = True
        p.locator('#inventory-cancel').blur()
        p.wait_for_function('pr=>gameplay.consumableDelayRemaining(pr)===0', arg=profile, timeout=5000)
    offset = raw.stat().st_size
    before = x.state(); same_entry(before); observe('quick_item_before_use', before, False)
    require(choose(before, mode=mode) == item, 'Fresh first source changed')
    if delayed:
        delayed_ready(before)
        delayed_budget(fresh['packet_counts'], before, moves=moves, opened=bought, bought=bought)
        check_selection(normal_selection(p), before, mode=mode, frozen=selection)
        require(p.evaluate('pr=>gameplay.consumableDelayRemaining(pr)', profile) == 0, 'Normal shared delay no longer zero')
    else:
        require(writes(before) == writes(fresh), 'No-write budget changed')
    require(x.quick_item_boundary('before_use', fresh, before) is True, 'Root use boundary rejected')
    if delayed:
        p.evaluate('''() => {
            const original = gameplay.event;
            window.t1103DelayObserved = [];
            gameplay.event = function(event, ...args) {
                if (event.type === 'consumable_delay_state' && t1103DelayObserved.length < 20)
                    t1103DelayObserved.push(structuredClone(event));
                return original.call(this, event, ...args);
            };
            window.t1103RestoreDelayObserver = () => { gameplay.event = original; };
        }''')
    try:
        x.write(PATH, dict(epoch=before['epoch'], source_slot=item['slot'], expected=item),
            lambda: p.keyboard.press('F1'), fresh=True)
        body = deepcopy(x.report['requests'][-1]['body'])
        result = x.wait(lambda s: s['epoch'] != before['epoch'] or
            ((s.get('world') or {}).get('inventory_operation') or {}).get('request_id') == body['request_id']
            and ((s.get('world') or {}).get('inventory_operation') or {}).get('status') != 'pending')
        x.snapshot('quick_item_result', result)
        same_entry(result)
        x.report['quick_item_proof'] = receipt_proof(before, result, body, packet_rows(raw, offset, raw.stat().st_size), mode=mode); x.save()
        if delayed:
            # Observational wait only: missing a 231ms event is a debt, never a retry.
            p.wait_for_timeout(3000)
            events = p.evaluate('()=>t1103DelayObserved')
            seen = any(e.get('epoch') == before['epoch'] and (e.get('state') or {}).get('profile_id') == 'same-item-client-delay-v1'
                       and type((e['state'].get('remaining_ms') or {}).get('4376')) is int
                       and 0 < e['state']['remaining_ms']['4376'] <= 232 for e in events)
            x.report.update(delay_events=events, delay_registration_observed=seen,
                            delay_observation_debt=None if seen else 'Positive231ms registration not captured; no repeat consumption')
    finally:
        if delayed:
            p.evaluate('()=>window.t1103RestoreDelayObserver?.()')
    observe('quick_item_confirmed_assets', result, True)
    require(x.quick_item_boundary('after_use', before, result) is True, 'Root result boundary rejected')
    p.wait_for_function('id=>gameplay.world?.inventory_operation?.request_id===id&&gameplay.world.inventory_operation.status==="confirmed"&&!gameplay.statItemBusy', arg=body['request_id'])
    x.panel('bag'); x.shot('quick-item-confirmed')
    posted = len(x.report['requests']); p.reload(wait_until='domcontentloaded')
    p.wait_for_function('()=>window.worldPreview?.live?.ready&&window.gameplay?.world&&window.quickbarIntegration')
    reload = x.state(); same_entry(reload); observe('quick_item_hard_reload', reload, True)
    require(len(x.report['requests']) == posted and writes(reload) == writes(result)
            and reload['world']['inventory_operation'] == result['world']['inventory_operation'], 'Reload wrote or changed receipt')
    require(p.evaluate('()=>JSON.stringify(quickbarIntegration.ui.bindings[0])') == json.dumps(dict(kind='item', id=profile['item'], caster=0), separators=(',', ':')),
            'Normal persistent binding differs after reload')
    x.report['hard_reload_zero_POST'] = True
    require(x.quick_item_boundary('after_reload', result, reload) is True, 'Root reload boundary rejected')
    before_resync = x.state(); same_entry(before_resync); observe('quick_item_before_resync', before_resync, True)
    require(x.quick_item_boundary('before_resync', reload, before_resync) is True, 'Root recovery boundary rejected')
    offset = raw.stat().st_size
    x.write('/api/resync', dict(epoch=before_resync['epoch']),
            lambda: p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', before_resync['epoch']))
    recovered = x.wait(lambda s: complete(s) and s['epoch'] > before_resync['epoch'], timeout=60)
    x.snapshot('quick_item_recovered', recovered)
    require(x.quick_item_boundary('recovered', before_resync, recovered) is True, 'Root recovery ownership rejected')
    observe('quick_item_recovered_assets', recovered, True)
    x.report['recovery_raw'] = entry_proof(packet_rows(raw, offset, raw.stat().st_size), recovered, mode=mode)
    final = x.state(); observe('quick_item_before_close', final, True)
    require(final['epoch'] == recovered['epoch'] and writes(final) == writes(recovered), 'Unexpected final entry or replay')
    require(x.quick_item_boundary('before_close', recovered, final) is True, 'Root close boundary rejected')
    expected_paths = (['/api/move'] * moves + ['/api/shop/open', '/api/shop/buy', '/api/shop/close'] if bought else []) + [PATH, '/api/resync']
    require([r['path'] for r in x.report['requests'][start_requests:]] == expected_paths, 'Bounded purchase/use/recovery sequence required')
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error or source drift')
    x.report.update(quick_item_observed=True, protected_non_vital_assets_verified=True,
        vital_persistence_verified=False,
        pointer_cancel_evidence='Current normal pointer preview/cancel zeroPOST' if delayed else 'Reuse T1051 normal-page offline pointer/cancel; no new live claim')
    x.save()
