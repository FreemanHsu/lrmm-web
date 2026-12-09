"""Finite normal UI return/learn9|10/allocate5/cast9|10; root opt-in only.

Import/help are offline. Fresh login is the only baseline. Unknown stops without
retry; raw99 tail never proves damage. No mutation on import.
"""
import argparse
import base64
import binascii
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
import time

from live_owned_session import ROOT, ORIGIN, OwnedSession, require, source_hashes, npc
from test_return_scroll_live import after_source, check_counts, owner_motion, proofs as return_proofs
from test_pet_target_live import read_rows, safe_rows
from test_pet_heal_live import complete, writes
from test_fireball_live import walk, approach_visible_monster, monster_visible, INTERIOR_PARTY

sys.path.insert(0, str(ROOT / 'gateway'))
from return_scroll_profiles import ordinary_return_scroll
from owner_weaken_profiles import profile
from owner_bind_profiles import profile as bind_profile
from skill_allocation import allocation_result
from skill_learning import learned_skill
from skill_cast import skill_alarm
from npc import npc_dialog
from shop import gold_update
from owner_motion_envelope import motion_envelope
sys.path.pop(0)

CHARACTER = 'arlen1707'
PATHS = dict(returned='/api/inventory/use-return-scroll', learned='/api/skills/learn',
             allocated='/api/skills/allocate', cast='/api/skill/owner-weaken')
EXTRA = (__file__, 'tests/browser/owner_weaken_assets.py',
         'tests/browser/test_return_scroll_live.py', 'tests/browser/test_pet_target_live.py',
         'tests/browser/test_pet_heal_live.py', 'tests/browser/test_fireball_live.py',
         'tests/browser/test_area_stun_live.py', 'tests/browser/test_self_effect_family_live.py',
         'tests/unit/test_owner_weaken_live_driver.py',
         'tests/unit/test_owner_motion_live_driver.py',
         'tests/unit/test_owner_weaken_moving_target_live_driver.py',
         'gateway/owner_motion_envelope.py', 'gateway/owner_motion_commands.py',
         'web/owner-motion-envelope.js', 'web/world-player.js', 'web/monster-stun-ui.js',
         'docs/tasks/T974-motion-live-driver.md',
         'tests/unit/test_owner_weaken_assets.py',
         'docs/evidence/t937-weaken-configuration/profiles.json',
         'docs/evidence/t949-bind-configuration/profiles.json')


def skill_mode(skill=9):
    """Two explicit fixed modes; no fallback from unknown skill to weaken."""
    require(type(skill) is int and skill in (9, 10), 'Only owner skill9/10 supported')
    if skill == 9:
        return dict(skill=9, kind='owner_weaken', capability='owner_weaken_capability',
                    ui='ownerWeakenUI', prefix='owner-weaken', label='weaken',
                    menu=(1, 3, 22), profile=profile(1), output='t937-weaken-actual')
    return dict(skill=10, kind='owner_bind', capability='owner_bind_capability',
                ui='ownerBindUI', prefix='owner-bind', label='bind',
                menu=(1, 3, 23), profile=bind_profile(1), output='t954-bind-actual')


def ready(s):
    return complete(s) and (s.get('world') or {}).get('synthesis_techniques_complete') is True


def current(s, epoch=None):
    require(ready(s) and s['world']['player']['name'] == CHARACTER
            and s['world']['player']['type'] == 0 and s['world']['player']['hp'] > 0,
            'Fresh complete living owned character required')
    require(epoch is None or s['epoch'] == epoch, 'Unexpected entry; stop business')
    require(s['pending'] is None and not s['world']['combat']['target']
            and not s['world']['pickup_pending'], 'Idle owned operation context required')


def terminal(s, key, rid):
    op = ((s.get('world') or {}).get('skill_operation') if key == 'cast' else
          (s.get('skill_learning') or {}).get('operation') if key == 'learned' else
          s.get('skill_allocation_operation') if key == 'allocated' else s.get('return_scroll_operation')) or {}
    return op.get('request_id') == rid and op.get('status') in ('confirmed', 'rejected', 'unconfirmed', 'conflict')


def received(rows, epoch):
    return [bytes.fromhex(r['data']) for r in safe_rows(rows) if r['epoch'] == epoch]


def return_receipt(before, after, item, rid, proof):
    """Arlen identity check; old shared verify_receipt is slot2-only."""
    op = after['return_scroll_operation']; to = op.get('to') or {}
    require(op.get('status') == 'confirmed' and not op.get('prior_session'), 'Return unknown; no retry')
    require(op['kind'] == 'use_return_scroll' and op['request_id'] == rid and op['epoch'] == before['epoch']
            and op['character'] == CHARACTER and op['source_slot'] == 1 and op['item'] == item
            and op['profile_id'] == 'ordinary-return-scroll-8593-v1'
            and op['from'] == dict(map=before['world']['map'], cell=owner_motion(before)['cell'])
            and op['expected_after'] == {'source': after_source(item)}, 'Return intent differs')
    require(after['epoch'] > before['epoch'] and to == dict(epoch=after['epoch'], map=after['world']['map'],
            cell=after['world']['player']['cell']), 'Return must have normal new entry')
    require(op['observed'] == dict(source85=bool(proof['source85']), transition=True, entry_inventory=True)
            and op['consumption_evidence'] == ('source85_and_entry_inventory' if proof['source85'] else 'normal_entry_inventory'),
            'Return observation differs')
    require(len(proof['transitionB0']) == len(proof['entry66']) == len(proof['inventory68']) == 1
            and not proof['source85_conflicts'], 'Unique B0/66/68 proof required')
    e = proof['entry66'][0]
    require(e['character'] == CHARACTER and e['map'] == to['map'] and e['cell'] == to['cell']
            and proof['inventory68'][0]['inventory'] == after['world']['inventory']
            and after['world']['inventory']['pocket'].get('1') == after_source(item), 'Raw return identity/assets differ')
    check_counts(before, after)


def learning_candidate(s, skill=9):
    skill_mode(skill)
    n = npc(s, 256, near=True); w = s['world']; dialog = s['npc_session']['dialog']
    candidate = dict(epoch=s['epoch'], npc_key=n['key'], expected_resource=256,
                     revision=dialog['revision'], skill=skill,
                     expected=dict(gold=w['player']['gold'], skill_points=w['skill_points'], skills=deepcopy(w['skills'])),
                     cost=dict(gold=70000, skill_points=0))
    require(s['skill_learning']['candidate'] == candidate and w['map'] == '057'
            and sum(o['id'] == 202 for o in dialog['options']) == 1, f'Exact advanced{skill} candidate required')
    return candidate


