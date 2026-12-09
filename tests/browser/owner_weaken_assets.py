"""Pure, finite T937 asset comparison; flags attest caller-reviewed receipts only.

No login, packet proof, persistence claim, retry, file or network operations.
Inputs are never changed. A returned report is detached, not an ACK.
"""
from copy import deepcopy
from math import isfinite
from live_owned_session import require
from test_fireball_live import differences
from test_pet_target_live import active_assets, origin_bytes, PET19_ROSTER, ready
from test_self_effect_family_live import EXISTING_TIMERS
from return_scroll_profiles import ordinary_return_scroll

SUPPORTED_MAPS = frozenset(('003', '057', '111', '112', '113', '114'))


def _scope(s):
    require(ready(s) and s.get('connected') is True, 'Complete connected entry required')
    w = s['world']; p = w['player']; collision = w.get('map_collision') or {}
    require(w['map'] in SUPPORTED_MAPS and s.get('map') == w['map']
            and collision.get('status') == 'active' and collision.get('map') == w['map']
            and collision.get('epoch') == s['epoch']
            and (not s.get('transition') or
                 s['transition'].get('epoch') == s['epoch'] and
                 s['transition'].get('to_map') == w['map'] and
                 type(s['transition'].get('completed_ms')) in (int, float) and
                 s['transition']['completed_ms'] <= s['bridge_ms']),
            'Supported complete current map entry required')
    require(p['name'] == 'arlen1707' and p['type'] == 0 and p['level'] == 200
            and p.get('status', 0) == 0 and p['hp'] > 0, 'Living owned Lv200 owner required')
    require({k: v['resource'] for k, v in w['pets'].items()} == PET19_ROSTER,
            'Exact eight-pet prepared roster required')
    require(len(s['latest']) == 4 and {m['slot'] for m in s['latest']} == {0, 1, 2, 3},
            'Complete current owned motion roster required')
    for key, pet in w['pets'].items():
        require(key == str(pet['storage']) + ':' + str(pet['slot'])
                and pet.get('stats_current') is True, 'Complete exact pet placement required')
        raw = origin_bytes(pet)
        require(pet.get('record_hex') == raw.hex()
                and pet.get('raw_hash') == pet['origin']['raw_hash']
                and set(pet['origin']) == {'record_hex', 'raw_hash', 'storage', 'slot'}
                and pet['origin'].get('storage') == raw[0] and pet['origin'].get('slot') == raw[1],
                'Pet origin aliases differ')
        require(len(pet['equipment_items']) == len(pet['equipment_durations']) == 3
                and all(type(v) is int and v >= 0 for v in pet['equipment_durations']),
                'Complete pet equipment duration array required')
    for actor in [p] + list(w['pets'].values()):
        stats = actor['stats']
        require(len(stats) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in stats)
                and actor['hp'] == stats[10] <= actor['max_hp'] == stats[12]
                and stats[11] <= stats[13], 'Invalid authoritative HP/MP bounds')
    skills = w['skills']
    require(len({v['skill'] for v in skills}) == len(skills), 'Duplicate learned skill')
    for row in skills:
        require(all(type(row[k]) is int for k in ('skill', 'level', 'allocated_sp')), 'Invalid skill integers')
    require(type(w['skill_points']) is int and w['skill_points'] >= 0
            and type(p['gold']) is int and p['gold'] >= 0, 'Invalid GP/SP')


def _assets(w):
    a = active_assets(w)
    a['skills'] = sorted(a['skills'], key=lambda v: v['skill'])
    # Preserve new/unknown pet fields rather than silently projecting them out.
    dynamic = {'generation', 'projection_revision', 'provenance', 'origin',
               'record_hex', 'raw_hash', 'stats_current', 'budget', 'hp'}
    a['pet_extra'] = {k: {f: deepcopy(v) for f, v in pet.items()
                        if f not in a['pets'][k] and f not in dynamic}
                      for k, pet in w['pets'].items()}
    # Active origin HP/MP may lag current authoritative stats. Keep the
    # non-vital growth/stat/equipment identity bytes exact; pocket raw is
    # already compared in full by active_assets. Existing raw timer bytes
    # 92..99 retain the established active-pet observation boundary.
    a['active_origin_stable'] = {k: [origin_bytes(p)[start:end].hex()
        for start, end in ((35, 61), (62, 82), (86, 92), (100, 104), (108, 110), (114, 116))]
        for k, p in w['pets'].items() if p['storage'] == 0}
    return a


