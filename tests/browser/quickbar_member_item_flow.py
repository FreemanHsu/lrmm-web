"""T1052: one owner F1 potion for a root-authenticated OwnedSession.

No CLI, browser, login, credentials, cleanup or retry. Root owns authentication,
lease/dispatch guards, RX archive and normal close, including all failure paths.
Required hook: quick_item_boundary(stage, before, after) must return True.
"""
from copy import deepcopy
import hashlib
import json
from math import isfinite

from live_owned_session import require, source_hashes
from test_mp_consumable_live import complete
from test_pet_heal_live import writes
from test_map113_live import assets
from test_fireball_live import differences
from test_self_effect_family_live import EXISTING_TIMERS

CHARACTER, SLOT, ITEM = 'arlen1707', 0, 3704
PATH = '/api/inventory/use-stat'
PROFILE = 'ordinary-character-stat-zero-delay-v1'
MAX_SECONDS = 180
FIELDS = {'slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'}


def current(s):
    require(complete(s) and s['connected'] and s['pending'] is None, 'Complete idle owned entry required')
    w, owner = s['world'], s['world']['player']
    require(owner['name'] == CHARACTER and type(owner['type']) is int and owner['type'] == 0 and owner.get('status', 0) == 0,
            'Fresh slot0 arlen1707 identity required')
    require(not w['pickup_pending'] and not w['combat']['target'], 'Peaceful idle required')
    require(w.get('synthesis_techniques_complete') is True and isinstance(w.get('synthesis_techniques'), list)
            and isinstance(w['initial_sections'].get('0x44'), dict), 'Complete technique assets required')
    rows = [m for m in s['latest'] if m['slot'] == 0]
    require(len(rows) == 1 and rows[0]['position_valid'] is True and not rows[0].get('position_requires_resync')
            and rows[0]['cell'] == rows[0]['target'], 'Current stationary owner required; no movement or preparatory resync')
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


def choose(s):
    current(s)
    profiles = [p for p in s['world'].get('consumable_capabilities', {}).get('profiles', []) if p.get('item') == ITEM]
    expected = dict(profile_id=PROFILE, item=ITEM, target=3, quantity=1, stat_index=10,
                    stat='hp', maximum_stat='max_hp', amount=65535, client_delay_ms=0)
    require(len(profiles) == 1 and all(type(profiles[0].get(k)) is type(v) and profiles[0][k] == v
                                     for k, v in expected.items()), 'Exact current zero-delay 3704 capability required')
    pocket = s['world']['inventory']['pocket']
    matches = [(k, r) for k, r in pocket.items() if r.get('item') == ITEM]
    require(matches, 'No current 3704; stop without purchase or substitute')
    require(all(type(k) is str and k.isascii() and k.isdigit() and str(int(k)) == k for k, _ in matches),
            'Canonical pocket addresses required')
    key, item = min(matches, key=lambda pair: int(pair[0]))  # Never skip an ineligible first stack.
    require(set(item) == FIELDS and all(type(v) is int for v in item.values())
            and item['slot'] == int(key) and 0 <= item['slot'] < 80 and 1 <= item['count'] <= 999
            and all(item[k] == 0 for k in FIELDS - {'slot', 'item', 'count'}), 'First 3704 stack is not ordinary; stop')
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