def learning_receipt(s, candidate, rid, rows, skill=9):
    skill_mode(skill)
    require(candidate['skill'] == skill, 'Learning skill differs from selected mode')
    op = s['skill_learning']['operation']; expected = candidate['expected']
    learned = dict(skill=skill, level=0, allocated_sp=0)
    observed = dict(gold=expected['gold']-70000, skill_points=expected['skill_points'], skill=learned)
    require(op.get('status') == 'confirmed' and not op.get('prior_session') and op['request_id'] == rid
            and op['epoch'] == candidate['epoch'] and op['skill'] == skill and op['expected'] == expected
            and op['observed'] == observed, 'Learning unknown/incomplete; no retry')
    packets = received(rows, candidate['epoch']); n = npc(s, 256, near=True); d = s['npc_session']['dialog']
    require(any(b[0] == 0x49 and learned_skill(b) == learned for b in packets)
            and b'\x46' + expected['skill_points'].to_bytes(2, 'little') in packets
            and any(b[0] == 0xbe and gold_update(b) == observed['gold'] for b in packets)
            and any(b[0] == 0xa7 and npc_dialog(b)['npc'] == n['id'] for b in packets), 'Actual49/46/BE/A7 missing')
    require(d and d['request_id'] == rid and d['npc'] == n['id'] and d['resource'] == 256
            and d['revision'] == candidate['revision']+1 and not s['npc_session']['pending']
            and not s['npc_session']['uncertain'], 'Learning A7 context differs')
    return deepcopy(op)


def allocation_intent(s, skill=9):
    skill_mode(skill)
    require([v for v in s['world']['skills'] if v['skill'] == skill] == [dict(skill=skill, level=0, allocated_sp=0)]
            and s['world']['skill_points'] >= 5
            and s['skill_allocation_capabilities']['skills'][str(skill)] == dict(skill=skill, max_level=5, thresholds=[5,15,25,40,55]),
            'Fresh learned0/current allocation profile required')
    return dict(epoch=s['epoch'], skill=skill, points=5,
                expected=dict(level=0, allocated_sp=0, skill_points=s['world']['skill_points']))


def allocation_receipt(s, body, rid, rows, skill=9):
    skill_mode(skill)
    require(body['skill'] == skill, 'Allocation skill differs from selected mode')
    op = s['skill_allocation_operation']; remaining = body['expected']['skill_points']-5
    result = dict(status=0, success=[dict(skill=skill, level=1, allocated_sp=5)], failure=[])
    require(op.get('status') == 'confirmed' and not op.get('prior_session') and op['request_id'] == rid
            and op['epoch'] == body['epoch'] and op['kind'] == 'allocate_skill_sp'
            and all(op[k] == body[k] for k in ('skill','points','expected'))
            and op['observed'] == dict(skill_points=remaining, result=result), 'Allocation unknown/incomplete; no retry')
    packets = received(rows, body['epoch'])
    require(b'\x46' + remaining.to_bytes(2,'little') in packets
            and any(b[0] == 0x47 and allocation_result(b) == result for b in packets), 'Actual46/47 missing')
    return deepcopy(op)


def moving_owner(s):
    """Read current server projection; this is never an HTTP proof payload."""
    current(s)
    owners=[m for m in s['latest'] if m.get('slot')==0]
    require(len(owners)==1, 'One current owner motion required')
    owner=owners[0]; proof=s['world'].get('owner_motion_eligibility') or {}
    collision=s['world'].get('map_collision') or {}
    require(owner.get('position_valid') is True and not owner.get('position_requires_resync')
            and type(owner.get('generation')) is int and owner['generation']==0
            and owner.get('cell')!=owner.get('target')
            and type(owner.get('motion_revision')) is int and owner['motion_revision']>0,
            'Current nonstationary wire owner required')
    require(proof.get('confirmed') is True and proof.get('kind')=='move'
            and type(proof.get('epoch')) is int and type(proof.get('motion_revision')) is int
            and type(proof.get('generation')) is int and proof['generation']>0
            and proof.get('epoch')==s['epoch'] and proof.get('motion_revision')==owner['motion_revision']
            and proof.get('target')==owner['target']
            and type(proof.get('entry_generation')) is int and proof['entry_generation']>0,
            'Current confirmed owner motion command required')
    require(collision.get('status')=='active' and collision.get('epoch')==s['epoch']
            and collision.get('entry_generation')==proof['entry_generation']
            and collision.get('map')==s['world']['map']
            and type(collision.get('revision')) is int and collision['revision']>=0
            and type(collision.get('map_sha256')) is str and len(collision['map_sha256'])==64
            and collision.get('width')==256 and collision.get('height')==256,
            'Current complete collision projection required')
    try:
        flags=base64.b64decode(collision['flags_b64'],validate=True)
        metadata=base64.b64decode(collision['metadata_b64'],validate=True)
    except (KeyError, ValueError, TypeError, binascii.Error):
        raise AssertionError('Current complete collision grids required') from None
    require(len(flags)==65536 and len(metadata)==131072, 'Current complete collision grids required')
    attrs=[int.from_bytes(metadata[i:i+2],'little') for i in range(0,len(metadata),2)]
    return owner, flags, attrs


def reported_cell(value):
    return (type(value) is list and len(value)==2
            and all(type(v) is int and 0 <= v <= 255 for v in value))


def cast_intent(s, skill=9, *, moving=False, moving_target=False):
    mode = skill_mode(skill)
    require(not moving_target or skill==9 and not moving, 'Moving target requires stationary owner skill9')
    current(s)
    require(s.get(mode['capability']) == mode['profile']
            and [v for v in s['world']['skills'] if v['skill'] == skill] == [dict(skill=skill, level=1, allocated_sp=5)]
            and s['world']['player']['stats'][11] >= 40, f'Fresh learned{skill}lv1/capability/MP required')
    owner, flags, attrs = moving_owner(s) if moving else (owner_motion(s), None, None)
    if moving_target:
        require(reported_cell(owner.get('cell')) and reported_cell(owner.get('target')),
                'Strict reported owner C/T required')
    candidates = []
    for e in s['world']['entities'].values():
        if moving_target and (any(type(e.get(k)) is not int for k in ('id','resource','entry_generation'))
                or not 0<e['resource']<=65535 or not 0<e['entry_generation']<=2**53-1): continue
        if (e.get('kind') != 4 or e.get('key') != '4:'+str(e.get('id')) or not 0 <= e['id'] <= 1023
                or e.get('status') == 1 or e.get('hp',0) <= 0 or e.get('entry_generation',0) <= 0): continue
        if moving_target:
            if (not reported_cell(e.get('cell')) or not reported_cell(e.get('target'))
                    or e['cell']==e['target']
                    or max(abs(a-b) for a,b in zip(owner['cell'],e['target']))>8): continue
        elif ('target' in e and e['cell'] != e['target']) or ('target' not in e and 'deadline' in e): continue
        if skill == 9 and (type(e.get('motion_revision')) is not int or not 0 <= e['motion_revision'] <= 2**53-1): continue
        distance = max(abs(a-b) for a,b in zip(owner['cell'], e['cell']))
        if distance <= 8 and (not moving or motion_envelope(owner,e['cell'],flags,attrs,256,256)):
            candidates.append((distance, e['id'], e))
    require(candidates, NO_MOVING_TARGET if moving_target else 'No fresh stationary monster in range; no cast')
    target = min(candidates, key=lambda r:r[:2])[2]
    expected = dict(skill=skill, level=1, mp=s['world']['player']['stats'][11])
    if skill == 9: expected['target_motion_revision'] = target['motion_revision']
    return dict(epoch=s['epoch'], expected=expected,
                target={k: target[k] for k in ('key','resource','entry_generation')})


