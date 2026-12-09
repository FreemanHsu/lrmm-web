"""Bounded normal recall composition for root's already authenticated session.

Import is inert: no login, navigation, retry, cleanup or persistence claim.
"""
from copy import copy, deepcopy
from math import isfinite
from pathlib import Path
import struct
import sys
import time

from live_owned_session import ROOT, OwnedSession, require
from quickbar_member_item_flow import current as owned_current, packet_rows, entry_proof as original_entry
from test_pet_target_live import (PetRecall, _rows, preparation_frames, preparation_lifecycle,
                                 stationary, origin_bytes, full_assets, send_delta, safe_rows)
from test_pet_heal_live import writes
from test_self_effect_family_live import EXISTING_TIMERS
from test_fireball_live import differences
sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from entry import map_entry
    from quest_state import parse_quest_snapshot
    from skills import skill_list, skill_points
finally:
    sys.path.pop(0)

PATH, MAX_SECONDS = '/api/pets/recall', 180
# Nine observed addresses, not every item with one of these IDs.
TIMERS = {('pocket', str(slot)): item for slot, item in
          ((0, 940), (3, 1411), (4, 1412), (7, 1050), (8, 4225), (12, 1051))}
TIMERS.update({('equipment', str(slot)): item for slot, item in ((1, 9315), (3, 9001), (11, 9485))})


def current(s, initial=None):
    owned_current(s)
    w, p = s['world'], s['world']['player']
    require(p['level'] == 200 and w['map'] == s['map'] == '003', 'Only fresh Lv200 safe003 preparation supported')
    require(type(s['entry_generation']) is int and s['entry_generation'] > 0
            and not w['combat'].get('events'), 'Complete peaceful current entry required')
    c = w['map_collision']
    require(c['status'] == 'active' and c['map'] == '003' and c['epoch'] == s['epoch']
            and c['entry_generation'] == s['entry_generation'], 'Current collision entry differs')
    require(len(w['pets']) == 8, 'Exactly eight fresh pets required')
    active = sorted(p['slot'] for p in w['pets'].values() if p['storage'] == 0)
    require(set(m['slot'] for m in s['latest']) == {0, *(slot + 1 for slot in active)}
            and len(s['latest']) == len(active) + 1, 'Complete owner motion roster required')
    for m in s['latest']: stationary(s, m['slot'])
    for key, pet in w['pets'].items():
        raw = origin_bytes(pet)
        require(pet['storage'] in (0, 1) and type(pet['slot']) is int
                and 0 <= pet['slot'] < (3 if pet['storage'] == 0 else 20)
                and pet['record_hex'] == raw.hex() and pet['raw_hash'] == pet['origin']['raw_hash']
                and (pet['origin']['storage'], pet['origin']['slot']) == tuple(raw[:2])
                and raw[:2] == bytes((pet['storage'], pet['slot'])), 'Complete current original120B aliases required')
        if pet['storage'] == 0:
            require(stationary(s, pet['slot'] + 1)['generation'] == pet['generation'], 'Active motion/source generation differs')
    for container in (s, w):
        for key, value in container.items():
            if key.endswith('_operation') and value:
                require(value.get('status') in ('confirmed', 'reply_observed'), 'Unresolved operation: ' + key)
    require(not s['npc_session']['pending'] and not s['npc_session']['uncertain'], 'Unresolved NPC state')
    if initial is not None:
        require(all(s[k] == initial[k] for k in ('epoch', 'entry_generation', 'retry'))
                and p['entity_id'] == initial['world']['player']['entity_id'], 'Owner entry/context changed; no retry')
        require(isfinite(s['bridge_ms']) and 0 <= s['bridge_ms'] - initial['bridge_ms'] <= MAX_SECONDS * 1000,
                'Finite preparation window exceeded')
        require(stationary(s, 0)['cell'] == stationary(initial, 0)['cell'], 'Owner moved during preparation')
    return active


def intent(s, slot):
    current(s)
    require(type(slot) is int and 0 <= slot <= 2, 'Current active slot0..2 only')
    source = s['world']['pets'].get('0:' + str(slot))
    require(source is not None and type(source['variant']) is int and source['variant'] in (0, 1)
            and type(source['equipment_slots']) is int and 0 <= source['equipment_slots'] <= 3,
            'Unsupported or absent current recall source')
    require(any('1:' + str(i) not in s['world']['pets'] for i in range(20)), 'Full pocket; no recall')
    return dict(epoch=s['epoch'], active_slot=slot, expected_source=deepcopy(source))


