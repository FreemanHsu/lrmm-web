"""Root opt-in: one fixed pet19/20/15/21 observation; normal UI/recovery only.

No action on import. Random failure and resistance are observations, not retries.
All raw evidence is RX-only; send98 is proved by one HTTP intent and counter delta.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
import re
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, source_hashes, stable_assets
from test_fireball_live import walk, INTERIOR_PARTY, differences, prepare_monster_target, ensure_monster_visibility
from test_self_effect_family_live import EXISTING_TIMERS
from test_pet_heal_live import complete, writes

# The existing pure reducers are shared by product and offline proof replay.
sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from pet_lifecycle import PetLifecycle
    from pet_recall import PetRecall
    from pet_summon import PetSummon
    from owner_pet_session import _rows
finally: sys.path.pop(0)

EXTRA = (__file__, 'tests/browser/test_fireball_live.py', 'tests/browser/test_pet_heal_live.py',
         'tests/unit/test_pet_target_live_driver.py', 'tests/unit/test_pet_family_live_driver.py',
         'tests/unit/test_pet_active_family_live_driver.py', 'tests/browser/test_self_effect_family_live.py',
         'docs/tasks/T919-current-active-pet-live-driver.md',
         'docs/tasks/T928-pet19-owned-preparation.md', 'tests/unit/test_pet19_preparation_live_driver.py',
         'docs/evidence/t489-timed-profile-source.json',
         'docs/tasks/T915-pet-family-live-driver.md', 'docs/tasks/T917-pet-family-revival-prerequisite.md', 'docs/CONTRACTS.md')
CHARACTER = '1707120702'
CAST_PATH = '/api/skill/pet-target'
REVIVE_PATH = '/api/pets/revive/scroll'
TERMINAL = {'confirmed', 'failed', 'resisted', 'rejected', 'unconfirmed'}
RESOLVED = TERMINAL - {'unconfirmed'}
EXPECTED = dict(skill=20, level=2, mp_cost=10)
ACTIVE_MAPS = ('111', '112', '113', '114')
ACTIVE_ROSTER = {'0:0':1318, '0:1':2035, '0:2':2034, '1:0':543, '1:1':543, '1:2':543, '1:3':419, '1:4':419}
PET19 = 'own-pet19-level7-v1'
RECALLED_ROSTER = {k:v for k,v in ACTIVE_ROSTER.items() if k != '0:0'} | {'1:5':1318}
PET19_ROSTER = {k:v for k,v in RECALLED_ROSTER.items() if k != '1:0'} | {'0:0':543}
PROFILES = {
    PET19: dict(resource=543, pet_level=200, variant=0, active_slot=0, skill=19, level=7, mp_cost=50, cooldown_ms=5000),
    'own-pet15-level7-v1': dict(resource=2035, pet_level=200, variant=0, active_slot=1, skill=15, level=7, mp_cost=50, cooldown_ms=5500),
    'own-pet21-level7-v1': dict(resource=2034, pet_level=200, variant=0, active_slot=2, skill=21, level=7, mp_cost=50, cooldown_ms=5000),
    'own-pet20-level2-v1': dict(resource=208, pet_level=16, variant=0, pocket_slot=1, **EXPECTED),
    'own-pet15-level3-v1': dict(resource=327, pet_level=38, variant=0, pocket_slot=4, skill=15, level=3, mp_cost=16),
    'own-pet21-level3-v1': dict(resource=341, pet_level=38, variant=0, pocket_slot=3, skill=21, level=3, mp_cost=16),
}


def fixed_profile(profile_id=None):
    # None is solely the T903/T899 offline helper compatibility path. The CLI
    # and run() require an explicit profile; old pocket6 is never a live default.
    require(profile_id is None or type(profile_id) is str and profile_id in PROFILES, 'Unknown fixed pet profile')
    p = deepcopy(PROFILES[profile_id or 'own-pet20-level2-v1'])
    p['profile_id'] = profile_id or 'own-pet20-level2-v1'
    if profile_id is None: p['pocket_slot'] = 6
    return p


def expected_profile(p, caster):
    return dict(profile_id=p['profile_id'], skill=p['skill'], level=p['level'],
                resource=p['resource'], pet_generation=caster['generation'], pet_level=p['pet_level'],
                mp_cost=p['mp_cost'], max_distance=8, cooldown_ms=p.get('cooldown_ms', 5000), target='monster')


def body_profile(body):
    c, e = body['caster'], body['expected']
    candidates = [p for p in PROFILES.values() if c['resource'] == p['resource']
                  and c['level'] == p['pet_level']
                  and e == {k:p[k] for k in ('skill', 'level', 'mp_cost')}]
    require(len(candidates) == 1 and all(type(e[k]) is int for k in e)
            and type(c['slot']) is int and 0 <= c['slot'] <= 2, 'Frozen profile/expected mismatch')
    p = candidates[0]
    require('active_slot' not in p or c['slot'] == p['active_slot'], 'Fixed active caster slot differs')
    return p


def origin_bytes(p):
    origin = p.get('origin') or p
    raw = bytes.fromhex(origin['record_hex'])
    require(len(raw) == 120 and hashlib.sha256(raw).hexdigest() == origin['raw_hash'], 'Complete hashed pet origin required')
    require((int.from_bytes(raw[2:4], 'little'), int.from_bytes(raw[35:37], 'little'), raw[30])
            == (p['resource'], p['level'], p['variant']), 'Pet origin identity differs from current view')
    return raw


def ready(s):
    return complete(s) and s['world'].get('synthesis_techniques_complete') is True


def stationary(s, slot):
    rows = [m for m in s['latest'] if m['slot'] == slot]
    require(len(rows) == 1, 'Unique current actor required')
    m = rows[0]
    require(m.get('position_valid') is True and not m.get('position_requires_resync')
            and m['cell'] == m['target'] and not m.get('attack'), 'Fresh stationary actor required')
    return m


def scope(s, *, active=False):
    require(ready(s), 'Complete current owned entry required')
    w = s['world']; p = w['player']
    require(p['name'] == CHARACTER and p['level'] == 15 and w['map'] in ('057', '003')
            and p.get('status', 0) == 0 and 0 < p['hp'] == p['stats'][10] <= p['max_hp'] == p['stats'][12]
            and not w['inventory']['equipment'], 'Dedicated living Lv15 unequipped character required')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'], 'Idle peaceful entry required')
    require(len(w['pets']) == 6 and {k for k, v in w['pets'].items() if v['storage'] == 0}
            == ({'0:0'} if active else set()), 'Six pets and expected active roster required')
    require(all(v.get('stats_current') is True for v in w['pets'].values()), 'Complete current pet stats required')
    require({m['slot'] for m in s['latest']} == ({0, 1} if active else {0}), 'Unexpected owned motion roster')
    stationary(s, 0)


def source(s, profile_id=None, *, active=False, awaiting_revival=False):
    p = fixed_profile(profile_id)
    require(not awaiting_revival or not active and profile_id in ('own-pet15-level3-v1', 'own-pet21-level3-v1'),
            'Only fixed pocket15/21 may use the revival prerequisite')
    if 'active_slot' in p:
        require(active and not awaiting_revival, 'Existing active pet only; no lifecycle prerequisite')
        return active_source(s, p)
    variant = 1 if awaiting_revival else p['variant']
    scope(s, active=active)
    if profile_id is not None:
        for row in s['world']['pets'].values(): origin_bytes(row)
    pet = s['world']['pets'].get('0:0' if active else '1:' + str(p['pocket_slot']))
    require(pet and pet['storage'] == (0 if active else 1) and pet['slot'] == (0 if active else p['pocket_slot'])
            and all(type(pet[k]) is int for k in ('storage','slot','resource','level','variant'))
            and pet['resource'] == p['resource'] and pet['level'] == p['pet_level'] and pet['variant'] == variant
            and pet.get('status', variant) == variant and type(pet['generation']) is int and pet['generation'] > 0
            and (0 if awaiting_revival else 1) <= pet['hp'] == pet['stats'][10] <= pet['max_hp'] == pet['stats'][12]
            and (0 if awaiting_revival else p['mp_cost']) <= pet['stats'][11] <= pet['stats'][13], 'Fresh exact profile pocket/identity and sufficient MP required')
    if active:
        require(stationary(s, 1)['generation'] == pet['generation'], 'Current pet motion generation required')
    return deepcopy(pet)


def monsters(s):
    result = []
    for key, e in s['world']['entities'].items():
        if (e.get('kind') != 4 or type(e.get('id')) is not int or not 0 <= e['id'] <= 1023
                or key != '4:' + str(e['id']) or e.get('key') != key
                or e.get('status') == 1 or e.get('hp', 0) <= 0
                or type(e.get('entry_generation')) is not int or e['entry_generation'] < 1
                or type(e.get('resource')) is not int or not 1 <= e['resource'] <= 65535):
            continue
        if ('target' in e and e['cell'] != e['target']) or ('target' not in e and 'deadline' in e):
            continue
        result.append(e)
    return result


def target(s, actor_slot, *, allowed_maps=('003',)):
    require(s['world']['map'] in allowed_maps, 'Unsupported current monster selection map')
    cell = stationary(s, actor_slot)['cell']
    options = [(max(abs(a-b) for a, b in zip(cell, e['cell'])), e['id'], e) for e in monsters(s)]
    options = [row for row in options if row[0] <= 8]
    require(options, 'No fresh stationary living monster within8; no cast')
    return deepcopy(min(options, key=lambda r: r[:2])[2])


def intent(s, profile_id=None):
    p = fixed_profile(profile_id)
    pet = source(s, profile_id, active=True)
    e = target(s, pet['slot']+1, allowed_maps=ACTIVE_MAPS if 'active_slot' in p else ('003',))
    require(writes(s).get('zone:send:152', 0) == 0, 'An98 already exists in this entry; no further cast')
    caster = {k: pet[k] for k in ('slot', 'generation', 'resource', 'level')}
    capability = expected_profile(p, caster)
    caps = s.get('pet_target_capabilities')
    require(type(caps) is dict and set(caps) == {'casters'} and type(caps['casters']) is list,
            'Fresh pet target capabilities required')
    matches = [c for c in caps['casters'] if c.get('caster', {}).get('slot') == caster['slot']]
    require(len(matches) == 1 and ('active_slot' in p or len(caps['casters']) == 1),
            'Exact one selected current caster capability required')
    c = matches[0]
    require(set(c) == {'caster', 'profile', 'cooldown_until'} and c['caster'] == caster
            and c['profile'] == capability and type(c['cooldown_until']) in (int,float)
            and math.isfinite(c['cooldown_until'])
            and 0 <= c['cooldown_until'] <= s['bridge_ms'], 'Exact fresh capability or cooldown mismatch')
    op = s.get('pet_target_operation') or {}
    require(not op or op.get('prior_session') is True or op.get('status') in RESOLVED,
            'Unresolved previous cast; no further cast')
    return dict(epoch=s['epoch'], caster=caster,
                target=dict(kind=4, id=e['id'], generation=e['entry_generation'], resource=e['resource']),
                expected={k:p[k] for k in ('skill', 'level', 'mp_cost')})


def assets(w, selected_key):
    """Protect every stable decoded asset; retain full snapshots separately.

    Only selected-pet placement and owner/selected-pet HP/MP are normalized.
    Other pet stats, all inventory fields/GP/skills/quests/44 stay exact.
    """
    a = stable_assets(w); a.pop('map')
    a['player'].pop('hp', None)
    a['player']['stats'] = deepcopy(w['player']['stats']); a['player']['stats'][10:12] = [None, None]
    a['synthesis_techniques'] = deepcopy(w['synthesis_techniques'])
    a['section44'] = deepcopy(w['initial_sections']['0x44'])
    require(selected_key in a['pets'], 'Selected pet missing; no identity substitution')
    selected = a['pets'].pop(selected_key)
    selected['storage'] = selected['slot'] = None; selected['stats'][10:12] = [None, None]
    a['selected_pet'] = selected
    # Keep non-target full origins exact. Selected-pet immutable raw spans follow
    # the existing recall evidence contract; budget/time/HPMP are not identities.
    if all('origin' in p or 'record_hex' in p for p in w['pets'].values()):
        a['other_pet_origins'] = {k:origin_bytes(p).hex() for k,p in w['pets'].items() if k != selected_key}
        raw = origin_bytes(w['pets'][selected_key])
        a['selected_pet_origin_identity'] = [raw[start:end].hex() for start,end in ((2,30),(31,35),(90,92))]
    return a


def full_assets(w):
    result = stable_assets(w)
    result['player']['stats'] = deepcopy(w['player']['stats'])
    result['synthesis_techniques'] = deepcopy(w['synthesis_techniques'])
    result['section44'] = deepcopy(w['initial_sections']['0x44'])
    return result


def check_assets(x, baseline, s, selected_key, label):
    require(ready(s), 'Full assets required for comparison')
    actual = assets(s['world'], selected_key)
    x.report.setdefault('asset_differences', {})[label] = differences(baseline, actual)
    if 'initial_assets' in x.report:
        x.report.setdefault('full_asset_differences', {})[label] = differences(
            x.report['initial_assets'], full_assets(s['world']))
    x.report.setdefault('vitals', {})[label] = dict(owner=deepcopy(s['world']['player']['stats'][10:14]),
        pet=deepcopy(s['world']['pets'][selected_key]['stats'][10:14]), selected_key=selected_key)
    x.save()
    require(not x.report['asset_differences'][label], 'Protected non-target asset difference; root review required')
    for actor in (s['world']['player'], s['world']['pets'][selected_key]):
        stats = actor['stats']
        require(all(type(stats[i]) is int and 0 <= stats[i] <= stats[i+2] for i in (10,11))
                and actor['hp'] == stats[10] and actor['max_hp'] == stats[12], 'Invalid authoritative HP/MP bounds')


def send_delta(before, after, opcode):
    require(before['epoch'] == after['epoch'], 'Entry changed; send delta cannot be inferred across recovery')
    a, b = writes(before), writes(after)
    delta = {k: b.get(k, 0)-a.get(k, 0) for k in set(a) | set(b) if b.get(k, 0) != a.get(k, 0)}
    require(delta == {'zone:send:' + str(opcode): 1}, 'Exactly one reviewed command required; extra98/other write forbidden')
    return delta


def revival_intent(s, profile_id):
    pet = source(s, profile_id, awaiting_revival=True)
    item = s['world']['inventory']['pocket'].get('2')
    fields = {'slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level'}
    require(type(item) is dict and set(item) == fields and all(type(item[k]) is int for k in fields)
            and item['slot'] == 2 and item['item'] == 8115 and 1 <= item['count'] <= 999
            and all(item[k] == 0 for k in fields - {'slot', 'item', 'count'}), 'Exact ordinary8115 source slot2 required')
    return dict(epoch=s['epoch'], item_slot=2, pocket_slot=pet['slot'], expected_item=deepcopy(item),
                expected_source=pet, expected_gold=s['world']['player']['gold'])


def revived_projection(pet):
    """T354/T664 pure A4 derivation; the old 67 is evidence, never rewritten."""
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from pet_view import PetView
        from owner_pet_session import _rows
        projection = PetView.from_packet(b'\x67' + origin_bytes(pet))
        def row(p): return _rows({'pet':dict(generation=pet['generation'], projection=p.public())})['pet']
        require(row(projection) == pet, 'Revival requires the complete current packet projection')
        return row(projection.revived())
    finally: sys.path.pop(0)


def consumed_scroll(body):
    item = deepcopy(body['expected_item'])
    item['count'] -= 1
    return item if item['count'] else None


def revival_proof(before, after, body, rid, packets):
    """One actual C3 and ordered A4/85 plus the exact current A4 projection."""
    scope(after)
    require(after['epoch'] == body['epoch'] == before['epoch'], 'Revival entry changed; do not infer an ACK')
    key = '1:' + str(body['pocket_slot'])
    projected = revived_projection(body['expected_source'])
    require(after['world']['pets'].get(key) == projected, 'A4 must revive only the original pocket projection')
    op = dict(kind='pet_revive_scroll', request_id=rid, epoch=body['epoch'], item_slot=2,
              pocket_slot=body['pocket_slot'], source_generation=body['expected_source']['generation'],
              item_count_before=body['expected_item']['count'], gold_before=body['expected_gold'], status='confirmed')
    require(after.get('pet_revive_scroll_operation') == op, 'Exact current confirmed revival receipt required')
    send_delta(before, after, 0xc3)
    expected = deepcopy(before['world']); expected['pets'][key] = projected
    item = consumed_scroll(body)
    if item is None: expected['inventory']['pocket'].pop('2')
    else: expected['inventory']['pocket']['2'] = item
    a, b = full_assets(expected), full_assets(after['world'])
    # Owner natural HP/MP may advance; all economic and other pet values stay exact.
    for value in (a, b):
        value['player'].pop('hp', None); value['player']['stats'][10:12] = [None, None]
    require(a == b, 'Revival changed protected assets beyond one8115 and selected A4')
    require(all(origin_bytes(p) == origin_bytes(after['world']['pets'][k])
                for k,p in before['world']['pets'].items() if k != key), 'Non-target origin changed during revival')
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from gameplay import inventory_delta
        relevant = [r for r in safe_rows(packets) if r['epoch'] == body['epoch']
                    and bytes.fromhex(r['data'])[0] in (0xa4, 0x85)]
        require(len(relevant) == 2 and bytes.fromhex(relevant[0]['data']) == bytes((0xa4, body['pocket_slot']))
                and bytes.fromhex(relevant[1]['data'])[0] == 0x85
                and inventory_delta(bytes.fromhex(relevant[1]['data'])) == (2, item)
                and bytes.fromhex(relevant[1]['data'])[2] == (1 if item else 0),
                'Exactly one ordered actual A4 then source85 required')
        for opcode in (0xa4, 0x85):
            name = 'zone:receive:' + str(opcode)
            require(after['packet_counts'].get(name, 0) - before['packet_counts'].get(name, 0) == 1,
                    'Revival RX count differs from raw proof')
        return dict(receipt=op, A4=deepcopy(relevant[0]), source85=deepcopy(relevant[1]))
    finally: sys.path.pop(0)


def revive_once(x, body):
    require(not x.report.get('revival_attempted') and not any(q['path'] == REVIVE_PATH for q in x.report['requests']),
            'Revival already attempted; never retry')
    x.report['revival_attempted'] = True; x.save()
    return x.click('#pet-revive-scroll-confirm', REVIVE_PATH, body, fresh=True)


def revive_first(x, s, raw, profile_id):
    body = revival_intent(s, profile_id)
    x.report['before_revival_assets'] = full_assets(s['world']); x.save()
    x.panel('pets')
    def preview():
        x.page.locator('#pet-revive-scroll-item').select_option('2')
        x.page.locator('#pet-revive-scroll-source').select_option(str(body['pocket_slot']))
    count, counts = len(x.report['requests']), writes(s)
    preview(); x.shot('revival_preview'); x.page.locator('#pet-revive-scroll-cancel').click()
    require(count == len(x.report['requests']) and counts == writes(x.state()), 'Revival preview/cancel sent a command')
    x.report['revival_cancel_zero_POST'] = True
    s = x.snapshot('before_revival'); body = revival_intent(s, profile_id); preview()
    offset = raw.stat().st_size
    revive_once(x, body); rid = x.report['requests'][-1]['body']['request_id']
    after = x.wait(lambda q: (q.get('pet_revive_scroll_operation') or {}).get('request_id') == rid
                   and (q.get('pet_revive_scroll_operation') or {}).get('status') != 'pending', timeout=40)
    x.snapshot('revival_result', after)
    x.report['revival_raw_proof'] = revival_proof(s, after, body, rid, read_rows(raw, offset)); x.save()
    # A4 leaves record30=1 in the old origin. Get a real new67 before the
    # ordinary source/asset helpers; never patch raw bytes to make them match.
    require(not x.report.get('revival_resync_attempted'), 'Revival refresh already attempted')
    x.report['revival_resync_attempted'] = True; x.save()
    x.write('/api/resync', dict(epoch=after['epoch']),
            lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', after['epoch']))
    fresh = x.wait(lambda q: ready(q) and q['epoch'] > after['epoch'], timeout=60)
    require(writes(fresh) == {'zone:send:100':1, 'zone:send:105':1}, 'Revival recovery replayed a command')
    pet = source(fresh, profile_id)
    key = '1:' + str(body['pocket_slot'])
    # Compare stable assets against the observed A4 projection without asking
    # origin_bytes to misread its stale raw state byte as current state.
    expected = assets(s['world'], key)
    expected['selected_pet']['variant'] = 0
    if consumed_scroll(body) is None: expected['inventory']['pocket'].pop('2')
    else: expected['inventory']['pocket']['2'] = consumed_scroll(body)
    check_assets(x, expected, fresh, key, 'revival_recovered')
    require(pet.get('provenance') == 'packet' and pet.get('projection_revision') == 0
            and fresh['world']['map'] == s['world']['map'], 'Fresh same-map packet67 required after A4')
    x.snapshot('revival_recovered', fresh); return fresh


def summon_rejection_proof(before, after, rid, pocket, packets):
    expected = dict(kind='pet_summon', request_id=rid, epoch=before['epoch'], pocket_slot=pocket['slot'],
                    active_slot=0, source_generation=pocket['generation'], status='rejected')
    require(after['epoch'] == before['epoch'] and after['world'].get('pet_operation') == expected,
            'Exact same-entry summon rejection required')
    scope(after); send_delta(before, after, 0x8d)
    require(after['world']['pets'] == before['world']['pets'], 'Rejected summon changed the roster')
    evidence = [r for r in safe_rows(packets) if r['epoch'] == before['epoch']
                and bytes.fromhex(r['data'])[0] in (0x8f, 0x90, 0x91)]
    require(len(evidence) == 1 and bytes.fromhex(evidence[0]['data']) == bytes((0x90, pocket['slot'])),
            'Actual matching90 required; no competing lifecycle result')
    return dict(receipt=expected, rejection90=deepcopy(evidence[0]))


def finish_summon_rejection(x, before, after, baseline, source_key, pocket, rid, packets):
    require(not x.report.get('summon_rejection_recovery_attempted'), 'Summon rejection already handled; never retry')
    x.report['summon_rejection'] = summon_rejection_proof(before, after, rid, pocket, packets)
    x.report['actual_outcome'] = 'not_attempted_summon_level_rejected'; x.save()
    check_assets(x, baseline, after, source_key, 'summon_rejected')
    require(not any(q['path'] == CAST_PATH for q in x.report['requests']), 'No cast allowed after summon rejection')
    x.report['summon_rejection_recovery_attempted'] = True; x.save()
    x.write('/api/resync', dict(epoch=after['epoch']),
            lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', after['epoch']))
    fresh = x.wait(lambda q: ready(q) and q['epoch'] > after['epoch'], timeout=60)
    require(writes(fresh) == {'zone:send:100':1, 'zone:send:105':1}, 'Rejected-summon recovery replayed a command')
    scope(fresh); check_assets(x, baseline, fresh, source_key, 'summon_rejected_recovered')
    x.snapshot('final_assets', fresh); x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error/source drift')
    x.report.update(status='observed_summon_level_rejected_requires_root_review', source_hashes_stable=True)
    x.save()


def cast_once(x, body, *, timeout=None):
    require(not x.report.get('cast_once_attempted') and not any(q['path'] == CAST_PATH for q in x.report['requests']), 'Cast already attempted; never retry')
    x.report['cast_once_attempted'] = True; x.save()
    if timeout is not None:
        return x.write(CAST_PATH, body, lambda:x.page.locator('#pet-target-confirm').click(timeout=timeout), fresh=True)
    return x.click('#pet-target-confirm', CAST_PATH, body, fresh=True)


def terminal(s, rid):
    op = s.get('pet_target_operation') or {}
    return op.get('request_id') == rid and op.get('status') in TERMINAL


def safe_rows(rows):
    """Existing sanitized RX log; additionally strip unknown99/9A value tails."""
    result = []
    for row in rows:
        if row.get('direction', 'receive') != 'receive' or row.get('role', 'zone') != 'zone': continue
        b = bytearray.fromhex(row['data'])
        if not b or b[0] == 0x98: continue
        r = deepcopy(row)
        if b[0] in (0x99, 0x9a):
            size, offset = (8, 6) if b[0] == 0x99 else (11, 8)
            if len(b) != size: continue
            b[offset:offset+2] = bytes(2)
            r['redactions'] = [dict(offset=offset, length=2, reason='uninterpreted_skill_value')]
        r['data'] = b.hex(); result.append(r)
    return result


def read_rows(raw, offset):
    require(raw.exists() and raw.stat().st_size >= offset, 'Capture missing/truncated')
    with raw.open('rb') as f:
        f.seek(offset)
        return safe_rows([json.loads(line) for line in f if line.strip()])


def proofs(rows, entry, body, before_mp, owner_id):
    p = body_profile(body); slot = body['caster']['slot']
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from skill_cast import skill_alarm, skill_broadcast
        from pet_control import parse_pet_control
        from skill_effects import skill_effects
        result = dict(alarms99=[], adjacent_pet_mp_debits=[], pet_mp_updates=[], broadcasts9A=[], combat_packets=[],
                      pet15_ends45=[], expected=deepcopy(body['expected']),
                      context={k:deepcopy(body[k]) for k in ('epoch','caster','target')})
        last = before_mp
        ordered = safe_rows(rows)
        order = {id(row):i for i,row in enumerate(ordered)}
        for row in ordered:
            if row['epoch'] != entry: continue
            b = bytes.fromhex(row['data'])
            if b[0] in (0x7b, 0x7c): result['combat_packets'].append(row)
            if b[0] == 0x99:
                a = skill_alarm(b)
                if (a['caster_kind'], a['target_kind'], a['target_id'], a['skill']) == (slot, 4, body['target']['id'], p['skill']):
                    result['alarms99'].append(dict(parsed=a, packet=row))
            if b[0] == 0x9a:
                a = skill_broadcast(b)
                if (a['source_kind'], a['source_id'], a['target_kind'], a['target_id'], a['skill'], a['level']) == (slot, owner_id, 4, body['target']['id'], p['skill'], p['level']):
                    result['broadcasts9A'].append(dict(parsed=a, packet=row))
            if b[0] == 0x45 and p['skill'] == 15:
                a = skill_effects(b)
                if (a['kind'], a['entity'], a['action']) == (4, body['target']['id'], 1) and {'skill':15,'effect':4} in a['effects']:
                    result['pet15_ends45'].append(dict(parsed=a, packet=row))
            if b[0] in (0xbc, 0xbd) and len(b) > 1 and b[1] == slot:
                e = parse_pet_control(b)
                if e['kind'] == 'active_stats': value = e['stats'][11]
                elif e['index'] == 11: value = e['value']
                else: continue
                update = dict(before=last, after=value, packet=row)
                result['pet_mp_updates'].append(update)
                if last-value == p['mp_cost']: result['adjacent_pet_mp_debits'].append(update)
                last = value
        # A completed request is not invalidated by an ordinary attack arriving
        # later in the same browser polling window. Preserve both sets and use
        # actual RX order, never timestamps or target damage, for the boundary.
        alarms = result['alarms99']; debits = result['adjacent_pet_mp_debits']
        values = {a['parsed']['raw_result'] for a in alarms}
        boundary = None
        if len(values) == 1:
            value = next(iter(values)); alarm_at = order[id(alarms[0]['packet'])]
            if value in (1,14) and len(debits) == 1:
                boundary = max(alarm_at, order[id(debits[0]['packet'])])
            elif value in (0,2,4,6,9) and not debits:
                boundary = alarm_at
        result['result_closure_capture_index'] = boundary
        result['combat_before_result_closure'] = [r for r in result['combat_packets'] if boundary is None or order[id(r)] <= boundary]
        result['post_result_combat'] = [r for r in result['combat_packets'] if boundary is not None and order[id(r)] > boundary]
        return result
    finally: sys.path.pop(0)


def verify_receipt(op, body, rid, proof):
    p = body_profile(body)
    require(proof.get('expected') == body['expected']
            and proof.get('context') == {k:body[k] for k in ('epoch','caster','target')},
            'Proof belongs to another fixed profile/context')
    require(op.get('kind') == 'pet_target' and op.get('epoch') == body['epoch']
            and op.get('request_id') == rid and op.get('caster') == body['caster']
            and op.get('target') == body['target'] and op.get('skill') == p['skill'] and op.get('level') == p['level']
            and op.get('status') in TERMINAL
            and (not op.get('prior_session') or op['status'] == 'unconfirmed'), 'Unrelated/prior-session receipt')
    require('expected' not in op or op['expected'].get('cost') == p['mp_cost'], 'Receipt cost differs from fixed profile')
    if op['status'] == 'unconfirmed': return 'unconfirmed'
    raw = op.get('raw_result')
    expected = {1:'confirmed', 14:'resisted', 0:'failed', 2:'rejected', 4:'rejected', 6:'rejected', 9:'rejected'}
    require(type(raw) is int and expected.get(raw) == op['status'] and op.get('result_observed') is True
            and proof['alarms99'] and all(a['parsed']['raw_result'] == raw for a in proof['alarms99']),
            'Actual matching99 missing or contradictory')
    require(not proof.get('combat_before_result_closure', proof['combat_packets']), 'Combat overlaps pending result; attribution requires root review')
    debit = bool(proof['adjacent_pet_mp_debits'])
    require(op.get('mp_observed') is (op['status'] in ('confirmed', 'resisted'))
            and debit == op['mp_observed'], 'Actual pet adjacent profile MP and result disagree')
    decreases = [u for u in proof['pet_mp_updates'] if u['after'] < u['before']]
    require(decreases == proof['adjacent_pet_mp_debits'] and len(decreases) == int(debit),
            'Unexplained or repeated pet MP decrease; no automatic retry')
    return op['status']


def lifecycle_proof(rows, epoch, *, summon, pocket_slot, profile_id=None):
    p = fixed_profile(profile_id)
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from pet_control import parse_pet_control
        from entry import pet_entry
        conversion = None
        for row in safe_rows(rows):
            if row['epoch'] != epoch: continue
            b = bytes.fromhex(row['data'])
            if b[0] == (0x8f if summon else 0x8e):
                e = parse_pet_control(b)
                if e['active_slot'] == 0 and e['pocket_slot'] == pocket_slot: conversion = row
            elif conversion and summon and b[:2] == b'\xbc\x00':
                parse_pet_control(b); return dict(conversion=conversion, fullBC=row)
            elif conversion and not summon and b[0] == 0x67:
                e = pet_entry(b)
                if (e['storage'], e['slot'], e['resource'], e['level'], e['variant']) == (1, pocket_slot, p['resource'], p['pet_level'], p['variant']):
                    return dict(conversion=conversion, pocket67=row)
        raise AssertionError('Ordered actual lifecycle dual proof missing')
    finally: sys.path.pop(0)


def prepare_target(x, s, profile_id=None):
    """At most two short surveys or one bounded approach, before summoning."""
    for attempt in range(3):
        source(s, profile_id)
        try: target(s, 0); return s
        except AssertionError: pass
        visible = monsters(s)
        if visible:
            goal = x.page.evaluate('''entities=>{
              const w=worldPreview,from=w.sim.player.cell,options=[];
              for(const e of entities){const [tx,ty]=e.cell;
                if(Math.max(Math.abs(tx-from.x),Math.abs(ty-from.y))>24)continue;
                for(let x=tx-4;x<=tx+4;x++)for(let y=ty-4;y<=ty+4;y++){
                  const r=w.nav.find(from,{x,y});
                  if(r.status==='ok'&&r.path.length>1&&r.path.length<=17){
                    const plan=w.planMove({x,y},{route:'astar',maxSteps:8,maxNativeSteps:9});
                    if(plan.status==='ok'&&(__INTERIOR__)(w,plan))options.push({cell:[x,y],length:r.path.length,key:e.key});}}
              }options.sort((a,b)=>a.length-b.length||a.key.localeCompare(b.key));return options[0]||null;
            }'''.replace('__INTERIOR__', INTERIOR_PARTY), visible)
            require(goal, 'No short approach to actual visible monster')
            x.report['approach_hint'] = goal; x.save()
            s = settle_owner(x, walk(x, goal['cell'], limit=4))
            source(s, profile_id); target(s, 0); return s
        require(attempt < 2, 'No visible monster after two surveys; stop')
        goal = x.page.evaluate('''()=>{
          const w=worldPreview,from=w.sim.player.cell;
          for(const [dx,dy] of [[4,0],[-4,0],[0,4],[0,-4]]){
            const cell={x:from.x+dx,y:from.y+dy},r=w.nav.find(from,cell);
            if(r.status==='ok'&&r.path.length>1&&r.path.length<=9){
              const plan=w.planMove(cell,{route:'astar',maxSteps:8,maxNativeSteps:9});
              if(plan.status==='ok'&&(__INTERIOR__)(w,plan))return [cell.x,cell.y];}}
          return null;
        }'''.replace('__INTERIOR__', INTERIOR_PARTY))
        require(goal, 'No short interior survey route')
        s = settle_owner(x, walk(x, goal, limit=2)); x.snapshot('survey_' + str(attempt+1), s)
    raise AssertionError('Target preparation exhausted')


def settle_owner(x, s):
    """One normal resync can replace an ended segment with real entry position.

    No elapsed-time coordinate rewrite, and never used after summon or cast.
    """
    try:
        stationary(s, 0)
        return s
    except AssertionError:
        pass
    require(ready(s) and s['world']['map']=='003' and s['pending'] is None
            and not any(p['storage']==0 for p in s['world']['pets'].values())
            and not s['world']['combat']['target']
            and not any(q['path']==CAST_PATH for q in x.report['requests'])
            and not x.report.get('precast_position_resync'), 'Position resync unavailable; stop')
    x.page.wait_for_function('()=>{const w=worldPreview;return w.live.ready&&!w.live.pending.size&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length&&!a.segment)}',timeout=20000)
    x.snapshot('before_position_resync',s);epoch=s['epoch']
    x.report['precast_position_resync']=True;x.save()
    x.write('/api/resync',dict(epoch=epoch),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
    fresh=x.wait(lambda q:ready(q) and q['epoch']>epoch and q['world']['map']=='003',timeout=60)
    require(writes(fresh)=={'zone:send:100':1,'zone:send:105':1},'Position recovery replayed a command')
    stationary(fresh,0);x.snapshot('position_resynced',fresh)
    return fresh


def pet_terminal(s, rid):
    op = (s.get('world') or {}).get('pet_operation') or {}
    return op.get('request_id') == rid and op.get('status') != 'pending'


def target_observation(s, body):
    """Record server projection even after death/removal; never reselect a target.

    Absence is not a death proof, nor is an HP difference a damage attribution.
    The complete snapshots and raw capture remain available for root review.
    """
    key = '4:' + str(body['target']['id'])
    e = (s.get('world') or {}).get('entities', {}).get(key)
    same = s['epoch'] == body['epoch'] and e is not None and (
        e.get('entry_generation'), e.get('resource')) == (body['target']['generation'], body['target']['resource'])
    return dict(epoch=s['epoch'], target=deepcopy(body['target']), same_generation=same,
                entity=deepcopy(e) if same else None, unavailable_or_replaced=not same)


def recover_unknown(x, s, baseline, body):
    """One authority-only refresh, no economic writes and no fabricated ACK."""
    x.report['cast_recovery_attempted'] = True; x.save()
    if not ready(s): s = x.wait(ready, timeout=60)
    if s['epoch'] == body['epoch']:
        x.write('/api/resync', dict(epoch=s['epoch']),
                lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', s['epoch']))
        s = x.wait(lambda q:ready(q) and q['epoch'] > body['epoch'], timeout=60)
    require(s['epoch'] > body['epoch'] and writes(s) == {'zone:send:100':1,'zone:send:105':1},
            'Unknown-result recovery replayed a command')
    x.snapshot('unconfirmed_recovered', s)
    if 'active_slot' in body_profile(body):
        check_active_assets(x, s, 'unconfirmed_recovered')
    else: check_assets(x, baseline, s, '0:0', 'unconfirmed_recovered')
    x.report.setdefault('partial_reasons', []).append(
        'Cast evidence requires root review; recovery does not complete old ACK; no recall/cast retry.')
    x.save()
    return s


def recover_cast_error(x):
    """Best-effort recovery after an ambiguous write/proof error, never twice.

    Once recall itself was attempted, its unknown lifecycle belongs to root
    review. A fully proved T928 preparation can recover the later single cast;
    neither path repeats or reverses an economic operation.
    """
    casts = [q for q in x.report['requests'] if q['path'] == CAST_PATH]
    if (len(casts) != 1 or x.report.get('cast_recovery_attempted')
            or any(q['path'] == '/api/pets/recall' for q in x.report['requests'])
            and not x.report.get('pet19_preparation_complete')): return
    recover_unknown(x, x.state(), x.report['protected_initial_assets'], casts[0]['body'])


def active_scope(s, *, roster=None):
    roster = ACTIVE_ROSTER if roster is None else roster
    require(ready(s) and s.get('connected') is True, 'Complete connected owned entry required')
    w = s['world']; owner = w['player']
    require(owner['name'] == 'arlen1707' and owner['type'] == 0 and owner['level'] == 200
            and w['map'] in ACTIVE_MAPS and owner.get('status', 0) == 0
            and 0 < owner['hp'] == owner['stats'][10] <= owner['max_hp'] == owner['stats'][12],
            'Current living owned slot0 Lv200 character required')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'], 'Idle peaceful entry required')
    require({k:p['resource'] for k,p in w['pets'].items()} == roster,
            'Exact frozen owned roster required')
    require({m['slot'] for m in s['latest']} == {0} | {int(k[2:])+1 for k in roster if k.startswith('0:')}, 'Complete owned motion roster required')
    for key, pet in w['pets'].items():
        require(key == str(pet['storage']) + ':' + str(pet['slot']) and pet.get('stats_current') is True,
                'Complete exact current pet placement required')
        origin_bytes(pet)


def active_source(s, p):
    active_scope(s, roster=PET19_ROSTER if p['profile_id'] == PET19 else None); stationary(s, 0)
    pet = s['world']['pets']['0:' + str(p['active_slot'])]
    require(all(type(pet[k]) is int for k in ('slot','storage','resource','level','variant','generation'))
            and pet['slot'] == p['active_slot'] and pet['storage'] == 0
            and pet['resource'] == p['resource'] and pet['level'] == p['pet_level']
            and pet['variant'] == 0 and pet.get('status', 0) == 0 and pet['generation'] > 0
            and 0 < pet['hp'] == pet['stats'][10] <= pet['max_hp'] == pet['stats'][12]
            and p['mp_cost'] <= pet['stats'][11] <= pet['stats'][13],
            'Fresh exact active profile/state0 and sufficient MP required')
    require(stationary(s, pet['slot']+1)['generation'] == pet['generation'], 'Current pet motion generation required')
    return deepcopy(pet)


def active_assets(w):
    a = full_assets(w); a.pop('map')
    a['pet_origin_identity'] = {}
    for key, pet in w['pets'].items():
        raw = origin_bytes(pet)
        # A proved543 summon retains its actual pocket0 origin until reentry.
        # Normalize only that explicit address transition, retaining all other
        # raw identity bytes and the current storage/slot in full_assets.
        identity = raw[:35]
        if pet['storage'] == 0 and raw[:2] != bytes((0,pet['slot'])):
            require((pet['resource'],pet['level'],pet['slot'],raw[:2]) == (543,200,0,b'\x01\x00'),
                    'Unexpected active origin placement')
            identity = b'\x00\x00' + raw[2:35]
        a['pet_origin_identity'][key] = ([identity.hex(),raw[90:92].hex()]
                                        if pet['storage'] == 0 else raw.hex())
    return a


def check_active_assets(x, s, label, *, observation_limit_seconds=600, reference=None, roster=None):
    """Keep full deltas; classify observed timers/vitals without a save claim."""
    ref = reference if reference is not None else x.report['active_initial_state']
    previous = ref if reference is not None else x.report.get('active_previous_state', ref)
    a, b = active_assets(ref['world']), active_assets(s['world'])
    record = dict(differences=deepcopy(differences(a,b)), crossed_epoch=previous['epoch'] != s['epoch'],
                  timers=[], vitals=[], experience=[])
    x.report.setdefault('active_asset_observations', {})[label] = record; x.save()
    active_scope(s, roster=roster if roster is not None else PET19_ROSTER if x.report['fixed_profile']['profile_id'] == PET19 else None)
    if not record['crossed_epoch']:
        require({k:p['generation'] for k,p in previous['world']['pets'].items()}
                == {k:p['generation'] for k,p in s['world']['pets'].items()},
                'Same-entry pet generation changed; no identity substitution')
    elapsed = (s['bridge_ms'] - ref['bridge_ms']) / 1000
    require(observation_limit_seconds in (600,3600) and 0 <= elapsed <= observation_limit_seconds, 'Finite asset observation window required')
    record['elapsed_seconds'] = elapsed
    record['observation_limit_seconds'] = observation_limit_seconds
    for group, items in b['inventory'].items():
        require(items.keys() == a['inventory'][group].keys(), 'Inventory slots changed')
        for slot, item in items.items():
            old = a['inventory'][group][slot]; duration = item['duration']
            if duration != old['duration']:
                require((group,old['item']) in EXISTING_TIMERS and type(duration) is int
                        and 0 < duration <= previous['world']['inventory'][group][slot]['duration'] <= old['duration']
                        and old['duration']-duration <= elapsed+5, 'Unexpected item duration change')
                record['timers'].append(dict(group=group, slot=slot, before=old['duration'], after=duration))
                item['duration'] = old['duration']
    # T930: only this proved active543/three3709 can expose elapsed seconds
    # on a fresh67. Keep raw/snapshot values and require explicit root review;
    # this bounded observation is not a claim about save-time clock behavior.
    for key, pet in b['pets'].items():
        old = a['pets'][key]
        prior = previous['world']['pets'][key]
        if pet['equipment_durations'] == old['equipment_durations'] == prior['equipment_durations']: continue
        actual = s['world']['pets'][key]
        raw = origin_bytes(actual)
        require(x.report['fixed_profile']['profile_id'] == PET19 and key == '0:0'
                and (record['crossed_epoch'] or (s['epoch'] != ref['epoch']
                     and pet['equipment_durations'] == prior['equipment_durations']
                     and raw == origin_bytes(prior))) and raw[:2] == b'\x00\x00'
                and all(v['resource'] == 543 and v['equipment_slots'] == 3
                        and v['equipment_items'] == [3709,3709,3709] for v in (old,pet,prior))
                and raw[101] == 3, 'Unreviewed pet equipment clock profile')
        for slot,(start,last,value) in enumerate(zip(old['equipment_durations'],prior['equipment_durations'],pet['equipment_durations'])):
            require(all(type(v) is int for v in (start,last,value)) and 0 < value <= last <= start
                    and start-value <= elapsed+5
                    and int.from_bytes(raw[102+6*slot:104+6*slot],'little') == 3709
                    and int.from_bytes(raw[104+6*slot:108+6*slot],'little') == value,
                    'Unexpected pet equipment duration or fresh67 mismatch')
            if value != start:
                record.setdefault('pet_equipment_timers',[]).append(dict(actor=key,slot=slot,item=3709,
                    before=start,previous=last,after=value,raw_hash=actual['origin']['raw_hash'],
                    category='cross_entry_pet_equipment_seconds_requires_root_review'))
        x.report.setdefault('partial_reasons',[]).append(label+':0:0:pet_equipment_seconds_requires_root_review')
        pet['equipment_durations'] = deepcopy(old['equipment_durations'])
    actors = [('owner',a['player'],b['player'],previous['world']['player'])] + [
        (key,a['pets'][key],b['pets'][key],previous['world']['pets'][key]) for key in a['pets'] if key.startswith('0:')]
    selected = '0:' + str(x.report['fixed_profile']['active_slot'])
    for key, old, now, prior in actors:
        for index in (10,11):
            value = now['stats'][index]
            require(type(value) is int and 0 <= value <= now['stats'][index+2], 'Invalid authoritative vital bounds')
            if value != prior['stats'][index]:
                category = ('cross_entry_vitals_requires_root_review' if record['crossed_epoch'] else
                            'selected_cast_mp' if key == selected and index == 11 and x.report.get('cast_attempted') else
                            'natural_recovery' if value >= prior['stats'][index] else 'unexpected_decrease_requires_root_review')
                record['vitals'].append(dict(actor=key,index=index,before=prior['stats'][index],after=value,category=category))
                if 'requires_root_review' in category:
                    x.report.setdefault('partial_reasons', []).append(label + ':' + key + ':' + category)
            now['stats'][index] = old['stats'][index]
        if key == 'owner': now['hp'] = old['hp']
        if now.get('experience') != old.get('experience'):
            record['experience'].append(dict(actor=key,before=old.get('experience'),after=now.get('experience')))
            # Preserve and stop on non-vital asset changes, even plausible gains.
    record['protected_differences'] = differences(a,b); x.save()
    require(not record['protected_differences'], 'Protected assets changed; root review required')
    x.report['active_previous_state'] = deepcopy(s); x.save()


def preparation_intent(s, *, summon=False):
    """Only original active0/1318 -> pocket5, then original pocket0/543 -> active0."""
    active_scope(s, roster=RECALLED_ROSTER if summon else ACTIVE_ROSTER)
    stationary(s, 0)
    for motion in s['latest']: stationary(s, motion['slot'])
    pet = deepcopy(s['world']['pets']['1:0' if summon else '0:0'])
    require(pet['resource'] == (543 if summon else 1318) and pet['level'] == 200
            and pet['variant'] == 0 and pet.get('status', 0) == 0
            and type(pet['generation']) is int and pet['generation'] > 0,
            'Fresh exact preparation source required')
    require(summon or stationary(s, 1)['generation'] == pet['generation'], 'Preparation actor generation differs')
    if summon:
        require(0 < pet['hp'] == pet['stats'][10] <= pet['stats'][12]
                and 50 <= pet['stats'][11] <= pet['stats'][13], 'Original543 must be living with50MP')
    op = s['world'].get('pet_operation')
    require(op is None or op.get('status') == 'confirmed', 'Prior lifecycle unresolved; no preparation')
    body = dict(epoch=s['epoch'], active_slot=0, expected_source=pet)
    if summon: body.update(pocket_slot=0, expected_target=None)
    return body


def preparation_frames(rows, epoch, owner):
    """Owner-only lifecycle bodies; no fabricated packets or sequence claims."""
    result = []
    for row in safe_rows(rows):
        if row['epoch'] != epoch: continue
        b = bytes.fromhex(row['data'])
        if b[0] in (0x67,0x53,0x8e,0x8f,0x90,0x91,0xa4): result.append(row)
        elif b[0] in (0xbc,0xbd,0xb6,0xb8) and len(b)>1 and b[1]<3: result.append(row)
        elif b[0] == 0x6e:
            identity = int.from_bytes(b[1:3], 'little')
            require(identity & 8191 != owner or identity >> 13 > 2,
                    'Owner pet state changed during preparation; stop for root review')
    return result


def snapshot_rx_prefix(s, rows):
    """Keep actual ordered RX at or before this bridge-clock snapshot."""
    entry = [r for r in safe_rows(rows) if r['epoch'] == s['epoch']]
    clock=lambda value:type(value) in (int,float) and math.isfinite(value) and value >= 0
    require(clock(s.get('bridge_ms')) and all(clock(r.get('received_ms')) for r in entry)
            and all(a['received_ms'] <= b['received_ms'] for a,b in zip(entry,entry[1:])),
            'Finite ordered RX/snapshot bridge clocks required; no write')
    # read_rows runs after the snapshot; later natural updates remain in the
    # capture but do not belong to this frozen lifecycle. Never sort or seed it.
    return [r for r in entry if r['received_ms'] <= s['bridge_ms']]


def preparation_lifecycle(s, rows):
    """Replay this actual entry up to the exact frozen snapshot, never seed views."""
    entry = snapshot_rx_prefix(s, rows)
    boundaries = [i for i,r in enumerate(entry) if bytes.fromhex(r['data'])[0] == 0x66]
    require(len(boundaries) == 1, 'One actual current66 boundary required')
    frames = preparation_frames(entry[boundaries[0]+1:], s['epoch'], s['world']['player']['entity_id'])
    life = PetLifecycle(s['epoch'])
    for seq,row in enumerate(frames,1): life.apply(bytes.fromhex(row['data']),s['epoch'],seq)
    require(not life.snapshot()['retired'] and _rows(life.snapshot()['records']) == s['world']['pets']
            and life.snapshot()['revision'] == s['world']['pet_roster_revision'],
            'Actual lifecycle prefix differs from frozen current pets; no write')
    return life


def preparation_proof(before, after, body, rid, life, packets, *, summon=False):
    """Existing pure intent reducers prove every ordered conversion and full record."""
    from copy import copy
    require(body == preparation_intent(before,summon=summon), 'Preparation request differs from fresh source')
    require(after['epoch'] == before['epoch'] == body['epoch'], 'Preparation entry changed; no inferred ACK')
    require(_rows(life.snapshot()['records']) == before['world']['pets']
            and life.snapshot()['revision'] == before['world']['pet_roster_revision'], 'Preparation lifecycle source differs')
    tracker = PetSummon(rid,0,0,life) if summon else PetRecall(rid,0,life)
    expected_receipt = dict(tracker.public(),status='confirmed')
    require(after['world'].get('pet_operation') == expected_receipt, 'Preparation unresolved or mismatched receipt; no next operation')
    frames = preparation_frames(packets,body['epoch'],before['world']['player']['entity_id'])
    result = None
    for row in frames:
        prior = copy(life); seq = life.snapshot()['last_sequence']+1
        packet = bytes.fromhex(row['data']); life.apply(packet,body['epoch'],seq)
        result = tracker.observe(packet,prior,life,body['epoch'],seq)
    require(result == 'confirmed' and not life.snapshot()['retired'], 'Actual ordered lifecycle dual proof missing')
    require(_rows(life.snapshot()['records']) == after['world']['pets']
            and life.snapshot()['revision'] == after['world']['pet_roster_revision'], 'Actual lifecycle/final full records differ')
    control = [bytes.fromhex(r['data'])[0] for r in frames if bytes.fromhex(r['data'])[0] not in (0xbc,0xbd)]
    require(control == ([0x8f] if summon else [0x53,0x8e,0x67]), 'Only one exact controlled storage transfer allowed')
    send_delta(before,after,0x8d if summon else 0x8c)
    for opcode in set(bytes.fromhex(r['data'])[0] for r in frames) - {0xbc,0xbd}:
        key = 'zone:receive:'+str(opcode)
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)
                == sum(bytes.fromhex(r['data'])[0] == opcode for r in frames), 'Actual lifecycle RX counts differ')
    return dict(receipt=expected_receipt,raw=frames,source=deepcopy(body['expected_source']),
                destination=deepcopy(after['world']['pets']['0:0' if summon else '1:5']))


def preparation_assets(x, before, after, proof, *, summon=False):
    """Only the proved transfer is projected; every other asset stays protected."""
    source_key, target_key = ('1:0','0:0') if summon else ('0:0','1:5')
    expected = deepcopy(before)
    require(target_key not in before['world']['pets'], 'Preparation destination was occupied')
    expected['world']['pets'].pop(source_key)
    # This row comes from the original reducer replay, including real BC/67,
    # never an invented67 or a broad omission of both pets from comparison.
    expected['world']['pets'][target_key] = deepcopy(proof['destination'])
    label = 'preparation_summoned' if summon else 'preparation_recalled'
    x.report.setdefault('preparation_asset_differences',{})[label] = differences(full_assets(before['world']),full_assets(after['world']))
    x.save()
    check_active_assets(x,after,label,reference=expected,roster=PET19_ROSTER if summon else RECALLED_ROSTER)


def preparation_once(x, body, *, summon=False):
    name = 'summon' if summon else 'recall'; flag = 'preparation_'+name+'_attempted'
    require(not x.report.get(flag) and not any(q['path'] == '/api/pets/'+name for q in x.report['requests'])
            and not x.report.get('cast_once_attempted'), 'Preparation already attempted; never retry')
    require(not summon or x.report.get('preparation_recall_verified') is True, 'Recall proof required before summon')
    x.report[flag] = True; x.save()
    return x.write('/api/pets/'+name,body,lambda:x.page.locator('#pet-'+name+'-confirm').click(timeout=500),fresh=True)


def load_prepared_reference(path):
    """Explicit reviewed zero-cast preparation; never redo management on resume."""
    folder = (ROOT/path).resolve().parent
    require(folder.parent == ROOT/'docs/evidence' and re.fullmatch(r't928-pet19-actual[0-9]{2}',folder.name)
            and (ROOT/path).resolve().name == 'report.json', 'Reviewed preparation archive required')
    review=json.loads((folder/'root-review.json').read_text())
    require(review.get('status') == 'accepted_preparation_zero_cast' and review.get('preparation_verified') is True
            and review.get('cast_count') == 0, 'Root acceptance of zero-cast preparation required')
    for name in ('report.json','packets.ndjson','verify.py'):
        require(hashlib.sha256((folder/name).read_bytes()).hexdigest() == review['files'][name], 'Preparation archive changed')
    previous=json.loads((folder/'report.json').read_text())
    require(previous.get('pet19_preparation_complete') is True and previous.get('actual_outcome') == 'not_attempted'
            and previous.get('ended_offline') and previous.get('normal_close_verified')
            and previous['terminal_state']['world'] is None
            and not any(q['path'] == CAST_PATH for q in previous['requests']), 'Prior preparation unresolved or already cast')
    state=next(z['state']for z in reversed(previous['steps'])if z['state'].get('world'))
    active_scope(state,roster=PET19_ROSTER)
    return deepcopy(state),tuple(str((folder/n).relative_to(ROOT))for n in ('report.json','packets.ndjson','verify.py','root-review.json'))


def prepare_pet19(x, s, raw):
    require(raw is not None and raw.exists() and not x.report.get('preparation_recall_attempted')
            and not x.report.get('preparation_summon_attempted'), 'Fresh single preparation required')
    initial = next(step['state'] for step in x.report['steps'] if step['step']=='fresh_entry')
    if x.report.get('prepared_reference') is not None:
        require(writes(initial) == {'zone:send:100':1,'zone:send:105':1}, 'Prepared entry replayed a command')
        check_active_assets(x,initial,'prepared_fresh_reentry',reference=x.report['prepared_reference'],
                            roster=PET19_ROSTER,observation_limit_seconds=3600)
        x.report.update(pet19_preparation_complete=True,active_initial_state=deepcopy(initial),
            active_previous_state=deepcopy(initial),initial_assets=full_assets(initial['world']),
            protected_initial_assets=active_assets(initial['world']),
            retained_preparation=dict(active_slot0=543,pocket_slot5=1318,automatic_restore=False,already_proved=True))
        x.save();return initial
    active_scope(initial)
    require(writes(initial) == {'zone:send:100':1,'zone:send:105':1}, 'Fresh login replayed a command')
    x.report['preparation_initial_state'] = deepcopy(initial)
    check_active_assets(x,s,'before_preparation',reference=initial,roster=ACTIVE_ROSTER)
    x.panel('pets')
    for summon in (False,True):
        name = 'summon' if summon else 'recall'
        # Select only the existing normal UI; HTTP guard freezes full source.
        if summon:
            x.page.locator('#pet-summon-source').select_option('0',timeout=500)
            x.page.locator('#pet-summon-target').select_option('0',timeout=500)
        else: x.page.locator('#pet-recall-source').select_option('0',timeout=500)
        before = x.snapshot('preparation_before_'+name); body = preparation_intent(before,summon=summon)
        if summon:
            require(before['epoch'] == s['epoch'] and before['world']['pets']['1:0'] == s['world']['pets']['1:0'],
                    'Original pocket543 changed before summon')
            check_active_assets(x,before,'between_preparation_steps',reference=s,roster=RECALLED_ROSTER)
        else: check_active_assets(x,before,'preparation_recall_gate',reference=initial,roster=ACTIVE_ROSTER)
        offset = raw.stat().st_size
        life = preparation_lifecycle(before,read_rows(raw,x.report['preparation_capture_offset']))
        x.report.setdefault('preparation_raw_offsets',{})[name] = offset; x.save()
        preparation_once(x,body,summon=summon)
        rid = x.report['requests'][-1]['body']['request_id']
        after = x.wait(lambda q:pet_terminal(q,rid),timeout=15); x.snapshot('preparation_'+name+'_result',after)
        proof = preparation_proof(before,after,body,rid,life,read_rows(raw,offset),summon=summon)
        x.report.setdefault('preparation_proofs',{})[name] = proof; x.save()
        preparation_assets(x,before,after,proof,summon=summon)
        x.report['preparation_'+name+'_verified'] = True; x.save(); s = after
    x.report.update(pet19_preparation_complete=True,active_initial_state=deepcopy(s),active_previous_state=deepcopy(s),
        initial_assets=full_assets(s['world']),protected_initial_assets=active_assets(s['world']),
        retained_preparation=dict(active_slot0=543,pocket_slot5=1318,automatic_restore=False))
    x.save()
    return s


def prepare_active_target(x, profile_id, raw=None):
    def capture_initial():
        if 'active_initial_state' not in x.report:
            initial = next(step['state'] for step in x.report['steps'] if step['step'] == 'fresh_entry')
            active_scope(initial)
            require(writes(initial) == {'zone:send:100':1,'zone:send:105':1}, 'Fresh login replayed a command')
            x.report.update(active_initial_state=deepcopy(initial), initial_assets=full_assets(initial['world']),
                            protected_initial_assets=active_assets(initial['world']))
            x.save()
    def prepared(s):
        if profile_id == PET19 and not x.report.get('pet19_preparation_complete'):
            return prepare_pet19(x, s, raw)
        capture_initial()
        return s
    def selector(s):
        s = prepared(s); check_active_assets(x,s,'precast_selection')
        return intent(s,profile_id)
    def visibility(session,s):
        s = prepared(s); check_active_assets(x,s,'before_survey')
        return ensure_monster_visibility(session,s)
    def recoverable(error):
        if profile_id == PET19 and x.report.get('preparation_recall_attempted') and not x.report.get('pet19_preparation_complete'):
            return False
        return str(error) in ('No fresh stationary living monster within8; no cast', 'Fresh stationary actor required')
    return prepare_monster_target(x, selector, recoverable_selection=recoverable,
        allowed_start_maps=ACTIVE_MAPS, visibility_strategy=visibility)


def active_ui_stage(x, stage, body=None):
    """Read only bounded UI diagnostics; no text/HTML, credentials or raw error."""
    x.report['ui_stage'] = stage; x.save()
    observed = x.page.evaluate('''body=>{
      const u=window.petTargetUI,el=id=>document.getElementById(id),p=u?.preview;
      const control=id=>{const e=el(id);return {present:!!e,disabled:e?.disabled??null}};
      const option=(id,value)=>{const e=el(id),o=e&&[...e.options].find(o=>o.value===value);return {present:!!o,disabled:o?.disabled??null,selected:e?.value??null}};
      return {epoch:u?.epoch??null,bound:u?.bound()??false,gate:(u?.gate()??'UI unavailable').slice(0,512),
        caster:option('pet-target-caster',String(body?.caster?.slot??'')),
        monster:option('monster-list',body?'4:'+body.target.id:''),
        select:control('pet-target-select'),confirm:control('pet-target-confirm'),cancel:control('pet-target-cancel'),
        preview_valid:u?.previewValid()??false,
        preview:p?{epoch:p.epoch,caster:p.caster,target:p.target,expected:{skill:p.profile.skill,level:p.profile.level,mp_cost:p.profile.mp_cost},mp:p.mp}:null};
    }''', body)
    x.report.setdefault('ui_steps', []).append(dict(stage=stage,observed=observed)); x.save()
    return observed


def active_preview_matches(observed, body, s):
    p = observed.get('preview')
    return (observed.get('preview_valid') is True and not observed.get('gate')
            and observed.get('confirm', {}).get('disabled') is False and type(p) is dict
            and all(p.get(k) == body[k] for k in ('epoch','caster','target','expected'))
            and p.get('mp') == s['world']['pets']['0:'+str(body['caster']['slot'])]['stats'][11])


def prepare_active_preview(x, profile_id):
    """At most three local previews/10 seconds; never retry a cast attempt."""
    import time
    deadline = time.monotonic()+10
    count = len(x.report['requests']); initial_counts = writes(x.state())
    for attempt in range(1,4):
        require(not x.report.get('cast_once_attempted') and not any(q['path'] == CAST_PATH for q in x.report['requests']),
                'Cast already attempted; local selection cannot restart')
        if time.monotonic() >= deadline: break
        stage = 'preview_' + str(attempt)
        active_ui_stage(x,stage+'_fresh_state')
        s = x.state()
        require(count == len(x.report['requests']) and writes(s) == initial_counts, 'Local preview sent a command')
        try: body = intent(s,profile_id)
        except AssertionError as error:
            if str(error) not in ('No fresh stationary living monster within8; no cast','Fresh stationary actor required'): raise
            x.report.setdefault('local_preview_retries', []).append(dict(attempt=attempt,reason=str(error)))
            x.save(); x.page.wait_for_timeout(200); continue
        check_active_assets(x,s,stage+'_assets')
        observed = active_ui_stage(x,stage+'_options',body)
        if not all(observed[k]['present'] and not observed[k]['disabled'] for k in ('monster','caster')): continue
        try:
            active_ui_stage(x,stage+'_choose_monster',body)
            x.page.locator('#monster-list').select_option('4:'+str(body['target']['id']),timeout=500)
            active_ui_stage(x,stage+'_choose_caster',body)
            x.page.locator('#pet-target-caster').select_option(str(body['caster']['slot']),timeout=500)
            observed = active_ui_stage(x,stage+'_select_gate',body)
            if observed['gate'] or observed['select']['disabled']: continue
            x.page.locator('#pet-target-select').click(timeout=500)
            observed = active_ui_stage(x,stage+'_selected',body)
            if not active_preview_matches(observed,body,s): continue
            if not x.report.get('cancel_zero_POST'):
                x.shot('preview'); active_ui_stage(x,stage+'_cancel',body)
                x.page.locator('#pet-target-cancel').click(timeout=500)
                require(count == len(x.report['requests']) and initial_counts == writes(x.state()), 'Preview/cancel sent a command')
                x.report['cancel_zero_POST'] = True; x.save(); continue
            require(time.monotonic() < deadline, 'Local preview time budget exhausted; no cast')
            return s,body
        except Exception as error:
            if type(error).__name__ != 'TimeoutError': raise
            x.report.setdefault('local_preview_retries', []).append(dict(attempt=attempt,stage=x.report['ui_stage'],error=safe_failure(error)))
            x.save()
    raise AssertionError('No current UI-valid preview within three attempts/10 seconds; no cast')


def safe_failure(error):
    """File/function/line only: exception messages may contain request data."""
    import traceback
    from pathlib import Path
    return dict(type=type(error).__name__,message=str(error)[:1400] if type(error) is AssertionError else '',
                frames=[dict(file=Path(f.filename).name,line=f.lineno,function=f.name)
                        for f in traceback.extract_tb(error.__traceback__)[-8:]])


def run_active(x, raw, profile_id):
    require(raw.exists(), 'Existing reviewed RX capture required')
    profile = fixed_profile(profile_id); key = '0:' + str(profile['active_slot'])
    x.report.update(fixed_profile=profile,actual_outcome='not_attempted'); x.save()
    if profile_id == PET19:
        x.report['preparation_capture_offset'] = raw.stat().st_size; x.save()
        prepare_active_target(x,profile_id,raw)
    else: prepare_active_target(x,profile_id)
    p = x.page
    active_ui_stage(x,'open_skills')
    p.wait_for_function('!!window.petTargetUI',timeout=1000); x.panel('skills')
    before,body = prepare_active_preview(x,profile_id); entry = body['epoch']
    x.snapshot('before_cast',before)
    mp, owner = before['world']['pets'][key]['stats'][11], before['world']['player']['entity_id']
    offset = raw.stat().st_size
    observed = active_ui_stage(x,'confirm_gate',body)
    require(active_preview_matches(observed,body,before), 'Preview changed before confirmation; no cast')
    x.report.update(actual_outcome='unconfirmed',cast_attempted=True,cast_raw_offset=offset); x.save()
    x.report['ui_stage'] = 'confirm_once'; x.save()
    cast_once(x,body,timeout=500); rid = x.report['requests'][-1]['body']['request_id']
    after = x.wait(lambda q:terminal(q,rid),timeout=40); x.snapshot('cast_result',after)
    op = deepcopy(after['pet_target_operation'])
    proof = proofs(read_rows(raw,offset),entry,body,mp,owner)
    x.report.update(cast_receipt=op,raw_proofs=proof,actual_outcome=op['status'],
        target_observations=dict(before=target_observation(before,body),after=target_observation(after,body)))
    x.save()
    if after['epoch'] == entry: x.report['cast_send_delta'] = send_delta(before,after,0x98)
    outcome = verify_receipt(op,body,rid,proof); x.shot('cast-result')
    check_active_assets(x,after,'cast_result')
    # Shared resync owns the zero-replay guard and never upgrades an old receipt.
    recovered = recover_unknown(x,after,x.report['protected_initial_assets'],body)
    x.snapshot('recovered',recovered); x.close()
    x.report['completed_logouts'] = [deepcopy(x.report['terminal_state'])]; x.save()
    x.select_owned_character(0,'arlen1707',label='relogin')
    s = x.wait(ready); x.snapshot('relogged',s)
    require(writes(s) == {'zone:send:100':1,'zone:send:105':1}, 'Relogin replayed a command')
    check_active_assets(x,s,'relogged'); x.snapshot('final_assets'); x.close()
    x.report['optional_pet15_ends45'] = proofs(read_rows(raw,offset),entry,body,mp,owner)['pet15_ends45']
    require(sum(q['path'] == CAST_PATH for q in x.report['requests']) == 1, 'Exactly one cast HTTP required')
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error/source drift')
    x.report.update(status='observed_' + outcome + '_requires_root_review',source_hashes_stable=True)
    x.save()


def reconcile_active(x, profile_id, report_path):
    """A separate normal login/close only; never repeat the archived skill."""
    from pathlib import Path
    p = Path(report_path).resolve(); selected = fixed_profile(profile_id)
    require('active_slot' in selected and p.name == 'report.json' and p.parent.parent == ROOT/'var'
            and re.fullmatch(r't919-pet' + str(selected['skill']) + r'-actual[0-9]{2}',p.parent.name),
            'Fixed prior active skill report required')
    data=p.read_bytes();old=json.loads(data);packet_data=p.with_name('packets.ndjson').read_bytes()
    require(old['actual_game_server'] is True and old['synthetic_events'] is False
            and old['fixed_profile']==selected and old['ended_offline'] and old['normal_close_verified']
            and old['terminal_state']['world'] is None and old['terminal_state']['phase']=='offline'
            and hashlib.sha256(packet_data).hexdigest()==old['raw_sha256'], 'Prior actual report/raw/offline mismatch')
    casts=[q for q in old['requests'] if q['path']==CAST_PATH]
    require(len(casts)==1 and old.get('cast_send_delta')=={'zone:send:152':1}, 'One archived cast required')
    op=old['cast_receipt'];body=casts[0]['body']
    prior=next(z['state']for z in old['steps']if z['step']=='before_cast')
    rows=[json.loads(line)for line in packet_data.splitlines()]
    rows=[r for r in rows if r['epoch']==op['epoch'] and r['received_ms']>=op['started_ms']]
    proof=proofs(rows,op['epoch'],body,prior['world']['pets']['0:'+str(selected['active_slot'])]['stats'][11],prior['world']['player']['entity_id'])
    outcome=verify_receipt(op,body,body['request_id'],proof)
    require(outcome in RESOLVED, 'Unresolved prior cast is not a resolved reconciliation')
    previous=next((z['state']for z in reversed(old['steps'])if z['state'].get('world')),prior)
    x.report.update(fixed_profile=selected,actual_outcome=outcome,active_initial_state=deepcopy(prior),
                    active_previous_state=deepcopy(previous),prior_report_sha256=hashlib.sha256(data).hexdigest(),
                    prior_raw_sha256=old['raw_sha256'],prior_cast_receipt=deepcopy(op),prior_raw_proofs=proof,
                    initial_assets=full_assets(prior['world']),protected_initial_assets=active_assets(prior['world']))
    x.save();x.page.goto(ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.petTargetUI && !!window.worldPreview?.live')
    x.select_owned_character(0,'arlen1707',label='reconcile_login');current=x.wait(ready)
    x.snapshot('relogged',current)
    require(writes(current)=={'zone:send:100':1,'zone:send:105':1},'Reconciliation replayed a command')
    check_active_assets(x,current,'relogged',observation_limit_seconds=3600);x.snapshot('final_assets',current);x.close()
    require([q['path']for q in x.report['requests']]==['/api/login','/api/characters/select','/api/logout'],
            'Reconciliation must only login/select/logout')
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser error/source drift')
    x.report.update(status='observed_reconciled_'+outcome+'_requires_root_review',source_hashes_stable=True)
    x.save()


def run(x, raw, profile_id, *, revive=False, reconcile=None):
    require(profile_id in PROFILES, 'Explicit fixed profile required for execution')
    profile = fixed_profile(profile_id)
    if reconcile is not None:
        require(not revive and profile_id != PET19,'Reconciliation forbids revival and pet19 preparation')
        return reconcile_active(x,profile_id,reconcile)
    if 'active_slot' in profile:
        require(not revive, 'Active profile forbids revival')
        return run_active(x, raw, profile_id)
    pocket_slot = profile['pocket_slot']; source_key = '1:' + str(pocket_slot)
    require(raw.exists(), 'Existing reviewed RX capture required')
    p = x.page; p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('!!window.petTargetUI && !!window.petUI && !!window.worldPreview?.live')
    x.select_owned_character(2, CHARACTER); s = x.wait(ready); x.snapshot('fresh_entry', s)
    require(writes(s) == {'zone:send:100':1, 'zone:send:105':1}, 'Fresh login replayed a command')
    if revive: s = revive_first(x, s, raw, profile_id)
    pocket = source(s, profile_id); require(s['world']['map'] in ('057','003'), 'Reviewed057 or saved003 starting entry required')
    baseline = assets(s['world'], source_key)
    x.report.update(initial_assets=full_assets(s['world']), protected_initial_assets=deepcopy(baseline),
                    selected_source=pocket, fixed_profile=profile, actual_outcome='not_attempted')
    x.save()
    if s['world']['map']=='057':
        s = walk(x, [180,84], transition='003', limit=32, allow_collision_replan=True, collision_replan_limit=16)
    check_assets(x, baseline, s, source_key, 'arrived003')
    s = prepare_target(x, s, profile_id); x.panel('pets')
    p.locator('#pet-summon-source').select_option(str(pocket_slot)); p.locator('#pet-summon-target').select_option('0')
    s = x.snapshot('before_summon'); pocket = source(s, profile_id); target(s, 0); entry = s['epoch']
    check_assets(x, baseline, s, source_key, 'before_summon'); offset = raw.stat().st_size
    x.click('#pet-summon-confirm', '/api/pets/summon', dict(epoch=entry, pocket_slot=pocket_slot, active_slot=0,
            expected_source=pocket, expected_target=None), fresh=True)
    rid = x.report['requests'][-1]['body']['request_id']
    after = x.wait(lambda q: pet_terminal(q, rid), timeout=15); x.snapshot('summon_result', after)
    op = (after.get('world') or {}).get('pet_operation') or {}
    if op.get('status') == 'rejected':
        finish_summon_rejection(x, s, after, baseline, source_key, pocket, rid, read_rows(raw, offset))
        return
    require(after['epoch'] == entry and op.get('status') == 'confirmed' and op.get('kind') == 'pet_summon'
            and op.get('source_generation') == pocket['generation'] and op.get('active_slot') == 0
            and op.get('pocket_slot') == pocket_slot, 'Summon unresolved; stop without retry')
    send_delta(s, after, 0x8d)
    x.report['summon_raw_proof'] = lifecycle_proof(read_rows(raw, offset), entry, summon=True, pocket_slot=pocket_slot, profile_id=profile_id)
    check_assets(x, baseline, after, '0:0', 'summoned')
    x.panel('skills')
    def preview(body):
        p.locator('#monster-list').select_option('4:' + str(body['target']['id']))
        p.locator('#pet-target-caster').select_option('0'); p.locator('#pet-target-select').click()
    body = intent(x.state(), profile_id); count = len(x.report['requests']); counts = writes(x.state())
    preview(body); x.shot('preview'); p.locator('#pet-target-cancel').click()
    require(count == len(x.report['requests']) and counts == writes(x.state()), 'Preview/cancel sent a command')
    x.report['cancel_zero_POST'] = True
    before = x.snapshot('before_cast'); body = intent(before, profile_id)
    cast_before_mp = before['world']['pets']['0:0']['stats'][11]
    cast_owner_id = before['world']['player']['entity_id']
    require(before['epoch'] == entry, 'Entry changed before cast')
    check_assets(x, baseline, before, '0:0', 'before_cast'); preview(body)
    offset = raw.stat().st_size
    x.report['actual_outcome'] = 'unconfirmed'; x.save()
    cast_once(x, body); rid = x.report['requests'][-1]['body']['request_id']
    after = x.wait(lambda q: terminal(q, rid), timeout=40); x.snapshot('cast_result', after)
    op = deepcopy(after['pet_target_operation']); x.report['cast_receipt'] = op; x.report['actual_outcome'] = op['status']
    x.report['target_observations'] = dict(before=target_observation(before, body), after=target_observation(after, body))
    x.report['cast_raw_offset'] = offset
    proof = proofs(read_rows(raw, offset), entry, body, cast_before_mp, cast_owner_id)
    x.report['raw_proofs'] = proof; x.save()
    # A recovery can reset counters. Never infer a missing delta from raw RX98.
    if after['epoch'] == entry: x.report['cast_send_delta'] = send_delta(before, after, 0x98)
    else: x.report['partial_reasons'] = ['Cast epoch changed; TX counter delta unavailable; no second cast.']
    outcome = verify_receipt(op, body, rid, proof); x.shot('cast-result')
    if outcome not in RESOLVED:
        recover_unknown(x, after, baseline, body)
        x.snapshot('final_assets'); x.close()
        require(sum(q['path'] == CAST_PATH for q in x.report['requests']) == 1, 'One cast HTTP required')
        require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error/source drift')
        x.report['source_hashes_stable'] = True
        x.report['status'] = 'observed_unconfirmed_requires_root_review'; x.save(); return
    require(after['epoch'] == entry, 'Resolved cast entry changed before recall')
    check_assets(x, baseline, after, '0:0', 'cast_result')
    x.panel('pets'); p.locator('#pet-recall-source').select_option('0')
    before = x.snapshot('before_recall'); scope(before, active=True)
    pet = deepcopy(before['world']['pets']['0:0'])
    require(pet['generation'] == body['caster']['generation'] and pet['resource'] == profile['resource']
            and pet['level'] == profile['pet_level'] and pet['variant'] == profile['variant'],
            'Original active pet changed; no recall substitution')
    destination = next((n for n in range(20) if '1:' + str(n) not in before['world']['pets']), None)
    require(destination is not None, 'No empty recall destination')
    offset = raw.stat().st_size
    x.click('#pet-recall-confirm', '/api/pets/recall', dict(epoch=entry, active_slot=0, expected_source=pet), fresh=True)
    rid = x.report['requests'][-1]['body']['request_id']
    after = x.wait(lambda q: pet_terminal(q, rid), timeout=15); x.snapshot('recall_result', after)
    recall = (after.get('world') or {}).get('pet_operation') or {}
    require(after['epoch'] == entry and recall.get('status') == 'confirmed' and recall.get('kind') == 'pet_recall'
            and recall.get('source_generation') == pet['generation'] and recall.get('active_slot') == 0
            and recall.get('pocket_slot') == destination, 'Recall unresolved; stop without retry')
    send_delta(before, after, 0x8c)
    x.report['recall_receipt'] = deepcopy(recall)
    x.report['recall_raw_proof'] = lifecycle_proof(read_rows(raw, offset), entry, summon=False, pocket_slot=destination, profile_id=profile_id)
    # No wait for monster45 start or expiry. Later optional15 end evidence is
    # kept separate from the closed cast proof and cannot upgrade its receipt.
    followup = proofs(read_rows(raw, x.report['cast_raw_offset']), entry, body, cast_before_mp, cast_owner_id)
    x.report['optional_pet15_ends45'] = followup['pet15_ends45']
    x.report['target_observations']['after_recall'] = target_observation(after, body)
    selected_key = '1:' + str(destination)
    check_assets(x, baseline, after, selected_key, 'recalled')
    x.write('/api/resync', dict(epoch=entry), lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda q: ready(q) and q['epoch'] > entry, timeout=60); x.snapshot('recovered', s)
    require(writes(s) == {'zone:send:100':1, 'zone:send:105':1}, 'Recovery replayed a command')
    check_assets(x, baseline, s, selected_key, 'recovered'); x.close()
    x.report['completed_logouts'] = [deepcopy(x.report['terminal_state'])]; x.save()
    x.select_owned_character(2, CHARACTER, label='relogin'); s = x.wait(ready); x.snapshot('relogged', s)
    require(writes(s) == {'zone:send:100':1, 'zone:send:105':1}, 'Relogin replayed a command')
    check_assets(x, baseline, s, selected_key, 'relogged'); x.snapshot('final_assets'); x.close()
    require(sum(q['path'] == CAST_PATH for q in x.report['requests']) == 1, 'One cast HTTP required')
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error/source drift')
    x.report.update(status='observed_' + outcome + '_requires_root_review', source_hashes_stable=True)
    x.save()


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--gateway-pid', type=int, required=True)
    parser.add_argument('--profile', choices=tuple(PROFILES), action='append', required=True)
    parser.add_argument('--revive-first', action='store_true', help='One ordinary8115 via normal UI before fixed15/21; never retry')
    parser.add_argument('--output', required=True)
    parser.add_argument('--reconcile-from', help='Prior actual report; only normal login/select/logout, no skill')
    parser.add_argument('--prepared-from', help='Root-reviewed zero-cast pet19 preparation; no repeat recall/summon')
    result = parser.parse_args(argv)
    if len(result.profile) != 1: parser.error('Exactly one fixed --profile is required')
    result.profile = result.profile[0]
    if result.revive_first and result.profile not in ('own-pet15-level3-v1', 'own-pet21-level3-v1'): parser.error('--revive-first is only for fixed15/21')
    if result.reconcile_from and (result.profile == PET19 or result.revive_first or 'active_slot' not in fixed_profile(result.profile)): parser.error('Reconcile requires an existing active profile, no revival')
    if result.prepared_from and (result.profile != PET19 or result.revive_first or result.reconcile_from): parser.error('Prepared continuation requires only fixed pet19')
    return result


def output_path(a):
    require(a.execute and a.gateway_pid > 0, 'Explicit root-owned execution required')
    profile = fixed_profile(a.profile)
    out = (ROOT / a.output).resolve()
    prefix = 't928' if a.profile == PET19 else 't919' if 'active_slot' in profile else 't915'
    mode = 'reconcile' if getattr(a,'reconcile_from',None) else 'actual'
    require(out.parent == ROOT / 'var' and re.fullmatch(prefix + r'-pet' + str(profile['skill']) + '-' + mode + r'[0-9]{2}', out.name),
            'Fresh profile-specific output directory required')
    return out


def main():
    a = arguments(); out = output_path(a)
    prepared,prepared_sources = load_prepared_reference(a.prepared_from) if a.prepared_from else (None,())
    out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, gateway_pid_attested=a.gateway_pid,
        ended_offline=False, fixed_profile=fixed_profile(a.profile), revive_first=a.revive_first,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
        limits=['One explicitly selected pet profile attempt including random failure/resistance; never retry.',
                'RX-only raw; sole TX98 from HTTP and same-entry send delta.',
                '15 end45 is optional; missing end remains unknown; no monster start45 requirement.',
                '21 HP/death is a server observation, not inferred damage or an alive-after-cast requirement.',
                'All asset/vital changes require root review; no full-save/Windows claim.'])
    if prepared is not None: report.update(prepared_reference=prepared,prepared_from=a.prepared_from)
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}), out, report, extra_sources=EXTRA+prepared_sources)
        try: run(x, raw, a.profile, revive=a.revive_first, reconcile=a.reconcile_from)
        except Exception as e:
            report.update(status='failed', failure=safe_failure(e))
            try: x.snapshot('failed_current')
            except Exception: pass
            try: recover_cast_error(x)
            except Exception as recovery_error:
                report['cast_error_recovery_error'] = type(recovery_error).__name__
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path'] == '/api/logout':
                    report['cleanup_error'] = 'SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as e: report['cleanup_error'] = type(e).__name__
            if raw.exists():
                data = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in read_rows(raw, offset)).encode()
                (out / 'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','actual_outcome','failure','ended_offline','cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'].startswith('observed_') and report['ended_offline'] and not report.get('cleanup_error') else 1



# T1021 is an explicit independent mode; all earlier entry points stay unchanged.
sys.path.insert(0, str(ROOT / 'gateway'))
try:
    import pet_positive_skill  # cache the existing pure module for offline replay
finally: sys.path.pop(0)

POSITIVE_PATH = '/api/skill/pet-positive'
POSITIVE_EXTRA = ('tests/unit/test_pet_positive_live_driver.py', 'docs/tasks/T1021-pet18-live-mode.md')
POSITIVE_OTHER_EXTRA = ('tests/unit/test_pet_positive_other_live_driver.py', 'docs/tasks/T1090-pet18-other-live-mode.md')
POSITIVE_SELF_EXTRA = ('tests/unit/test_pet_positive_self_live_driver.py', 'docs/tasks/T1081-pet18-self-live-mode.md')


def positive_terminals(self_pet=False, other_pet=False):
    return (TERMINAL - {'confirmed'}) | {'result_observed'} if self_pet or other_pet else TERMINAL


def positive_budget(x, path):
    if not (x.report.get('self_pet') or x.report.get('other_pet')): return
    closes = {'/api/logout', '/api/characters/cancel'}
    require(not any(q['path'] in closes for q in x.report['requests']), 'Self-pet close already attempted; no further POST')
    limits = {'/api/login':1, '/api/characters/select':1, '/api/logout':1, '/api/characters/cancel':1,
              '/api/pets/summon':1, POSITIVE_PATH:1, '/api/pets/recall':1, '/api/resync':2}
    if x.report.get('other_pet'): limits.update({'/api/pets/summon':2,'/api/pets/recall':2,'/api/resync':1})
    require(path in limits and sum(q['path'] == path for q in x.report['requests']) < limits[path],
            'Self-pet action budget/zero revive and move violated')


def positive_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def positive_scope(s, *, active=False, self_pet=False, other_pet=False, target_active=False):
    require(not target_active or other_pet and active, 'Target requires current other-pet caster')
    self_pet=self_pet or other_pet
    require(ready(s) and s.get('connected') is True, 'Complete connected positive18 entry required')
    w = s['world']; owner = w['player']
    require(owner['name'] == CHARACTER and owner['type'] == 0 and type(owner['level']) is int
            and (owner['level'] == 20 if self_pet else owner['level'] >= 20)
            and w['map'] == ('057' if self_pet else '023') and owner.get('status', 0) == 0
            and not w['inventory']['equipment'], 'Living grown slot2 owner on fixed mode map required; no business action')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'], 'Peaceful idle entry required')
    keys = {'1:'+str(i) for i in range(6)}
    if active: keys = keys - {'1:5'} | {'0:0'}
    if target_active: keys = keys - {'1:1'} | {'0:1'}
    actors={0,1,2} if target_active else {0,1} if active else {0}
    require(set(w['pets']) == keys and {m['slot'] for m in s['latest']} == actors, 'Exact six-pet placement required')
    stationary(s, 0)
    for key, pet in w['pets'].items():
        require(key == str(pet['storage'])+':'+str(pet['slot']) and pet.get('stats_current') is True, 'Current full pet rows required')
        origin_bytes(pet)
    for actor in [owner, *w['pets'].values()]:
        st = actor['stats']
        require(type(st) is list and len(st) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in st)
                and 0 <= st[10] <= st[12] and 0 <= st[11] <= st[13]
                and actor['hp'] == st[10] and actor['max_hp'] == st[12], 'Invalid complete authoritative stats')
    require(owner['hp'] > 0, 'Living owner required')
    pet = w['pets']['0:0' if active else '1:5']
    require((pet['resource'],pet['level']) == (278,35) and type(pet['generation']) is int
            and pet['generation'] > 0 and type(pet['variant']) is int and pet['variant'] in (0,1), 'Exact owned278/35 required')
    if self_pet:
        require(pet['variant'] == 0 and pet['hp'] > 0, 'Self-pet mode never revives dormant278')
    if active:
        require(pet['variant'] == 0 and pet.get('status',0) == 0 and pet['hp'] > 0
                and stationary(s,1)['generation'] == pet['generation'], 'Current living active278 required')
    if other_pet:
        target=w['pets']['0:1' if target_active else '1:1']
        require(type(target['variant']) is int and (target['resource'],target['level'],target['variant']) == (208,20,0)
                and type(target['generation']) is int and target['generation'] > 0
                and target['hp'] > 0 and target.get('status',0) == 0, 'Exact living pocket1 target208/20 required')
        if target_active: require(stationary(s,2)['generation'] == target['generation'], 'Current target generation/position required')
    return deepcopy(pet)


def positive_compare(x, reference, current, label, *, before_key='1:5', after_key='1:5', exact_selected=False, revived=False, self_pet=False, exact_origin=False, allow_cross_entry_packet_fields=False):
    # Reuse the original full asset/immutable-origin contract. Growth is frozen
    # by this new reviewed reference, never historical Lv15/208Lv16 constants.
    a, b = assets(reference['world'],before_key), assets(current['world'],after_key)
    if revived:
        require(x.report.get('revival_raw_proof') and a['selected_pet']['variant'] == 1 and b['selected_pet']['variant'] == 0,
                'Only independently proved A4 may change selected variant')
        a['selected_pet']['variant']=0
    elapsed = (current['bridge_ms']-reference['bridge_ms'])/1000
    require(0 <= elapsed <= 3600, 'Baseline/observation clock outside reviewed one-hour bound')
    record = dict(full_differences=differences(full_assets(reference['world']),full_assets(current['world'])),
                  timers=[], elapsed_seconds=elapsed,
                  vitals={name:dict(before=reference['world'][group][key]['stats'][10:14],after=current['world'][group][other]['stats'][10:14])
                          for name,group,key,other in [('selected','pets',before_key,after_key)]})
    record['vitals']['owner'] = dict(before=reference['world']['player']['stats'][10:14],after=current['world']['player']['stats'][10:14])
    if self_pet:
        record['pet_wire_changes']=[]
        for key, pet in reference['world']['pets'].items():
            target=after_key if key == before_key else key
            prior=origin_bytes(pet); now=origin_bytes(current['world']['pets'][target])
            if prior != now:
                record['pet_wire_changes'].append(dict(before_key=key,after_key=target,
                    before=prior.hex(),after=now.hex(),before_sha256=hashlib.sha256(prior).hexdigest(),
                    after_sha256=hashlib.sha256(now).hexdigest(),
                    offsets=[i for i,(a,b) in enumerate(zip(prior,now)) if a != b]))
    x.report.setdefault('positive_asset_observations',{})[label] = record; x.save()
    if exact_origin:
        require(origin_bytes(reference['world']['pets'][before_key]) == origin_bytes(current['world']['pets'][after_key]),
                'Same-entry selected pet origin changed without lifecycle evidence')
    require(reference['world']['map'] == current['world']['map'] == ('057' if self_pet else '023'), 'Unexpected map change')
    if self_pet:
        require(reference['world']['player']['cell'] == current['world']['player']['cell']
                and reference['world']['player'].get('budget') == current['world']['player'].get('budget'),
                'Self-pet mode forbids owner movement/budget changes')
    for group, items in b['inventory'].items():
        require(items.keys() == a['inventory'][group].keys(), 'Inventory slots changed')
        for slot,item in items.items():
            old = a['inventory'][group][slot]
            if item['duration'] != old['duration']:
                require((group,old['item']) in EXISTING_TIMERS and type(item['duration']) is int
                        and 0 < item['duration'] <= old['duration'] and old['duration']-item['duration'] <= elapsed+5,
                        'Unreviewed inventory timer difference')
                record['timers'].append(dict(group=group,slot=slot,before=old['duration'],after=item['duration']))
                item['duration'] = old['duration']
    if not self_pet and x.report.get('positive_once:'+POSITIVE_PATH):
        original=a['player'].get('effects',[])
        observed=b['player'].get('effects',[])
        require(all(r['slot'] != 5 for r in original) and all(r['kind'] == 18 for r in observed if r['slot'] == 5),
                'Unexpected effect5 occupant after18')
        b['player']['effects']=[r for r in observed if r['slot'] != 5]
    if exact_selected:
        require(origin_bytes(reference['world']['pets'][before_key]) == origin_bytes(current['world']['pets'][after_key])
                and record['vitals']['selected']['before'] == record['vitals']['selected']['after'],
                'Unused selected278 raw67/vitals changed; new root review required')
        prior, now = record['vitals']['owner']['before'],record['vitals']['owner']['after']
        require(all(prior[i] <= now[i] <= prior[i+2] for i in (0,1)), 'Owner baseline vitals regressed')
    if allow_cross_entry_packet_fields:
        require(self_pet and reference['epoch'] != current['epoch'], 'Packet-local exception requires explicit cross-entry self comparator')
        from storage_pet import matches_transfer_record
        require(a['other_pet_origins'].keys() == b['other_pet_origins'].keys(), 'Other pet raw addresses changed')
        for key, raw in a['other_pet_origins'].items():
            require(matches_transfer_record(raw, b['other_pet_origins'][key]), 'Other pet raw changed outside96..99')
            b['other_pet_origins'][key] = raw
    record['protected_differences'] = differences(a,b); x.save()
    require(not record['protected_differences'], 'Protected grown-owner/208/other asset difference; root review required')



def positive_other_scope(s):
    pets=s['world']['pets']
    return positive_scope(s,active='0:0' in pets,other_pet=True,target_active='0:1' in pets)


def positive_other_mp_window(before, current, rows, receipt):
    """Audit every adjacent caster MP update through the frozen asset snapshot.

    The product receipt stays frozen. Later debits are asset anomalies, never
    retroactive evidence for it; a terminal success cannot hide another loss.
    """
    require(type(rows) is list and type(receipt) is dict, 'Complete cast MP window required')
    require(before['epoch'] == current['epoch'] == receipt.get('epoch'), 'Cast MP window entry changed')
    from pet_control import parse_pet_control
    pet=before['world']['pets']['0:0']; current_pet=current['world']['pets']['0:0']
    require(receipt.get('caster') == {k:pet[k] for k in ('slot','generation','resource','level')}
            and current_pet['generation'] == pet['generation'], 'Cast MP window caster changed')
    write=receipt.get('write_started_ms')
    require(type(write) in (int,float) and math.isfinite(write)
            and before['bridge_ms'] <= write <= current['bridge_ms'], 'Cast MP window write clock required')
    last=write_mp=pet['stats'][11]; maximum=pet['stats'][13]
    audit=dict(snapshot_mp=last,write_mp=last,final_mp=last,updates=[],debits=[],anomalies=[])
    for row in snapshot_rx_prefix(current,rows):
        if row['received_ms'] <= before['bridge_ms']: continue
        packet=bytes.fromhex(row['data'])
        if packet[0] not in (0xbc,0xbd) or len(packet)<2 or packet[1] != pet['slot']: continue
        event=parse_pet_control(packet)
        values=dict(enumerate(event['stats'])) if event['kind']=='active_stats' else {event['index']:event['value']}
        if 13 in values and values[13] != maximum:
            audit['anomalies'].append(dict(reason='caster_max_mp_changed',raw=row))
        if 11 not in values: continue
        value=values[11]; update=dict(before=last,after=value,raw=row)
        audit['updates'].append(update)
        if value > maximum: audit['anomalies'].append(dict(reason='caster_mp_above_maximum',**update))
        if value < last:
            if row['received_ms'] <= write or last-value != 16 or audit['debits']:
                audit['anomalies'].append(dict(reason='unexplained_caster_mp_debit',**update))
            audit['debits'].append(update)
        last=value
        if row['received_ms'] <= write: write_mp=value
    audit.update(write_mp=write_mp,final_mp=last)
    if write_mp != (receipt.get('expected') or {}).get('mp'):
        audit['anomalies'].append(dict(reason='write_mp_differs_from_receipt'))
    if (receipt.get('mp_observed') is True) != bool(audit['debits']):
        audit['anomalies'].append(dict(reason='debit_not_observed_by_frozen_receipt'))
    if last != current_pet['stats'][11]:
        audit['anomalies'].append(dict(reason='final_mp_differs_from_snapshot'))
    return audit


def positive_other_compare(x, reference, current, label, *, lifecycle=None, cast=False,
                           cast_rows=None, cast_receipt=None):
    """Two fixed participants; only actual conversion proofs permit stat recalculation."""
    from storage_pet import matches_transfer_record
    positive_other_scope(reference); positive_other_scope(current)
    elapsed=(current['bridge_ms']-reference['bridge_ms'])/1000
    require(0 <= elapsed <= 3600, 'Other-pet baseline exceeds one hour')
    def roles(s):
        pets=s['world']['pets']
        return {'caster':'0:0' if '0:0' in pets else '1:5','target':'0:1' if '0:1' in pets else '1:1'}
    left,right=roles(reference),roles(current)
    record=dict(full_differences=differences(full_assets(reference['world']),full_assets(current['world'])),
                pet_wire_changes=[],vitals={},timers=[],elapsed_seconds=elapsed)
    x.report.setdefault('positive_asset_observations',{})[label]=record; x.save()
    if cast:
        record['caster_mp_window']=positive_other_mp_window(reference,current,cast_rows,cast_receipt)
        x.save()
        require(not record['caster_mp_window']['anomalies'], 'Unexplained caster MP change in complete cast window')
    if lifecycle is not None:
        require(lifecycle.get('before_pets_sha256') == positive_digest(reference['world']['pets'])
                and lifecycle.get('after_pets_sha256') == positive_digest(current['world']['pets']),
                'Lifecycle proof does not bind both complete pet snapshots')
    a,b=full_assets(reference['world']),full_assets(current['world'])
    require(a['map'] == b['map'] == '057' and reference['world']['player']['cell'] == current['world']['player']['cell']
            and reference['world']['player'].get('budget') == current['world']['player'].get('budget'), 'Other-pet owner moved')
    for name,old_key in list(left.items())+[(k,k) for k in reference['world']['pets'] if k not in left.values()]:
        new_key=right[name] if name in right else old_key
        prior=reference['world']['pets'][old_key]; now=current['world']['pets'][new_key]
        raw,wire=origin_bytes(prior),origin_bytes(now)
        record['vitals'][name]=dict(before=prior['stats'][10:14],after=now['stats'][10:14])
        if raw != wire:
            record['pet_wire_changes'].append(dict(before_key=old_key,after_key=new_key,before=raw.hex(),after=wire.hex(),
                before_sha256=hashlib.sha256(raw).hexdigest(),after_sha256=hashlib.sha256(wire).hexdigest(),
                offsets=[i for i,(u,v) in enumerate(zip(raw,wire)) if u != v]))
        x.save()  # retain real bytes/vitals even if a later protected comparison fails
        participant=name in left
        converted=participant and lifecycle is not None
        if converted:
            require(lifecycle['receipt']['epoch'] == current['epoch'] == reference['epoch']
                    and lifecycle['receipt']['status'] == 'confirmed', 'Current full lifecycle proof required')
            require(all(raw[i:j] == wire[i:j] for i,j in ((2,30),(31,35),(90,92))), 'Participant raw identity changed')
        elif reference['epoch'] != current['epoch']:
            require(old_key == new_key and matches_transfer_record(raw.hex(),wire.hex()), 'Cross-entry raw differs outside96..99')
        else:
            require(old_key == new_key and raw == wire and prior['generation'] == now['generation'], 'Same-entry origin/generation changed')
        old=a['pets'].pop(old_key); new=b['pets'].pop(new_key)
        if participant:
            if converted:
                old['storage']=new['storage'];old['slot']=new['slot']
                old['stats']=deepcopy(new['stats']);old['synergy']=new['synergy']
            elif reference['epoch'] == current['epoch']:
                require(old['stats'][10] <= new['stats'][10] <= old['stats'][12], 'Participant HP regressed')
                if not (cast and name == 'caster'):
                    require(old['stats'][11] <= new['stats'][11] <= old['stats'][13], 'Non-caster MP regressed')
                old['stats'][10:12]=new['stats'][10:12]
        a['pets'][name]=old;b['pets'][name]=new
    owner0,owner1=reference['world']['player']['stats'],current['world']['player']['stats']
    record['vitals']['owner']=dict(before=owner0[10:14],after=owner1[10:14])
    require(all(owner0[i] <= owner1[i] <= owner0[i+2] for i in (10,11)), 'Owner HP/MP regressed')
    a['player'].pop('hp',None);b['player'].pop('hp',None)
    a['player']['stats'][10:12]=b['player']['stats'][10:12]
    for group,items in b['inventory'].items():
        require(items.keys() == a['inventory'][group].keys(), 'Inventory slots changed')
        for slot,item in items.items():
            old=a['inventory'][group][slot]
            if item['duration'] != old['duration']:
                require((group,old['item']) in EXISTING_TIMERS and type(item['duration']) is int
                        and 0 < item['duration'] <= old['duration'] and old['duration']-item['duration'] <= elapsed+5,
                        'Unreviewed inventory timer difference')
                record['timers'].append(dict(group=group,slot=slot,before=old['duration'],after=item['duration']))
                item['duration']=old['duration']
    record['protected_differences']=differences(a,b);x.save()
    require(not record['protected_differences'], 'Protected other-pet asset difference')


def positive_normal_close(report, proof):
    """Only T1019 q.Run may use a root-signed close in place of its stale flag.

    A failed growth observation can still have a fully proved normal logout.
    The proof does not erase that failure or certify growth/save completion.
    """
    if report.get('normal_close_verified') is True: return True
    require(report.get('tool') == 'T1019' and report.get('mode') == 'slot2-growth-only'
            and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and report.get('ended_offline') is True and proof.get('normal_close_verified') is True,
            'Only root-reviewed T1019 normal closure may replace the report flag')
    identity=report.get('close_identity')
    require(type(identity) is dict and set(identity) == {'attempt','public','zones','retry'}
            and all(type(v) is int for v in identity.values()) and identity['attempt'] == identity['public'] > 0
            and identity['zones'] == 1 and identity['retry'] >= 0, 'Exact current T1019 close identity required')
    final=report.get('terminal_state') or {}; transport=final.get('transport') or {}
    require(final.get('phase') == 'offline' and final.get('connected') is False and final.get('ready') is False
            and 'world' in final and final['world'] is None and 'pending' in final and final['pending'] is None
            and final.get('epoch') == identity['public']+1 and final.get('retry') == identity['retry']
            and transport.get('zone_connections') == 0 and transport.get('last_close') ==
                dict(epoch=identity['attempt'],complete=True,roles=['login','manager','zone']),
            'T1019 final offline state does not prove the bound full close')
    requests=report.get('requests') or []; responses=report.get('responses') or []
    require(requests and requests[-1].get('path') == '/api/logout' and requests[-1].get('body') == {}
            and requests[-1].get('attempt') == identity['attempt']
            and requests[-1].get('dispatch_may_have_executed') is True
            and sum(q.get('path') == '/api/logout' for q in requests) == 1
            and responses and responses[-1] == dict(path='/api/logout',status=200),
            'One last successful normal logout must belong to this close')
    boundaries=report.get('authentication_boundaries') or []
    require(boundaries and boundaries[-1].get('accepted') is True
            and boundaries[-1].get('epoch') == identity['attempt'] and boundaries[-1].get('retry') == identity['retry'],
            'Last accepted authentication boundary differs from current closure')
    boundary=boundaries[-1]; snapshots=boundary.get('snapshots') or []
    require(boundary.get('goal') in ('selecting','online') and snapshots
            and snapshots[-1].get('phase') == boundary['goal'] and snapshots[-1].get('connected') is True
            and snapshots[-1].get('epoch') == identity['attempt'] and snapshots[-1].get('retry') == identity['retry']
            and str(identity['attempt']) not in boundary.get('actual_closes',{}),
            'Current accepted authentication snapshot missing or already closed')
    online=[step['state'] for step in report.get('steps',[]) if (step.get('state') or {}).get('world')]
    require(online and online[-1].get('phase') == 'online' and online[-1].get('connected') is True
            and online[-1].get('epoch') == identity['public'] and online[-1].get('retry') == identity['retry']
            and online[-1].get('pending') is None and online[-1]['world'].get('player',{}).get('name') == CHARACTER
            and online[-1].get('transport',{}).get('zone_connections') == identity['zones'],
            'Last owned online snapshot does not bind the closing session')
    return True


def positive_reference(args):
    import gzip
    paths = [(ROOT/getattr(args,name)).resolve() for name in ('baseline_report','baseline_proof')]
    for path, sha in zip(paths,(args.baseline_sha256,args.baseline_proof_sha256)):
        require(path.is_relative_to(ROOT) and path.is_file() and re.fullmatch('[0-9a-f]{64}',sha)
                and hashlib.sha256(path.read_bytes()).hexdigest() == sha, 'Pinned root baseline file mismatch')
    blob=paths[0].read_bytes()
    report=json.loads(gzip.decompress(blob) if paths[0].suffix == '.gz' else blob)
    blob=paths[1].read_bytes()
    proof=json.loads(gzip.decompress(blob) if paths[1].suffix == '.gz' else blob)
    require(proof.get('status') == 'verified_slot2_pet18_baseline' and proof.get('report_sha256') == args.baseline_sha256
            and proof.get('full_other_assets_verified') is True and type(proof.get('source_commit')) is str
            and re.fullmatch('[0-9a-f]{40}',proof['source_commit']) and proof['source_commit'] == report.get('source_commit')
            and report.get('ended_offline') is True and positive_normal_close(report,proof),
            'Explicit completed root-reviewed baseline required')
    selected=[z['state'] for z in report['steps'] if z['step'] == proof.get('baseline_step')]
    require(len(selected) == 1 and positive_digest(selected[0]) == proof.get('baseline_state_sha256'), 'Unique pinned baseline snapshot required')
    positive_scope(selected[0],self_pet=getattr(args,'self_pet',False),other_pet=getattr(args,'other_pet',False))
    return deepcopy(selected[0]),tuple(str(p.relative_to(ROOT)) for p in paths)


def positive_intent(s, *, self_pet=False, other_pet=False):
    from pet_positive_skill import profile, self_profile, other_profile
    from pet_summon_session import strict_equal
    pet=positive_scope(s,active=True,self_pet=self_pet,other_pet=other_pet,target_active=other_pet); owner=s['world']['player']
    require(pet['stats'][11] >= 16 and type(s.get('entry_generation')) is int and s['entry_generation'] > 0
            and type(owner['entity_id']) is int and 0 <= owner['entity_id'] <= 1023, 'Current MP/owner entry generation required')
    if not (self_pet or other_pet):
        require(max(abs(a-b) for a,b in zip(stationary(s,0)['cell'],stationary(s,1)['cell'])) <= 8, 'Owner outside8')
        effects=s['world'].get('skill_effects') or {}
        require(effects.get('complete') is True and effects.get('epoch') == s['epoch'] and effects.get('kind') == 3
                and effects.get('entity') == owner['entity_id'] and type(effects.get('effects')) is list
                and effects['effects'] == [dict(skill=r['kind'],effect=r['slot']) for r in sorted(owner['effects'],key=lambda r:r['slot'])]
                and all(r['effect'] != 5 for r in effects['effects']), 'Complete current empty owner effect5 required')
    caster={k:pet[k] for k in ('slot','generation','resource','level')}
    caps=s.get('pet_positive_capabilities')
    field='other_pet_casters' if other_pet else 'self_casters' if self_pet else 'casters'
    require(type(caps) is dict and set(caps) in ({'casters'},{'casters','self_casters'},
            {'casters','self_casters','other_pet_casters'})
            and type(caps.get(field)) is list and len(caps[field]) == 1, 'One exact positive capability required')
    c=caps[field][0]
    require(set(c) == ({'caster','profile','cooldown_until','targets'} if other_pet else {'caster','profile','cooldown_until'}) and c['caster'] == caster and c['profile'] == (other_profile(caster) if other_pet else self_profile(caster) if self_pet else profile(caster))
            and type(c['cooldown_until']) in (int,float) and math.isfinite(c['cooldown_until'])
            and 0 <= c['cooldown_until'] <= s['bridge_ms'], 'Current positive capability/cooldown mismatch')
    op=s.get('pet_positive_operation')
    require(not op or op.get('prior_session') is True or op.get('status') in positive_terminals(self_pet,other_pet)-{'unconfirmed'}, 'Unresolved positive intent')
    require(writes(s).get('zone:send:152',0) == 0, '98 already sent; no second cast')
    target=dict(kind=3,id=owner['entity_id'],entry_generation=s['entry_generation'])
    if self_pet: target.update(kind=caster['slot'],generation=caster['generation'])
    if other_pet:
        p=s['world']['pets']['0:1']
        target.update(kind=1,**{k:p[k] for k in ('generation','resource','level')})
        require(strict_equal(c['targets'],[target]) and strict_equal(c['caster'],caster)
                and strict_equal(c['profile'],other_profile(caster)) and max(abs(a-b) for a,b in zip(stationary(s,1)['cell'],stationary(s,2)['cell'])) <= 8,
                'Explicit current target capability within caster8 required')
    return dict(epoch=s['epoch'],caster=caster,target=target,expected=dict(skill=18,level=3,mp_cost=16))


def positive_once(x, path, body, selector):
    positive_budget(x,path)
    scoped=x.report.get('other_pet') and path in ('/api/pets/summon','/api/pets/recall')
    slot=body.get('active_slot') if scoped else None
    require(not scoped or type(slot) is int and slot in (0,1), 'Fixed other-pet lifecycle slots only')
    require(path in (POSITIVE_PATH,REVIVE_PATH,'/api/pets/summon','/api/pets/recall')
            and not any(q['path'] == path and (not scoped or q['body'].get('active_slot') == slot)
                        for q in x.report['requests']), 'Positive18 action already attempted; never retry')
    flag='positive_once:'+path+(':'+str(slot) if scoped else '')
    require(not x.report.get(flag), 'Ambiguous positive18 action; never retry')
    x.report[flag]=True; x.save()
    return x.write(path,body,lambda:x.page.locator(selector).click(timeout=1000),fresh=True)


def positive_proof(before, body, rid, rows, receipt=None, *, self_pet=False, other_pet=False):
    from pet_positive_skill import PetPositiveCast, PetPositiveSelfCast, PetPositiveOtherCast
    from pet_control import parse_pet_control
    from skill_cast import skill_alarm
    from skill_effects import skill_effects
    pet=before['world']['pets']['0:0']; stats=deepcopy(pet['stats'])
    evidence=dict(mp=[],alarms=[],effects=[],combat_before_closure=[])
    ordered=safe_rows(rows); baseline=None
    if receipt is not None:
        # Snapshot.bridge_ms, RX.received_ms and callback.write_started_ms all
        # use gateway bridge.now(). Capture starts before the snapshot read.
        start=before.get('bridge_ms'); write=receipt.get('write_started_ms')
        current=[r for r in ordered if r['epoch'] == body['epoch']]
        number=lambda v:type(v) in (int,float) and math.isfinite(v)
        baseline=dict(snapshot_ms=start,write_started_ms=write,prewrite_stats=[],snapshot_mp=stats[11])
        reason=None
        if not (before['epoch'] == receipt.get('epoch') == body['epoch'] and number(start) and number(write) and start <= write
                and all(number(r.get('received_ms')) for r in current)
                and all(a['received_ms'] <= b['received_ms'] for a,b in zip(current,current[1:]))):
            reason='write_clock_unavailable_or_inconsistent_requires_root_review'
        else:
            for row in current:
                if not start < row['received_ms'] <= write: continue
                packet=bytes.fromhex(row['data'])
                if packet[0] in (0xbc,0xbd) and len(packet) > 1 and packet[1] == body['caster']['slot']:
                    event=parse_pet_control(packet)
                    values=dict(enumerate(event['stats'])) if event['kind'] == 'active_stats' else {event['index']:event['value']}
                    if 13 in values and values[13] != stats[13] or 11 in values and not stats[11] <= values[11] <= stats[13]:
                        reason='prewrite_non_natural_mp_change_requires_root_review'; break
                    for index,value in values.items(): stats[index]=value
                    baseline['prewrite_stats'].append(row)
            if reason is None and (receipt.get('expected') or {}).get('mp') != stats[11]:
                reason='receipt_write_mp_differs_from_actual_prewrite_rx_requires_root_review'
        baseline['reconstructed_mp']=stats[11]
        if reason:
            return dict(replayed=None,evidence=evidence,write_baseline=baseline,write_baseline_verified=False,review_reason=reason)
        ordered=[r for r in current if r['received_ms'] > write]
    cast_type=PetPositiveOtherCast if other_pet else PetPositiveSelfCast if self_pet else PetPositiveCast
    if self_pet or other_pet:
        require(body['caster'] == {k:pet[k] for k in ('slot','generation','resource','level')}
                and body['epoch'] == before['epoch']
                and body['target']['id'] == before['world']['player']['entity_id']
                and body['target']['entry_generation'] == before['entry_generation'], 'Self-pet proof source/entry mismatch')
    if other_pet:
        p=before['world']['pets']['0:1']
        require(body['target'] == dict(kind=1,id=before['world']['player']['entity_id'],entry_generation=before['entry_generation'],
                **{k:p[k] for k in ('generation','resource','level')}), 'Frozen other target identity differs')
    tracked_slots={body['caster']['slot'],body['target']['kind']} if other_pet else {body['caster']['slot']}
    tracker=cast_type(rid,body['caster'],body['target'],stats[11],stats[13],0)
    for seq,row in enumerate(ordered,1):
        if row['epoch'] != body['epoch']: continue
        b=bytes.fromhex(row['data'])
        if tracker.public()['status'] == 'pending' and (b[0] == 0x66
                or b[0] == 0x53 and len(b) > 1 and b[1] in tracked_slots
                or b[0] in (0x8e,0x8f) and parse_pet_control(b)['active_slot'] in tracked_slots
                or other_pet and b[0] == 0x67 and len(b)>2 and b[1] == 0 and b[2] in tracked_slots):
            tracker.finish()
        if other_pet and b[0] == 0x6e:
            # Same exact 11B layout/owner split as OwnerPetSession's reducer.
            require(len(b) == 11, 'Malformed original6E in other-pet proof')
            identity=int.from_bytes(b[1:3],'little')
            if (identity & 8191 == body['target']['id'] and identity >> 13 in tracked_slots
                    and b[3] == 1):
                tracker.finish()
        if b[0] in (0x7b,0x7c) and tracker.public()['status'] == 'pending':
            evidence['combat_before_closure'].append(row); tracker.finish()
        if b[0] in (0xbc,0xbd) and len(b) > 1 and b[1] < 3:
            event=parse_pet_control(b)
            values=dict(enumerate(event['stats'])) if event['kind'] == 'active_stats' else {event['index']:event['value']}
            if other_pet and event['active_slot'] in tracked_slots and values.get(10,1) == 0: tracker.finish()
            tracker.observe_stats(event['active_slot'],values,seq); evidence['mp'].append(row)
        elif b[0] == 0x99:
            tracker.observe_alarm(skill_alarm(b),seq); evidence['alarms'].append(row)
        elif b[0] == 0x45:
            tracker.observe_effect(skill_effects(b),seq); evidence['effects'].append(row)
    tracker.finish()
    result=dict(replayed=tracker.public(),evidence=evidence)
    if receipt is not None: result.update(write_baseline=baseline,write_baseline_verified=True)
    return result


def positive_verify(op, body, rid, proof, *, self_pet=False, other_pet=False):
    require(op.get('epoch') == body['epoch'] and op.get('request_id') == rid and op.get('status') in positive_terminals(self_pet,other_pet),
            'Unrelated positive receipt')
    if self_pet or other_pet:
        require(op.get('kind') == ('pet_positive_other' if other_pet else 'pet_positive_self') and op.get('target') == body['target']
                and op.get('caster') == body['caster'] and op.get('effect_observed') is False, 'Wrong self-pet receipt identity/effect claim')
    if proof.get('write_baseline_verified') is False:
        return 'unconfirmed'  # preserve the actual receipt; no product-error or retry claim
    replay=proof['replayed']
    require(all(op.get(k) == v for k,v in replay.items()), 'Independent RX evidence replay differs from receipt')
    require(type(op.get('write_started_ms')) in (int,float) and op['write_started_ms'] >= op['started_ms']
            and op.get('cooldown_until') == op['write_started_ms']+5000, 'Actual98 write/CD metadata required')
    return op['status']


def positive_lifecycle(before, after, body, rid, life, rows, *, summon, pocket_slot=5, active_slot=0):
    from copy import copy
    require(after['epoch'] == before['epoch'] == body['epoch'], 'Lifecycle epoch changed')
    require(type(active_slot) is int and 0 <= active_slot <= 2 and type(pocket_slot) is int and 0 <= pocket_slot < 20
            and body['active_slot'] == active_slot, 'Exact lifecycle slots required')
    if summon: require(body['pocket_slot'] == pocket_slot, 'Exact summon pocket required')
    else: require(next((i for i in range(20) if '1:'+str(i) not in before['world']['pets']),None) == pocket_slot, 'Exact first empty recall pocket required')
    tracker=PetSummon(rid,pocket_slot,active_slot,life) if summon else PetRecall(rid,active_slot,life)
    snapshot_rx_prefix(before,[])  # validate the lower snapshot clock too
    require(before['bridge_ms'] <= after['bridge_ms'], 'Lifecycle snapshot clocks reversed')
    interval=[r for r in snapshot_rx_prefix(after,rows) if r['received_ms'] > before['bridge_ms']]
    frames=preparation_frames(interval,body['epoch'],before['world']['player']['entity_id'])
    result=None
    for row in frames:
        prior=copy(life); seq=life.snapshot()['last_sequence']+1; packet=bytes.fromhex(row['data'])
        life.apply(packet,body['epoch'],seq); result=tracker.observe(packet,prior,life,body['epoch'],seq)
    op=after['world'].get('pet_operation')
    require(result in ('confirmed','rejected') and op == dict(tracker.public(),status=result)
            and _rows(life.snapshot()['records']) == after['world']['pets']
            and life.snapshot()['revision'] == after['world']['pet_roster_revision'], 'Actual lifecycle and receipt/full rows differ')
    control=[bytes.fromhex(r['data'])[0] for r in frames if bytes.fromhex(r['data'])[0] not in (0xbc,0xbd)]
    require(control == ([0x90] if result == 'rejected' else [0x8f] if summon else [0x53,0x8e,0x67]), 'Single exact lifecycle sequence required')
    require(result != 'rejected' or summon and after['world']['pets'] == before['world']['pets'], 'Rejected summon changed pets')
    send_delta(before,after,0x8d if summon else 0x8c)
    for opcode in set(control):
        key='zone:receive:'+str(opcode)
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0) == control.count(opcode),
                'Lifecycle RX count differs from actual rows')
    return dict(receipt=deepcopy(op),raw=frames,before_pets_sha256=positive_digest(before['world']['pets']),
                after_pets_sha256=positive_digest(after['world']['pets']))


def positive_resync(x, s, label):
    positive_budget(x,'/api/resync')
    require(not x.report.get('resync:'+label), 'Recovery already attempted')
    x.report['resync:'+label]=True; x.save()
    x.write('/api/resync',dict(epoch=s['epoch']),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',s['epoch']))
    fresh=x.wait(lambda q:ready(q) and q['epoch'] > s['epoch'],timeout=60)
    require(writes(fresh) == {'zone:send:100':1,'zone:send:105':1}, 'Recovery replayed a business command')
    return x.snapshot(label,fresh)


def positive_revive(x, s, raw, *, allowed):
    pet=positive_scope(s)
    if pet['variant'] == 0:
        require(pet['hp'] > 0, 'Alive278 has invalid HP')
        x.report['revival_skipped_already_alive']=True; x.save(); return s
    require(allowed, 'Dead278 requires explicit --revive-first; zero business writes')
    item=s['world']['inventory']['pocket'].get('2')
    fields={'slot','item','count','option','option_level','duration','synergy','synergy_level'}
    require(type(item) is dict and set(item) == fields and all(type(item[k]) is int for k in fields)
            and item['slot'] == 2 and item['item'] == 8115 and 1 <= item['count'] <= 999
            and all(item[k] == 0 for k in fields-{'slot','item','count'}), 'Fresh ordinary8115 source required')
    x.panel('pets')
    x.page.locator('#pet-revive-scroll-item').select_option('2')
    x.page.locator('#pet-revive-scroll-source').select_option('5')
    before=x.snapshot('before_revival'); pet=positive_scope(before)
    positive_compare(x,s,before,'revival_write_gate',exact_selected=True)
    item=before['world']['inventory']['pocket']['2']
    body=dict(epoch=before['epoch'],item_slot=2,pocket_slot=5,expected_item=deepcopy(item),expected_source=pet,expected_gold=before['world']['player']['gold'])
    offset=raw.stat().st_size
    positive_once(x,REVIVE_PATH,body,'#pet-revive-scroll-confirm'); rid=x.report['requests'][-1]['body']['request_id']
    after=x.wait(lambda q:(q.get('pet_revive_scroll_operation') or {}).get('request_id') == rid and (q.get('pet_revive_scroll_operation') or {}).get('status') != 'pending')
    projected=revived_projection(pet); require(after['epoch'] == before['epoch'] and after['world']['pets']['1:5'] == projected, 'Exact A4 projection required')
    expected_op=dict(kind='pet_revive_scroll',request_id=rid,epoch=before['epoch'],item_slot=2,pocket_slot=5,
                     source_generation=pet['generation'],item_count_before=item['count'],gold_before=body['expected_gold'],status='confirmed')
    require(after.get('pet_revive_scroll_operation') == expected_op, 'Exact revive receipt required'); send_delta(before,after,0xc3)
    from gameplay import inventory_delta
    evidence=[r for r in read_rows(raw,offset) if r['epoch'] == before['epoch'] and bytes.fromhex(r['data'])[0] in (0xa4,0x85)]
    consumed=consumed_scroll(body)
    require(len(evidence) == 2 and bytes.fromhex(evidence[0]['data']) == b'\xa4\x05'
            and inventory_delta(bytes.fromhex(evidence[1]['data'])) == (2,consumed), 'One actual ordered A4/85 consumption required')
    expected=deepcopy(before); expected['world']['pets']['1:5']=projected
    if consumed is None: expected['world']['inventory']['pocket'].pop('2')
    else: expected['world']['inventory']['pocket']['2']=consumed
    a,b=full_assets(expected['world']),full_assets(after['world'])
    for z in (a,b): z['player'].pop('hp',None); z['player']['stats'][10:12]=[None,None]
    require(a == b, 'Revival changed other full assets')
    require(all(origin_bytes(p) == origin_bytes(after['world']['pets'][key]) for key,p in before['world']['pets'].items() if key != '1:5'),
            'Revival changed other raw67 origins')
    for opcode in (0xa4,0x85):
        key='zone:receive:'+str(opcode)
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0) == 1, 'Revival RX count differs')
    x.report['revival_raw_proof']=dict(receipt=expected_op,raw=evidence); x.snapshot('revival_result',after)
    resync_offset=raw.stat().st_size
    fresh=positive_resync(x,after,'revival_recovered'); revived=positive_scope(fresh)
    require(revived['variant'] == 0 and revived.get('provenance') == 'packet' and revived.get('projection_revision') == 0,
            'Actual new67/state0 required, old A4 origin cannot substitute')
    # Compare against the original immutable raw identity and observed A4 state.
    expected=deepcopy(before); expected['world']['inventory']=deepcopy(after['world']['inventory'])
    positive_compare(x,expected,fresh,'revival_recovered_assets',revived=True)
    fresh67=[r for r in read_rows(raw,resync_offset) if r['epoch'] == fresh['epoch'] and bytes.fromhex(r['data']) == b'\x67'+origin_bytes(revived)]
    require(len(fresh67) == 1, 'Actual unique new67/state0 required in recovery capture')
    x.report['revival_new67']=fresh67[0]; x.save()
    return fresh


def positive_run(x, raw, reference, *, revive=False, self_pet=False, other_pet=False):
    require(not self_pet or not revive, 'Self-pet mode forbids revival')
    require(not other_pet or not (self_pet or revive), 'Other-pet mode forbids self/revival')
    x.report.update(self_pet=self_pet,other_pet=other_pet)
    require(raw.exists(), 'Existing RX-only capture required'); capture=raw.stat().st_size
    x.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
    x.page.wait_for_function('!!window.petPositiveUI && !!window.petUI && !!window.worldPreview?.live')
    x.select_owned_character(2,CHARACTER); s=x.wait(ready); x.snapshot('fresh_entry',s)
    require(writes(s) == {'zone:send:100':1,'zone:send:105':1}, 'Fresh entry replayed a command')
    positive_scope(s,self_pet=self_pet,other_pet=other_pet)
    if other_pet: positive_other_compare(x,reference,s,'root_baseline')
    else: positive_compare(x,reference,s,'root_baseline',exact_selected=True,self_pet=self_pet)
    if self_pet or other_pet:
        x.report['revival_skipped_already_alive']=True; x.save()
    else:
        s=positive_revive(x,s,raw,allowed=revive)
    baseline=deepcopy(s)
    pet=positive_scope(s,self_pet=self_pet,other_pet=other_pet)
    require(pet['variant'] == 0 and pet['hp'] > 0 and pet['stats'][11] >= 16, 'Alive278 with16MP required before summon')
    for pocket,slot in ([(5,0),(1,1)] if other_pet else [(5,0)]):
        suffix='_target' if slot == 1 else ''
        x.panel('pets'); x.page.locator('#pet-summon-source').select_option(str(pocket)); x.page.locator('#pet-summon-target').select_option(str(slot))
        offset=raw.stat().st_size  # retain the snapshot-to-dispatch RX gap
        before=x.snapshot('before_summon'+suffix)
        if other_pet:
            positive_other_scope(before);positive_other_compare(x,s,before,'before_summon'+suffix)
            pet=deepcopy(before['world']['pets']['1:'+str(pocket)])
        else:
            pet=positive_scope(before,self_pet=self_pet);positive_compare(x,baseline,before,'before_summon',exact_selected=True,self_pet=self_pet)
        body=dict(epoch=before['epoch'],pocket_slot=pocket,active_slot=slot,expected_source=pet,expected_target=None)
        life=preparation_lifecycle(before,read_rows(raw,capture))
        positive_once(x,'/api/pets/summon',body,'#pet-summon-confirm'); rid=x.report['requests'][-1]['body']['request_id']
        s=x.wait(lambda q:pet_terminal(q,rid),timeout=15); x.snapshot('summon_result'+suffix,s)
        proof=positive_lifecycle(before,s,body,rid,life,read_rows(raw,offset),summon=True,pocket_slot=pocket,active_slot=slot)
        x.report['summon_proof']=proof
        if other_pet:x.report.setdefault('summon_proofs',[]).append(proof)
        x.save()
        if proof['receipt']['status'] == 'rejected':
            if other_pet:positive_other_compare(x,before,s,'summon_rejected'+suffix)
            else:
                positive_scope(s,self_pet=self_pet);positive_compare(x,baseline,s,'summon_rejected',self_pet=self_pet)
            x.report['actual_outcome']='not_attempted_summon_level_rejected'
            x.snapshot('final_assets',s); x.close(); return
        if other_pet:positive_other_compare(x,before,s,'summoned'+suffix,lifecycle=proof)
        else:
            positive_scope(s,active=True,self_pet=self_pet);positive_compare(x,baseline,s,'summoned',after_key='0:0',self_pet=self_pet)
    x.panel('skills'); count=len(x.report['requests']); counts=writes(s)
    if other_pet:
        x.page.locator('#pet-positive-target').select_option('other_pet')
    elif self_pet:x.page.locator('#pet-positive-target').select_option('self_pet')
    x.page.locator('#pet-positive-caster').select_option('0')
    if other_pet:x.page.locator('#pet-positive-other-target').select_option('1')
    x.page.locator('#pet-positive-select').click()
    x.shot('positive_preview'); x.page.locator('#pet-positive-cancel').click()
    require(count == len(x.report['requests']) and counts == writes(x.state()), 'Preview/cancel sent POST')
    x.report['cancel_zero_POST']=True
    offset=raw.stat().st_size
    before=x.snapshot('before_cast'); body=positive_intent(before,self_pet=self_pet,other_pet=other_pet)
    if other_pet:positive_other_compare(x,s,before,'preview_assets')
    else:
        if self_pet:positive_compare(x,s,before,'preview_assets',before_key='0:0',after_key='0:0',self_pet=True,exact_origin=True)
        positive_compare(x,baseline,before,'before_cast',after_key='0:0',self_pet=self_pet)
    x.page.locator('#pet-positive-select').click()
    x.report['actual_outcome']='unconfirmed'; x.save()
    positive_once(x,POSITIVE_PATH,body,'#pet-positive-confirm'); rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda q:(q.get('pet_positive_operation') or {}).get('request_id') == rid and (q.get('pet_positive_operation') or {}).get('status') in positive_terminals(self_pet,other_pet))
    x.snapshot('cast_result',s); proof=positive_proof(before,body,rid,read_rows(raw,offset),s['pet_positive_operation'],self_pet=self_pet,other_pet=other_pet)
    x.report.update(cast_receipt=deepcopy(s['pet_positive_operation']),raw_proofs=proof)
    outcome=positive_verify(s['pet_positive_operation'],body,rid,proof,self_pet=self_pet,other_pet=other_pet); x.report['actual_outcome']=outcome
    if s['epoch'] == before['epoch']: x.report['cast_send_delta']=send_delta(before,s,0x98)
    else: require(outcome == 'unconfirmed', 'Resolved cast lost entry counts')
    x.save()
    count=len(x.report['requests']); counts=writes(s); oldepoch=s['epoch']
    x.report['observation_stage']='hard_refresh_navigation';x.save()
    x.page.reload(wait_until='domcontentloaded')
    x.report['observation_stage']='hard_refresh_client_ready';x.save()
    x.page.wait_for_function('() => !!window.worldPreview?.live?.get && !!window.petPositiveUI && !!window.petUI',timeout=15000)
    x.report['observation_stage']='hard_refresh_authoritative_state';x.save()
    s=x.wait(ready)
    require(count == len(x.report['requests']) and s['epoch'] == oldepoch and writes(s) == counts, 'Hard refresh replayed a command')
    require(s.get('pet_positive_operation') == x.report['cast_receipt'], 'Hard refresh changed the frozen positive receipt')
    x.snapshot('hard_refreshed',s); x.report['hard_refresh_zero_POST']=True
    x.report['observation_stage']='hard_refresh_verified';x.save()
    if other_pet:
        # No new ACK from a recovery or other target can repair this cast.
        cast_rows=read_rows(raw,capture)
        preparation_lifecycle(s,cast_rows)
        positive_other_compare(x,before,s,'cast_assets',cast=True,cast_rows=cast_rows,
                               cast_receipt=x.report['cast_receipt'])
        if outcome == 'unconfirmed':x.snapshot('final_assets',s);x.close();return
    else:
        positive_scope(s,active=True,self_pet=self_pet);positive_compare(x,baseline,s,'hard_refreshed',after_key='0:0',self_pet=self_pet)
        if self_pet:positive_compare(x,before,s,'cast_assets',before_key='0:0',after_key='0:0',self_pet=True,exact_origin=True)
        if outcome == 'unconfirmed':
            s=positive_resync(x,s,'unconfirmed_recovered')
            positive_scope(s,active=True,self_pet=self_pet);positive_compare(x,baseline,s,'unconfirmed_recovered',after_key='0:0',self_pet=self_pet)
            x.snapshot('final_assets',s); x.close(); return
    for slot,pocket in ([(1,1),(0,5)] if other_pet else [(0,5)]):
        suffix='_target' if slot == 1 else ''
        x.panel('pets');x.page.locator('#pet-recall-source').select_option(str(slot))
        offset=raw.stat().st_size
        before=x.snapshot('before_recall'+suffix)
        if other_pet:
            positive_other_scope(before);positive_other_compare(x,s,before,'before_recall'+suffix)
            pet=deepcopy(before['world']['pets']['0:'+str(slot)])
        else:pet=positive_scope(before,active=True,self_pet=self_pet)
        require(next((i for i in range(20) if '1:'+str(i) not in before['world']['pets']),None) == pocket, 'Exact first empty recall pocket required')
        body=dict(epoch=before['epoch'],active_slot=slot,expected_source=pet)
        life=preparation_lifecycle(before,read_rows(raw,capture))
        positive_once(x,'/api/pets/recall',body,'#pet-recall-confirm');rid=x.report['requests'][-1]['body']['request_id']
        s=x.wait(lambda q:pet_terminal(q,rid),timeout=15);x.snapshot('recall_result'+suffix,s)
        proof=positive_lifecycle(before,s,body,rid,life,read_rows(raw,offset),summon=False,pocket_slot=pocket,active_slot=slot)
        x.report['recall_proof']=proof
        if other_pet:
            x.report.setdefault('recall_proofs',[]).append(proof)
            positive_other_compare(x,before,s,'recalled'+suffix,lifecycle=proof)
        else:
            positive_scope(s,self_pet=self_pet);positive_compare(x,baseline,s,'recalled',self_pet=self_pet)
    recalled=deepcopy(s)
    s=positive_resync(x,s,'recovered');positive_scope(s,self_pet=self_pet,other_pet=other_pet)
    if other_pet:positive_other_compare(x,recalled,s,'recovered_from_recall')
    else:
        positive_compare(x,baseline,s,'recovered',self_pet=self_pet)
        if self_pet:positive_compare(x,recalled,s,'recovered_from_recall',exact_selected=True,self_pet=True)
    x.snapshot('final_assets',s);x.close()


class PositiveOwnedSession(OwnedSession):
    """Existing guard with a finite business window and explicit action budget."""
    def __init__(self,*args,**kwargs):
        import time
        self.deadline=time.monotonic()+480  # retain120 seconds for normal close
        super().__init__(*args,**kwargs)

    def guard(self,route):
        import time
        if route.request.method == 'POST' and (self.report.get('self_pet') or self.report.get('other_pet')):
            from urllib.parse import urlsplit
            try: positive_budget(self,urlsplit(route.request.url).path)
            except AssertionError:
                self.armed=None; self.report['errors'].append(dict(type='SelfPetBudgetRejected')); self.save(); route.abort(); return
        self_cancel = (self.report.get('self_pet') or self.report.get('other_pet')) and route.request.url == ORIGIN+'/api/characters/cancel'
        if route.request.method == 'POST' and not route.request.url.endswith('/api/logout') and not self_cancel:
            if time.monotonic() >= self.deadline or len(self.report['requests']) >= 9:
                self.armed=None; self.report['errors'].append(dict(type='PositiveBudgetExhausted')); self.save(); route.abort(); return
        return super().guard(route)

    def wait(self,predicate,timeout=40):
        import time
        remaining=self.deadline-time.monotonic()
        # close has its own inherited bounded40-second observation.
        closes = {'/api/logout', '/api/characters/cancel'} if (self.report.get('self_pet') or self.report.get('other_pet')) else {'/api/logout'}
        if self.report['requests'] and self.report['requests'][-1]['path'] in closes: remaining=40
        require(remaining > 0, 'Finite positive18 observation window exhausted')
        return super().wait(predicate,timeout=min(timeout,remaining))


def positive_arguments(argv=None):
    parser=argparse.ArgumentParser(description='Explicit root-only one-shot pet18 owner observation')
    parser.add_argument('--positive18',action='store_true',required=True)
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--gateway-pid',type=int,required=True)
    parser.add_argument('--revive-first',action='store_true'); parser.add_argument('--self-pet',action='store_true')
    parser.add_argument('--other-pet',action='store_true')
    parser.add_argument('--output',required=True)
    for flag in ('baseline-report','baseline-sha256','baseline-proof','baseline-proof-sha256'):
        parser.add_argument('--'+flag,required=True)
    args=parser.parse_args(argv)
    if args.self_pet and args.revive_first: parser.error('--self-pet forbids --revive-first')
    if args.other_pet and (args.self_pet or args.revive_first): parser.error('--other-pet forbids --self-pet and --revive-first')
    return args


def positive_main():
    a=positive_arguments(); require(a.execute and a.gateway_pid > 0, 'Explicit root-owned execution required')
    reference,sources=positive_reference(a)
    out=(ROOT/a.output).resolve()
    pattern=r't1090-pet18-other-actual[0-9]{2}' if a.other_pet else r't1081-pet18-self-actual[0-9]{2}' if a.self_pet else r't1021-pet18-actual[0-9]{2}'
    require(out.parent == ROOT/'var' and re.fullmatch(pattern,out.name), 'Fresh positive18 output directory required')
    out.mkdir(exist_ok=False)
    report=dict(status='running',actual_game_server=True,synthetic_events=False,actual_outcome='not_attempted',self_pet=a.self_pet,other_pet=a.other_pet,
        ended_offline=False,gateway_pid_attested=a.gateway_pid,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        baseline_report=a.baseline_report,baseline_sha256=a.baseline_sha256,baseline_proof=a.baseline_proof,
        baseline_proof_sha256=a.baseline_proof_sha256,limits=dict(max_seconds=600,business_seconds=480,
        revive=0 if a.self_pet or a.other_pet else 1,summon=2 if a.other_pet else 1,cast18=1,recall=2 if a.other_pet else 1,resync=1 if a.other_pet else 2,move=0,combat=0),save_claim=False)
    raw=ROOT/'var/transition-packets.ndjson'; offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        x=PositiveOwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=EXTRA+POSITIVE_EXTRA+(POSITIVE_OTHER_EXTRA if a.other_pet else POSITIVE_SELF_EXTRA if a.self_pet else ())+sources)
        try:
            positive_run(x,raw,reference,revive=a.revive_first,self_pet=a.self_pet,other_pet=a.other_pet)
            require(not report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser error/source drift')
            report.update(status='observed_'+report['actual_outcome']+'_requires_root_review',source_hashes_stable=True)
        except Exception as error:
            report.update(status='failed',failure=safe_failure(error))
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path'] == '/api/logout': report['cleanup_error']='SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as error: report['cleanup_error']=type(error).__name__
            if raw.exists():
                data=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in read_rows(raw,offset)).encode()
                (out/'packets.ndjson').write_bytes(data); report['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','actual_outcome','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status'].startswith('observed_') and report['ended_offline'] and not report.get('cleanup_error') else 1


if __name__ == '__main__': raise SystemExit(positive_main() if '--positive18' in sys.argv[1:] else main())