def cast_receipt(s, body, rid, rows, skill=9):
    mode = skill_mode(skill)
    require(body['expected']['skill'] == skill and body['expected']['level'] == 1,
            'Cast skill/level differs from selected mode')
    op = s['world']['skill_operation']; target = body['target']; before = body['expected']['mp']
    require(op.get('status') == 'confirmed' and not op.get('prior_session') and op['kind'] == mode['kind']
            and op['request_id'] == rid and op['epoch'] == body['epoch'] and op['skill'] == skill and op['level'] == 1
            and op['target'] == target and op['expected'] == dict(mp=before,cost=40)
            and op.get('raw_result') == 1 and op['mp_observed'] and op['success_observed'], 'Cast unknown/incomplete; no retry')
    alarms, debits, updates = [], [], []; last = before
    for b in received(rows, body['epoch']):
        if b[0] == 0x99:
            a = skill_alarm(b)
            if (a['caster_kind'], a['target_kind'], a['target_id'], a['skill']) == (3,4,int(target['key'][2:]),skill): alarms.append(a)
        value = (int.from_bytes(b[3:5], 'little') if len(b)==5 and b[:3]==b'\xbd\x03\x0b' else
                 int.from_bytes(b[24:26], 'little') if len(b)==31 and b[:2]==b'\xbc\x03' else None)
        if value is not None:
            update = dict(before=last, after=value, packet=b.hex()); updates.append(update)
            if last-value == 40: debits.append(update)
            last = value
    require(alarms and all(a['raw_result'] == 1 for a in alarms) and len(debits) == 1,
            'Matching actual99 and unique adjacent40MP required')
    return dict(receipt=deepcopy(op), alarms99=alarms, adjacent_mp_debits=debits, owner_mp_updates=updates,
                exact_initial_debit=debits[0]['before'] == before and debits[0]['after'] == before-40)


def reviewed_assets(report, cast_proof=None):
    """Root-authorized narrow rules; preserve all helper review observations."""
    require(report['safe'] and not report['protected_differences'], 'Protected assets changed; root review required')
    approved = []
    for reason in report['requires_root_review']:
        if reason == 'cross_entry_pet_equipment_seconds':
            require(report['pet_equipment_timers'], 'Missing strictly checked timer evidence')
        elif reason == 'owner:owner_cast_mp_requires_root_review':
            changes = [v for v in report['vitals'] if v['actor']=='owner' and v['index']==11]
            require(cast_proof and cast_proof['exact_initial_debit'] and len(changes)==1
                    and changes[0]['before']-changes[0]['after']==40
                    and changes[0]['before']==cast_proof['adjacent_mp_debits'][0]['before']
                    and changes[0]['after']==cast_proof['adjacent_mp_debits'][0]['after'], 'MP change lacks exact same-cast review proof')
        else:
            raise AssertionError('Unapproved asset observation requires root review: '+reason)
        approved.append(reason)
    return approved


class Flow:
    def __init__(self, x, initial, *, prepared=False, skill=9, moving=False, moving_target=False):
        require(not moving or prepared, 'Moving observation requires prepared mode')
        validate_mode(prepared=prepared,skill=skill,moving=moving,moving_target=moving_target)
        self.moving_target=moving_target
        self.target_deadline=None
        self.mode = skill_mode(skill); self.skill = skill
        self.paths = dict(PATHS, cast='/api/skill/'+self.mode['prefix'])
        self.prepared=prepared
        self.moving=moving; self.started=time.monotonic()
        self.motion_request_at=len(x.report['requests'])
        self.x = x; self.initial = deepcopy(initial); self.previous = deepcopy(initial)
        self.stages = {k: False for k in PATHS}; self.attempted = set()
        self.anchor(initial)

    def anchor(self, state):
        self.epoch = state['epoch']; self.counts = writes(state); self.request_at = len(self.x.report['requests'])

    def check(self, s, label, *, cast_proof=None, cross_entry=False):
        if self.moving: self.moving_limits()
        sys.path.insert(0, str(ROOT / 'gateway'))
        try:
            from owner_weaken_assets import check
        finally:
            sys.path.pop(0)
        current(s, None if cross_entry else self.epoch)
        require(not self.x.report['errors'], 'Browser/guard error; stop')
        report = check(self.initial, self.previous, s, **self.stages, prepared=self.prepared, skill=self.skill)
        row = dict(step=label, report=report, auto_review=[])
        self.x.report.setdefault('asset_checks', []).append(row); self.x.save()
        row['auto_review'] = reviewed_assets(report, cast_proof); self.x.save()
        self.previous = deepcopy(s)
        return s

    def budget(self, s, *, handoff=False):
        if self.moving: self.moving_limits()
        require(s['epoch'] > self.epoch if handoff else s['epoch'] == self.epoch,
                'Unexpected entry while checking writes')
        expected = deepcopy(self.counts)
        codes = {'/api/move':0x72, '/api/npc/open':0xa6, '/api/npc/select':0xa6,
                 self.paths['learned']:0xa6, self.paths['allocated']:0x48, self.paths['cast']:0x98}
        for request in self.x.report['requests'][self.request_at:]:
            path = request['path']
            require(not self.moving_target or path==self.paths['cast'],
                    'Moving target prepared forbids all other business')
            require(not self.moving or path in ('/api/move',self.paths['cast']),
                    'Moving prepared mode forbids other business')
            require(path in codes or path == '/api/npc/close', 'Unexpected business path')
            if path in codes:
                key = 'zone:send:'+str(codes[path]); expected[key] = expected.get(key,0)+1
        if handoff:
            expected['zone:send:105'] = expected.get('zone:send:105',0)+1
            # Same normal B0 cumulative-counter policy as return check_counts.
            delta = writes(s).get('zone:send:100',0)-expected.get('zone:send:100',0)
            require(delta in (0,1), 'Unexpected extra zone connect')
            if delta: expected['zone:send:100'] = expected.get('zone:send:100',0)+1
        if self.moving_target:
            require(sum(r['path']==self.paths['cast'] for r in self.x.report['requests'][self.request_at:])<=1,
                    'Moving target allows at most one cast')
        require(writes(s) == expected, 'Unexpected Zone send or business replay')

    def target_remaining(self):
        require(self.moving_target and self.target_deadline is not None,
                'Moving target observation window not started')
        remaining=self.target_deadline-time.monotonic()
        require(remaining>0, 'Moving target 30-second observation window exhausted')
        return remaining

    def moving_limits(self, *, before_move=False):
        moves=sum(r['path']=='/api/move' for r in self.x.report['requests'][self.motion_request_at:])
        require(moves < 140 if before_move else moves <= 140, 'Moving prepared movement budget exhausted')
        require(time.monotonic()-self.started<=1800, 'Moving prepared time budget exhausted')

    def once(self, stage, selector, body):
        if self.moving: self.moving_limits()
        if self.moving_target: self.target_remaining()
        require(stage in PATHS and stage not in self.attempted and not self.stages[stage], 'Lifetime operation already attempted')
        require(not self.prepared or stage=='cast','Prepared mode forbids return/learn/allocation')
        predecessor = {'learned':'returned','allocated':'learned','cast':'allocated'}.get(stage)
        require(not predecessor or self.stages[predecessor] or stage=='cast' and self.prepared or
                stage == 'learned' and self.initial['world']['map'] == '057'
                and 'returned' not in self.attempted, 'Previous stage not confirmed')
        self.attempted.add(stage)  # reserve even if click/HTTP fails
        self.x.report['attempted'] = sorted(self.attempted); self.x.save()
        self.x.click(selector, self.paths[stage], body, fresh=True)
        return self.x.report['requests'][-1]['body']['request_id']

    def confirmed(self, stage, s, proof):
        self.x.report.setdefault('receipts', {})[stage] = deepcopy(proof)
        self.stages[stage] = True; self.x.report['stages'] = deepcopy(self.stages); self.x.save()
        self.check(s, stage+'_assets', cast_proof=proof if stage=='cast' else None, cross_entry=stage=='returned')