def owner_packets(player, rows, evidence):
    """Only actual owner BC03/BD03 explain monotonic vitality changes."""
    out = deepcopy(player)
    for row in rows:
        b = bytes.fromhex(row['data'])
        if b[0] not in (0xbc, 0xbd) or len(b) < 2 or b[1] != 3: continue
        old = deepcopy(out['stats'])
        if b[0] == 0xbc:
            require(len(b) == 33, 'Malformed owner BC')
            values = list(struct.unpack_from('<14H', b, 2))
            require(int.from_bytes(b[30:32], 'little') == out['free_points'] and b[32] == out['budget'],
                    'Owner BC points/budget changed')
        else:
            require(len(b) == 5 and b[2] < 14, 'Malformed owner BD')
            values = deepcopy(old); values[b[2]] = int.from_bytes(b[3:5], 'little')
        require(all(old[i] <= values[i] <= values[i+2] if i in (10, 11) else old[i] == values[i]
                    for i in range(14)), 'Owner damage/death or non-vital BC/BD change')
        evidence.append(dict(actor='owner', before=old, after=values, raw=deepcopy(row),
                             classification='actual_BC_BD_observed_not_persistence'))
        out['stats'] = values
        for key, index in (('hp', 10), ('mp', 11), ('max_hp', 12), ('max_mp', 13)):
            if key in out: out[key] = values[index]
    return out


def entry_proof(rows, s):
    evidence = original_entry(rows, s)
    packets = [bytes.fromhex(r['data']) for r in rows]; w = s['world']
    require(len([p for p in packets if p[0] == 0x67]) == 8, 'Exactly eight original entry67 required')
    for opcode, parse, expected in ((0x43, parse_quest_snapshot, w['quests']),
                                   (0x4a, skill_list, w['skills']), (0x46, skill_points, w['skill_points'])):
        observed = [r for r in rows if bytes.fromhex(r['data'])[0] == opcode]
        if opcode == 0x46 and len(observed) == 2:
            require(observed[0]['received_ms'] == observed[1]['received_ms']
                    and observed[0]['data'] == observed[1]['data']
                    and sum('redactions' in r for r in observed) == 1, 'Unexplained repeated SP capture')
        else:
            require(len(observed) == 1, 'One complete original asset required: ' + hex(opcode))
        require(all(parse(bytes.fromhex(r['data'])) == expected for r in observed), 'Complete original entry asset differs')
    index = next(i for i, p in enumerate(packets) if p[0] == 0x66)
    player = map_entry(packets[index], 0)['player']; vital = []
    expected = owner_packets(player, rows[index+1:], vital)
    require(all(w['player'].get(k) == v for k, v in expected.items()), 'Complete original owner66 differs')
    evidence.update(raw=deepcopy(rows), owner_vitals=vital, persistence_verified=False)
    return evidence


