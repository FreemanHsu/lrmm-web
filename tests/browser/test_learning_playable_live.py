"""Root opt-in, finite normal-UI NPC learning/SP allocation/self-effect/recovery.
Import/help are offline. Bounded same-map approach only; no purchase, item use, combat or retry.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes, npc

sys.path.insert(0, str(ROOT / 'gateway'))
from skill_allocation import allocation_result
from skill_effects import skill_effects
from skill_cast import skill_alarm
from skill_learning import learned_skill
from npc import npc_dialog
from shop import gold_update
sys.path.pop(0)

BASELINE = ROOT / 'docs/evidence/t699-self-effect-actual01/report.json'
BASELINE_SHA = 'a2e3b79b0d9494f2b12c8619d28296e098cfcc574a3aa2e0a4cf050507001d85'
EXTRA_SOURCES = (__file__, 'tests/unit/test_learning_playable_live_driver.py', BASELINE,
                 'docs/evidence/t699-root-verification.json', 'docs/evidence/t697-current-config-02.json', 'docs/evidence/t703-learning-config-01.json')
PROFILE = dict(skill=2, level=1, target='self', mp_cost=7, effect=2, cooldown_ms=4500, duration_ms=3000)
LEARNING_PATH = (1, 53, 74, 83, 121)


def complete(s):
    w = s.get('world') or {}
    return s.get('ready') and s.get('phase') == 'online' and all(w.get(k) is True for k in
        ('pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete'))


def baseline():
    require(hashlib.sha256(BASELINE.read_bytes()).hexdigest() == BASELINE_SHA, 'Accepted baseline changed')
    r = json.loads(BASELINE.read_text())
    return next(x['state'] for x in r['steps'] if x['step'] == 'recovered')


def assert_assets(reference, state, *, learned=False, upgraded=False, allow_effect=False):
    require(complete(state), 'Full current online assets required')
    require(not upgraded or learned, 'Upgrade requires learned skill')
    expected = stable_assets(reference['world'])
    if learned:
        expected['player']['gold'] -= 5000
        expected['skills'].append(dict(skill=2, level=1 if upgraded else 0, allocated_sp=3 if upgraded else 0))
    if upgraded: expected['skill_points'] -= 3
    actual = stable_assets(state['world'])
    effect = actual['player'].pop('effects'); expected['player'].pop('effects')
    require(effect == [] or allow_effect and effect == [dict(kind=2, slot=2)], 'Unexpected owner effects')
    require(actual == expected, 'Target result or full non-target assets differ')
    w = state['world']
    require(w['initial_sections']['0x44'] == reference['world']['initial_sections']['0x44']
            and w['synthesis_techniques_complete'] is True
            and w['synthesis_techniques'] == reference['world']['synthesis_techniques'], 'Full44 changed')
    require(set(w['pets']) == {'1:0', '1:2', '1:3', '1:4', '1:5', '1:6'} and len(state['latest']) == 1, 'Pets must remain pocketed')
    require(not w['pickup_pending'] and not w['combat']['target'] and state['pending'] is None, 'Peaceful idle required')
    require(type(w['player']['stats'][11]) is int and 0 <= w['player']['stats'][11] <= w['player']['stats'][13] == 15, 'Invalid current MP')


def send_budget(before, state, *, moved=0, menus=0, learned=0, allocated=0, cast=0, recovered=False, previous=None):
    counts = state['packet_counts']
    heartbeat = counts.get('zone:send:None', 0)
    floor = previous if previous is not None else ({} if recovered else before)
    require(type(heartbeat) is int and heartbeat >= floor.get('zone:send:None', 0), 'Invalid or regressing empty heartbeat counter')
    if recovered:
        expected = {'zone:send:100': 1, 'zone:send:105': 1}
    else:
        expected = {k: v for k, v in before.items() if k.startswith('zone:send:') and k != 'zone:send:None' and v}
        for op, n in ((0x72, moved), (0xa6, menus + learned), (0x48, allocated), (0x98, cast)):
            if n: expected['zone:send:' + str(op)] = expected.get('zone:send:' + str(op), 0) + n
    actual = {k: v for k, v in counts.items() if k.startswith('zone:send:') and k != 'zone:send:None' and v}
    require(all(type(v) is int and v >= 0 for k, v in counts.items() if k.startswith('zone:send:'))
            and actual == expected, 'Unexpected zone writes or replay across epoch')


def packets(raw, offset, epoch):
    with raw.open('rb') as f: f.seek(offset); data = f.read()
    return [bytes.fromhex(r['data']) for line in data.splitlines()
            if (r := json.loads(line))['epoch'] == epoch]


def effect_packet(rows, actor, action):
    return any(p[0] == 0x45 and (e := skill_effects(p))['kind'] == 3 and e['entity'] == actor
               and e['action'] == action and dict(skill=2, effect=2) in e['effects'] for p in rows)


def terminal(s, key, *, world=False):
    op = (s.get('world') or {}).get(key) if world else s.get(key)
    return op and op.get('status') in ('confirmed', 'rejected', 'conflict', 'unconfirmed')


def current(state, entry):
    require(complete(state) and state['epoch'] == entry, 'Unexpected disconnect/recovery; stop all business writes')


def run(x, raw):
    p = x.page; reference = baseline()
    p.goto(ORIGIN + '/', wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.gameplay && window.npcUI && window.skillLearningUI && window.selfEvasionUI && window.skillAllocationUI')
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
    previous = deepcopy(counts)
    budget = dict(moved=0, menus=0, learned=0, allocated=0, cast=0)
    def check(state, **change):
        nonlocal previous
        require(not x.report['errors'], 'Browser/guard error; stop further business writes')
        current(state, entry)
        budget.update(change)
        assert_assets(reference, state, learned=bool(budget['learned']), upgraded=bool(budget['allocated']), allow_effect=bool(budget['cast']))
        send_budget(counts, state, previous=previous, **budget)
        previous = deepcopy(state['packet_counts'])
    require(s['world']['skill_effects'] == dict(epoch=entry, kind=3, entity=actor, complete=True, effects=[], known_absent=[]), 'Fresh effect snapshot differs')
    require(raw.exists(), 'Non-authentication packet capture required')
    allocation = s['skill_allocation_capabilities']['skills']['2']
    require(allocation['thresholds'][0] == 3 and allocation['thresholds'][1] > 3, 'Reviewed level1 threshold changed')
    require(PROFILE in s['self_effect_capabilities']['profiles'], 'Exact current level1 profile required')
    p.wait_for_function('() => window.worldPreview.live.ready && selfEvasionUI.world === gameplay.world')
    x.panel('minimap'); p.wait_for_function('() => !document.getElementById("minimap-canvas").hidden')
    x.shot('entry-map-npc-minimap')
    s, moves = x.approach(267, [89, 118], lambda state, moved: check(state, moved=moved))
    x.report['actual_moves'] = moves; x.shot('near-learning-npc')
    s = x.npc_menu(267, LEARNING_PATH, lambda state, menus: check(state, menus=menus))
    candidate = deepcopy(s['skill_learning']['candidate']); n = npc(s, 267, near=True)
    expected = dict(epoch=entry, npc_key=n['key'], expected_resource=267, revision=s['npc_session']['dialog']['revision'], skill=2,
                    expected=dict(gold=2815212, skill_points=6, skills=deepcopy(reference['world']['skills'])),
                    cost=dict(gold=5000, skill_points=0))
    require(candidate == expected, 'Exact current learning candidate required')
    p.wait_for_function('() => !window.skillLearningUI.busy && window.skillLearningUI.candidate?.skill === 2')
    before = len(x.report['requests'])
    p.locator('#npc-options [data-choice="201"]').click(); x.shot('learning-preview')
    require(p.locator('#skill-learning-preview').is_visible(), 'Normal learning preview missing')
    p.locator('#skill-learning-cancel').click()
    require(len(x.report['requests']) == before, 'Learning preview/cancel sent POST')
    check(x.state()); x.report['learning_cancel_zero_POST'] = True
    p.locator('#npc-options [data-choice="201"]').click()
    s = x.snapshot('before_learning'); check(s)
    require(s['skill_learning']['candidate'] == candidate, 'Learning candidate changed')
    npc(s, 267, near=True); offset = raw.stat().st_size
    intent = {k: v for k, v in candidate.items() if k != 'cost'}
    x.click('#skill-learning-confirm', '/api/skills/learn', intent, fresh=True)
    request_id = x.report['requests'][-1]['body']['request_id']
    s = x.wait(lambda s: s['epoch'] != entry or terminal(s['skill_learning'], 'operation'))
    x.snapshot('learning_result', s); current(s, entry)
    op = s['skill_learning']['operation']; dialog = s['npc_session']['dialog']
    require(op['status'] == 'confirmed' and op['skill'] == 2 and op['request_id'] == request_id
            and op['expected'] == candidate['expected']
            and op['observed'] == dict(gold=2810212, skill_points=6, skill=dict(skill=2, level=0, allocated_sp=0)), 'Learning receipts incomplete')
    check(s, learned=1); rows = packets(raw, offset, entry)
    require(any(p[0] == 0x49 and learned_skill(p) == dict(skill=2, level=0, allocated_sp=0) for p in rows)
            and bytes([0x46, 6, 0]) in rows
            and any(p[0] == 0xbe and gold_update(p) == 2810212 for p in rows)
            and any(p[0] == 0xa7 and npc_dialog(p)['npc'] == n['id'] for p in rows), 'Actual49/46/BE/A7 missing')
    require(dialog and dialog['request_id'] == request_id and dialog['npc'] == n['id'] and dialog['resource'] == 267
            and dialog['revision'] == candidate['revision'] + 1 and not s['npc_session']['pending']
            and not s['npc_session']['uncertain'], 'Learning A7 binding missing')
    x.report['learning_receipt'] = deepcopy(op); x.shot('learning-confirmed')
    p.wait_for_function('() => window.skillLearningUI.operation?.status === "confirmed" && !window.skillLearningUI.busy && !window.npcUI.busy')
    check(x.state())
    x.click('#npc-close', '/api/npc/close', dict(epoch=entry, request_id=request_id))
    s = x.wait(lambda s: s['epoch'] != entry or s['npc_session']['dialog'] is None)
    check(s); require(not s['npc_session']['pending'], 'NPC session still pending')
    require(p.locator('#skills-panel').is_hidden(), 'Skills panel unexpectedly already open')
    p.locator('#skills-toggle').focus(); p.keyboard.press('i')
    require(p.locator('#skills-panel').is_visible(), 'Normal I panel did not open')
    p.locator('#skill-allocation-select').select_option('2'); p.locator('#skill-allocation-points').fill('3')
    s = x.snapshot('before_allocation'); check(s)
    offset = raw.stat().st_size
    x.click('#skill-allocation-confirm', '/api/skills/allocate', dict(epoch=entry, skill=2, points=3,
            expected=dict(level=0, allocated_sp=0, skill_points=6)), fresh=True)
    s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'skill_allocation_operation'))
    x.snapshot('allocation_result', s); current(s, entry)
    require(s['skill_allocation_operation']['status'] == 'confirmed', 'Allocation unknown/rejected; stop')
    check(s, allocated=1)
    rows = packets(raw, offset, entry)
    require(b'\x46\x03\x00' in rows and any(p[0] == 0x47 and allocation_result(p) ==
            dict(status=0, success=[dict(skill=2, level=1, allocated_sp=3)], failure=[]) for p in rows), 'Actual47/46 missing')
    x.report['allocation_receipt'] = deepcopy(s['skill_allocation_operation']); x.save()
    p.wait_for_function('() => skillAllocationUI.operation?.status === "confirmed" && !skillAllocationUI.busy')
    p.locator('#self-evasion-choice').select_option('2:1')
    before = len(x.report['requests']); p.locator('#self-evasion-select').click(); x.shot('self-effect-preview')
    p.locator('#self-evasion-cancel').click()
    require(len(x.report['requests']) == before, 'Preview/cancel sent POST')
    check(x.state())
    x.report['cast_cancel_zero_POST'] = True
    p.locator('#self-evasion-select').click()
    s = x.snapshot('before_cast'); check(s); mp = s['world']['player']['stats'][11]
    require(mp >= 7, 'Current MP insufficient; no cast')
    offset = raw.stat().st_size
    x.click('#self-evasion-cast', '/api/skill/self-effect', dict(epoch=entry, expected=dict(skill=2, level=1, mp=mp)), fresh=True)
    s = x.wait(lambda s: s['epoch'] != entry or terminal(s, 'skill_operation', world=True))
    x.snapshot('cast_result', s); current(s, entry); op = s['world']['skill_operation']
    require(op['status'] == 'confirmed' and op['kind'] == 'self_effect' and op['skill'] == 2 and op['level'] == 1
            and op['expected'] == dict(mp=mp, cost=7, effect=2) and op.get('raw_result') == 1
            and all(op[k] for k in ('mp_observed', 'success_observed', 'effect_observed')), 'MP/99/45 receipt missing')
    check(s, cast=1)
    rows = packets(raw, offset, entry)
    require(bytes([0xbd, 3, 11]) + (mp-7).to_bytes(2, 'little') in rows and effect_packet(rows, actor, 0)
            and any(p[0] == 0x99 and skill_alarm(p) == dict(caster_kind=3, target_kind=3, target_id=actor, raw_result=1, skill=2)
                    for p in rows), 'Actual MP/99/45 start missing')
    x.report['cast_receipt'] = deepcopy(op); x.save(); x.shot('self-effect-confirmed')
    # The deadline bounds waiting only. Only current-owner server45 can end the effect.
    s = x.wait(lambda s: s['epoch'] != entry or 2 in (s.get('world') or {}).get('skill_effects', {}).get('known_absent', []), timeout=20)
    x.snapshot('effect_ended', s); check(s)
    require(effect_packet(packets(raw, offset, entry), actor, 1) and not s['world']['skill_effects']['effects'], 'Real45 end missing')
    assert_assets(reference, s, learned=True, upgraded=True); x.report['server_effect_end_verified'] = True
    s = x.snapshot('before_recovery'); check(s); posted = len(x.report['requests'])
    x.write('/api/resync', dict(epoch=entry), lambda: p.evaluate('e => window.worldPreview.live.post("/api/resync",{epoch:e})', entry))
    s = x.wait(lambda s: complete(s) and s['epoch'] > entry, timeout=60)
    assert_assets(reference, s, learned=True, upgraded=True); send_budget(counts, s, recovered=True)
    require(s['world']['skill_effects']['complete'] and not s['world']['skill_effects']['effects'], 'Recovered MP/effects differ')
    require(len(x.report['requests']) == posted+1, 'Recovery replayed browser requests')
    x.snapshot('recovered', s); x.shot('recovered-map-skills')
    x.report.update(recovery_verified=True, protected_assets_verified=True)
    x.close(); require(not x.report['errors'], 'Browser/guard errors recorded')
    require(source_hashes(x.extra_sources) == x.source, 'Source changed')
    x.report.update(status='passed', source_hashes_stable=True); x.save()



TARGET_LEARNING = {3: dict(path=(1,53,72,84,121), gold=4000), 4: dict(path=(1,53,74,85,121), gold=30000), 7: dict(path=(1,53,72,88,121), gold=4000), 8: dict(path=(1,53,73,89,121), gold=6000)}
TARGET_SOURCES = ('docs/evidence/t757-learning-config-01.json', 'docs/research/t756-target-skill-learning-entry.md')


def assert_target_assets(reference, state, learned=()):
    """Fresh full preimage; only exactly learned level0 rows and reviewed GP differ."""
    require(type(learned) is tuple and all(type(k) is int and k in TARGET_LEARNING for k in learned)
            and len(set(learned)) == len(learned), 'Distinct reviewed target skills required')
    require(complete(reference) and complete(state), 'Full current online assets required')
    expected = stable_assets(reference['world'])
    require(not any(row['skill'] in learned for row in expected['skills']), 'Target already present in preimage')
    for skill in learned:
        expected['player']['gold'] -= TARGET_LEARNING[skill]['gold']
        expected['skills'].append(dict(skill=skill, level=0, allocated_sp=0))
    require(expected['player']['gold'] >= 0, 'Insufficient reference GP')
    actual = stable_assets(state['world'])
    # Order is not ownership: compare all complete skill rows with duplicates retained.
    expected['skills'].sort(key=lambda row:row['skill']); actual['skills'].sort(key=lambda row:row['skill'])
    require(actual == expected, 'Learning GP/skills or full non-target assets differ')
    w=state['world'];before=reference['world']
    require(w['initial_sections']['0x44'] == before['initial_sections']['0x44']
            and w['synthesis_techniques_complete'] is True
            and w['synthesis_techniques'] == before['synthesis_techniques'], 'Full44 changed')
    require(len(state['latest']) == 1 and all(p['storage']==1 for p in w['pets'].values()), 'Own pets must remain pocketed')
    require(not w['pickup_pending'] and not w['combat']['target'] and state['pending'] is None, 'Peaceful idle required')
    stats=w['player']['stats'];require(type(stats[11]) is int and 0 <= stats[11] <= stats[13], 'Invalid MP')


def run_target_learning(x, raw, targets):
    """Same shared login/menu/one-shot/recovery transport; no upgrade or cast."""
    require(type(targets) is tuple and all(type(k) is int for k in targets) and targets in ((3,), (7,), (4,), (8,), (4,8)), 'Reviewed finite learning targets required')
    counter = targets in ((3,), (7,)); guard = None  # Both use the complete raw/proof/refresh branch.
    counter_kwargs = {'skill':7} if targets == (7,) else {}
    if counter:
        from counter_learning_assets import CounterLearningAssets, learning_proof
        require(raw.is_file(), 'Root RX capture required before login')
        counter_offset = raw.stat().st_size
        def counter_rows():
            with raw.open('rb') as stream:
                stream.seek(counter_offset); data = stream.read()
            require(not data or data.endswith(b'\n'), 'Truncated RX capture; stop')
            return [json.loads(line) for line in data.splitlines()]
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('() => window.worldPreview?.live && window.skillLearningUI && window.npcUI')
    s=x.snapshot('fresh_gateway');require(s['phase']=='offline' and s['world'] is None and not s['connected'],'Gateway already occupied')
    x.click('#character-login','/api/login',{'select_character':True})
    s=x.wait(lambda s:s['phase']=='selecting');x.snapshot('actual_roster',s)
    rows=[r for r in s['character_selection']['characters'] if r['slot']==2]
    require(len(rows)==1 and rows[0]['name']=='1707120702' and rows[0]['type']==0,'Owned character differs')
    p.locator('#character-selection input[value="2"]').check()
    x.write('/api/characters/select',dict(epoch=s['epoch'],selection_id=s['character_selection']['selection_id'],slot=2,name='1707120702'),lambda:p.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click())
    s=x.wait(complete);reference=deepcopy(s);assert_target_assets(reference,s);x.snapshot('fresh_entry',s)
    require(s['world']['map']=='057' and all(not any(r['skill']==k for r in s['world']['skills']) for k in targets),'Current map or unlearned targets differ')
    require(s['world']['player']['gold']>=sum(TARGET_LEARNING[k]['gold'] for k in targets),'Insufficient current GP')
    if counter:
        guard = CounterLearningAssets(s,counter_rows(),**counter_kwargs)
        x.report['counter_learning_fresh_proof'] = guard.fresh
    entry,counts=s['epoch'],deepcopy(s['packet_counts']);previous=deepcopy(counts);learned=[]
    budget=dict(moved=0,menus=0,learned=0,allocated=0,cast=0)
    def check(state,**change):
        nonlocal previous
        require(not x.report['errors'],'Browser error; stop business writes');current(state,entry);budget.update(change)
        assert_target_assets(reference,state,tuple(learned));
        if guard is not None:
            x.report['counter_learning_last_proof'] = guard.observe(state,counter_rows(),x.report['requests'])
        send_budget(counts,state,previous=previous,**budget);previous=deepcopy(state['packet_counts'])
    require(raw.exists(),'Non-authentication packet capture required')
    s,moves=x.approach(267,[89,118],lambda state,moved:check(state,moved=moved));x.report['actual_moves']=moves
    for skill in targets:
        profile=TARGET_LEARNING[skill];menu_base=budget['menus']
        s=x.npc_menu(267,profile['path'],lambda state,menus:check(state,menus=menu_base+menus))
        candidate=deepcopy(s['skill_learning']['candidate']);n=npc(s,267,near=True)
        expected=dict(epoch=entry,npc_key=n['key'],expected_resource=267,revision=s['npc_session']['dialog']['revision'],skill=skill,
                      expected=dict(gold=s['world']['player']['gold'],skill_points=s['world']['skill_points'],skills=deepcopy(s['world']['skills'])),cost=dict(gold=profile['gold'],skill_points=0))
        require(candidate==expected,'Exact current target learning candidate required')
        p.wait_for_function('skill => !window.skillLearningUI.busy && window.skillLearningUI.candidate?.skill===skill',arg=skill)
        posted=len(x.report['requests']);p.locator('#npc-options [data-choice="201"]').click();x.shot('learning-'+str(skill)+'-preview')
        p.locator('#skill-learning-cancel').click();require(len(x.report['requests'])==posted,'Preview/cancel sent POST');check(x.state())
        p.locator('#npc-options [data-choice="201"]').click();s=x.snapshot('before_learning_'+str(skill));check(s)
        require(s['skill_learning']['candidate']==candidate,'Candidate changed');offset=raw.stat().st_size
        counter_before = deepcopy(s) if counter else None
        x.click('#skill-learning-confirm','/api/skills/learn',{k:v for k,v in candidate.items() if k!='cost'},fresh=True)
        request_id=x.report['requests'][-1]['body']['request_id']
        s=x.wait(lambda s:s['epoch']!=entry or terminal(s['skill_learning'],'operation'));x.snapshot('learning_result_'+str(skill),s);current(s,entry)
        op=s['skill_learning']['operation'];newskill=dict(skill=skill,level=0,allocated_sp=0)
        after_gp=candidate['expected']['gold']-profile['gold'];sp=candidate['expected']['skill_points']
        require(op['status']=='confirmed' and op['skill']==skill and op['request_id']==request_id and op['expected']==candidate['expected']
                and op['observed']==dict(gold=after_gp,skill_points=sp,skill=newskill),'Learning results unknown/mismatched; no further learning')
        if counter:
            guard.receipt = learning_proof(counter_before,s,x.report['requests'][-1]['body'],counter_rows(),**counter_kwargs)
            x.report['counter_learning_receipt'] = deepcopy(guard.receipt)
        learned.append(skill);check(s,learned=len(learned));rows=packets(raw,offset,entry)
        require(any(q[0]==0x49 and learned_skill(q)==newskill for q in rows) and bytes([0x46])+sp.to_bytes(2,'little') in rows
                and any(q[0]==0xbe and gold_update(q)==after_gp for q in rows)
                and any(q[0]==0xa7 and npc_dialog(q)['npc']==n['id'] for q in rows),'Actual49/46/BE/A7 missing')
        dialog=s['npc_session']['dialog'];require(dialog and dialog['request_id']==request_id and dialog['npc']==n['id'] and dialog['resource']==267
                and dialog['revision']==candidate['revision']+1 and not s['npc_session']['pending'] and not s['npc_session']['uncertain'],'Learning A7 binding missing')
        x.report.setdefault('learning_receipts',[]).append(deepcopy(op));x.shot('learning-'+str(skill)+'-confirmed')
        p.wait_for_function('() => window.skillLearningUI.operation?.status==="confirmed" && !window.skillLearningUI.busy && !window.npcUI.busy')
        x.click('#npc-close','/api/npc/close',dict(epoch=entry,request_id=request_id));s=x.wait(lambda s:s['epoch']!=entry or s['npc_session']['dialog'] is None);check(s)
    if counter:
        posted=len(x.report['requests']); p.reload(wait_until='domcontentloaded')
        p.wait_for_function('() => window.worldPreview?.live && window.skillLearningUI && window.npcUI')
        s=x.wait(lambda q:complete(q) and q['epoch']==entry)
        p.wait_for_function('rid => window.skillLearningUI.operation?.request_id===rid && window.skillLearningUI.operation?.status==="confirmed" && !window.skillLearningUI.busy',arg=request_id)
        require(len(x.report['requests'])==posted,'Hard refresh sent POST');check(s)
        x.snapshot('counter_learning_reloaded',s);x.report['counter_learning_reload_zero_POST']=True
    x.snapshot('before_recovery',s);posted=len(x.report['requests'])
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>window.worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);assert_target_assets(reference,s,tuple(learned));send_budget(counts,s,recovered=True)
    require(len(x.report['requests'])==posted+1,'Recovery replayed requests')
    if guard is not None:
        x.report['counter_learning_recovered_proof']=guard.observe(s,counter_rows(),x.report['requests'])
    x.snapshot('recovered',s);x.shot('learning-recovered')
    x.report.update(recovery_verified=True,protected_assets_verified=True,learning_cancel_zero_POST=True)
    x.close();require(not x.report['errors'],'Browser errors recorded');require(source_hashes(x.extra_sources)==x.source,'Source changed')
    x.report.update(status='passed',source_hashes_stable=True);x.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--output'); parser.add_argument('--gateway-pid', type=int)
    parser.add_argument('--learn-targets',choices=('3','7','4','8','4,8'),help='Only learn reviewed target skills at level0; no allocation/cast')
    args = parser.parse_args(); require(args.execute and args.output and args.gateway_pid and args.gateway_pid > 0, 'Explicit root-owned execution required')
    out = (ROOT / args.output).resolve(); require(out.is_relative_to(ROOT / 'var'), 'New var output required'); out.mkdir(exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, gateway_pid_attested=args.gateway_pid,
                  source_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  historical_evidence_sha256=BASELINE_SHA, ended_offline=False,
                  capture_note='Non-authentication RX; 49/47/4A undefined row tails and 99 undefined final2 bytes redacted by gateway with metadata; no outgoing98 identity captured',
                  limits=['One skill2 learning/level1 example only; no whole-family live claim', 'Completed-action recovery; no partial cut or SQL save',
                          'No rejection, effect replacement, Windows parity or other skill visuals claimed'])
    if args.learn_targets:
        report.update(historical_evidence_sha256=None,learning_targets=[int(k) for k in args.learn_targets.split(',')],limits=['Only level0 target learning; no upgrade or cast', 'Completed-action recovery; no partial cut or selected SQL save', 'Original MYD learning fields not decoded; deployed named configuration and original generic code used'])
    counter_extra=()
    if args.learn_targets in ('3','7'):
        from counter_learning_assets import EXTRA as counter_extra
        if args.learn_targets=='7':counter_extra=counter_extra+('tests/unit/test_counter_learning_seven.py',)
        report['limits']=[('Only skill3 level0 learning; no allocation/cast or skill7' if args.learn_targets=='3' else 'Only skill7 level0 learning; no allocation/cast or other learning'), 'No partial-cut/Windows/SQL claim; full raw pocket proof and exact inventory durations', 'T700 original fields and T703 observed current learning configuration']
    raw = ROOT / 'var/transition-packets.ndjson'; offset = raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)
        report['browser'] = browser.version
        x = OwnedSession(browser.new_page(viewport={'width':1440, 'height':1050}), out, report, extra_sources=EXTRA_SOURCES+(counter_extra if args.learn_targets in ('3','7') else TARGET_SOURCES if args.learn_targets else ()))
        try:
            if args.learn_targets:run_target_learning(x,raw,tuple(int(k) for k in args.learn_targets.split(',')))
            else:run(x,raw)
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
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')}, ensure_ascii=False))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__': raise SystemExit(main())