def cancel_preview(x, open_preview, cancel, label):
    count = len(x.report['requests']); before = writes(x.state())
    open_preview(); x.shot(label); x.page.locator(cancel).click()
    require(len(x.report['requests']) == count and writes(x.state()) == before, 'Preview/cancel sent a command')
    x.report.setdefault('zero_post_cancels', []).append(label); x.save()


def checked_walk(x, flow, goal, **options):
    """Check assets and send budget before EVERY existing normal walk segment."""
    class Checked:
        def __getattr__(self, key): return getattr(x,key)
        def write(self, *args, **kwargs):
            s=flow.check(x.snapshot('before_walk_segment'),'before_walk_segment'); flow.budget(s)
            if flow.moving is True: flow.moving_limits(before_move=True)
            return x.write(*args, **kwargs)
        def snapshot(self, label, state=None):
            s=x.snapshot(label,state)
            if ready(s) and s['epoch']==flow.epoch:
                flow.check(s,label+'_assets'); flow.budget(s)
            return s
    s=walk(Checked(),goal,**options)
    handoff=s['epoch']!=flow.epoch
    flow.check(s,'walk_complete',cross_entry=handoff); flow.budget(s,handoff=handoff)
    if handoff: flow.anchor(s)
    return s


def recover_and_relogin(x, flow):
    s = flow.check(x.snapshot('before_recovery'), 'before_recovery'); flow.budget(s)
    entry = s['epoch']; count = len(x.report['requests'])
    x.write('/api/resync', dict(epoch=entry), lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s = x.wait(lambda s: ready(s) and s['epoch'] > entry, timeout=60); x.snapshot('recovered',s)
    require(writes(s) == {'zone:send:100':1,'zone:send:105':1} and len(x.report['requests'])==count+1, 'Recovery replayed business')
    flow.check(s,'recovery_assets',cross_entry=True); x.shot('recovered'); x.close()
    x.report.setdefault('completed_logouts',[]).append(deepcopy(x.report['terminal_state'])); x.save()
    x.select_owned_character(0,CHARACTER,label='relogin'); s=x.wait(ready); x.snapshot('relogged',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1}, 'Relog replayed business')
    flow.check(s,'relogin_assets',cross_entry=True); x.shot('relogged')
    flow.check(x.snapshot('final_assets'),'final_assets',cross_entry=True); x.close()
    x.report['completed_recovery_no_replay']=True; x.save()


def validate_mode(*, prepared=False, stationary_only=False, moving=False, moving_target=False, skill=9, stop_after='cast'):
    require(not moving_target or prepared and skill==9 and not moving and not stationary_only and stop_after=='cast',
            'Moving target prepared requires --prepared-cast --skill 9 --stop-after cast and no other motion mode')
    require(not moving or prepared and not stationary_only and stop_after=='cast',
            'Moving prepared requires --prepared-cast, cast stage and no --stationary-only')