def interval(before, after, life, rows, *, body=None, baseline=None):
    """Original lifecycle replay + explicit full protected-asset classification."""
    current(after, before)
    baseline = before if baseline is None else baseline
    for motion in after['latest']:
        prior_motion = stationary(before, motion['slot'])
        require(motion['cell'] == prior_motion['cell'] and motion['generation'] == prior_motion['generation'],
                'Retained member moved or changed generation')
    require(life.snapshot()['epoch'] == before['epoch'] and not life.snapshot()['retired']
            and _rows(life.snapshot()['records']) == before['world']['pets']
            and life.snapshot()['revision'] == before['world']['pet_roster_revision'], 'Stale source lifecycle')
    out = dict(raw=deepcopy(rows), receipt=None, vitals=[], timers=[], pet_equipment_timers=[],
               non_source_pets=[], source_mp_clamps=[], protected_differences=[], persistence_verified=False)
    tracker = None
    if body is not None:
        require(set(body) == {'epoch', 'request_id', 'active_slot', 'expected_source'}
                and {k: v for k, v in body.items() if k != 'request_id'} == intent(before, body['active_slot']),
                'Frozen full expected_source differs')
        tracker = PetRecall(body['request_id'], body['active_slot'], life)
        out['receipt'] = dict(tracker.public(), status='confirmed')
        require(after['world']['pet_operation'] == out['receipt'], 'Unconfirmed receipt; no next source')
    for row in rows:
        require(row['epoch'] == before['epoch'], 'Cross-entry packet')
        require(bytes.fromhex(row['data'])[0] in (0x53, 0x8e, 0x67, 0xbc, 0xbd,
                    0x6a, 0x6b, 0x6c, 0x6d, 0x78, 0x75, 0x76, 0x77),
                'Damage/state/growth/unknown asset packet requires root review')
    frames = preparation_frames(rows, before['epoch'], before['world']['player']['entity_id'])
    controls = [bytes.fromhex(r['data'])[0] for r in frames if bytes.fromhex(r['data'])[0] not in (0xbc, 0xbd)]
    require(controls == ([0x53, 0x8e, 0x67] if tracker else []), 'Missing/extra/reordered lifecycle evidence')
    result = None
    for row in frames:
        packet = bytes.fromhex(row['data']); prior = copy(life); seq = life.snapshot()['last_sequence'] + 1
        if packet[0] in (0xbc, 0xbd):
            key = '0:' + str(packet[1]); records = prior.snapshot()
            record = records['records'].get(key) or records['retired'].get(str(packet[1]))
            require(record is not None, 'Unknown vital source')
            old_record = record; old = record['projection']['view']
        life.apply(packet, before['epoch'], seq)
        if packet[0] in (0xbc, 0xbd):
            records = life.snapshot(); record = records['records'].get(key) or records['retired'].get(str(packet[1]))
            now = record['projection']['view']
            require(old['stats'][10] <= now['stats'][10] <= now['stats'][12],
                    'Pet HP vitality decreased; unresolved HPMP debt is not normal recall')
            classification = 'actual_BC_BD_observed_not_persistence'
            if now['stats'][11] < old['stats'][11]:
                # T1070 original BattleOff -> SendRefreshSTS clamps MP before
                # source BC. This finite profile is NOT a generic vital waiver.
                source = body['expected_source'] if tracker else {}
                profile = {543: [3709, 3709, 3709], 2035: [0, 0, 0], 2034: [0, 0, 0]}
                require(tracker is not None and packet[0] == 0xbc and packet[1] == body['active_slot']
                        and key in prior.snapshot()['records']  # BC precedes53, not a retired source.
                        and old_record['generation'] == record['generation'] == source['generation']
                        == tracker.public()['source_generation']
                        and before['epoch'] == after['epoch'] == body['epoch'] == tracker.public()['epoch']
                        and all(p['resource'] == source['resource'] and p['equipment_slots'] == 3
                                and p['equipment_items'] == profile.get(source['resource'])
                                and p['storage'] == 0 and p['slot'] == body['active_slot']
                                and p['variant'] in (0, 1) for p in (source, old, now))
                        and 0 <= now['stats'][4] <= 65525
                        and now['stats'][13] == now['stats'][4] + 10 < old['stats'][13]
                        and now['stats'][11] == min(old['stats'][11], now['stats'][13]),
                        'Pet MP vitality decreased outside exact recall source BC max-MP clamp')
                classification = 'actual_recall_source_max_mp_clamp_not_persistence'
                out['source_mp_clamps'].append(dict(actor=key, generation=record['generation'],
                    epoch=body['epoch'], before_mp=old['stats'][11], after_mp=now['stats'][11],
                    before_max_mp=old['stats'][13], after_max_mp=now['stats'][13],
                    new_stat4=now['stats'][4], raw=deepcopy(row), classification=classification,
                    persistence_verified=False))
            else:
                require(now['stats'][11] <= now['stats'][13], 'Invalid bounded pet MP')
            if not tracker or packet[1] != body['active_slot']:
                require(all(old['stats'][i] == now['stats'][i] for i in range(14) if i not in (10, 11))
                        and old['synergy'] == now['synergy'], 'Non-source pet stat/synergy changed')
            out['vitals'].append(dict(actor=key, before=old, after=now, raw=deepcopy(row),
                classification=classification))
        if tracker: result = tracker.observe(packet, prior, life, before['epoch'], seq)
    require(not life.snapshot()['retired'] and _rows(life.snapshot()['records']) == after['world']['pets']
            and life.snapshot()['revision'] == after['world']['pet_roster_revision'], 'Actual full lifecycle/after mismatch')
    if tracker:
        require(result == 'confirmed', 'Pure PetRecall did not confirm')
        out['send8c'] = dict(payload_hex=tracker.payload.hex(), counter_delta=send_delta(before, after, 0x8c),
                             raw_captured=False, source='normal_UI_frozen_HTTP_and_gateway_counter')
        source = body['expected_source']; destination = after['world']['pets']['1:' + str(out['receipt']['pocket_slot'])]
        out.update(source=deepcopy(source), destination=deepcopy(destination))
        old, new = source['equipment_durations'], destination['equipment_durations']
        if old != new:
            require(source['storage'] == 0 and source['resource'] == 543 and source['equipment_slots'] == 3
                    and source['equipment_items'] == [3709, 3709, 3709], 'Unreviewed source equipment clock')
            elapsed = (after['bridge_ms'] - before['bridge_ms']) / 1000; raw = origin_bytes(destination)
            for i, (a, b) in enumerate(zip(old, new)):
                require(type(a) is int and type(b) is int and 0 < b <= a and a-b <= elapsed+5
                        and int.from_bytes(raw[104+i*6:108+i*6], 'little') == b,
                        'Unbounded equipment timer or new67 mismatch')
                out['pet_equipment_timers'].append(dict(source_slot=source['slot'], pocket_slot=destination['slot'],
                    equipment_slot=i, item=3709, before=a, after=b, classification='actual_8E_67_not_persistence'))
    else:
        require(writes(after) == writes(before), 'Read/preview/cancel sent a command')
    for opcode in {0x53, 0x8e, 0x67, 0xbc, 0xbd}:
        key = 'zone:receive:' + str(opcode)
        require(after['packet_counts'].get(key, 0)-before['packet_counts'].get(key, 0)
                == sum(bytes.fromhex(r['data'])[0] == opcode for r in rows), 'Original RX count mismatch')
    a, b = full_assets(before['world']), full_assets(after['world'])
    a['player'] = owner_packets(before['world']['player'], rows, out['vitals'])
    b['player'] = deepcopy(after['world']['player'])
    # Exact reducer equality above protects all fields of every pet. The source
    # is transformed only by actual53/8E/67; other origins/generations stay exact.
    a['pets'] = deepcopy(after['world']['pets']); b['pets'] = deepcopy(after['world']['pets'])
    for key, pet in before['world']['pets'].items():
        if body is not None and key == '0:' + str(body['active_slot']): continue
        require(key in after['world']['pets'] and pet['origin'] == after['world']['pets'][key]['origin']
                and pet['generation'] == after['world']['pets'][key]['generation'], 'Non-source original pet changed')
        out['non_source_pets'].append(dict(key=key, before=deepcopy(pet), after=deepcopy(after['world']['pets'][key])))
    elapsed = (after['bridge_ms'] - before['bridge_ms']) / 1000
    for group, items in b['inventory'].items():
        for slot, row in items.items():
            old = a['inventory'].get(group, {}).get(slot)
            if old is None or row['duration'] == old['duration']: continue
            require(TIMERS.get((group, slot)) == old['item'] == row['item']
                    and (group, old['item']) in EXISTING_TIMERS and type(row['duration']) is int
                    and 0 < row['duration'] <= old['duration'] and old['duration']-row['duration'] <= elapsed+5,
                    'Unknown/unbounded inventory timer')
            base = baseline['world']['inventory'].get(group, {}).get(slot)
            require(base is not None and base['item'] == row['item']
                    and 0 < row['duration'] <= base['duration']
                    and base['duration']-row['duration'] <= (after['bridge_ms']-baseline['bridge_ms'])/1000+5,
                    'Cumulative inventory timer exceeded fresh elapsed bound')
            out['timers'].append(dict(group=group, slot=slot, item=row['item'], before=old['duration'], after=row['duration']))
            row['duration'] = old['duration']
    out['protected_differences'] = differences(a, b)
    require(not out['protected_differences'], 'Unclassified full protected asset change')
    return out


