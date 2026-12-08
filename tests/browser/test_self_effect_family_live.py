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


if __name__ == '__main__':
    raise SystemExit(existing_main() if '--existing-self-family' in sys.argv or '--self-check' in sys.argv else main())