def run(x, raw, *, stop_after='cast', prepared=False, stationary_only=False, skill=9, no_return=False, moving=False, moving_target=False):
    validate_mode(prepared=prepared,stationary_only=stationary_only,moving=moving,moving_target=moving_target,skill=skill,stop_after=stop_after)
    mode=skill_mode(skill)
    p=x.page; require(raw.exists(),'Existing sanitized RX capture required')
    p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('!!window.returnScrollUI && !!window.skillLearningUI && !!window.skillAllocationUI && !!window.'+mode['ui'])
    x.select_owned_character(0,CHARACTER); s=x.wait(ready); x.snapshot('fresh_entry',s)
    require(not no_return or prepared or s['world']['map']=='057',
            'Return already completed: fresh057 required; do not consume another scroll')
    flow=Flow(x,s,prepared=prepared,skill=skill,moving=moving,moving_target=moving_target); flow.check(s,'fresh_assets'); owner_motion(s)
    if prepared:
        x.report['prepared_cast_only']=True;x.report['moving_prepared']=moving;x.report['moving_target_prepared']=moving_target;x.save()
        return cast_and_recover(x,flow,s,raw,stationary_only=stationary_only)
    if s['world']['map'] != '057':
        item=deepcopy(s['world']['inventory']['pocket']['1']); cap=ordinary_return_scroll(item,1)
        require(cap is not None and s['return_scroll_capabilities']=={'profiles':[cap]},'Fresh ordinary8593 slot1 capability required')
        x.panel('bag')
        def preview_return():
            p.locator('#bag-grid [data-slot="1"]').click(); p.locator('#inventory-use-return-scroll').click()
        cancel_preview(x,preview_return,'#return-scroll-cancel','return-preview')
        before=flow.check(x.snapshot('before_return'),'before_return'); flow.budget(before)
        require(before['world']['inventory']['pocket']['1']==item,'Return source changed')
        preview_return(); offset=raw.stat().st_size
        rid=flow.once('returned','#return-scroll-confirm',dict(epoch=before['epoch'],source_slot=1,expected=item))
        s=x.wait(lambda s:terminal(s,'returned',rid),timeout=45); x.snapshot('return_result',s)
        proof=return_proofs(read_rows(raw,offset),before['epoch'],s['epoch'],item)
        x.report['return_raw_proof']=proof; x.save(); return_receipt(before,s,item,rid,proof)
        flow.confirmed('returned',s,dict(operation=s['return_scroll_operation'],raw=proof)); flow.anchor(s); x.shot('returned')
        if s['world']['map'] != '057':
            x.report['status']='confirmed_return_destination_not_057'; x.save(); return
    else:
        x.report['return_skipped'] = 'Fresh complete057 entry; no return item needed or resent'
        x.save()
    # Existing bounded normal-party movement; NPC coordinates are planning hints.
    s=checked_walk(x,flow,[85,118],limit=24,stop_when=near_npc,allow_collision_replan=True,collision_replan_limit=16)
    flow.check(s,'near_npc'); flow.budget(s); npc(s,256,near=True); x.shot('near-choice-mirror')
    s=x.npc_menu(256,mode['menu'],lambda state,menus:(flow.check(state,'npc_menu_'+str(menus)),flow.budget(state)))
    candidate=learning_candidate(s,skill)
    p.wait_for_function(f'!skillLearningUI.busy && skillLearningUI.candidate?.skill==={skill}')
    open_learning=lambda:p.locator('#npc-options [data-choice="202"]').click()
    cancel_preview(x,open_learning,'#skill-learning-cancel','learning-preview')
    s=flow.check(x.snapshot('before_learning'),'before_learning'); flow.budget(s)
    require(learning_candidate(s,skill)==candidate,'Learning candidate changed'); open_learning(); offset=raw.stat().st_size
    rid=flow.once('learned','#skill-learning-confirm',{k:v for k,v in candidate.items() if k!='cost'})
    s=x.wait(lambda s:s['epoch']!=flow.epoch or terminal(s,'learned',rid)); x.snapshot('learning_result',s); current(s,flow.epoch)
    proof=learning_receipt(s,candidate,rid,read_rows(raw,offset),skill); flow.confirmed('learned',s,proof); flow.budget(s); x.shot(f'learned{skill}')
    p.wait_for_function('skillLearningUI.operation?.status==="confirmed" && !skillLearningUI.busy && !npcUI.busy')
    x.click('#npc-close','/api/npc/close',dict(epoch=s['epoch'],request_id=rid))
    s=x.wait(lambda s:s['epoch']!=flow.epoch or s['npc_session']['dialog'] is None); flow.check(s,'closed_npc'); flow.budget(s)
    x.panel('skills'); p.locator('#skill-allocation-select').select_option(str(skill)); p.locator('#skill-allocation-points').fill('5')
    s=flow.check(x.snapshot('before_allocation'),'before_allocation'); body=allocation_intent(s,skill); offset=raw.stat().st_size
    rid=flow.once('allocated','#skill-allocation-confirm',body)
    s=x.wait(lambda s:s['epoch']!=flow.epoch or terminal(s,'allocated',rid)); x.snapshot('allocation_result',s); current(s,flow.epoch)
    proof=allocation_receipt(s,body,rid,read_rows(raw,offset),skill); flow.confirmed('allocated',s,proof); flow.budget(s); x.shot(f'allocated{skill}-level1')
    if stop_after=='allocation':
        recover_and_relogin(x,flow); x.report['status']='learning_allocation_verified_cast_not_attempted'; x.save(); return
    return cast_and_recover(x,flow,s,raw)

NO_MOVING_TARGET = 'No fresh moving monster within both conservative endpoints; no cast'
NO_TARGET = 'No fresh stationary monster in range; no cast'
NO_STATIONARY_OWNER = 'Fresh stationary owner required'


def target_selection_error(s, skill=9):
    try: cast_intent(s,skill)
    except AssertionError as error:
        if str(error) not in (NO_TARGET, NO_STATIONARY_OWNER): raise
        return str(error)
    return None