def prepare_slot0_pocket_roster(page, owned, report, *, raw_path, entry_offset):
    """At most one normal recall per current active slot; return eight pockets.

    Required root hook: recall_preparation_boundary(stage, before, after)->True.
    Root owns failure cleanup and separately authorized normal fresh re-entry.
    """
    require(isinstance(owned, OwnedSession) and owned.page is page and owned.report is report and owned.owned,
            'Same authenticated root OwnedSession/page/report required')
    hook = getattr(owned, 'recall_preparation_boundary', None)
    require(callable(hook), 'Required root recall_preparation_boundary callback missing')
    require('recall_preparation' not in report, 'Preparation already entered; never retry')
    selected = [r['body'] for r in report['requests'] if r['path'] == '/api/characters/select']
    require(selected and selected[-1]['slot'] == 0 and selected[-1]['name'] == 'arlen1707', 'Root slot0 selection proof required')
    raw = Path(raw_path); started = time.monotonic()
    rec = report['recall_preparation'] = dict(status='started', entry_offset=entry_offset, attempts=[],
        observations=[], receipts=[], persistence_verified=False, active_hpmp_persistence_debt='unresolved')
    owned.save()
    def boundary(stage, before, after):
        require(time.monotonic() - started <= MAX_SECONDS, 'Finite wall-clock preparation budget exhausted')
        require(hook(stage, deepcopy(before), deepcopy(after)) is True, 'Root boundary rejected: ' + stage)
    def captured(s):
        rows = safe_rows(packet_rows(raw, entry_offset, raw.stat().st_size))
        return [r for r in rows if r['epoch'] == s['epoch'] and r['received_ms'] <= s['bridge_ms']]
    try:
        initial = owned.snapshot('recall_preparation_fresh'); current(initial)
        boundary('fresh', None, initial)
        prefix = captured(initial); rec['entry'] = entry_proof(prefix, initial)
        life = preparation_lifecycle(initial, prefix)
        rec['initial'] = deepcopy(initial); slots = current(initial)
        require(writes(initial) == {'zone:send:100': 1, 'zone:send:105': 1}, 'Unused fresh entry required')
        previous = initial
        def observe(label, s, body=None):
            nonlocal prefix, previous, life
            current(s, initial); rows = captured(s)
            require(rows[:len(prefix)] == prefix, 'Original RX prefix changed/truncated')
            record = dict(stage=label, before=deepcopy(previous), after=deepcopy(s), raw=deepcopy(rows[len(prefix):]),
                          differences=differences(full_assets(previous['world']), full_assets(s['world'])))
            rec['observations'].append(record); owned.save()
            record['classification'] = interval(previous, s, life, record['raw'], body=body, baseline=initial)
            prefix, previous = rows, s; owned.save()
            return record['classification']
        for slot in slots:
            owned.panel('pets')
            before = owned.snapshot('recall_before_preview_' + str(slot)); observe('before_preview', before)
            count = len(report['requests'])
            page.locator('#pet-recall-source').select_option(str(slot), timeout=500)
            require(page.locator('#pet-recall-confirm').is_enabled(), 'Normal recall preview unavailable')
            page.locator('#pet-recall-cancel').click(timeout=500)
            canceled = owned.snapshot('recall_cancel_' + str(slot)); observe('cancel', canceled)
            require(len(report['requests']) == count and not page.locator('#pet-recall-confirm').is_enabled(),
                    'Preview/cancel must send zero POST and release selection')
            rec.setdefault('cancellations', []).append(dict(active_slot=slot, post_delta=0))
            page.locator('#pet-recall-source').select_option(str(slot), timeout=500)
            before = owned.snapshot('recall_confirm_before_' + str(slot)); observe('confirm_before', before)
            body = intent(before, slot)
            require(page.locator('#pet-recall-confirm').is_enabled(), 'Normal confirmation unavailable')
            selection = page.evaluate("() => {const u=window.petUI,s=u?.selection;return s && u.validSelection() && !u.gate() ? {epoch:s.epoch,active_slot:s.active,expected_source:s.source} : null}")
            require(selection == body, 'Normal UI frozen source differs from current expected_source')
            boundary('confirm_before', before, before)
            require(slot not in rec['attempts'] and len(rec['attempts']) < 3, 'Per-slot budget exhausted')
            rec['attempts'].append(slot); owned.save()
            owned.write(PATH, body, lambda: page.locator('#pet-recall-confirm').click(timeout=500), fresh=True)
            require(len(report['requests']) == count+1 and report['requests'][-1]['path'] == PATH, 'Exactly one recall POST required')
            sent = deepcopy(report['requests'][-1]['body'])
            require({k:v for k,v in sent.items() if k != 'request_id'} == body, 'Dispatched source differs')
            rid = sent['request_id']
            def terminal(s):
                op = (s.get('world') or {}).get('pet_operation') or {}
                require(s.get('epoch') == initial['epoch'] and s.get('phase') == 'online', 'Entry lost; no retry')
                return op.get('request_id') == rid and op.get('status') != 'pending'
            after = owned.wait(terminal, timeout=15); owned.snapshot('recall_confirmed_' + str(slot), after)
            proof = observe('confirmed', after, sent); rec['receipts'].append(proof); owned.save()
            boundary('confirmed', before, after)
        require(time.monotonic() - started <= MAX_SECONDS, 'Finite wall-clock preparation budget exhausted')
        require(not current(previous, initial) and len(rec['receipts']) == len(slots), 'Eight pockets not fully confirmed')
        rec.update(status='confirmed', final=deepcopy(previous), pocket_roster=deepcopy(previous['world']['pets']),
                   normal_fresh_reentry_required=True, persistence_verified=False)
        owned.save(); return previous
    except Exception as error:
        rec.update(status='failed', error=dict(type=type(error).__name__, message=str(error)), persistence_verified=False)
        owned.save(); raise