def _expected(initial, returned, learned, allocated, skill=9):
    require(type(skill) is int and skill in (9, 10), 'Only owner skill9/10 supported')
    expected = _assets(initial['world'])
    if returned:
        row = expected['inventory']['pocket']['1']; row['count'] -= 1
        if row['count'] == 0: del expected['inventory']['pocket']['1']
    if learned:
        expected['player']['gold'] -= 70000
        expected['skills'].append(dict(skill=skill, level=int(allocated), allocated_sp=5 if allocated else 0))
        expected['skills'].sort(key=lambda v: v['skill'])
    if allocated: expected['skill_points'] -= 5
    return expected


def _economy(a):
    return dict(gold=a['player']['gold'], skill_points=a['skill_points'], skills=a['skills'],
                source=a['inventory']['pocket'].get('1'))


def check(initial, previous, current, *, returned=False, learned=False,
          allocated=False, cast=False, observation_limit_seconds=600, prepared=False, skill=9):
    """Compare cumulative reviewed results against the caller's fresh baseline.

    Require report['safe'] and resolve every requires_root_review before
    proceeding with business operations. Root review observations do not
    certify save-time behavior. Structural/timer violations raise AssertionError;
    other protected differences remain in a safe=False report. Flags cannot
    authorize retries or establish that any receipt was received.
    """
    require(type(skill) is int and skill in (9, 10), 'Only owner skill9/10 supported')
    require(all(type(v) is bool for v in (returned, learned, allocated, cast)), 'Boolean stages required')
    require(not allocated or learned, 'Allocation requires reviewed learning')
    require(type(prepared) is bool and (not prepared or not returned and not learned and not allocated), 'Prepared mode cannot repeat return/learning/allocation')
    require(not cast or allocated or prepared, 'Cast requires reviewed allocation')
    for s in (initial, previous, current): _scope(s)
    w = initial['world']; skills = {v['skill']: v for v in w['skills']}
    require((skills.get(skill)==dict(skill=skill,level=1,allocated_sp=5) if prepared else skill not in skills) and any(skills.get(k, {}).get('level') == level
            for k, level in ((1, 7), (2, 7), (3, 5), (5, 7), (7, 5), (27, 3))),
            f'Fresh {"prepared1/allocated5" if prepared else "unlearned"} skill{skill} and full prerequisite required')
    require(ordinary_return_scroll(w['inventory']['pocket'].get('1'), 1) is not None
            and w['player']['gold'] >= 70000 and w['skill_points'] >= 5, 'Fresh sufficient ordinary8593/GP/SP required')
    require(type(observation_limit_seconds) is int and observation_limit_seconds in (600, 3600), 'Finite observation limit required')
    require(all(type(s['epoch']) is int and type(s['bridge_ms']) in (int, float)
                and isfinite(s['bridge_ms']) for s in (initial, previous, current))
            and initial['epoch'] <= previous['epoch'] <= current['epoch']
            and initial['bridge_ms'] <= previous['bridge_ms'] <= current['bridge_ms'], 'Ordered finite observations required')
    elapsed = (current['bridge_ms'] - initial['bridge_ms']) / 1000
    require(elapsed <= observation_limit_seconds, 'Finite asset observation window required')
    a, prior, actual = (_assets(s['world']) for s in (initial, previous, current))
    expected = _expected(initial, returned, learned, allocated, skill)
    # A stale stage cannot roll back an already observed expenditure. Previous
    # must be one exact earlier economic stage; timings/vitals are checked below.
    allowed = [_economy(_expected(initial, r, l, n, skill))
               for r in (False, True) for l in (False, True) for n in (False, True)
               if r <= returned and l <= learned and n <= allocated and (not n or l)]
    require(_economy(prior) in allowed, 'Previous economic stage is unknown or newer than reviewed flags')
    record = dict(safe=False, differences=differences(a, actual),
                  previous_differences=differences(prior, actual), protected_differences=[],
                  crossed_epoch=previous['epoch'] != current['epoch'], elapsed_seconds=elapsed,
                  observation_limit_seconds=observation_limit_seconds,
                  stages=dict(returned=returned, learned=learned, allocated=allocated, cast=cast),
                  timers=[], pet_equipment_timers=[], vitals=[], experience=[], requires_root_review=[],
                  pet_origin_differences=differences(
                      {k: p['origin'] for k, p in initial['world']['pets'].items()},
                      {k: p['origin'] for k, p in current['world']['pets'].items()}))
    b = deepcopy(actual)
    if not record['crossed_epoch']:
        require({k: p['generation'] for k, p in previous['world']['pets'].items()}
                == {k: p['generation'] for k, p in current['world']['pets'].items()},
                'Same-entry pet generation changed')
    for group, items in b['inventory'].items():
        for slot, row in items.items():
            old = a['inventory'].get(group, {}).get(slot)
            last = prior['inventory'].get(group, {}).get(slot)
            if old is None or last is None: continue  # full protected delta below
            start, prev, value = old['duration'], last['duration'], row['duration']
            if value == prev == start: continue
            require((group, old['item']) in EXISTING_TIMERS and all(type(v) is int for v in (start, prev, value))
                    and 0 < value <= prev <= start and start - value <= elapsed + 5,
                    'Unexpected item duration change')
            record['timers'].append(dict(group=group, slot=slot, before=start, previous=prev, after=value))
            row['duration'] = start
    for key, pet in b['pets'].items():
        old, last = a['pets'][key], prior['pets'][key]
        if pet['equipment_durations'] == old['equipment_durations'] == last['equipment_durations']: continue
        source = current['world']['pets'][key]; raw = origin_bytes(source)
        require(key == '0:0' and (record['crossed_epoch'] or (current['epoch'] != initial['epoch']
                and pet['equipment_durations'] == last['equipment_durations']
                and raw == origin_bytes(previous['world']['pets'][key])))
                and raw[:2] == b'\x00\x00' and raw[101] == 3
                and all(v['resource'] == 543 and v['equipment_slots'] == 3
                        and v['equipment_items'] == [3709, 3709, 3709] for v in (old, last, pet)),
                'Unreviewed pet equipment clock profile')
        for slot, (start, prev, value) in enumerate(zip(old['equipment_durations'], last['equipment_durations'], pet['equipment_durations'])):
            require(all(type(v) is int for v in (start, prev, value))
                    and 0 < value <= prev <= start and start - value <= elapsed + 5
                    and int.from_bytes(raw[102+6*slot:104+6*slot], 'little') == 3709
                    and int.from_bytes(raw[104+6*slot:108+6*slot], 'little') == value,
                    'Unexpected pet equipment duration or fresh67 mismatch')
            record['pet_equipment_timers'].append(dict(actor=key, slot=slot, item=3709,
                before=start, previous=prev, after=value, raw_hash=source['origin']['raw_hash']))
        record['requires_root_review'].append('cross_entry_pet_equipment_seconds')
        pet['equipment_durations'] = deepcopy(old['equipment_durations'])
    actors = [('owner', a['player'], prior['player'], b['player'])] + [
        (key, a['pets'][key], prior['pets'][key], b['pets'][key]) for key in a['pets'] if key.startswith('0:')]
    for key, old, last, now in actors:
        for index in (10, 11):
            value, prev = now['stats'][index], last['stats'][index]
            if value != prev:
                category = ('cross_entry_vitals_requires_root_review' if record['crossed_epoch'] else
                            'owner_cast_mp_requires_root_review' if key == 'owner' and index == 11 and cast and value < prev else
                            'increase_observed' if value > prev else 'unexpected_decrease_requires_root_review')
                record['vitals'].append(dict(actor=key, index=index, before=prev, after=value, category=category))
                if 'requires_root_review' in category: record['requires_root_review'].append(key + ':' + category)
            now['stats'][index] = old['stats'][index]
        if key == 'owner': now['hp'] = old['hp']
        if now.get('experience') != old.get('experience'):
            record['experience'].append(dict(actor=key, before=old.get('experience'), after=now.get('experience')))
    record['protected_differences'] = differences(expected, b)
    record['safe'] = not record['protected_differences']
    return record