def recover_target_position(x, flow):
    """One normal recovery, with complete protected assets before re-anchoring."""
    s=flow.check(x.snapshot('before_target_recovery'),'before_target_recovery'); flow.budget(s)
    epoch=s['epoch']; map_id=s['world']['map']; count=len(x.report['requests'])
    x.write('/api/resync',dict(epoch=epoch),lambda:x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',epoch))
    s=x.wait(lambda s:ready(s) and s['epoch']>epoch,timeout=60)
    x.snapshot('stationary_target_entry',s)
    require(s['world']['map']==map_id and writes(s)=={'zone:send:100':1,'zone:send:105':1}
            and len(x.report['requests'])==count+1,'Target recovery changed map or replayed business')
    flow.check(s,'target_recovery_assets',cross_entry=True)
    flow.anchor(s)
    return s


def prepare_cast_target(x, flow, *, stationary_only=False, skill=9):
    """Fresh selection, optional town exit, one current-entity approach; no cast."""
    s=flow.check(x.snapshot('fresh_cast_target'),'fresh_cast_target'); flow.budget(s)
    require(writes(s).get('zone:send:152',0)==0,'Unexpected cast before target')
    error=target_selection_error(s,skill)
    if error is None: return s
    if stationary_only:
        # A normal arrival need not emit a final stationary75 (T039).
        # One fresh observation window avoids repeating approach/resync when
        # recovery has an unresolved pet-vital difference. No fabricated stop.
        def stationary_target(state):
            if not ready(state): return False
            flow.check(state,'stationary_wait_assets'); flow.budget(state)
            return target_selection_error(state,skill) is None
        return x.wait(stationary_target,timeout=30)
    if s['world']['map']=='057':
        # This verified exit belongs only to fresh057, never to current003.
        s=checked_walk(x,flow,[180,84],transition='003',limit=32,
                       allow_collision_replan=True,collision_replan_limit=16)
        error=target_selection_error(s,skill)
    if error==NO_STATIONARY_OWNER:
        s=recover_target_position(x,flow)
        error=target_selection_error(s,skill)
    if error is None: return s
    require(error==NO_TARGET,'Fresh stationary owner required')
    if not monster_visible(s):
        # Entry readiness can precede current entity packets; wait, never survey
        # historical coordinates or accept an entity from the previous epoch.
        def visible(state):
            if not ready(state): return False
            flow.check(state,'target_visibility_assets'); flow.budget(state)
            return monster_visible(state)
        s=x.wait(visible,timeout=3)
        error=target_selection_error(s,skill)
        if error is None: return s
        require(error==NO_TARGET,'Fresh stationary owner required')
    s=approach_visible_monster(x,s,walker=lambda session,goal,**options:checked_walk(session,flow,goal,**options))
    # The normal movement may retain the reported start; never rewrite it.
    error=target_selection_error(s,skill)
    if error==NO_STATIONARY_OWNER:
        s=recover_target_position(x,flow)
    def selectable(state):
        if not ready(state): return False
        flow.check(state,'target_wait_assets'); flow.budget(state)
        return target_selection_error(state,skill) is None
    s=x.wait(selectable,timeout=10)
    flow.check(s,'current_target_assets'); flow.budget(s)
    cast_intent(s,skill)  # Re-select only the current entry; approach_hint is not an identity.
    return s


SHORT_MOTION_GOAL=r'''entities=>{
 const w=worldPreview,l=w.live,from=w.sim.player.cell;
 if(!l.ready||l.pending.size||[w.sim.player,...w.sim.pets].some(a=>a.action||a.route.length||a.segment))return null;
 const projection=w.liveWorld?.map_collision;if(!projection||!window.OwnerMotionEnvelope)return null;
 const current=entities.map(e=>{
  const m=w.liveWorld.entities?.[e.key];
  return m&&m.kind===4&&m.hp>0&&m.status!==1&&m.resource===e.resource&&m.entry_generation===e.entry_generation
   &&JSON.stringify(m.cell)===JSON.stringify(e.cell)
   &&(m.target?JSON.stringify(m.cell)===JSON.stringify(m.target):!Object.hasOwn(m,'deadline'))?m:null;
 }).filter(Boolean);
 if(!current.length)return null;
 const bytes=Uint8Array.from(atob(projection.metadata_b64),c=>c.charCodeAt(0));
 if(bytes.length!==131072)return null;
 const view=new DataView(bytes.buffer),attrs=Array.from({length:65536},(_,i)=>view.getUint16(i*2,true));
 // Sixteen current local offsets, at most sixteen current entities; no survey.
 for(const size of [1,2])for(const [dx,dy]of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[-1,1],[1,-1],[-1,-1]]){
  const goal={x:from.x+size*dx,y:from.y+size*dy};
  const plan=w.planMove(goal,{route:'astar',maxSteps:8,maxNativeSteps:9});
  if(plan.status!=='ok'||plan.shortened||plan.path.length<2||plan.path.length>3||!(__INTERIOR__)(w,plan))continue;
  const owner=plan.actors.find(a=>a.slot===0);
  if(!owner||owner.target[0]!==goal.x||owner.target[1]!==goal.y)continue;
  for(const e of current){
   if(window.OwnerMotionEnvelope.evaluate({cell:[from.x,from.y],target:owner.target},e.cell,w.nav.flags,attrs,256,256))
    return {cell:owner.target,key:e.key};
  }
 }return null;
}'''.replace('__INTERIOR__',INTERIOR_PARTY)

MOVING_UI_MATCH=r'''e=>{
 const w=worldPreview,l=w.live,u=l.motion.get(0),m=w.liveWorld?.entities?.[e.target.key];
 const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),c=l.collision?.current?.projection;
 return l.ready&&l.epoch===e.epoch&&!l.pending.size&&w.moveProgress()==='reached'
  &&u&&['cell','target','generation','motion_revision','position_valid'].every(k=>same(u[k],e.owner[k]))
  &&same(w.liveWorld.owner_motion_eligibility,e.proof)&&same(w.liveWorld.map_collision,e.collision)
  &&same(c,e.collision)&&m&&['key','kind','id','resource','entry_generation','cell','target','deadline','hp','status'].every(k=>same(m[k],e.target[k]))
  &&!!window[e.ui]?.v.ownerMotionEnvelope(u,m);
}'''


def moving_selection(x, flow, s):
    """Require this run's actual normal72 and current normal UI, never arrival."""
    flow.check(s,'moving_selection_assets'); flow.budget(s)
    body=cast_intent(s,flow.skill,moving=True)
    owner,_,_=moving_owner(s); proof=s['world']['owner_motion_eligibility']
    moves=[r for r in x.report['requests'][flow.motion_request_at:] if r['path']=='/api/move']
    require(moves and all(r.get('http_status')==200 for r in moves), 'This run needs a successful normal move')
    actors=moves[-1]['body']['actors']; issued=[a for a in actors if a.get('slot')==0]
    baseline=next(m for m in flow.initial['latest'] if m['slot']==0)
    old_proof=flow.initial['world'].get('owner_motion_eligibility') or {}
    require(moves[-1]['body']['epoch']==s['epoch'] and len(issued)==1
            and issued[0].get('generation')==owner['generation'] and issued[0].get('target')==owner['target']
            and owner['motion_revision']>baseline.get('motion_revision',0)
            and proof['generation']>old_proof.get('generation',0), 'Normal move/current wire attribution differs')
    target=s['world']['entities'][body['target']['key']]
    expected=dict(epoch=s['epoch'],owner=owner,proof=proof,collision=s['world']['map_collision'],target=target,ui=flow.mode['ui'])
    require(x.page.evaluate(MOVING_UI_MATCH,expected) is True, 'Current normal UI reached/envelope/collision required')
    x.report.setdefault('moving_selections',[]).append(dict(epoch=s['epoch'],owner=deepcopy(owner),
        command=deepcopy(proof),collision_revision=expected['collision']['revision'],target=deepcopy(body['target'])))
    x.save()
    return body


def prepare_moving_target(x, flow):
    """One existing approach plus one tiny normal segment, no pre-cast recovery."""
    require(flow.prepared and flow.moving, 'Explicit moving prepared flow required')
    s=flow.check(x.snapshot('fresh_moving_target'),'fresh_moving_target'); flow.budget(s)
    require(writes(s).get('zone:send:152',0)==0, 'Unexpected cast before target')
    error=target_selection_error(s,flow.skill)
    require(error in (None,NO_TARGET), 'Fresh stationary owner required')
    if not monster_visible(s):
        def visible(state):
            if not ready(state): return False
            flow.check(state,'moving_visibility_assets'); flow.budget(state)
            return monster_visible(state)
        s=x.wait(visible,timeout=3)
        error=target_selection_error(s,flow.skill)
        require(error in (None,NO_TARGET), 'Fresh stationary owner required')
    if error==NO_TARGET:
        s=approach_visible_monster(x,s,walker=lambda session,goal,**options:checked_walk(session,flow,goal,**options))
    # Even a fresh near target must follow an actual ordinary move in this run.
    # The planning cell is local only; selection below rechecks real wire C/T.
    s=flow.check(x.snapshot('before_short_motion'),'before_short_motion'); flow.budget(s)
    def short_goal(state):
        if not ready(state): return None
        flow.check(state,'short_motion_wait_assets'); flow.budget(state)
        entities=[e for e in state['world']['entities'].values() if e.get('kind')==4
                  and e.get('key')=='4:'+str(e.get('id')) and e.get('hp',0)>0 and e.get('status')!=1
                  and e.get('entry_generation',0)>0 and e.get('cell')==e.get('target',e.get('cell'))
                  and ('target' in e or 'deadline' not in e)]
        entities=sorted(entities,key=lambda e:e['id'])[:16]
        if not entities: return None
        candidate=x.page.evaluate(SHORT_MOTION_GOAL,entities)
        return candidate if type(candidate)is dict and candidate.get('key')in[e['key']for e in entities] else None
    goal=short_goal(s)
    if goal is None:
        # A nearby current monster can be moving at approach completion. Wait
        # read-only once; no extra approach, position recovery or skill request.
        selected={}
        def available(state):
            candidate=short_goal(state)
            if candidate is None:return False
            selected['goal']=candidate;return True
        s=x.wait(available,timeout=30)
        goal=selected.get('goal')
    require(type(goal)is dict, 'No bounded safe current short motion; no cast')
    x.snapshot('short_motion_ready',s)
    x.report['short_motion_hint']=goal;x.save()
    s=checked_walk(x,flow,goal['cell'],limit=2)
    moving_selection(x,flow,s)
    return s


def prepare_moving_target_observation(x, flow):
    """Both candidate selections share one read-only 30-second window."""
    require(flow.moving_target and flow.prepared and flow.skill==9, 'Explicit moving target mode required')
    if flow.target_deadline is None:
        flow.target_deadline=time.monotonic()+30
    def candidate(state):
        flow.target_remaining()
        # Do not wait through loss of current ownership/readiness.
        flow.check(state,'moving_target_observation_assets'); flow.budget(state)
        try: cast_intent(state,9,moving_target=True)
        except AssertionError as error:
            if str(error)==NO_MOVING_TARGET: return False
            raise
        return True
    state=x.state()
    return state if candidate(state) else x.wait(candidate,timeout=flow.target_remaining())


def moving_target_stamp(s, body):
    """Freeze whole target plus authoritative owner; exclude diagnostic receive time."""
    entity=deepcopy(s['world']['entities'][body['target']['key']])
    entity.pop('received_ms',None)
    owner=deepcopy(owner_motion(s)); owner.pop('received_ms',None)
    return dict(body=deepcopy(body),target=entity,owner=owner,
                owner_eligibility=deepcopy(s['world'].get('owner_motion_eligibility')))


def confirm_moving_target(x, flow, body, frozen):
    flow.target_remaining()
    s=x.snapshot('moving_target_before_confirm')
    flow.check(s,'moving_target_confirm_assets'); flow.budget(s)
    fresh=cast_intent(s,9,moving_target=True)
    require(fresh==body and moving_target_stamp(s,fresh)==frozen,
            'Moving target frozen preimage changed; no cast')
    require(x.page.evaluate("""b=>ownerWeakenUI.previewValid() &&
        ownerWeakenUI.preview.epoch===b.epoch && ownerWeakenUI.preview.mp===b.expected.mp &&
        ownerWeakenUI.preview.targetMotionRevision===b.expected.target_motion_revision &&
        ['key','resource','entry_generation'].every(k=>ownerWeakenUI.preview.target[k]===b.target[k])""",body) is True,
        'Moving target preview invalid; no cast')
    x.report['moving_target_confirmed_preimage']=deepcopy(frozen); x.save()


def cast_and_recover(x,flow,s,raw,*,stationary_only=False):
    skill=flow.skill; mode=flow.mode; prefix=mode['prefix']; ui=mode['ui']
    p=x.page;x.panel('skills')
    p.wait_for_function('!skillAllocationUI.busy && !!worldPreview.live')
    s=(prepare_moving_target_observation(x,flow) if flow.moving_target else
       prepare_moving_target(x,flow) if flow.moving else
       prepare_cast_target(x,flow,stationary_only=stationary_only,skill=skill))
    body=moving_selection(x,flow,s) if flow.moving else cast_intent(s,skill,moving_target=flow.moving_target)
    flow.check(s,'before_cast_selection'); flow.budget(s)
    p.locator('#monster-list').select_option(body['target']['key'])
    open_cast=lambda:p.locator('#'+prefix+'-select').click()
    cancel_preview(x,open_cast,'#'+prefix+'-cancel',mode['label']+'-preview')
    # Cancelled preview is not a target reservation. Re-select from current
    # authority after its screenshot; never reuse a moving monster identity.
    s=flow.check(x.state(),'after_cancel_selection'); flow.budget(s)
    if flow.moving_target:
        s=prepare_moving_target_observation(x,flow)
    elif not flow.moving and target_selection_error(s,skill) is not None:
        def selectable_after_cancel(state):
            if not ready(state): return False
            flow.check(state,'after_cancel_wait_assets'); flow.budget(state)
            return target_selection_error(state,skill) is None
        s=x.wait(selectable_after_cancel,timeout=10)
    body=moving_selection(x,flow,s) if flow.moving else cast_intent(s,skill,moving_target=flow.moving_target)
    p.locator('#monster-list').select_option(body['target']['key'])
    frozen=moving_target_stamp(s,body) if flow.moving_target else None
    x.snapshot('before_cast',s); flow.check(s,'before_cast'); flow.budget(s); open_cast()
    require(p.evaluate(f'b=>{ui}.previewValid() && {ui}.preview?.mp===b.expected.mp && {ui}.preview?.target.key===b.target.key',body),'Normal target preview not valid')
    if flow.moving:
        require(moving_selection(x,flow,x.state())==body, 'Moving selection changed before confirm; no cast')
        require(p.evaluate(f'{ui}.previewValid()') is True, 'Moving preview expired before confirm; no cast')
    if flow.moving_target:
        x.report['moving_target_selected_preimage']=deepcopy(frozen); x.save()
        # Capture before the authoritative snapshot used for RX counters.
        # Any packet between that snapshot and the click must remain available;
        # finish_moving_target still cuts by the snapshot bridge_ms bounds.
        cast_capture_offset=raw.stat().st_size
        confirm_moving_target(x,flow,body,frozen)
    if flow.moving_target:
        x.report['moving_target_outcome']=dict(cast_terminal='attempt_not_completed',
            asset_review='pending_root_review',recovery_save='recovery_pending',root_review_required=True)
        x.save()
    offset=cast_capture_offset if flow.moving_target else raw.stat().st_size
    rid=flow.once('cast','#'+prefix+'-confirm',body)
    s=x.wait(lambda s:s['epoch']!=flow.epoch or terminal(s,'cast',rid)); x.snapshot('cast_result',s)
    if flow.moving_target:
        # Preserve the terminal even if the raw capture is absent/truncated.
        x.report['moving_target_outcome'].update(cast_terminal=deepcopy((s.get('world') or {}).get('skill_operation')),
                                                observed_epoch=s['epoch'],request_id=rid)
        x.save()
        return finish_moving_target(x,flow,s,body,rid,read_rows(raw,offset))
    current(s,flow.epoch)
    proof=cast_receipt(s,body,rid,read_rows(raw,offset),skill); flow.confirmed('cast',s,proof); flow.budget(s); x.shot(mode['label']+'-result')
    recover_and_relogin(x,flow)
    x.report['status']='confirmed_flow_recovery_relogin'; x.save()


def finish_moving_target(x, flow, s, body, rid, rows):
    """Persist actual terminal before any evidence/asset assertion can stop us."""
    outcome=x.report.setdefault('moving_target_outcome',{})
    outcome.update(cast_terminal=deepcopy((s.get('world') or {}).get('skill_operation')),
                   observed_epoch=s['epoch'],request_id=rid,asset_review='pending_root_review',
                   recovery_save='recovery_pending',root_review_required=True)
    x.save()
    current(s,flow.epoch);flow.budget(s)
    before=next(v['state'] for v in reversed(x.report['steps']) if v['step']=='moving_target_before_confirm')
    from owner_weaken_assets import check, review_moving_target_b6
    outcome['unadjusted_asset_report']=check(flow.initial,before,s,prepared=True,skill=9,
        cast=s['world']['skill_operation'].get('status')=='confirmed')
    x.save()
    if not terminal(s,'cast',rid) or s['world']['skill_operation']['status']!='confirmed':
        x.report['status']='moving_target_attempt_stopped_recovery_pending';x.save();return
    bounded=[r for r in rows if before['bridge_ms']<r['received_ms']<=s['bridge_ms']]
    proof=cast_receipt(s,body,rid,bounded,9)
    outcome['cast_proof']=deepcopy(proof);x.save()
    review=review_moving_target_b6(flow.initial,before,s,body,proof,bounded)
    outcome['asset_review']=review;x.save()
    reviewed_assets(review['asset_report'])
    x.report['status']='moving_target_confirmed_finite_review_recovery_pending';x.save()
    # Root performs a separately owned zero-business loading/save review.
    # Do not automatically resync/relogin or retry a rejected/unknown cast.


def near_npc(s):
    try: npc(s,256,near=True); return True
    except AssertionError: return False


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--output',required=True)
    parser.add_argument('--gateway-pid',type=int,required=True)
    parser.add_argument('--stop-after',choices=('allocation','cast'),default='cast')
    parser.add_argument('--skill',type=int,choices=(9,10),default=9,help='Fixed skill mode; legacy default9, bind10')
    parser.add_argument('--no-return',action='store_true',help='Full flow requires fresh057; never consume another return scroll')
    parser.add_argument('--prepared-cast',action='store_true',help='Fresh selected skill lv1/allocated5 only; forbids return/learning/allocation')
    parser.add_argument('--stationary-only',action='store_true',help='Prepared only: wait at most30s for current in-range target; no approach or pre-cast resync')
    parser.add_argument('--moving-prepared',action='store_true',help='Prepared9/10 only: actual normal move, current wire C!=T and complete remaining envelope; no pre-cast resync')
    parser.add_argument('--moving-target-prepared',action='store_true',help='Prepared9 only: one30s read-only moving-monster window; no movement or pre-cast resync')
    a=parser.parse_args(argv); require(a.execute and a.gateway_pid>0,'Explicit root-owned execution required')
    mode=skill_mode(a.skill)
    require(not a.stationary_only or a.prepared_cast,'Stationary observation requires prepared mode')
    validate_mode(prepared=a.prepared_cast,stationary_only=a.stationary_only,moving=a.moving_prepared,moving_target=a.moving_target_prepared,skill=a.skill,stop_after=a.stop_after)
    out=(ROOT/a.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t1039' if a.moving_target_prepared else mode['output']),'Fresh dedicated output required')
    out.mkdir(exist_ok=False)
    raw=ROOT/'var/transition-packets.ndjson'; require(raw.exists(),'Capture must exist before login'); offset=raw.stat().st_size
    report=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,
                ended_offline=False,stop_after=a.stop_after,skill=a.skill,no_return=a.no_return,
                source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                limits=[(f'Prepared cast only: no return item, learning or SP allocation; at most one{a.skill}lv1/40MP.' if a.prepared_cast else ('No return scroll; ' if a.no_return else 'One return8593, ')+f'one learn{a.skill}/70000GP, one5SP, at most one{a.skill}lv1/40MP.'),
                        'No pending-cut, random0/14/refusal, damage-value, SQL or Windows acceptance claim.',
                        'Root authorizes strict fresh67 non-increasing clocks and same-cast exact40MP/99 review only.',
                        'Other asset review or unknown stops; no external evidence resumption or business retry.'])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=EXTRA)
        try: run(x,raw,stop_after=a.stop_after,prepared=a.prepared_cast,stationary_only=a.stationary_only,skill=a.skill,no_return=a.no_return,moving=a.moving_prepared,moving_target=a.moving_target_prepared)
        except Exception as error:
            report.update(status='stopped_requires_root_review',failure=dict(type=type(error).__name__,
                          message=str(error)[:1400] if type(error) is AssertionError else ''))
            try:
                failed=x.snapshot('failed_current')
                if a.moving_target_prepared and 'moving_target_outcome' in report:
                    report['moving_target_outcome']['failure_observation']=dict(epoch=failed['epoch'],
                        operation=deepcopy((failed.get('world') or {}).get('skill_operation')))
                    x.save()
            except Exception:pass
        finally:
            try:
                if x.owned and report['requests'] and report['requests'][-1]['path']=='/api/logout':
                    report['cleanup_error']='SentLogoutUnverifiedNoRetry'
                else:x.close()
            except Exception as error:report['cleanup_error']=type(error).__name__
            try:
                captured=read_rows(raw,offset)
                data=''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in captured).encode()
                (out/'packets.ndjson').write_bytes(data); report['raw_sha256']=hashlib.sha256(data).hexdigest()
                report['source_hashes_stable']=source_hashes(EXTRA)==x.source
                require(report['source_hashes_stable'] and not report['errors'],'Source drift/browser errors')
            except Exception as error:report['final_check_error']=type(error).__name__
            x.save(); browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status'] in ('confirmed_flow_recovery_relogin','learning_allocation_verified_cast_not_attempted') and report['ended_offline'] and not report.get('cleanup_error') and not report.get('final_check_error') else 1


if __name__=='__main__':raise SystemExit(main())
