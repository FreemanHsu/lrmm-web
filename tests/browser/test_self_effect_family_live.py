"""Root opt-in, finite normal-UI SP allocation/self-effect/MP-use/recovery.
Import/help are offline. No navigation, purchase, NPC, combat or automatic retry.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes

sys.path.insert(0, str(ROOT / 'gateway'))
from skill_allocation import allocation_result
from skill_effects import skill_effects
from skill_cast import skill_alarm
from gameplay import inventory_delta
from entry import map_entry
sys.path.pop(0)

BASELINE = ROOT / 'docs/evidence/t691-mp-actual03/report.json'
BASELINE_SHA = 'ba75545f51a8ed91b2b609f2136132e13a4301949fd4da64d723d903a3138d98'
EXTRA_SOURCES = (__file__, 'tests/unit/test_self_effect_family_live_driver.py', BASELINE,
                 'docs/evidence/t691-root-verification.json', 'docs/evidence/t697-current-config-02.json')
PROFILE = dict(skill=1, level=2, target='self', mp_cost=12, effect=1, cooldown_ms=4500, duration_ms=3000)
SOURCE = dict(slot=12, item=3705, count=1, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)


def complete(s):
    w = s.get('world') or {}
    return s.get('ready') and s.get('phase') == 'online' and all(w.get(k) is True for k in
        ('pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete'))


def baseline():
    require(hashlib.sha256(BASELINE.read_bytes()).hexdigest() == BASELINE_SHA, 'Accepted baseline changed')
    r = json.loads(BASELINE.read_text())
    return next(x['state'] for x in r['steps'] if x['step'] == 'recovered')


def assert_assets(reference, state, *, upgraded=False, consumed=False, allow_effect=False):
    require(complete(state), 'Full current online assets required')
    expected = stable_assets(reference['world'])
    if upgraded:
        expected['skills'] = [dict(skill=1, level=2, allocated_sp=8)]
        expected['skill_points'] = 6
    if consumed: del expected['inventory']['pocket']['12']
    actual = stable_assets(state['world'])
    # Owner MP regenerates independently; effects have their own 45 evidence below.
    effect = actual['player'].pop('effects'); expected['player'].pop('effects')
    require(effect == [] or allow_effect and effect == [dict(kind=1, slot=1)], 'Unexpected owner effects')
    require(actual == expected, 'Target result or full non-target assets differ')
    w = state['world']
    require(w['initial_sections']['0x44'] == reference['world']['initial_sections']['0x44'], 'Full44 changed')
    require(set(w['pets']) == {'1:0', '1:2', '1:3', '1:4', '1:5', '1:6'} and len(state['latest']) == 1, 'Pets must remain pocketed')
    require(not w['pickup_pending'] and not w['combat']['target'] and state['pending'] is None, 'Peaceful idle required')
    require(0 <= w['player']['stats'][11] <= w['player']['stats'][13] == 15, 'Invalid current MP')


def send_budget(before, state, *, allocated=0, cast=0, used=0, recovered=False):
    counts = state['packet_counts']
    heartbeat = counts.get('zone:send:None', 0)
    require(type(heartbeat) is int and heartbeat >= (0 if recovered else before.get('zone:send:None', 0)),
            'Invalid or regressing empty heartbeat counter')
    if recovered:
        expected = {'zone:send:100': 1, 'zone:send:105': 1}
    else:
        expected = {k: v for k, v in before.items() if k.startswith('zone:send:') and k != 'zone:send:None' and v}
        for op, n in ((72, allocated), (152, cast), (132, used)):
            if n: expected['zone:send:' + str(op)] = expected.get('zone:send:' + str(op), 0) + n
    require({k: v for k, v in counts.items() if k.startswith('zone:send:') and k != 'zone:send:None' and v} == expected,
            'Unexpected zone writes or replay across epoch')


def packets(raw, offset, epoch):
    with raw.open('rb') as f: f.seek(offset); data = f.read()
    return [bytes.fromhex(r['data']) for line in data.splitlines()
            if (r := json.loads(line))['epoch'] == epoch]


def effect_packet(rows, actor, action):
    return any(p[0] == 0x45 and (e := skill_effects(p))['kind'] == 3 and e['entity'] == actor
               and e['action'] == action and dict(skill=1, effect=1) in e['effects'] for p in rows)


def terminal(s, key, *, world=False):
    op = (s.get('world') or {}).get(key) if world else s.get(key)
    return op and op.get('status') in ('confirmed', 'rejected', 'conflict', 'unconfirmed')


def current(state, entry):
    require(complete(state) and state['epoch'] == entry, 'Unexpected disconnect/recovery; stop all business writes')


def run(x, raw):
    p = x.page; reference = baseline()
    p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.gameplay && window.selfEvasionUI && window.skillAllocationUI')
    s = x.snapshot('fresh_gateway')
    require(s['phase'] == 'offline' and s['world'] is None and not s['connected'], 'Gateway already occupied')
    x.click('#character-login', '/api/login', {'select_character': True})
    s = x.wait(lambda s: s['phase'] == 'selecting'); x.snapshot('actual_roster', s)
    rows = [r for r in s['character_selection']['characters'] if r['slot'] == 2]
    require(len(rows) == 1 and rows[0]['name'] == '1707120702' and rows[0]['type'] == 0, 'Owned character differs')
    p.locator('#character-selection input[value="2"]').check()
    x.write('/api/characters/select', dict(epoch=s['epoch'], selection_id=s['character_selection']['selection_id'], slot=2, name='1707120702'),
            lambda: p.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click())
    s = x.wait(complete); assert_assets(reference, s); x.snapshot('fresh_entry', s)
    entry, actor, counts = s['epoch'], s['world']['player']['entity_id'], deepcopy(s['packet_counts'])
    require(s['world']['player']['stats'][11] == 15 and s['world']['inventory']['pocket']['12'] == SOURCE, 'Fresh MP/source differs')
    require(s['world']['skill_effects'] == dict(epoch=entry, kind=3, entity=actor, complete=True, effects=[], known_absent=[]), 'Fresh effect snapshot differs')
    require(raw.exists(), 'Non-authentication packet capture required')
    allocation = s['skill_allocation_capabilities']['skills']['1']
    require(allocation['thresholds'][1] == 8 and allocation['thresholds'][2] > 8, 'Reviewed level2 threshold changed')
    require(PROFILE in s['self_effect_capabilities']['profiles'], 'Exact current level2 profile required')
    p.wait_for_function('() => worldPreview.live.ready && selfEvasionUI.world === gameplay.world')
    x.panel('minimap'); p.wait_for_function('() => !document.getElementById("minimap-canvas").hidden')
    x.shot('entry-map-npc-minimap')
    p.locator('#skills-toggle').click()
    p.locator('#skill-allocation-select').select_option('1'); p.locator('#skill-allocation-points').fill('4')
    s = x.snapshot('before_allocation'); current(s, entry); assert_assets(reference, s); send_budget(counts, s)
    offset = raw.stat().st_size
    x.click('#skill-allocation-confirm', '/api/skills/allocate', dict(epoch=entry, skill=1, points=4,
            expected=dict(level=1, allocated_sp=4, skill_points=10)), fresh=True)
    s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'skill_allocation_operation'))
    x.snapshot('allocation_result', s); current(s, entry)
    require(s['skill_allocation_operation']['status'] == 'confirmed', 'Allocation unknown/rejected; stop')
    assert_assets(reference, s, upgraded=True); send_budget(counts, s, allocated=1)
    rows = packets(raw, offset, entry)
    require(b'\x46\x06\x00' in rows and any(p[0] == 0x47 and allocation_result(p) ==
            dict(status=0, success=[dict(skill=1, level=2, allocated_sp=8)], failure=[]) for p in rows), 'Actual47/46 missing')
    x.report['allocation_receipt'] = deepcopy(s['skill_allocation_operation']); x.save()
    p.wait_for_function('() => skillAllocationUI.operation?.status === "confirmed" && !skillAllocationUI.busy')
    p.locator('#self-evasion-choice').select_option('1:2')
    before = len(x.report['requests']); p.locator('#self-evasion-select').click(); x.shot('self-effect-preview')
    p.locator('#self-evasion-cancel').click()
    require(len(x.report['requests']) == before, 'Preview/cancel sent POST')
    s = x.state(); current(s, entry); assert_assets(reference, s, upgraded=True); send_budget(counts, s, allocated=1)
    x.report['cancel_zero_POST'] = True
    p.locator('#self-evasion-select').click()
    s = x.snapshot('before_cast'); current(s, entry); mp = s['world']['player']['stats'][11]
    require(mp >= 12, 'Current MP insufficient; no cast')
    offset = raw.stat().st_size
    x.click('#self-evasion-cast', '/api/skill/self-effect', dict(epoch=entry, expected=dict(skill=1, level=2, mp=mp)), fresh=True)
    s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'skill_operation', world=True))
    x.snapshot('cast_result', s); current(s, entry); op = s['world']['skill_operation']
    require(op['status'] == 'confirmed' and op['kind'] == 'self_effect' and op['skill'] == 1 and op['level'] == 2
            and op['expected'] == dict(mp=mp, cost=12, effect=1) and op.get('raw_result') == 1
            and all(op[k] for k in ('mp_observed', 'success_observed', 'effect_observed')), 'MP/99/45 receipt missing')
    assert_assets(reference, s, upgraded=True, allow_effect=True); send_budget(counts, s, allocated=1, cast=1)
    rows = packets(raw, offset, entry)
    require(bytes([0xbd, 3, 11]) + (mp-12).to_bytes(2, 'little') in rows and effect_packet(rows, actor, 0)
            and any(p[0] == 0x99 and skill_alarm(p) == dict(caster_kind=3, target_kind=3, target_id=actor, raw_result=1, skill=1)
                    for p in rows), 'Actual MP/99/45 start missing')
    x.report['cast_receipt'] = deepcopy(op); x.save(); x.shot('self-effect-confirmed')
    # The deadline bounds waiting only. Only current-owner server45 can end the effect.
    s = x.wait(lambda s: s['epoch'] != entry or 1 in (s.get('world') or {}).get('skill_effects', {}).get('known_absent', []), timeout=20)
    x.snapshot('effect_ended', s); current(s, entry)
    require(effect_packet(packets(raw, offset, entry), actor, 1) and not s['world']['skill_effects']['effects'], 'Real45 end missing')
    assert_assets(reference, s, upgraded=True); x.report['server_effect_end_verified'] = True
    x.panel('bag'); p.locator('#bag-grid [data-slot="12"]').click()
    s = x.snapshot('before_use'); current(s, entry); assert_assets(reference, s, upgraded=True)
    mp = s['world']['player']['stats'][11]; used = mp < s['world']['player']['stats'][13]
    if used:
        offset = raw.stat().st_size
        x.click('#inventory-use-hp', '/api/inventory/use-stat', dict(epoch=entry, source_slot=12, expected=SOURCE), fresh=True)
        s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'inventory_operation', world=True))
        x.snapshot('use_result', s); current(s, entry)
        require(s['world']['inventory_operation']['status'] == 'confirmed', 'MP use unknown; stop')
        require(s['world']['player']['stats'][11] == 15 > mp, 'Actual positive MP increase missing')
        rows = packets(raw, offset, entry)
        require(b'\xbd\x03\x0b\x0f\x00' in rows and any(p[0] == 0x85 and inventory_delta(p) == (12, None) for p in rows), 'Actual source85 deletion/MP BD missing')
        x.report['use_receipt'] = deepcopy(s['world']['inventory_operation']); x.shot('positive-mp-confirmed')
    else:
        p.locator('#inventory-cancel').click()
        x.report['mp_use_skipped'] = 'MP naturally full before use; kept item, no recast or consume'
    x.report['positive_mp_increase'] = bool(used)
    s = x.snapshot('before_recovery'); current(s, entry); assert_assets(reference, s, upgraded=True, consumed=used)
    send_budget(counts, s, allocated=1, cast=1, used=int(used)); posted = len(x.report['requests'])
    x.write('/api/resync', dict(epoch=entry), lambda: p.evaluate('e => worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda s: complete(s) and s['epoch'] > entry, timeout=60)
    assert_assets(reference, s, upgraded=True, consumed=used); send_budget(counts, s, recovered=True)
    require(s['world']['player']['stats'][11] == 15 and not s['world']['skill_effects']['effects'], 'Recovered MP/effects differ')
    require(len(x.report['requests']) == posted+1, 'Recovery replayed browser requests')
    x.snapshot('recovered', s); x.shot('recovered-map-bag-skills')
    x.report.update(recovery_verified=True, protected_assets_verified=True)
    x.close(); require(not x.report['errors'], 'Browser/guard errors recorded')
    require(source_hashes(x.extra_sources) == x.source, 'Source changed')
    x.report.update(status='passed', source_hashes_stable=True); x.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args(); require(args.execute and args.output and args.gateway_pid and args.gateway_pid > 0, 'Explicit root-owned execution required')
    out = (ROOT / args.output).resolve(); require(out.is_relative_to(ROOT / 'var'), 'New var output required'); out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, gateway_pid_attested=args.gateway_pid,
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  historical_evidence_sha256=BASELINE_SHA, ended_offline=False,
                  capture_note='Non-authentication RX; 47/4A undefined row tails and 99 undefined final2 bytes redacted by gateway with metadata; no outgoing98 identity captured',
                  limits=['One skill1 level2 example only; no whole-family live claim', 'Completed-action recovery; no partial cut or SQL save',
                          'No rejection, effect replacement, Windows parity or other skill visuals claimed'])
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width':1440, 'height':1050}), out, report, extra_sources=EXTRA_SOURCES)
        try: run(x, raw)
        except Exception as e:
            report.update(status='failed', failure={'type':type(e).__name__, 'message':str(e)[:200] if type(e) is AssertionError else ''})
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try: x.close()
            except Exception as e: report['cleanup_error'] = type(e).__name__
            if raw.exists():
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out / 'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error','positive_mp_increase')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


# T841 is an explicit, separate scenario. The original T699 functions above
# remain unchanged so their historical proof and AST checks remain useful.
EXISTING_PROFILES = (
    dict(skill=3, level=5, target='self', mp_cost=50, effect=3, cooldown_ms=6000, duration_ms=5500),
    dict(skill=7, level=5, target='self', mp_cost=50, effect=5, cooldown_ms=7000, duration_ms=6500),
)
EXISTING_EXTRA = (__file__, 'tests/unit/test_self_effect_family_live_driver.py',
                  'docs/tasks/T840-skill-family-scope.md', 'docs/tasks/T841-self-effect-live.md',
                  'docs/evidence/t697-current-config-02.json', 'docs/evidence/t489-timed-profile-source.json')
EXISTING_POSTS = ('/api/login', '/api/characters/select', '/api/skill/self-effect',
                  '/api/skill/self-effect', '/api/resync', '/api/logout',
                  '/api/login', '/api/characters/select', '/api/logout')
# T489: six wall-clock pocket timers, three equipped online timers. Pocket
# type1 timers and all pet equipment durations remain exact in this flow.
EXISTING_TIMERS = {('pocket', item) for item in (940, 1411, 1412, 1050, 4225, 1051)} | {
    ('equipment', item) for item in (9315, 9001, 9485)}


def existing_http_budget(requests, *, final=False):
    paths = tuple(r['path'] for r in requests)
    require(paths == EXISTING_POSTS[:len(paths)] and len(paths) <= 9
            and (not final or len(paths) == 9), 'Unexpected HTTP order/count; exactly nine required')


def existing_ready(s):
    w = s.get('world') or {}
    return complete(s) and w.get('synthesis_techniques_complete') is True and all(
        p.get('stats_current') is True for p in w.get('pets', {}).values())


def existing_assets(reference, state, previous, *, casts=0, spent_since=0, elapsed=0, active=None):
    """Fresh assets, bounded timers, and explicit within/across-epoch vitals.

    Cross-epoch natural gains may disappear, but never below the initial
    non-consumed floor. Such differences are returned, never called saved.
    """
    require(existing_ready(state) and state['connected'], 'Full current owner/skills/pets/assets required')
    require(type(casts) is int and 0 <= casts <= 2 and type(spent_since) is int
            and 0 <= spent_since <= 1 and 0 <= elapsed <= 360, 'Invalid finite asset budget')
    w, before, prior = state['world'], reference['world'], previous['world']
    require(w['player']['name'] == 'arlen1707' and w['player']['type'] == 0
            and w['map'] == before['map'] == '113' and w['player']['cell'] == before['player']['cell'],
            'Owned character/map/position changed')
    require(len(w['skills']) == 18 and len({r['skill'] for r in w['skills']}) == 18
            and len(w['inventory']['pocket']) == 19 and len(w['inventory']['equipment']) == 11
            and len(w['pets']) == 8, 'Fresh full asset shape differs; stop for root review')
    for profile in EXISTING_PROFILES:
        require(profile in state.get('self_effect_capabilities', {}).get('profiles', [])
                and sum(r['skill'] == profile['skill'] and r['level'] == profile['level'] for r in w['skills']) == 1,
                'Fresh exact learned skill/profile missing')
    require(w['initial_sections']['0x44'] == before['initial_sections']['0x44']
            and w['synthesis_techniques'] == before['synthesis_techniques'], 'Full44/techniques changed')
    require(not w['pickup_pending'] and not w['combat']['target'] and state['pending'] is None,
            'Peaceful idle required')
    expected, actual = stable_assets(before), stable_assets(w)
    effects = w['skill_effects']; actor = w['player']['entity_id']
    allowed = [] if active is None else [dict(skill=active['skill'], effect=active['effect'])]
    require(effects['epoch'] == state['epoch'] and effects['kind'] == 3 and effects['entity'] == actor
            and effects['complete'] is True and effects['effects'] in ([], allowed)
            and w['player']['effects'] == [dict(kind=r['skill'], slot=r['effect']) for r in effects['effects']],
            'Unexpected/incomplete owner effects')
    expected['player'].pop('effects'); actual['player'].pop('effects')
    changes = dict(timers=[], vitals=[], crossed_epoch=state['epoch'] != previous['epoch'])
    for group, rows in actual['inventory'].items():
        require(rows.keys() == expected['inventory'][group].keys(), 'Inventory slots changed')
        for slot, row in rows.items():
            old = expected['inventory'][group][slot]; last = prior['inventory'][group][slot]
            a, b = old['duration'], row['duration']
            require(type(b) is int and 0 <= b <= last['duration'] <= a, 'Invalid/increased item duration')
            if b != a:
                require((group, old['item']) in EXISTING_TIMERS and 0 < b and a-b <= elapsed+5,
                        'Unknown/expired/excessive duration loss')
                changes['timers'].append(dict(domain=group, slot=slot, item=old['item'], before=a, after=b))
            row['duration'] = a
    for key, pet in w['pets'].items():
        require(pet['hp'] == pet['stats'][10] and pet['max_hp'] == pet['stats'][12], 'Incomplete pet vitals')
        if pet['storage'] != 0: continue
        for i in (10, 11):
            floor = before['pets'][key]['stats'][i] if changes['crossed_epoch'] else prior['pets'][key]['stats'][i]
            value = pet['stats'][i]
            require(type(value) is int and floor <= value <= pet['stats'][i+2], 'Pet vitals below protected floor/maximum')
            changes['vitals'].append(dict(actor=key, index=i, before=prior['pets'][key]['stats'][i], after=value))
            actual['pets'][key]['stats'][i] = expected['pets'][key]['stats'][i]
    mp = w['player']['stats'][11]
    floor = max(0, before['player']['stats'][11]-casts*50) if changes['crossed_epoch'] else max(
        0, prior['player']['stats'][11]-spent_since*50)
    require(type(mp) is int and floor <= mp <= w['player']['stats'][13]
            and w['player']['hp'] == w['player']['stats'][10] > 0, 'Owner MP/HP outside protected bounds')
    changes['vitals'].append(dict(actor='owner', index=11, before=prior['player']['stats'][11], after=mp))
    require(actual == expected, 'Non-target stable assets changed')
    motions = state['latest']; wanted = {0} | {p['slot']+1 for p in w['pets'].values() if p['storage'] == 0}
    initial_cells = {m['slot']: m['cell'] for m in reference['latest']}
    require(len(motions) == len(wanted) and {m['slot'] for m in motions} == wanted and all(
        m.get('position_valid') is True and not m.get('position_requires_resync')
        and m['cell'] == m['target'] == initial_cells.get(m['slot']) for m in motions), 'Party moved or is incomplete')
    return changes


def existing_effect(rows, actor, profile, action):
    return [p.hex() for p in rows if p and p[0] == 0x45 and
            (e := skill_effects(p))['kind'] == 3 and e['entity'] == actor and e['action'] == action
            and dict(skill=profile['skill'], effect=profile['effect']) in e['effects']]


def existing_proofs(rows, actor, profile, mp):
    """Every owner MP delta is retained; exactly one adjacent 50-MP BD fall."""
    last = mp; sequence = []; drops = []
    for p in rows:
        value = (int.from_bytes(p[3:5], 'little') if len(p) == 5 and p[:3] == b'\xbd\x03\x0b' else
                 int.from_bytes(p[24:26], 'little') if len(p) == 31 and p[:2] == b'\xbc\x03' else None)
        if value is None: continue
        sequence.append(dict(before=last, after=value, raw=p.hex()))
        if value < last:
            require(p[0] == 0xbd and last-value == profile['mp_cost'], 'Unexpected owner MP decline')
            drops.append(p.hex())
        last = value
    alarms = [p.hex() for p in rows if p and p[0] == 0x99 and skill_alarm(p) == dict(
        caster_kind=3, target_kind=3, target_id=actor, raw_result=1, skill=profile['skill'])]
    start = existing_effect(rows, actor, profile, 0)
    require(len(drops) == 1 and alarms and start, 'Actual adjacent ownerBD/99/45 start missing')
    return dict(owner_mp=sequence, consumed_bd=drops, success99=alarms, start45=start)


def existing_entry_proof(rows, state):
    entries = [map_entry(p, 0) for p in rows if p and p[0] == 0x66]
    require(len(entries) == 1 and entries[0]['player']['entity_id'] == state['world']['player']['entity_id']
            and entries[0]['player']['name'] == 'arlen1707' and entries[0]['map'] == state['world']['map']
            and entries[0]['player']['effects'] == [] and state['world']['skill_effects']['effects'] == [],
            'Fresh actual66 empty effects required')
    return dict(epoch=state['epoch'], effects=[], raw66=[p.hex() for p in rows if p and p[0] == 0x66])


def run_existing(x, raw):
    import time
    p = x.page; started = time.monotonic()
    p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.gameplay && window.selfEvasionUI')
    require(raw.exists(), 'Non-authentication packet capture required')
    offset = raw.stat().st_size
    x.select_owned_character(0, 'arlen1707')
    s = x.wait(existing_ready); x.snapshot('fresh_entry', s)
    reference = deepcopy(s); previous = deepcopy(s); counts = deepcopy(s['packet_counts'])
    entry, actor = s['epoch'], s['world']['player']['entity_id']; casts = 0
    existing_assets(reference, s, previous)
    require(s['world']['player']['stats'][11] >= 100, 'Fresh MP insufficient for finite two casts')
    send_budget({}, s, recovered=True)
    x.report['fresh66'] = existing_entry_proof(packets(raw, offset, entry), s)
    x.report.update(asset_observations=[], casts=[], cancel_zero_POST=[], cross_epoch_vitals=[])

    def check(s, *, spent_since=0, active=None, recovered=False):
        nonlocal previous
        require(not x.report['errors'], 'Browser/guard errors; stop')
        current(s, entry); existing_http_budget(x.report['requests'])
        changes = existing_assets(reference, s, previous, casts=casts, spent_since=spent_since,
                                  elapsed=time.monotonic()-started, active=active)
        send_budget(counts, s, cast=casts, recovered=recovered)
        if changes['crossed_epoch']: x.report['cross_epoch_vitals'].append(changes)
        x.report['asset_observations'].append(changes); previous = deepcopy(s)
        return s

    p.wait_for_function('() => worldPreview.live.ready && selfEvasionUI.bound()')
    x.panel('skills')
    for profile in EXISTING_PROFILES:
        key = str(profile['skill']) + ':5'
        # Previous iteration requires real45 end AND independent cooldown pacing.
        p.locator('#self-evasion-choice').select_option(key)
        p.wait_for_function('() => selfEvasionUI.gate() === "" && !selfEvasionUI.busy', timeout=20000)
        check(x.state()); before = len(x.report['requests'])
        p.locator('#self-evasion-select').click(); x.shot('skill-' + key.replace(':', '-') + '-preview')
        p.locator('#self-evasion-cancel').click()
        require(len(x.report['requests']) == before, 'Preview/cancel sent POST')
        check(x.state()); x.report['cancel_zero_POST'].append(profile['skill'])
        p.locator('#self-evasion-select').click()
        s = x.snapshot('before_cast_' + str(profile['skill'])); check(s)
        mp = s['world']['player']['stats'][11]
        require(mp >= 50 and p.evaluate('selfEvasionUI.preview?.mp') == mp, 'Current MP/preview differs; no resend')
        offset = raw.stat().st_size
        x.click('#self-evasion-cast', '/api/skill/self-effect', dict(epoch=entry,
                expected=dict(skill=profile['skill'], level=5, mp=mp)), fresh=True)
        casts += 1; request_id = x.report['requests'][-1]['body']['request_id']
        # Receipt predicate must match THIS cast, not the previous terminal.
        s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'skill_operation', world=True)
                   and (s['world']['skill_operation'] or {}).get('request_id') == request_id)
        x.snapshot('cast_' + str(profile['skill']), s); check(s, spent_since=1, active=profile)
        op = s['world']['skill_operation']
        require(op['status'] == 'confirmed' and op['epoch'] == entry and op['request_id'] == request_id
                and op['kind'] == 'self_effect' and op['skill'] == profile['skill'] and op['level'] == 5
                and op['expected'] == dict(mp=mp, cost=50, effect=profile['effect']) and op.get('raw_result') == 1
                and all(op[k] is True for k in ('mp_observed', 'success_observed', 'effect_observed')),
                'Matching current three-proof receipt missing')
        proof = existing_proofs(packets(raw, offset, entry), actor, profile, mp)
        cast_record = dict(profile=profile, receipt=deepcopy(op), raw_proofs=proof)
        x.report['casts'].append(cast_record); x.save()
        p.wait_for_function('id => selfEvasionUI.operation?.request_id === id && selfEvasionUI.operation.status === "confirmed" && !selfEvasionUI.busy', arg=request_id)
        x.shot('skill-' + str(profile['skill']) + '-confirmed')
        s = x.wait(lambda s: s['epoch'] != entry or profile['effect'] in
                   (check(s, active=profile)['world']['skill_effects']['known_absent']), timeout=20)
        x.snapshot('effect_ended_' + str(profile['skill']), s); check(s)
        rows = packets(raw, offset, entry)
        proof = existing_proofs(rows, actor, profile, mp)
        proof['end45'] = existing_effect(rows, actor, profile, 1)
        require(proof['end45'], 'Actual owner45 end missing; no next cast')
        cast_record['raw_proofs'] = proof; x.save()
        require(type(op.get('started_ms')) in (int, float), 'Current receipt clock missing')
        s = x.wait(lambda s: s['epoch'] != entry or check(s)['bridge_ms'] >=
                   op['started_ms'] + profile['cooldown_ms'] + 250, timeout=20)
        check(s)

    x.snapshot('before_recovery', check(x.state())); offset = raw.stat().st_size; old_entry = entry
    x.write('/api/resync', dict(epoch=entry), lambda: p.evaluate('e => worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda s: existing_ready(s) and s['epoch'] > old_entry, timeout=60); entry = s['epoch']
    x.snapshot('recovered', s); check(s, recovered=True)
    x.report['recovery66'] = existing_entry_proof(packets(raw, offset, entry), s); x.shot('recovered-skills')
    x.close(); existing_http_budget(x.report['requests']); x.report['first_normal_close'] = deepcopy(x.report['terminal_state'])
    offset = raw.stat().st_size; old_entry = entry
    x.select_owned_character(0, 'arlen1707', label='relogin')
    s = x.wait(existing_ready); require(s['epoch'] > old_entry, 'Relogin must have a new epoch'); entry = s['epoch']
    x.snapshot('relogged', s); check(s, recovered=True)
    x.report['relogin66'] = existing_entry_proof(packets(raw, offset, entry), s)
    x.panel('skills'); x.shot('relogged-skills'); x.close()
    existing_http_budget(x.report['requests'], final=True)
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser errors/source drift')
    x.report.update(status='passed', source_hashes_stable=True, protected_assets_verified=True,
                    recovery_verified=True, relogin_verified=True, natural_gains_persistence_claimed=False)
    x.save()


def existing_arguments(argv):
    parser = argparse.ArgumentParser(description='T841: two existing slot0 self casts; offline self-check or explicit root execution')
    parser.add_argument('--existing-self-family', action='store_true'); parser.add_argument('--self-check', action='store_true')
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args(argv)
    if args.self_check:
        require(not args.execute and not args.output and args.gateway_pid is None, 'Self-check is offline only')
    else:
        require(args.existing_self_family and args.execute and args.output and args.gateway_pid and args.gateway_pid > 0,
                'Explicit existing-family root execution required')
        out = (ROOT / args.output).resolve()
        require(out.parent == ROOT / 'var' and out.name.startswith('t841-self-effect-actual'), 'Dedicated fresh T841 var output required')
    return args


def existing_main():
    args = existing_arguments(sys.argv[1:])
    if args.self_check:
        import unittest
        suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests/unit'), pattern='test_self_effect_family_live_driver.py')
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    out = (ROOT / args.output).resolve(); out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, ended_offline=False,
                  mode='existing-self-family', gateway_pid_attested=args.gateway_pid,
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  limits=['Only existing 3lv5/7lv5 self activation/end; no combat benefit or original visuals',
                          'Completed recovery/relogin only; no SQL save, rejection or unresolved cut',
                          'Cross-epoch HP/MP differences recorded; natural gains persistence not claimed'])
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width':1440, 'height':1050}), out, report, extra_sources=EXISTING_EXTRA)
        try: run_existing(x, raw)
        except Exception as e:
            report.update(status='failed', failure={'type':type(e).__name__, 'message':str(e)[:200] if type(e) is AssertionError else ''})
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                # A sent but unverified logout is not sent a second time.
                if x.owned and report['requests'] and report['requests'][-1]['path'] == '/api/logout':
                    report['cleanup_error'] = 'SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as e: report['cleanup_error'] = type(e).__name__
            if raw.exists():
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out / 'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


# T964 is a separate, root-only prepared scenario; earlier modes stay intact.
SPEED_PROFILE = dict(skill=28, level=3, target='self', mp_cost=70, effect=13,
                     cooldown_ms=25000, duration_ms=480000)
HASTE_PROFILE = dict(skill=29, level=2, target='self', mp_cost=70, effect=14,
                     cooldown_ms=25000, duration_ms=480000)
HASTE_EVIDENCE = (
    ('docs/evidence/t976-owner-haste-contract/source.json', '15149bca7bedf749a1ee11ed6be20d6c543bc94fc6aac7d886d77913374ab4bc'),
    ('docs/evidence/t978-haste-configuration/profiles.json', '293757b68377410597a20c1404a91efa74fec09942cf2e3ca30e9008256f27d1'))
SPEED_POSTS = ('/api/login', '/api/characters/select', '/api/skill/self-effect', '/api/logout')
SPEED_EXTRA = (__file__, 'tests/unit/test_owner_speed_live_driver.py',
    'tests/browser/owner_weaken_assets.py', 'tests/browser/test_pet_target_live.py',
    'tests/browser/test_fireball_live.py', 'tests/browser/test_pet_heal_live.py',
    'docs/tasks/T964-owner-speed-live.md', 'docs/evidence/t959-owner-speed-contract/source.json',
    'docs/evidence/t961-speed-configuration/profiles.json')

HASTE_EXTRA = SPEED_EXTRA + ('tests/unit/test_owner_haste_live_driver.py',
    'docs/tasks/T981-owner-haste-live.md',) + tuple(path for path, _ in HASTE_EVIDENCE)


def prepared_profile(haste):
    require(type(haste) is bool, 'Explicit fixed prepared scenario required')
    return HASTE_PROFILE if haste else SPEED_PROFILE


def speed_http_budget(requests, *, final=False):
    paths = tuple(r['path'] for r in requests)
    require(paths == SPEED_POSTS[:len(paths)] and len(paths) <= 4
            and (not final or len(paths) == 4), 'Unexpected prepared HTTP order/count')


def speed_scope(s, *, vacant=False, haste=False):
    profile = prepared_profile(haste); skill, level, effect = (profile[k] for k in ('skill', 'level', 'effect'))
    # Reuse the full prepared-party structural checks, NOT the 9/10 economic flow.
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from owner_weaken_assets import _scope
        if haste:
            from owner_haste_profiles import original_profile, effect_slot_available
        else:
            from owner_speed_profiles import original_profile, effect_slot_available
        from test_pet_target_live import stationary
        _scope(s)
    finally: sys.path.pop(0)
    w = s['world']; p = w['player']; effects = w['skill_effects']
    require(w['map'] == '003' and len(w['skills']) == 20
            and [r for r in w['skills'] if r['skill'] == skill] == [dict(skill=skill, level=level, allocated_sp=65 if haste else 63)]
            and profile in s.get('self_effect_capabilities', {}).get('profiles', []),
            'Fresh exact prepared map003/20skills/level/allocation/profile required')
    require(type(p['entity_id']) is int and 0 <= p['entity_id'] <= 1023
            and effects['epoch'] == s['epoch'] and effects['kind'] == 3
            and effects['entity'] == p['entity_id'] and effects['complete'] is True,
            'Complete current owner66 effects required')
    require(type(effects['effects']) is list and all(type(r) is dict and set(r) == {'skill','effect'}
            and all(type(r[k]) is int and 0 <= r[k] <= 255 for k in ('skill','effect'))
            for r in effects['effects']), 'Invalid complete owner effect rows')
    stripped = deepcopy(effects)
    if not vacant:
        stripped['effects'] = [r for r in effects['effects'] if r != dict(skill=skill, effect=effect)]
    require(effect_slot_available(original_profile(skill, level), stripped)
            and len({r['effect'] for r in effects['effects']}) == len(effects['effects'])
            and not set(effects['known_absent']) & {r['effect'] for r in effects['effects']}
            and p['effects'] == [dict(kind=r['skill'], slot=r['effect']) for r in effects['effects']],
            'Invalid/occupied prepared owner effect slots')
    require(s['pending'] is None and not w['pickup_pending'] and not w['combat']['target'], 'Peaceful idle required')
    for slot in (0, 1, 2, 3): stationary(s, slot)
    if vacant: require(p['stats'][11] >= 70, 'Fresh MP insufficient; zero cast')


def speed_assets(initial, previous, state, *, proof=None, spent=False, rows=(), haste=False):
    profile = prepared_profile(haste); skill, effect = profile['skill'], profile['effect']
    from math import isfinite
    sys.path.insert(0, str(ROOT / 'gateway'))
    try:
        from owner_weaken_assets import _assets
        from test_fireball_live import differences
    finally: sys.path.pop(0)
    for s in (initial, previous, state): speed_scope(s, haste=haste)
    require(all(type(s['epoch']) is int and s['epoch'] == initial['epoch']
                and type(s['bridge_ms']) in (int, float) and isfinite(s['bridge_ms'])
                for s in (initial, previous, state))
            and initial['bridge_ms'] <= previous['bridge_ms'] <= state['bridge_ms'],
            'Same-entry ordered observations required; no recovery normalization')
    elapsed = (state['bridge_ms'] - initial['bridge_ms']) / 1000
    require(0 <= elapsed <= 360 and type(spent) is bool and (not spent or proof), 'Finite fresh asset/proof budget required')
    w = state['world']; before = initial['world']; prior = previous['world']
    require(w['player']['entity_id'] == before['player']['entity_id'] == prior['player']['entity_id']
            and w['player']['cell'] == before['player']['cell'] == prior['player']['cell'], 'Owner moved/rebound')
    for s in (previous, state):
        require({m['slot']: (m['cell'], m.get('generation')) for m in s['latest']}
                == {m['slot']: (m['cell'], m.get('generation')) for m in initial['latest']}
                and {k: p['generation'] for k, p in s['world']['pets'].items()}
                == {k: p['generation'] for k, p in before['pets'].items()}, 'Party moved/rebound')
    a, last, b = (_assets(s['world']) for s in (initial, previous, state))
    # stable_assets historically omits budgets; explicitly protect them here.
    for snapshot in (previous, state):
        require({k: pet['budget'] for k, pet in snapshot['world']['pets'].items()}
                == {k: pet['budget'] for k, pet in before['pets'].items()}
                and {m['slot']: m['budget'] for m in snapshot['latest'] if m['slot'] != 0}
                == {m['slot']: m['budget'] for m in initial['latest'] if m['slot'] != 0},
                'Pet budget changed')
    budget_proof = None
    if haste:
        budget_proof = haste_authority(initial, state, rows if proof else ())
    else:
        require(all(s['world']['player']['budget'] == before['player']['budget']
                    and next(m['budget'] for m in s['latest'] if m['slot'] == 0) == before['player']['budget']
                    for s in (initial, previous, state)), 'Skill28 cannot change owner budget')
    record = dict(elapsed_seconds=elapsed, differences=differences(a, b), timers=[], vitals=[],
                  owner_budget=budget_proof)
    # Only matching current-owner45 may change the new slot; preserve every other slot.
    expected_effects = deepcopy(before['skill_effects']['effects'])
    if proof:
        actor = w['player']['entity_id']
        for packet in rows:
            if not packet or packet[0] != 0x45: continue
            event = skill_effects(packet)
            if event['kind'] != 3 or event['entity'] != actor: continue
            require(event['action'] in (0, 1) and event['effects'] == [dict(skill=skill, effect=effect)],
                    'Unreviewed current-owner effect delta')
            expected_effects = [r for r in expected_effects if r['effect'] != effect]
            if event['action'] == 0: expected_effects.append(dict(skill=skill, effect=effect))
    require(sorted(w['skill_effects']['effects'], key=lambda r:r['effect'])
            == sorted(expected_effects, key=lambda r:r['effect']), 'Owner effects lack matching current45')
    a['player'].pop('effects'); b['player'].pop('effects')
    for group, items in b['inventory'].items():
        for slot, item in items.items():
            old = a['inventory'].get(group, {}).get(slot); prev = last['inventory'].get(group, {}).get(slot)
            if old is None or prev is None: continue  # retained in full protected differences
            start, recent, value = old['duration'], prev['duration'], item['duration']
            if value == recent == start: continue
            require((group, old['item']) in EXISTING_TIMERS and all(type(v) is int for v in (start,recent,value))
                    and 0 < value <= recent <= start and start-value <= elapsed+5, 'Unreviewed item timer')
            record['timers'].append(dict(group=group, slot=slot, before=start, previous=recent, after=value))
            item['duration'] = start
    actors = [('owner', a['player'], last['player'], b['player'])] + [
        (key, a['pets'][key], last['pets'][key], b['pets'][key]) for key in a['pets']
        if key.startswith('0:') and key in b['pets'] and key in last['pets']]
    for key, old, prev, now in actors:
        for index in (10, 11):
            value, recent = now['stats'][index], prev['stats'][index]
            floor = recent
            if spent and key == 'owner' and index == 11:
                require(proof['owner_mp'] and proof['owner_mp'][0]['before'] == recent,
                        'MP raw preimage differs from last protected state')
                floor = proof['owner_mp'][-1]['after']
            require(type(value) is int and floor <= value <= now['stats'][index+2],
                    'Unproved vital decrease/out-of-bounds increase')
            record['vitals'].append(dict(actor=key,index=index,before=recent,after=value))
            now['stats'][index] = old['stats'][index]
        if key == 'owner': now['hp'] = old['hp']
    record['protected_differences'] = differences(a, b)
    record['safe'] = not record['protected_differences']
    return record


def haste_bc(packet):
    """Decode only the original complete owner BC03, including its budget tail."""
    if packet[:2] != b'\xbc\x03': return None
    require(len(packet) == 33, 'Owner BC03 must be exactly33 bytes')
    stats = [int.from_bytes(packet[i:i+2], 'little') for i in range(2, 30, 2)]
    require(1 <= packet[32] <= 31 and stats[10] <= stats[12] and stats[11] <= stats[13],
            'Invalid authoritative BC03 budget/vitals')
    return dict(stats=stats, free_points=int.from_bytes(packet[30:32], 'little'),
                budget=packet[32], raw=packet.hex())


def haste_proofs(rows, actor, mp):
    """29 uses adjacent original BD or complete33B BC MP, never a predicted cost."""
    last = mp; sequence = []; drops = []
    for packet in rows:
        bc = haste_bc(packet)
        value = bc['stats'][11] if bc else (int.from_bytes(packet[3:5], 'little')
            if len(packet) == 5 and packet[:3] == b'\xbd\x03\x0b' else None)
        if value is None: continue
        sequence.append(dict(before=last, after=value, raw=packet.hex()))
        if value < last:
            require(last-value == HASTE_PROFILE['mp_cost'], 'Unexpected owner MP decline')
            drops.append(packet.hex())
        last = value
    alarms = [p.hex() for p in rows if p and p[0] == 0x99 and skill_alarm(p) == dict(
        caster_kind=3, target_kind=3, target_id=actor, raw_result=1, skill=29)]
    start = existing_effect(rows, actor, HASTE_PROFILE, 0)
    require(len(drops) == 1 and len(alarms) == 1 and len(start) == 1,
            'Exactly one adjacent ownerMP/99/45 start required')
    return dict(owner_mp=sequence, consumed_stats=drops, success99=alarms, start45=start)


def haste_authority(initial, state, rows):
    """Replay current-capture BC/BD;45 has no authority over movement budget.

    Caller supplies only post-write rows filtered to the protected current epoch.
    Full stats/free points remain protected, including an intermediate drift that
    a later packet reverses. No fixed speed, ratio, expiry or local restoration.
    """
    require(state['epoch'] == initial['epoch'], 'Current BC epoch required')
    before = initial['world']['player']; now = state['world']['player']
    stats = deepcopy(before['stats']); budget = before['budget']; observed = []
    require(type(budget) is int and 1 <= budget <= 31, 'Valid initial owner budget required')
    for packet in rows:
        bc = haste_bc(packet)
        if bc:
            require(bc['free_points'] == before['free_points']
                    and all(bc['stats'][i] == before['stats'][i] for i in range(14) if i not in (10, 11))
                    and bc['stats'][10] >= stats[10], 'Unreviewed BC03 stats/free points')
            stats = deepcopy(bc['stats']); budget = bc['budget']; observed.append(bc)
        elif packet[:2] == b'\xbd\x03':
            require(len(packet) == 5 and packet[2] < 14, 'Malformed owner BD')
            index = packet[2]; value = int.from_bytes(packet[3:5], 'little')
            require(index in (10, 11) or value == before['stats'][index], 'Unreviewed owner BD stat')
            require(index != 10 or value >= stats[10], 'Unproved owner HP decrease')
            stats[index] = value
    owner_motion = [m for m in state['latest'] if m['slot'] == 0]
    require(type(now['budget']) is int and now['budget'] == budget
            and len(owner_motion) == 1 and type(owner_motion[0]['budget']) is int
            and owner_motion[0]['budget'] == budget, 'Owner budget lacks matching current BC03')
    if rows:
        require(now['stats'] == stats and now['free_points'] == before['free_points'],
                'Latest owner stats/free points differ from original BC/BD sequence')
    return dict(before=before['budget'], after=budget, bc03=observed)


def speed_receipt(state, request_id, mp, rows, epoch, *, haste=False):
    profile = prepared_profile(haste)
    current(state, epoch); actor = state['world']['player']['entity_id']
    op = state['world'].get('skill_operation') or {}
    require(op.get('status') == 'confirmed' and op.get('epoch') == epoch and op.get('request_id') == request_id
            and op.get('kind') == 'self_effect' and op.get('target') == 'self'
            and op.get('skill') == profile['skill'] and op.get('level') == profile['level']
            and op.get('expected') == dict(mp=mp, cost=profile['mp_cost'], effect=profile['effect']) and op.get('raw_result') == 1
            and all(op.get(k) is True for k in ('mp_observed','success_observed','effect_observed')),
            'Matching current prepared MP/99/45 receipt missing')
    proof = haste_proofs(rows, actor, mp) if haste else existing_proofs(rows, actor, profile, mp)
    require(len(proof['success99']) == 1 and len(proof['start45']) == 1,
            'Exactly one matching99 and owner45 start required')
    return proof


def run_speed(x, raw, *, haste=False):
    profile = prepared_profile(haste); skill, level = profile['skill'], profile['level']
    label = 'owner-haste' if haste else 'owner-speed'
    for path, digest in (HASTE_EVIDENCE if haste else (
        ('docs/evidence/t959-owner-speed-contract/source.json', '3e4d947069ea9e366dd2a56ed72ff457a5497c5f733b09e0069c33371fcc3ac0'),
        ('docs/evidence/t961-speed-configuration/profiles.json', '5e69c34a2573b74f4d7895e7950dc46946e3bba7dd458540b004e4721dcb2083'))):
        require(hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == digest, 'Reviewed speed evidence changed')
    p = x.page
    p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.gameplay && window.selfEvasionUI && window.quickbarIntegration')
    require(raw.exists(), 'Non-authentication packet capture required')
    entry_offset = raw.stat().st_size
    x.select_owned_character(0, 'arlen1707')
    s = x.wait(existing_ready); x.snapshot('fresh_entry', s); speed_scope(s, vacant=True, haste=haste)
    initial = deepcopy(s); previous = deepcopy(s); entry = s['epoch']; counts = deepcopy(s['packet_counts'])
    send_budget({}, s, recovered=True)
    # Full66 proof is deliberately stricter than merely seeing a public empty slot.
    x.report['fresh66'] = existing_entry_proof(packets(raw, entry_offset, entry), s)
    cast_rows = []; proof = None; casts = 0

    def check(s, label, *, spent=False):
        nonlocal previous
        current(s, entry); speed_http_budget(x.report['requests'])
        require(not x.report['errors'], 'Browser/guard errors; stop')
        record = speed_assets(initial, previous, s, proof=proof, spent=spent, rows=cast_rows, haste=haste)
        x.report.setdefault('asset_checks', []).append(dict(step=label, report=record)); x.save()
        require(record['safe'], 'Protected asset difference; preserve report and stop without retry')
        if haste:
            require(p.evaluate('budget => worldPreview.sim.player.budget === budget && worldPreview.sim.player.storedBudget === budget',
                               s['world']['player']['budget']), 'Visible simulation lacks current authoritative budget')
        send_budget(counts, s, cast=casts); previous = deepcopy(s)
        return s

    check(s, 'fresh_assets')
    p.wait_for_function('() => worldPreview.live.ready && selfEvasionUI.bound()')
    require(p.locator('#skills-panel').is_hidden(), 'Fresh skills panel must be closed')
    p.locator('#skills-toggle').focus(); p.keyboard.press('i')
    require(p.locator('#skills-panel').is_visible(), 'Normal I skills panel did not open')
    before = len(x.report['requests'])
    p.locator('#quickbar-source').select_option(f'skill:{skill}:0')
    p.locator('#quickbar-target').select_option('0'); p.locator('#quickbar-bind').click()
    p.locator('#quickbar-bind').blur(); p.keyboard.press('F1')
    require(p.evaluate('p => selfEvasionUI.preview?.profile.skill === p.skill && selfEvasionUI.preview?.profile.level === p.level', profile), 'Normal F1 prepared self preview missing')
    x.shot(label + '-preview'); p.locator('#self-evasion-cancel').click()
    require(len(x.report['requests']) == before, 'Preview/cancel sent POST')
    check(x.snapshot('cancelled'), 'cancelled'); speed_scope(previous, vacant=True, haste=haste)
    x.report['cancel_zero_POST'] = True; x.save()
    p.locator('#self-evasion-cancel').blur(); p.keyboard.press('F1')
    s = check(x.snapshot('before_cast'), 'before_cast'); speed_scope(s, vacant=True, haste=haste)
    mp = s['world']['player']['stats'][11]
    require(p.evaluate('selfEvasionUI.preview?.mp') == mp, 'Fresh preview MP changed; no retry')
    cast_offset = raw.stat().st_size
    x.click('#self-evasion-cast', '/api/skill/self-effect', dict(epoch=entry,
        expected=dict(skill=skill,level=level,mp=mp)), fresh=True)
    casts = 1; request_id = x.report['requests'][-1]['body']['request_id']
    s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'skill_operation', world=True)
        and s['world']['skill_operation'].get('request_id') == request_id)
    x.snapshot('cast_result', s)
    cast_rows = packets(raw, cast_offset, entry)
    # Preserve the original receipt/raw evidence BEFORE any post-ACK asset failure.
    x.report['cast_receipt'] = deepcopy((s.get('world') or {}).get('skill_operation')); x.save()
    proof = speed_receipt(s, request_id, mp, cast_rows, entry, haste=haste)
    x.report['raw_proofs'] = proof; x.save(); check(s, 'after_cast', spent=True)
    p.wait_for_function('id => selfEvasionUI.operation?.request_id === id && selfEvasionUI.operation.status === "confirmed" && !selfEvasionUI.busy', arg=request_id)
    x.shot(label + '-confirmed')
    posted = len(x.report['requests'])
    p.reload(wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live?.ready && window.selfEvasionUI?.bound()')
    s = x.snapshot('hard_refreshed'); cast_rows = packets(raw, cast_offset, entry)
    require(len(x.report['requests']) == posted, 'Hard refresh replayed POST')
    speed_receipt(s, request_id, mp, cast_rows, entry, haste=haste); check(s, 'hard_refreshed')
    require(p.evaluate('id => !selfEvasionUI.preview && !selfEvasionUI.flight && !selfEvasionUI.busy && (selfEvasionUI.operation?.request_id === id || selfEvasionUI.previousOperation?.request_id === id)', request_id),
            'Refresh must display receipt only, without a pending or new intent')
    x.shot(label + '-hard-refreshed')
    s = x.snapshot('before_close'); cast_rows = packets(raw, cast_offset, entry); check(s, 'before_close')
    x.close(); speed_http_budget(x.report['requests'], final=True)
    require(not x.report['errors'] and source_hashes(x.extra_sources) == x.source, 'Browser errors/source drift')
    x.report.update(status='passed', source_hashes_stable=True, protected_assets_verified=True,
                    hard_refresh_zero_POST=True, recovery_verified=False, persistence_verified=False)
    x.save()


def speed_arguments(argv):
    parser = argparse.ArgumentParser(description='T964/T981: explicit prepared28lv3 or29lv2 single self cast; root execution only')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--owner-speed-prepared', action='store_true')
    modes.add_argument('--prepared-haste', action='store_true')
    parser.add_argument('--self-check', action='store_true'); parser.add_argument('--execute', action='store_true')
    parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    args = parser.parse_args(argv)
    require(args.owner_speed_prepared or args.prepared_haste, 'Explicit prepared mode required')
    if args.self_check:
        require(not args.execute and args.output is None and args.gateway_pid is None, 'Self-check is offline only')
    else:
        require(args.execute and args.output and args.gateway_pid and args.gateway_pid > 0, 'Explicit root-owned execution and PID required')
        out = (ROOT / args.output).resolve()
        require(out.parent == ROOT / ('var/t981' if args.prepared_haste else 'var/t964') and out.name.startswith('actual'),
                'Fresh dedicated prepared actual output required')
    return args


def speed_main():
    args = speed_arguments(sys.argv[1:])
    if args.self_check:
        import unittest
        suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests/unit'), pattern='test_owner_haste_live_driver.py' if args.prepared_haste else 'test_owner_speed_live_driver.py')
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    out = (ROOT / args.output).resolve(); out.parent.mkdir(exist_ok=True); out.mkdir(exist_ok=False)
    report = dict(status='running', mode='prepared-haste' if args.prepared_haste else 'owner-speed-prepared', actual_game_server=True, synthetic_events=False,
        gateway_pid_attested=args.gateway_pid, ended_offline=False,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        capture_note='Non-authentication RX only; no private outgoing98 identity captured',
        limits=[('One prepared29lv2/70MP' if args.prepared_haste else 'One prepared28lv3/70MP') + ' self cast only; no learning/allocation/item/move/attack/retry',
                'No recovery/save, natural eight-minute end, attack benefit, original audiovisual or Windows claim'])
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,report,extra_sources=HASTE_EXTRA if args.prepared_haste else SPEED_EXTRA)
        try: run_speed(x, raw, haste=args.prepared_haste)
        except Exception as e:
            report.update(status='failed', failure={'type':type(e).__name__,'message':str(e)[:200] if type(e) is AssertionError else ''})
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path'] == '/api/logout':
                    report['cleanup_error'] = 'SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as e: report['cleanup_error'] = type(e).__name__
            if raw.exists():
                with raw.open('rb') as f: f.seek(offset); data = f.read()
                (out/'packets.ndjson').write_bytes(data); report['raw_sha256'] = hashlib.sha256(data).hexdigest()
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


# T1010: separate opt-in mode; prior functions remain unchanged.
CLEANSE_PROFILE = dict(skill=25, level=3, target='self_or_owned_pet', mp_cost=60,
                       max_distance=8, duration_ms=0, cooldown_ms=5000)
CLEANSE_POSTS = ('/api/login', '/api/characters/select', '/api/skill/owner-cleanse', '/api/logout')
CLEANSE_EXTRA = (__file__, 'tests/unit/test_owner_cleanse_live_driver.py',
    'tests/browser/owner_weaken_assets.py', 'tests/browser/test_pet_target_live.py',
    'tests/browser/test_fireball_live.py', 'tests/browser/test_pet_heal_live.py',
    'docs/tasks/T1010-owner-cleanse-live-mode.md',
    'docs/evidence/t999-owner-cleanse-contract/source.json',
    'docs/evidence/t1001-cleanse-configuration/profiles.json')


def cleanse_scope(s, choice, *, castable=False):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from owner_weaken_assets import _scope
        from test_pet_target_live import stationary
    finally: sys.path.pop(0)
    require(choice in ('self', 'pet0', 'pet1', 'pet2'), 'Explicit owned cleanse target required')
    _scope(s)
    w = s['world']; p = w['player']; e = w['skill_effects']
    require(s.get('owner_cleanse_capability') == CLEANSE_PROFILE and all(
        type(s['owner_cleanse_capability'][k]) is type(v) for k, v in CLEANSE_PROFILE.items()),
        'Fresh exact verified25lv3 capability required')
    require([r for r in w['skills'] if r['skill'] == 25] == [dict(skill=25,level=3,allocated_sp=63)],
            'Fresh unique25lv3 allocated63 required')
    require(type(p['entity_id']) is int and 0 <= p['entity_id'] <= 1023
            and e['epoch'] == s['epoch'] and e['kind'] == 3 and e['entity'] == p['entity_id']
            and e['complete'] is True, 'Complete current owner66 effects required')
    require(type(e['effects']) is list and all(type(r) is dict and set(r) == {'skill','effect'}
            and all(type(r[k]) is int and 0 <= r[k] <= 255 for k in r) for r in e['effects'])
            and len({r['effect'] for r in e['effects']}) == len(e['effects'])
            and not set(e['known_absent']) & {r['effect'] for r in e['effects']}
            and p['effects'] == [dict(kind=r['skill'],slot=r['effect']) for r in e['effects']],
            'Invalid current owner effect projection')
    require(s['pending'] is None and not w['combat']['target'] and not w['pickup_pending'],
            'Peaceful idle context required')
    owner = stationary(s, 0)
    for m in (owner,) if choice == 'self' else (owner,stationary(s,int(choice[-1])+1)):
        require(type(m['cell']) is list and len(m['cell'])==2 and all(type(v) is int and 0<=v<=255 for v in m['cell'])
                and ('motion_revision' not in m or type(m['motion_revision']) is int and 0<=m['motion_revision']<=2**53-1),
                'Exact current stationary coordinates/revision required')
    require(type(owner.get('generation',0)) is int and owner.get('generation', 0) == 0, 'Owner generation differs')
    target = dict(kind=3,id=p['entity_id'],generation=0,resource=0)
    if choice != 'self':
        slot = int(choice[-1]); pet = w['pets']['0:'+str(slot)]; motion = stationary(s, slot+1)
        require(pet['storage'] == 0 and pet['slot'] == slot and pet['variant'] == 0
                and pet['stats_current'] is True and pet['hp'] > 0
                and type(pet['generation']) is int and pet['generation'] > 0
                and type(pet['resource']) is int and 0 < pet['resource'] <= 65535
                and motion['generation'] == pet['generation']
                and type(motion.get('motion_revision')) is int and motion['motion_revision'] >= 0
                and max(abs(a-b) for a,b in zip(owner['cell'],motion['cell'])) <= 8,
                'Current living stationary in-range owned pet required')
        target.update(kind=slot,generation=pet['generation'],resource=pet['resource'])
    if castable:
        require(p['stats'][11] >= 60, 'Fresh60MP required; no replenishment')
        require(choice != 'self' or not any(r['effect'] == 10 for r in e['effects']),
                'Known owner effect10 blocks self only')
        require((w.get('skill_operation') or {}).get('status') not in ('pending','unconfirmed','conflict'),
                'Unresolved skill operation; stop')
    return target


def cleanse_preimage(s, target):
    return dict(complete=target['kind'] == 3, effects=sorted(
        (deepcopy(r) for r in s['world']['skill_effects']['effects'] if r['effect'] in (8,15)),
        key=lambda r:(r['effect'],r['skill'])) if target['kind'] == 3 else [])


def cleanse_rows(raw, offset):
    # Preserve existing full sanitized RX, including fresh66/67. Validate99
    # before safe_rows, which otherwise silently drops malformed99.
    from test_pet_target_live import read_rows
    require(raw.exists() and raw.stat().st_size >= offset, 'Capture missing/truncated')
    with raw.open('rb') as f:
        f.seek(offset)
        for line in f:
            if not line.strip(): continue
            r = json.loads(line)
            if r.get('direction','receive') != 'receive' or r.get('role','zone') != 'zone': continue
            b = bytes.fromhex(r['data'])
            if b and b[0] == 0x99: skill_alarm(b)  # exact8B, tail opaque
    return read_rows(raw, offset)


def cleanse_proofs(rows, epoch, target, mp):
    alarms = []; updates = []; debits = []; effects = []; last = mp
    for r in rows:
        if r['epoch'] != epoch or r.get('direction','receive') != 'receive' or r.get('role','zone') != 'zone': continue
        b = bytes.fromhex(r['data'])
        if not b: continue
        if b[0] == 0x99:
            a = skill_alarm(b)
            require((a['caster_kind'],a['target_kind'],a['target_id'],a['skill']) ==
                    (3,target['kind'],target['id'],25), 'Unrelated99 contaminates unique cast')
            alarms.append(a)
        if b[0] == 0x45:
            e = skill_effects(b)
            if (e['kind'],e['entity']) == (target['kind'],target['id']): effects.append(e)
        value = None
        if b[:3] == b'\xbd\x03\x0b':
            require(len(b) == 5, 'Malformed ownerMP BD'); value = int.from_bytes(b[3:5],'little')
        elif b[:2] == b'\xbc\x03':
            require(len(b) in (31,33), 'Malformed ownerBC'); value = int.from_bytes(b[24:26],'little')
        if value is not None:
            change = dict(before=last,after=value,packet=b.hex()); updates.append(change)
            if b[0] == 0xbd and last-value == 60: debits.append(change)
            last = value
    return dict(alarms99=alarms,owner_mp_updates=updates,adjacent_mp_debits=debits,
                target_effect_packets45=effects,tail_interpreted=False,effect_end_causality_proven=False)


def cleanse_receipt(s, before, body, request_id, rows):
    op = (s.get('world') or {}).get('skill_operation') or {}
    pre = cleanse_preimage(before,body['target'])
    require(s['epoch'] == body['epoch'] and not op.get('prior_session') and
            op.get('kind') == 'owner_cleanse' and op.get('epoch') == body['epoch']
            and op.get('request_id') == request_id and op.get('skill') == 25 and op.get('level') == 3
            and op.get('target') == body['target'] and op.get('expected') ==
                dict(mp=body['expected']['mp'],cost=60,effects=pre['effects'])
            and op.get('effects_complete') is pre['complete']
            and op.get('effect_end_causality_proven') is False, 'Mismatched current cleanse receipt')
    proof = cleanse_proofs(rows,body['epoch'],body['target'],body['expected']['mp'])
    require(len(proof['alarms99']) == 1, 'Unique current matching99 required')
    result = proof['alarms99'][0]['raw_result']
    require(op.get('raw_result') == result, 'Receipt99 result differs')
    decreases = [v for v in proof['owner_mp_updates'] if v['after'] < v['before']]
    if op.get('status') == 'confirmed':
        require(result == 1 and all(op.get(k) is True for k in ('cast_confirmed','mp_observed','success_observed'))
                and len(proof['adjacent_mp_debits']) == 1 and decreases == proof['adjacent_mp_debits'],
                'Exact adjacent ownerBD60MP plus unique99 proof missing')
    elif op.get('status') == 'rejected':
        require(2 <= result <= 8 and all(op.get(k) is False for k in ('cast_confirmed','mp_observed','success_observed'))
                and not decreases, 'Rejected result conflicts with consumption evidence')
    else: raise AssertionError('Unknown/unconfirmed cleanse result; stop without retry')
    def pairs(values):
        require(type(values) is list and all(type(v) is dict and set(v)=={'skill','effect'}
            and all(type(v[k]) is int and 0<=v[k]<=255 for k in v) for v in values), 'Invalid effect receipt rows')
        result = {(v['skill'],v['effect']) for v in values}
        require(len(result)==len(values), 'Duplicate effect receipt rows'); return result
    ended = pairs(op.get('ended_effects_observed'))
    raw_ended = {(r['skill'],r['effect']) for e in proof['target_effect_packets45'] if e['action']==1 for r in e['effects']}
    expected = pairs(pre['effects']); matched = expected & ended
    require(ended <= raw_ended and pairs(op.get('expected_effects_ended_observed')) == matched
            and op.get('expected_effects_all_ended_observed') is (bool(expected) and matched==expected),
            'Exact preimage ending evidence differs')
    proof.update(receipt=deepcopy(op),preimage=pre,
        consumption_only=not bool(expected),pet_effect_preimage_unknown=body['target']['kind'] != 3,
        owner_effect9_before=[r for r in before['world']['skill_effects']['effects'] if r['effect']==9],
        owner_effect9_after=[r for r in s['world']['skill_effects']['effects'] if r['effect']==9],
        poison_clear_causality_verified=False)
    return proof


def cleanse_progress(previous, current):
    changing={'ended_effects_observed','expected_effects_ended_observed','expected_effects_all_ended_observed'}
    require({k:v for k,v in previous.items() if k not in changing} ==
            {k:v for k,v in current.items() if k not in changing}, 'Terminal receipt identity/evidence changed')
    require(all(r in current['ended_effects_observed'] for r in previous['ended_effects_observed']),
            'Receipt endings regressed')


def cleanse_review_assets(record, proof=None):
    require(record['safe'] and not record['protected_differences'], 'Protected assets changed; stop')
    reviewed = []
    for reason in record['requires_root_review']:
        require(reason == 'owner:owner_cast_mp_requires_root_review', 'Unapproved asset observation: '+reason)
        changes = [v for v in record['vitals'] if v['actor']=='owner' and v['index']==11]
        updates = (proof or {}).get('owner_mp_updates',[])
        debits = (proof or {}).get('adjacent_mp_debits',[])
        require(proof and proof['receipt']['status']=='confirmed' and len(changes)==len(debits)==1 and updates
                and changes[0]['before']==updates[0]['before'] and changes[0]['after']==updates[-1]['after']
                and all(v['after']>=v['before'] or v==debits[0] for v in updates),
                'Same-cast60MP full raw chain asset proof missing')
        reviewed.append(reason)
    return reviewed


class CleanseFlow:
    def __init__(self, x, initial, choice):
        import time
        from test_pet_heal_live import writes
        self.x=x; self.initial=deepcopy(initial); self.previous=deepcopy(initial); self.choice=choice
        self.started=time.monotonic(); self.epoch=initial['epoch']; self.counts=writes(initial); self.proof=None
        self.target=cleanse_scope(initial,choice,castable=True)
        self.motion={m['slot']:deepcopy(m['cell']) for m in initial['latest'] if m['slot'] in (0,self.target['kind']+1 if choice!='self' else 0)}

    def budget(self, s):
        import time
        from test_pet_heal_live import writes
        require(time.monotonic()-self.started <= 600, 'Fixed600s budget exhausted')
        paths=tuple(r['path'] for r in self.x.report['requests'])
        require(paths == CLEANSE_POSTS[:len(paths)] and len(paths)<=3, 'Unexpected cleanse HTTP order/count')
        expected=dict(self.counts)
        if '/api/skill/owner-cleanse' in paths: expected['zone:send:152']=expected.get('zone:send:152',0)+1
        require(s['epoch']==self.epoch and writes(s)==expected, 'Unexpected entry or wire sends; zero movement required')

    def check(self, s, label):
        from owner_weaken_assets import check
        self.budget(s)
        require(not self.x.report['errors'], 'Browser/guard errors')
        record=check(self.initial,self.previous,s,prepared=True,skill=9,cast=self.proof is not None,
                     observation_limit_seconds=600)
        row=dict(step=label,report=record,asset_comparator='prepared9_only_no_skill9_action',
                 actual_cast_skill=25 if self.proof else None,auto_review=[])
        self.x.report.setdefault('asset_checks',[]).append(row); self.x.save()
        row['auto_review']=cleanse_review_assets(record,self.proof)
        require(cleanse_scope(s,self.choice)==self.target and s['world']['map']==self.initial['world']['map'],
                'Target or map changed')
        require(all(m['cell']==self.motion[m['slot']] for m in s['latest'] if m['slot'] in self.motion),
                'Owner/selected target moved')
        self.previous=deepcopy(s); self.x.save(); return s


def run_cleanse(x, raw, choice):
    import time
    started=time.monotonic()
    from test_pet_heal_live import writes
    p=x.page; p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.ownerCleanseUI && window.quickbarIntegration')
    require(raw.exists(),'Non-authentication capture required')
    x.select_owned_character(0,'arlen1707')
    s=x.wait(lambda s:complete(s) and s['world'].get('synthesis_techniques_complete') is True)
    x.snapshot('fresh_cleanse_entry',s)
    try:
        require(writes(s)=={'zone:send:100':1,'zone:send:105':1}, 'Unexpected fresh-entry business')
        flow=CleanseFlow(x,s,choice); flow.started=started; flow.check(s,'fresh_cleanse_assets')
        require(p.locator('#skills-panel').is_hidden(), 'Fresh skills panel must be closed')
        p.locator('#skills-toggle').focus(); p.keyboard.press('i')
        require(p.locator('#skills-panel').is_visible(), 'Normal I panel missing')
        p.locator('#owner-cleanse-target').select_option(choice)
        n=len(x.report['requests']); counts=writes(s)
        p.locator('#quickbar-source').select_option('skill:25:0'); p.locator('#quickbar-target').select_option('0')
        p.locator('#quickbar-bind').click(); p.locator('#quickbar-bind').blur(); p.keyboard.press('F1')
        require(p.evaluate('ownerCleanseUI.previewValid() && ownerCleanseUI.preview.level===3 && ownerCleanseUI.preview.cost===60'),
                'Normal F1 cleanse preview missing')
        x.shot('cleanse_preview'); p.locator('#owner-cleanse-cancel').click()
        s=flow.check(x.snapshot('cleanse_cancelled'),'cleanse_cancelled')
        require(len(x.report['requests'])==n and writes(s)==counts, 'Preview/cancel sent POST')
        x.report['cancel_zero_POST']=True; x.save()
        p.locator('#owner-cleanse-select').click()
        s=flow.check(x.snapshot('before_cleanse_cast'),'before_cleanse_cast')
        target=cleanse_scope(s,choice,castable=True); before=deepcopy(s)
        body=dict(epoch=s['epoch'],expected=dict(skill=25,level=3,mp=s['world']['player']['stats'][11]),target=target)
        require(p.evaluate('b=>ownerCleanseUI.previewValid() && ownerCleanseUI.preview.mp===b.expected.mp && JSON.stringify(ownerCleanseUI.preview.target)===JSON.stringify(b.target)',body),
                'Fresh preview differs; no retry')
    except AssertionError as error:
        x.report.update(status='stopped_precondition',stop_reason=str(error),protected_assets_verified=False)
        x.save(); return
    offset=raw.stat().st_size; x.report['cast_capture_offset']=offset; x.save()
    x.click('#owner-cleanse-confirm','/api/skill/owner-cleanse',body,fresh=True)
    request=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('skill_operation')or{}).get('request_id')==request
        and ((s.get('world')or{})['skill_operation']['status']!='pending'))
    x.snapshot('cleanse_cast_result',s); x.report['cast_receipt']=deepcopy(s['world']['skill_operation']); x.save()
    rows=cleanse_rows(raw,offset)
    x.report['raw_proofs']=cleanse_proofs(rows,body['epoch'],target,body['expected']['mp']); x.save()
    flow.proof=cleanse_receipt(s,before,body,request,rows); x.report['raw_proofs']=flow.proof; x.save()
    flow.check(s,'cleanse_result_assets'); x.shot('cleanse_server_result'); n=len(x.report['requests'])
    p.reload(wait_until='domcontentloaded')
    p.wait_for_function('() => worldPreview.live.ready && window.ownerCleanseUI?.bound()')
    s=x.snapshot('cleanse_hard_refreshed')
    require(len(x.report['requests'])==n,'Hard refresh sent POST')
    proof=cleanse_receipt(s,before,body,request,cleanse_rows(raw,offset))
    cleanse_progress(flow.proof['receipt'],proof['receipt'])
    x.report['raw_proofs']=proof; flow.check(s,'cleanse_refresh_assets')
    require(p.evaluate('!ownerCleanseUI.preview && !ownerCleanseUI.flight && !ownerCleanseUI.busy'), 'Refresh restored active intent')
    x.report['hard_refresh_zero_POST']=True; x.shot('cleanse_refreshed')
    s=flow.check(x.snapshot('cleanse_before_close'),'cleanse_before_close')
    final_proof=cleanse_receipt(s,before,body,request,cleanse_rows(raw,offset))
    cleanse_progress(proof['receipt'],final_proof['receipt'])
    x.report['raw_proofs']=final_proof
    x.report.update(status='observed_cleanse_'+proof['receipt']['status'],protected_assets_verified=True,
        independent_relogin_verified=False,persistence_verified=False,poison_clear_causality_verified=False)
    x.save()


def cleanse_arguments(argv):
    parser=argparse.ArgumentParser(description='T1010: explicit single prepared25lv3 cleanse; root execution only')
    parser.add_argument('--owner-cleanse',action='store_true')
    parser.add_argument('--cleanse-target',required=True,choices=('self','pet0','pet1','pet2'))
    parser.add_argument('--self-check',action='store_true'); parser.add_argument('--execute',action='store_true')
    parser.add_argument('--output'); parser.add_argument('--gateway-pid',type=int)
    args=parser.parse_args(argv)
    require(args.owner_cleanse,'Explicit cleanse mode required')
    if args.self_check:
        require(not args.execute and args.output is None and args.gateway_pid is None,'Self-check is offline only')
    else:
        require(args.execute and args.output and args.gateway_pid and args.gateway_pid>0,'Explicit root execution/PID required')
        out=(ROOT/args.output).resolve(); prefix='t1007-cleanse-actual'
        require(out.parent==ROOT/'var' and out.name.startswith(prefix)
                and out.name[len(prefix):].isascii() and out.name[len(prefix):].isdigit(),
                'Fresh direct var/t1007-cleanse-actualNN numeric output required')
    return args


def cleanse_main():
    args=cleanse_arguments(sys.argv[1:])
    if args.self_check:
        import unittest
        suite=unittest.defaultTestLoader.discover(str(ROOT/'tests/unit'),pattern='test_owner_cleanse_live_driver.py')
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    out=(ROOT/args.output).resolve(); out.mkdir(exist_ok=False)
    report=dict(status='running',mode='owner-cleanse',target_choice=args.cleanse_target,actual_game_server=True,
        synthetic_events=False,gateway_pid_attested=args.gateway_pid,ended_offline=False,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        capture_note='Existing full sanitized RX archive; private98 excluded;99 tail opaque/redacted',
        limits=['One25lv3 attempt;600s;zero movement/learning/allocation/items/attack/resync/retry',
                'MP+99 confirms consumption only;45 endings independent, natural expiry possible;pet preimage unknown',
                'Independent observer/SQL and persistence belong to root separately'])
    raw=ROOT/'var/transition-packets.ndjson'; offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,report,extra_sources=CLEANSE_EXTRA)
        try: run_cleanse(x,raw,args.cleanse_target)
        except Exception as e:
            report.update(status='failed',failure=dict(type=type(e).__name__,message=str(e)[:200] if type(e) is AssertionError else ''))
            try: x.snapshot('failed_current')
            except Exception: pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path']=='/api/logout':
                    report['cleanup_error']='SentLogoutUnverifiedNoRetry'
                else: x.close()
            except Exception as e: report['cleanup_error']=type(e).__name__
            try:
                if raw.exists():
                    from test_pet_target_live import read_rows
                    data=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in read_rows(raw,offset)).encode()
                    (out/'packets.ndjson').write_bytes(data); report['raw_sha256']=hashlib.sha256(data).hexdigest()
                require(not report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors/source drift')
                require(report.get('normal_close_verified') and report.get('ended_offline'), 'Normal owned close unverified')
                report['source_hashes_stable']=True
            except Exception as e: report['verification_error']=type(e).__name__
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','stop_reason','ended_offline','cleanup_error','verification_error')},ensure_ascii=False))
    return 0 if report['status'] in ('observed_cleanse_confirmed','observed_cleanse_rejected') and not report.get('cleanup_error') and not report.get('verification_error') else 1


# T1435: explicit slot2 single7 scenario; historical functions remain unchanged.
SINGLE7_PROFILE = dict(skill=7,level=1,target='self',mp_cost=10,effect=5,cooldown_ms=3000,duration_ms=3300)
SINGLE7_POSTS = ('/api/login','/api/characters/select','/api/skills/allocate',
                '/api/skill/self-effect','/api/resync','/api/logout')
SINGLE7_EXTRA = (__file__,'tests/unit/test_single7_live_driver.py',
                 'tests/browser/single7_assets.py','tests/unit/test_single7_assets.py',
                 'tests/browser/counter_learning_assets.py',
                 'docs/tasks/T1433-single7-allocation-self-cast.md',
                 'docs/evidence/t697-current-config-02.json','docs/evidence/t412-skill-allocation-configuration-01.json')


def single7_http_budget(requests, *, final=False):
    paths=tuple(r['path'] for r in requests)
    require(paths==SINGLE7_POSTS[:len(paths)] and len(paths)<=6 and (not final or len(paths)==6),
            'Only single7 allocation/cast/completed recovery and normal close permitted')


def single7_rows(raw, offset):
    require(type(offset)is int and offset>=0 and raw.is_file() and raw.stat().st_size>=offset,
            'Original non-authentication RX capture required')
    with raw.open('rb') as f:f.seek(offset);data=f.read(32*1024*1024+1)
    require(len(data)<=32*1024*1024 and (not data or data.endswith(b'\n')),'Bounded complete RX lines required')
    return [json.loads(line) for line in data.splitlines() if line.strip()]


def single7_packet_interval(state, rows, before):
    from counter_learning_assets import prefix
    return [bytes.fromhex(r['data'])for r in prefix(state,rows)if r['received_ms']>before['bridge_ms']]


def single7_allocation_intent(s):
    require([v for v in s['world']['skills'] if v['skill']==7]==[dict(skill=7,level=0,allocated_sp=0)]
            and type(s['world']['skill_points'])is int and s['world']['skill_points']>=5
            and s['skill_allocation_capabilities']['skills']['7']==dict(skill=7,max_level=5,thresholds=[5,12,22,35,50]),
            'Fresh learned7lv0/current trusted allocation profile required')
    require(SINGLE7_PROFILE in s['self_effect_capabilities']['profiles'],'Exact trusted self7lv1 profile required')
    return dict(epoch=s['epoch'],skill=7,points=5,
                expected=dict(level=0,allocated_sp=0,skill_points=s['world']['skill_points']))


def run_single7(x, raw):
    """Explicit root-owned slot2 mode; no independent CLI/login/transport stack."""
    import time
    from single7_assets import SingleSevenAssets,allocation_proof,cast_proof
    started=time.monotonic();p=x.page
    require(raw.is_file(),'Original capture must exist before login')
    offset=raw.stat().st_size
    def remaining():
        left=180-(time.monotonic()-started);require(left>0,'Single7 fixed180s exhausted');return left
    def wait(predicate, timeout=40):return x.wait(predicate,timeout=min(timeout,remaining()))
    def wait_ui(expression, **kwargs):
        return p.wait_for_function(expression,timeout=min(20000,remaining()*1000),**kwargs)
    p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    wait_ui('() => window.worldPreview?.live && window.gameplay && window.selfEvasionUI && window.skillAllocationUI')
    x.select_owned_character(2,'1707120702')
    s=wait(existing_ready);x.snapshot('fresh_entry',s)
    guard=SingleSevenAssets(s,single7_rows(raw,offset))
    entry=s['epoch'];actor=s['world']['player']['entity_id'];counts=deepcopy(s['packet_counts'])
    allocated=cast=0
    send_budget({},s,recovered=True);single7_allocation_intent(s)
    x.report.update(single7_profile=deepcopy(SINGLE7_PROFILE),single7_assets=[],single7_fresh_proof=deepcopy(guard.fresh))
    def check(state, *, recovered=False):
        remaining();require(not x.report['errors'],'Browser/guard errors; no continuation')
        single7_http_budget(x.report['requests']);current(state,entry)
        send_budget(counts,state,allocated=allocated,cast=cast,recovered=recovered)
        observation=guard.observe(state,single7_rows(raw,offset),requests=x.report['requests'])
        x.report['single7_assets'].append(deepcopy(observation));x.save();return state
    check(s)
    require(p.locator('#skills-panel').is_hidden(),'Fresh normal skills panel must be closed')
    p.locator('#skills-toggle').focus();p.keyboard.press('i')
    require(p.locator('#skills-panel').is_visible(),'Normal I skills panel missing')
    p.locator('#skill-allocation-select').select_option('7');p.locator('#skill-allocation-points').fill('5')
    wait_ui('() => window.skillAllocationUI.choice?.skill===7 && window.skillAllocationUI.choice.points===5 && !document.getElementById("skill-allocation-confirm").disabled')
    posted=len(x.report['requests']);x.shot('single7-allocation-preview');p.locator('#skill-allocation-cancel').click()
    require(len(x.report['requests'])==posted,'Allocation preview/cancel sent POST')
    check(x.snapshot('single7_allocation_cancelled'));x.report['single7_allocation_cancel_zero_POST']=True
    p.locator('#skill-allocation-select').select_option('7');p.locator('#skill-allocation-points').fill('5')
    before=check(x.snapshot('single7_before_allocation'));body=single7_allocation_intent(before)
    x.click('#skill-allocation-confirm','/api/skills/allocate',body,fresh=True)
    allocated=1;request=deepcopy(x.report['requests'][-1]['body'])
    s=wait(lambda z:z['epoch']!=entry or terminal(z,'skill_allocation_operation') and z['skill_allocation_operation'].get('request_id')==request['request_id'])
    x.snapshot('single7_allocation_result',s);current(s,entry)
    guard.allocation=allocation_proof(before,s,request,single7_rows(raw,offset))
    x.report['single7_allocation_receipt']=deepcopy(guard.allocation);check(s)
    wait_ui('id => window.skillAllocationUI.operation?.request_id===id && window.skillAllocationUI.operation.status==="confirmed" && !window.skillAllocationUI.busy',arg=request['request_id'])
    x.shot('single7-allocation-confirmed')
    p.locator('#self-evasion-choice').select_option('7:1')
    wait_ui('() => window.selfEvasionUI.gate()==="" && !window.selfEvasionUI.busy')
    check(x.state());posted=len(x.report['requests'])
    p.locator('#self-evasion-select').click();x.shot('single7-cast-preview');p.locator('#self-evasion-cancel').click()
    require(len(x.report['requests'])==posted,'Cast preview/cancel sent POST')
    check(x.snapshot('single7_cast_cancelled'));x.report['single7_cast_cancel_zero_POST']=True
    p.locator('#self-evasion-select').click()
    before=check(x.snapshot('single7_before_cast'));mp=before['world']['player']['stats'][11]
    require(type(mp)is int and mp>=10 and p.evaluate('window.selfEvasionUI.preview?.mp')==mp,'Current MP/preview mismatch; no cast')
    cast_before=deepcopy(before)
    x.click('#self-evasion-cast','/api/skill/self-effect',dict(epoch=entry,expected=dict(skill=7,level=1,mp=mp)),fresh=True)
    cast=1;request=deepcopy(x.report['requests'][-1]['body'])
    s=wait(lambda z:z['epoch']!=entry or terminal(z,'skill_operation',world=True) and z['world']['skill_operation'].get('request_id')==request['request_id'])
    x.snapshot('single7_cast_result',s);current(s,entry)
    guard.cast=cast_proof(before,s,request,single7_rows(raw,offset))
    x.report['single7_cast_receipt']=deepcopy(guard.cast)
    rawproof=existing_proofs(single7_packet_interval(s,single7_rows(raw,offset),cast_before),actor,SINGLE7_PROFILE,mp)
    x.report['single7_raw_proofs']=rawproof;check(s)
    wait_ui('id => window.selfEvasionUI.operation?.request_id===id && window.selfEvasionUI.operation.status==="confirmed" && !window.selfEvasionUI.busy',arg=request['request_id'])
    x.shot('single7-cast-confirmed')
    # Deadline only bounds waiting: original current-owner45 action1 must end it.
    s=wait(lambda z:z['epoch']!=entry or 5 in check(z)['world']['skill_effects']['known_absent'],timeout=20)
    x.snapshot('single7_effect_ended',s);check(s)
    rawproof=existing_proofs(single7_packet_interval(s,single7_rows(raw,offset),cast_before),actor,SINGLE7_PROFILE,mp)
    rawproof['end45']=existing_effect(single7_packet_interval(s,single7_rows(raw,offset),cast_before),actor,SINGLE7_PROFILE,1)
    require(rawproof['end45'] and not s['world']['skill_effects']['effects'],'Actual owner45 end missing; no recovery')
    x.report['single7_raw_proofs']=rawproof;x.report['single7_server_effect_end_verified']=True;x.save()
    posted=len(x.report['requests']);p.reload(wait_until='domcontentloaded')
    wait_ui('() => window.worldPreview?.live.ready && window.selfEvasionUI?.bound() && window.skillAllocationUI')
    s=check(x.snapshot('single7_reloaded'))
    require(len(x.report['requests'])==posted,'Hard refresh sent POST')
    require(s['world']['skill_operation']['request_id']==request['request_id'] and s['world']['skill_operation']['status']=='confirmed','Refresh lost exact cast receipt')
    x.report['single7_reload_zero_POST']=True;x.shot('single7-refreshed')
    s=check(x.snapshot('single7_before_recovery'));old=entry
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e => window.worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=wait(lambda z:existing_ready(z) and z['epoch']>old,timeout=60);entry=s['epoch']
    x.snapshot('recovered',s);check(s,recovered=True)
    x.report['single7_recovery_verified']=True;x.shot('single7-recovered')
    check(x.snapshot('single7_before_close'),recovered=True);x.close();single7_http_budget(x.report['requests'],final=True)
    remaining();require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors/source drift')
    require(x.report.get('ended_offline')is True and x.report.get('normal_close_verified')is True,'Normal owned close required')
    x.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
                    persistence_verified=False,single7_selected_save_verified=False)
    x.save()


# T1473 append-only candidate for test_self_effect_family_live.py.
# Not a standalone driver; no main, login, recovery, close or default mode.
OWNER_PET_POSITIVE_POSTS = ('/api/login', '/api/characters/select',
                          '/api/skill/owner-pet-positive', '/api/logout')
OWNER_PET_POSITIVE_EXTRA = (
    __file__, 'gateway/owner_pet_positive_intent.py',
    'tests/browser/test_pet_target_live.py', 'tests/browser/counter_learning_assets.py',
    'tests/browser/dye807_assets.py', 'docs/tasks/T1468-owner-pet-positive-contract.md')


def owner_pet_positive_equal(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def owner_pet_positive_http_budget(requests, *, cast=False, final=False):
    wanted = 4 if final else 3 if cast else 2
    require(type(requests) is list and len(requests) == wanted
            and [r['path'] for r in requests] == list(OWNER_PET_POSITIVE_POSTS[:wanted])
            and all(type(r.get('http_status')) is int and r['http_status'] == 200 for r in requests),
            'Only original login/select, one owner-pet cast and root normal logout')
    require(owner_pet_positive_equal(requests[0]['body'], {'select_character': True}), 'Exact owned login')
    selected = requests[1]['body']
    require(set(selected) == {'epoch', 'selection_id', 'slot', 'name'}
            and type(selected['slot']) is int and selected['slot'] == 0
            and selected['name'] == 'arlen1707'
            and all(type(selected[k]) is int and selected[k] > 0 for k in ('epoch', 'selection_id')),
            'Root must have selected the exact owned slot0')
    if final: require(requests[-1]['body'] == {}, 'Normal empty logout body')


def owner_pet_positive_driver_profile(skill=2, level=7):
    from owner_pet_positive_intent import owner_pet_positive_profile
    value=owner_pet_positive_profile(skill,level)
    require(value is not None,'Only reviewed owner2/lv7 or owner7/lv5 own-pet mode')
    return value


def owner_pet_positive_target(state, *, skill=2, level=7, map_id='057'):
    owned_profile=owner_pet_positive_driver_profile(skill,level)
    from test_pet_target_live import origin_bytes
    w = state.get('world') or {}; p = w.get('player') or {}
    require(state.get('phase') == 'online' and state.get('ready') is True
            and state.get('connected') is True and state.get('pending') is None
            and type(state.get('epoch')) is int and state['epoch'] > 0
            and type(state.get('entry_generation')) is int and state['entry_generation'] > 0,
            'Complete current entry required')
    require(map_id in ('057','003') and w.get('map') == map_id and p.get('name') == 'arlen1707'
            and type(p.get('type')) is int and p['type'] == 0
            and type(p.get('entity_id')) is int and 0 <= p['entity_id'] <= 1023,
            'Exact owned slot0 selected map required')
    require(all(w.get(k) is True for k in ('pets_snapshot_complete', 'skills_snapshot_complete',
            'quests_snapshot_complete', 'synthesis_techniques_complete')) and len(w['pets']) == 8,
            'Complete eight-pet and asset sections required')
    if 'owner_pet_positive_capabilities' in state:
        values=state['owner_pet_positive_capabilities'];allowed=[owner_pet_positive_driver_profile(),owner_pet_positive_driver_profile(7,5)]
        require(type(values)is list and len(values)<=2 and all(any(owner_pet_positive_equal(v,a)for a in allowed)for v in values)
                and [v['skill']for v in values]==sorted(set(v['skill']for v in values)), 'Strict closed current capability collection')
        require(any(owner_pet_positive_equal(v,owned_profile)for v in values),'Selected trusted own-pet capability required')
    else:
        require(skill==2 and level==7 and owner_pet_positive_equal(state.get('owner_pet_positive_capability'),owned_profile),
                'Legacy shape supplies only original owner2/7 capability')
    require([r for r in w['skills'] if r['skill'] == skill] == [dict(skill=skill,level=level,allocated_sp=60 if skill==2 else 50)],
            'Exact already learned selected skill; no learning or allocation')
    require(type(p.get('stats')) is list and len(p['stats']) == 14
            and all(type(v) is int and 0 <= v <= 65535 for v in p['stats'])
            and 0 < p['hp'] == p['stats'][10] <= p['max_hp'] == p['stats'][12]
            and 0 <= p['stats'][11] <= p['stats'][13], 'Full living owner stats')
    require(not w['pickup_pending'] and not w['combat']['target'], 'Peaceful idle only')
    require({k for k,v in w['pets'].items() if v['storage'] == 0} == {'0:0','0:1','0:2'},
            'Existing three active pets; no summon/recall substitution')
    pet = w['pets']['0:0']; origin_bytes(pet)
    require(type(pet['storage']) is int and pet['storage'] == 0
            and type(pet['slot']) is int and pet['slot'] == 0
            and type(pet['resource']) is int and pet['resource'] == 543
            and type(pet['level']) is int and pet['level'] == 200
            and type(pet['generation']) is int and pet['generation'] > 0
            and pet['stats_current'] is True and type(pet['variant']) is int and pet['variant'] == 0
            and len(pet['stats']) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in pet['stats'])
            and 0 < pet['hp'] == pet['stats'][10] <= pet['max_hp'] == pet['stats'][12]
            and 0 <= pet['stats'][11] <= pet['stats'][13], 'Same current living active0/543')
    positions = []
    for slot, generation in ((0,0),(1,pet['generation'])):
        found = [m for m in state['latest'] if type(m.get('slot')) is int and m['slot'] == slot]
        require(len(found) == 1, 'Unique current owner/target motion')
        m = found[0]
        require(type(m.get('generation')) is int and m['generation'] == generation
                and m.get('position_valid') is True and not m.get('position_requires_resync',False),
                'Current untainted owner/target position')
        for cell in (m['cell'],m['target']):
            require(type(cell) is list and len(cell) == 2
                    and all(type(v) is int and 0 <= v <= 255 for v in cell), 'Exact current grid coordinates')
        require(m['cell'] == m['target'], 'No skill while owner or target is moving')
        positions.append(m['cell'])
    require(max(abs(a-b) for a,b in zip(*positions)) <= 8, 'Current target beyond skill distance')
    return dict(kind=0, id=p['entity_id'], entry_generation=state['entry_generation'],
                generation=pet['generation'], resource=543, level=200)


def owner_pet_positive_proof(before, after, body, rows, *, skill=2, level=7):
    """Independent same-entry raw double proof; full other assets need the guard.

    Replay ordinals are local, never gateway RX sequence or protocol ACK IDs.
    Owner nonvitals/points/budget stay exact; natural increases remain observed.
    """
    import uuid
    from counter_learning_assets import prefix, clock
    from owner_pet_positive_intent import OwnerPetPositive
    profile=owner_pet_positive_driver_profile(skill,level)
    target = owner_pet_positive_target(before,skill=skill,level=level)
    require(owner_pet_positive_equal(owner_pet_positive_target(after,skill=skill,level=level),target)
            and after['epoch'] == before['epoch'] and after['retry'] == before['retry']
            and 0 <= clock(after['bridge_ms'])-clock(before['bridge_ms']) <= 180000,
            'Same owner/target generation and bounded actual interval required')
    require(type(body) is dict and set(body) == {'epoch','request_id','expected','target'}, 'Exact operation body')
    rid = body['request_id']; require(type(rid) is str and str(uuid.UUID(rid)) == rid, 'Canonical request UUID')
    mp = before['world']['player']['stats'][11]
    require(owner_pet_positive_equal(body, dict(epoch=before['epoch'],request_id=rid,
            expected=dict(skill=skill,level=level,mp=mp),target=target)), 'Actual request bound to complete preimage')
    old = prefix(before,rows); selected = prefix(after,rows)
    require(owner_pet_positive_equal(selected[:len(old)],old), 'Previously captured RX prefix changed')
    operation = OwnerPetPositive(rid,target,0,mp=mp,max_mp=before['world']['player']['stats'][13],skill=skill,level=level)
    role = deepcopy(before['world']['player']); deltas=[]; alarms=[]
    interval = [r for r in selected if r['received_ms'] > before['bridge_ms']]
    for ordinal,row in enumerate(interval,1):
        b = bytes.fromhex(row['data'])
        if b[0] in (0xbc,0xbd) and len(b)>1 and b[1] == 3:
            prior = deepcopy(role['stats'])
            if b[0] == 0xbc:
                parsed = haste_bc(b)
                require(parsed['free_points'] == role['free_points'] and parsed['budget'] == role['budget'],
                        'Owner BC free points/budget changed')
                values = parsed['stats']
            else:
                require(len(b) == 5 and b[2] < 14, 'Exact owner BD required')
                values=deepcopy(prior); values[b[2]]=int.from_bytes(b[3:],'little')
            require(all(values[i] == prior[i] for i in range(14) if i not in (10,11))
                    and prior[10] <= values[10] <= values[12], 'Owner nonvitals or HP changed unexpectedly')
            decreased = values[11] < prior[11]
            if decreased:
                require(prior[11]-values[11] == profile['mp_cost'] and not any(d['debit'] for d in deltas),
                        'Only one adjacent selected owner MP debit')
            require(0 <= values[11] <= values[13], 'Owner MP exceeds actual maximum')
            operation.observe_stats(dict(enumerate(values)),ordinal)
            role['stats']=values;role['hp']=values[10]
            if 'mp' in role:role['mp']=values[11]
            deltas.append(dict(replay_sequence=ordinal,raw=deepcopy(row),before=prior,after=deepcopy(values),debit=decreased))
        elif b[0] == 0x99:
            parsed = skill_alarm(b)
            require(not alarms and owner_pet_positive_equal(parsed,dict(caster_kind=3,target_kind=0,
                    target_id=target['id'],skill=skill,raw_result=1)), 'Unique matching successful99 required')
            operation.observe_alarm(parsed,ordinal)
            alarms.append(dict(replay_sequence=ordinal,raw=deepcopy(row),parsed=parsed))
        else:
            operation.observe_other(ordinal)  # No45/petMP/current67 can supply this proof.
    expected = operation.public(); actual = after['world'].get('skill_operation') or {}
    require(expected['status'] == 'result_observed' and len(alarms) == 1
            and sum(d['debit'] for d in deltas) == 1, 'Actual owner MP and success99 both required')
    require(set(actual) <= set(expected)|{'epoch','started_ms','prior_session'}
            and owner_pet_positive_equal({k:actual.get(k) for k in expected},expected)
            and type(actual.get('epoch')) is int and actual['epoch'] == before['epoch']
            and actual.get('prior_session',False) is False, 'Exact current public double receipt')
    require(owner_pet_positive_equal(role['stats'],after['world']['player']['stats'])
            and role['free_points'] == after['world']['player']['free_points']
            and role['budget'] == after['world']['player']['budget'], 'Final owner fields not explained by original interval')
    return dict(before=deepcopy(before),after=deepcopy(after),body=deepcopy(body),receipt=deepcopy(actual),
                raw=dict(owner_deltas=deltas,success99=alarms,sequence_kind='local_replay_only',effect_observed=False))


def run_owner_pet_positive(x, raw, *, assets, skill=2, level=7):
    """Root has already selected/adopted slot0. Return final; root owns close.

    REQUIRED dependency: independently reviewed full same-entry asset guard.
    No default guard, historical866 bridge, login, resync, close or CLI here.
    """
    import time
    profile=owner_pet_positive_driver_profile(skill,level)
    from dye807_assets import command_writes, heartbeat_count, heartbeat_progress
    require(assets is not None and callable(getattr(assets,'observe',None))
            and callable(getattr(assets,'cast_proof',None)), 'Reviewed complete asset guard required before all actions')
    require(owner_pet_positive_equal(getattr(assets,'profile',None),profile)
            or (skill==2 and level==7 and not hasattr(assets,'profile')),
            'Selected skill must match the complete asset guard before any UI action')
    require(not getattr(x,'_owner_pet_positive_mode_started',False), 'Owner-pet mode cannot be replayed')
    x._owner_pet_positive_mode_started=True
    require(type(x.report.get('raw_offset')) is int and x.report['raw_offset'] >= 0,
            'Root must freeze the complete pre-entry original RX offset')
    offset=x.report['raw_offset'];started=time.monotonic();cast=False;p=x.page
    def remaining():
        left=180-(time.monotonic()-started);require(left>0,'One-shot180s mode budget exhausted');return left
    def wait_ui(expr,**kwargs):return p.wait_for_function(expr,timeout=min(15000,remaining()*1000),**kwargs)
    first=x.snapshot('owner_pet_positive_fresh');entry=first['epoch'];target=owner_pet_positive_target(first,skill=skill,level=level)
    counts=command_writes(first);heartbeat_count(first,limit=7)
    require(counts=={'zone:send:100':1,'zone:send:105':1},'Fresh entry must have no business writes')
    previous=first
    def check(state):
        nonlocal previous
        remaining();require(not x.report['errors'],'Browser/guard error; no continuation')
        owner_pet_positive_http_budget(x.report['requests'],cast=cast)
        require(state['epoch']==entry and state['retry']==first['retry']
                and owner_pet_positive_equal(owner_pet_positive_target(state,skill=skill,level=level),target), 'No unexpected recovery/target change')
        expected=dict(counts)
        if cast:expected['zone:send:152']=1
        require(command_writes(state)==expected,'Only one actual98 permitted')
        heartbeat_progress(previous,state,limit=7)
        observation=assets.observe(state,single7_rows(raw,offset),requests=x.report['requests'])
        require(type(observation)is dict and type(observation.get('epoch'))is int
                and observation['epoch']==entry and observation.get('full_assets_verified')is True,
                'Independent full asset observation required')
        x.report.setdefault('owner_pet_positive_assets',[]).append(deepcopy(observation));x.save()
        previous=deepcopy(state);return state
    check(first)
    x.panel('skills');wait_ui('() => !!window.ownerPetPositiveUI')
    if skill!=2:p.locator('#owner-pet-positive-skill').select_option(str(skill))
    p.locator('#owner-pet-positive-target').select_option('0')
    p.locator('#owner-pet-positive-select').click();x.shot('owner-pet-positive-preview')
    posts=len(x.report['requests']);p.locator('#owner-pet-positive-cancel').click()
    require(len(x.report['requests'])==posts,'Preview cancellation sent a POST')
    check(x.snapshot('owner_pet_positive_cancelled'));x.report['owner_pet_positive_cancel_zero_POST']=True
    p.locator('#owner-pet-positive-select').click()
    before=check(x.snapshot('owner_pet_positive_before_cast'));mp=before['world']['player']['stats'][11]
    require(mp>=profile['mp_cost'],'Current ownerMP cannot fund selected cost; no retry')
    body=dict(epoch=entry,expected=dict(skill=skill,level=level,mp=mp),target=target)
    wait_ui('() => !document.getElementById("owner-pet-positive-confirm").disabled')
    x.click('#owner-pet-positive-confirm','/api/skill/owner-pet-positive',body,fresh=True)
    cast=True;request=deepcopy(x.report['requests'][-1]['body'])
    def done(s):
        op=(s.get('world')or{}).get('skill_operation')or{}
        return s['epoch']!=entry or (op.get('request_id')==request['request_id']
                and op.get('status')in('result_observed','unconfirmed','conflict'))
    result=x.wait(done,timeout=min(15,remaining()))
    x.snapshot('owner_pet_positive_result_candidate',result)  # Persist before validating.
    proof=owner_pet_positive_proof(before,result,request,single7_rows(raw,offset),skill=skill,level=level)
    independent=assets.cast_proof(before,result,request,single7_rows(raw,offset))
    require(owner_pet_positive_equal(independent,proof),'Independent full receipt proof differs')
    assets.cast=deepcopy(proof)
    x.report['owner_pet_positive_receipt']=deepcopy(proof);check(result)
    wait_ui('id => window.ownerPetPositiveUI.operation?.request_id===id && window.ownerPetPositiveUI.operation.status==="result_observed"',arg=request['request_id'])
    x.shot('owner-pet-positive-result-observed')
    final=check(x.snapshot('owner_pet_positive_before_root_close'))
    x.report.update(owner_pet_positive_profile=deepcopy(profile),owner_pet_positive_observed=True,owner_pet_positive_effect_verified=False,
                    owner_pet_positive_persistence_verified=False)
    x.save();return final


if __name__ == '__main__':
    raise SystemExit(cleanse_main() if '--owner-cleanse' in sys.argv else speed_main() if '--owner-speed-prepared' in sys.argv or '--prepared-haste' in sys.argv else existing_main() if '--existing-self-family' in sys.argv or '--self-check' in sys.argv else main())