def entry_proof(rows, s):
    from entry import map_entry
    from gameplay import inventory_entry
    packets = [bytes.fromhex(r['data']) for r in rows if r['epoch'] == s['epoch'] and 'data' in r
               and r['received_ms'] <= s['bridge_ms']]
    entries = [map_entry(p, 0) for p in packets if p[0] == 0x66]
    require(len(entries) == 1, 'One fresh actual66 required')
    p, w = entries[0]['player'], s['world']
    require(entries[0]['map'] == w['map'] and p['name'] == CHARACTER and p['type'] == 0
            and p['entity_id'] == w['player']['entity_id'], 'Actual66 identity differs')
    require([inventory_entry(p) for p in packets if p[0] == 0x68] == [w['inventory']], 'Fresh full68 differs')
    observed = sorted(p[1:].hex() for p in packets if p[0] == 0x67)
    require(observed == sorted(p['record_hex'] for p in w['pets'].values()), 'Every fresh full67 required')
    require(writes(s) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Entry sent unexpected business')
    return dict(epoch=s['epoch'], owner66=p, pets67=len(observed), full68=True)


def asset_observation(initial, previous, s, item, *, consumed, max_seconds=MAX_SECONDS):
    """Reuse the complete stable asset projection; separately retain all vitals.

    Pet HP/MP changes are observations, never a persistence pass. Cross-entry
    active-pet decreases are known unresolved debt, not a new F-key defect.
    All non-vital assets, raw opaque pet bytes and pocket pet vitals stay exact;
    only evidenced inventory/packet timers and active543 three3709 may vary.
    """
    current(s)
    require(type(max_seconds) is int and 0 < max_seconds <= 3600, 'Finite explicit observation cap required')
    stamps = [q['bridge_ms'] for q in (initial, previous, s)]
    require(all(type(v) in (int, float) and isfinite(v) for v in stamps)
            and stamps[0] <= stamps[1] <= stamps[2] and stamps[2] - stamps[0] <= max_seconds * 1000,
            'Finite monotonic observation window required')
    a, b = assets(initial['world']), assets(s['world'])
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


def receipt_proof(before, s, body, rows):
    from gameplay import inventory_delta
    item = body['expected']; maximum = before['world']['player']['stats'][12]
    op = s['world'].get('inventory_operation') or {}
    require(s['epoch'] == before['epoch'] == body['epoch'] and op.get('status') == 'confirmed'
            and not op.get('prior_session') and op.get('kind') == 'use_stat'
            and op.get('request_id') == body['request_id'] and op.get('source_slot') == item['slot']
            and op.get('item') == item and op.get('profile_id') == PROFILE and op.get('stat_index') == 10
            and op.get('stat') == 'hp' and op.get('observed') == dict(source=True, stat=True, value=maximum),
            'Current exact source85/ownerBD two-evidence receipt required')
    packets = [bytes.fromhex(r['data']) for r in rows if r['epoch'] == before['epoch'] and 'data' in r
               and before['bridge_ms'] <= r['received_ms'] <= s['bridge_ms']]
    updates = [inventory_delta(p) for p in packets if p[0] == 0x85]
    require(updates == [(item['slot'], after_item(item))], 'Unique complete source85 decrement required')
    bd = bytes((0xbd, 3, 10)) + maximum.to_bytes(2, 'little')
    require(bd in packets and s['world']['player']['stats'][10] == maximum, 'Actual ownerBD03/10 required')
    expected = writes(before); expected['zone:send:132'] = expected.get('zone:send:132', 0) + 1
    require(writes(s) == expected, 'Exactly one84; no other business writes')
    return dict(receipt=deepcopy(op), source85=[p.hex() for p in packets if p[0] == 0x85],
        owner_bd=[p.hex() for p in packets if len(p) == 5 and p[:3] == b'\xbd\x03\x0a'],
        send84=dict(evidence='guarded exact HTTP intent plus zone:send:132 count delta=1',
                    raw84_captured=False, source_slot=item['slot'], target=3),
        causal_transaction_id_on_wire=False)


def run(x, raw, entry_offset):
    """Called after root's fresh authenticated slot0 selection, closes in root finally.

    entry_offset is captured by root BEFORE login. One post-confirmation resync
    observes restored assets and zero replay; it is not used to retry an action.
    """
    require(callable(getattr(x, 'quick_item_boundary', None)), 'Root ownership/lease boundary hook required')
    require(not x.report.get('quick_item_started'), 'Finite flow already started; no retry')
    x.report['quick_item_started'] = True; x.save()
    p = x.page
    fresh = x.snapshot('quick_item_fresh')
    require(x.quick_item_boundary('fresh', None, fresh) is True, 'Root fresh boundary rejected')
    item = choose(fresh)
    x.report.update(target_item=deepcopy(item), quantity_used_budget=1, quantity_bought=0,
        raw_capture_rx_only=True, vital_persistence_verified=False)
    x.report['fresh_raw'] = entry_proof(packet_rows(raw, entry_offset, raw.stat().st_size), fresh)
    start_requests = len(x.report['requests']); previous = fresh
    def observe(label, s, consumed):
        nonlocal previous
        x.snapshot(label, s)
        observation = asset_observation(fresh, previous, s, item, consumed=consumed)
        x.report.setdefault('quick_item_asset_observations', []).append(dict(label=label, **observation)); x.save()
        require(not observation['protected_differences'], 'Protected non-vital asset change; inspect saved differences')
        previous = s
    def same_entry(s):
        require(s['epoch'] == fresh['epoch'] and s['entry_generation'] == fresh['entry_generation']
                and s['world']['player']['entity_id'] == fresh['world']['player']['entity_id'], 'Unexpected entry change')
    p.wait_for_function('()=>worldPreview.live.ready&&window.memberSelectionUI&&window.quickbarIntegration&&gameplay.world===worldPreview.liveWorld')
    p.locator('#quickbar-source').select_option('item:3704:0')
    p.locator('#quickbar-target').select_option('0')
    p.locator('#quickbar-bind').click(); p.locator('#quickbar-bind').blur()
    p.keyboard.press('1')  # Normal Digit1 selection, not a direct member model mutation.
    selection = p.evaluate('()=>({selection:memberSelectionUI.snapshot(),binding:quickbarIntegration.ui.bindings[0],page:quickbarIntegration.ui.page})')
    owner = current(fresh)
    require(selection['selection']['actors'] == [dict(slot=0, generation=owner['generation'])]
            and selection['selection']['epoch'] == fresh['epoch']
            and selection['selection']['entry_generation'] == fresh['entry_generation']
            and selection['binding'] == dict(kind='item', id=ITEM, caster=0) and selection['page'] == 0,
            'Normal Digit1 must select the unique current owner and F1 binding')
    x.report['normal_selection'] = selection; x.save()
    before = x.state(); same_entry(before); observe('quick_item_before_use', before, False)
    require(choose(before) == item and writes(before) == writes(fresh), 'Fresh source or no-write budget changed')
    require(x.quick_item_boundary('before_use', fresh, before) is True, 'Root use boundary rejected')
    offset = raw.stat().st_size
    x.write(PATH, dict(epoch=before['epoch'], source_slot=item['slot'], expected=item),
            lambda: p.keyboard.press('F1'), fresh=True)
    body = deepcopy(x.report['requests'][-1]['body'])
    result = x.wait(lambda s: s['epoch'] != before['epoch'] or
        ((s.get('world') or {}).get('inventory_operation') or {}).get('request_id') == body['request_id']
        and ((s.get('world') or {}).get('inventory_operation') or {}).get('status') != 'pending')
    x.snapshot('quick_item_result', result)
    same_entry(result)
    x.report['quick_item_proof'] = receipt_proof(before, result, body, packet_rows(raw, offset, raw.stat().st_size)); x.save()
    observe('quick_item_confirmed_assets', result, True)
    require(x.quick_item_boundary('after_use', before, result) is True, 'Root result boundary rejected')
    p.wait_for_function('id=>gameplay.world?.inventory_operation?.request_id===id&&gameplay.world.inventory_operation.status==="confirmed"&&!gameplay.statItemBusy', arg=body['request_id'])
    x.panel('bag'); x.shot('quick-item-confirmed')
    posted = len(x.report['requests']); p.reload(wait_until='domcontentloaded')
    p.wait_for_function('()=>window.worldPreview?.live?.ready&&window.gameplay?.world&&window.quickbarIntegration')
    reload = x.state(); same_entry(reload); observe('quick_item_hard_reload', reload, True)
    require(len(x.report['requests']) == posted and writes(reload) == writes(result)
            and reload['world']['inventory_operation'] == result['world']['inventory_operation'], 'Reload wrote or changed receipt')
    require(p.evaluate('()=>JSON.stringify(quickbarIntegration.ui.bindings[0])') == json.dumps(dict(kind='item', id=ITEM, caster=0), separators=(',', ':')),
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
    x.report['recovery_raw'] = entry_proof(packet_rows(raw, offset, raw.stat().st_size), recovered)
    final = x.state(); observe('quick_item_before_close', final, True)
    require(final['epoch'] == recovered['epoch'] and writes(final) == writes(recovered), 'Unexpected final entry or replay')
    require(x.quick_item_boundary('before_close', recovered, final) is True, 'Root close boundary rejected')
    require([r['path'] for r in x.report['requests'][start_requests:]] == [PATH, '/api/resync'], 'Exactly one use and one recovery required')
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error or source drift')
    x.report.update(quick_item_observed=True, protected_non_vital_assets_verified=True,
        vital_persistence_verified=False,
        pointer_cancel_evidence='Reuse T1051 normal-page offline pointer/cancel; no new live claim')
    x.save()
