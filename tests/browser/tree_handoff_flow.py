"""T1045 finite composition for a root-authenticated OwnedSession.

No main, browser creation, credentials, login, logout or automatic retries.
The root subclass must implement handoff_boundary(stage, before, after).
This component leaves connection ownership and failure cleanup with root.
"""
from copy import deepcopy
import base64
import json
from math import isfinite
from pathlib import Path
import sys
import time

from live_owned_session import ROOT, OwnedSession, require, npc
from test_map113_live import Flow, GATES014, PLAN, assets, current, box
from test_pet_heal_live import complete, writes
from test_fireball_live import differences
from test_quest2_return_submit_live import GATES as T615_GATES, transport, saved_path
from test_quest2_017_live import validate_pet
from test_self_effect_family_live import EXISTING_TIMERS

sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from quest_handoff import TreeHandoffIntent, HANDOFF_TEXT
    from storage_pet import matches_transfer_record
finally:
    sys.path.pop(0)

ROUTE = ('003', '006', '023', '059', '017')
GATES = {k: GATES014[k] for k in ROUTE[:2]}
GATES.update({k: (*v, None) for k, v in T615_GATES.items()})
# Interior navigation does not use a gate/arrival; no invented arrival region.
GATES['017'] = (None, None, None, None)
MAX_MOVES, MAX_SECONDS = 140, 1800
PATH = '/api/quests/tree-handoff'
CANDIDATE_FIELDS = {'epoch', 'npc_key', 'expected_resource', 'revision', 'baseline_digest'}
ROLE = '[data-role="quest-handoff-{}"]'


def asset_observation(initial, previous, state):
    """Full fresh projections + raw pets; only evidenced clocks/owner regen vary.

    Across entries only T373/T530 packet-local96..99 may differ; same-entry
    raw remains exact. Unknown timers/vital losses/unclassified fields stop.
    The caller saves the original snapshots/diffs before invoking this helper.
    """
    stamps = [s['bridge_ms'] for s in (initial, previous, state)]
    require(all(type(v) in (int, float) and isfinite(v) for v in stamps)
            and stamps[0] <= stamps[1] <= stamps[2]
            and stamps[2] - stamps[0] <= MAX_SECONDS * 1000,
            'Finite monotonic asset observation window required')
    elapsed = (stamps[2] - stamps[0]) / 1000
    a, last, now = [assets(s['world']) for s in (initial, previous, state)]
    evidence = dict(timers=[], vitals=[], pet_wire_changes=[], elapsed_seconds=elapsed)
    # Compare every decoded owner field included by the shared full projection.
    for projection in (a, last, now):
        projection.pop('map')
    # Cached snapshots do not refresh serialized durations. Bound decreases
    # from the initial authoritative view, never the last UI poll timestamp.
    for group, rows in now['inventory'].items():
        require(rows.keys() == a['inventory'][group].keys() == last['inventory'][group].keys(),
                'Inventory placement changed')
        for slot, row in rows.items():
            old, prior = a['inventory'][group][slot], last['inventory'][group][slot]
            start, prev, value = old['duration'], prior['duration'], row['duration']
            require(all(type(v) is int and v >= 0 for v in (start, prev, value)), 'Invalid duration')
            if value == prev == start:
                continue
            require((group, old['item']) in EXISTING_TIMERS and row['item'] == prior['item'] == old['item']
                    and 0 < value <= prev <= start and start-value <= elapsed+5, 'Unknown or unbounded item timer')
            evidence['timers'].append(dict(group=group, slot=slot, initial=start, previous=prev, current=value))
            row['duration'] = old['duration']
    require(now['pets'].keys() == a['pets'].keys() == last['pets'].keys(), 'Pet roster changed')
    for key in now['pets']:
        pets = [s['world']['pets'][key] for s in (initial, previous, state)]
        for pet in pets:
            validate_pet(key, pet)
        require(all(p['storage'] == 1 for p in pets), 'No active pets allowed')
        # Validate every full original/hash above. Only the existing transfer
        # comparison excludes packet-local96..99 across entry; addresses stay exact.
        snapshots = (initial, previous, state)
        for left, right, label in ((0, 1, 'initial_to_previous'), (1, 2, 'previous_to_current'),
                                   (0, 2, 'initial_to_current')):
            old, new = pets[left], pets[right]
            same_entry = snapshots[left]['epoch'] == snapshots[right]['epoch']
            require(old['record_hex'] == new['record_hex'] if same_entry else
                    matches_transfer_record(old['record_hex'], new['record_hex']),
                    'Pet raw change outside cross-entry packet-local96..99; root review required')
            if old['record_hex'] != new['record_hex']:
                aa, bb = bytes.fromhex(old['record_hex']), bytes.fromhex(new['record_hex'])
                evidence['pet_wire_changes'].append(dict(key=key, comparison=label,
                    before_epoch=snapshots[left]['epoch'], after_epoch=snapshots[right]['epoch'],
                    offsets=[i for i in range(120) if aa[i] != bb[i]],
                    before=aa[96:100].hex(), after=bb[96:100].hex(),
                    before_record_hex=old['record_hex'], after_record_hex=new['record_hex'],
                    before_raw_hash=old['raw_hash'], after_raw_hash=new['raw_hash'],
                    classification='cross_entry_packet_local_96_99_not_persistence',
                    persistence_verified=False))
        if previous['epoch'] == state['epoch']:
            require(pets[1]['generation'] == pets[2]['generation'], 'Same-entry pet generation changed')
    for s in (initial, previous, state):
        p = s['world']['player']; stats = p['stats']
        require(len(stats) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in stats)
                and p['hp'] == stats[10] <= p['max_hp'] == stats[12] and stats[11] <= stats[13]
                and ('mp' not in p or p['mp'] == stats[11]),
                'Complete bounded owner vitals required')
    for i, name in ((10, 'hp'), (11, 'mp')):
        start, prev, value = [v['player']['stats'][i] for v in (a, last, now)]
        require(start <= prev <= value <= now['player']['stats'][i+2], 'Owner vitals decreased')
        if value != prev:
            # Passive gain only; all combat/skill/effect changes are gated separately.
            evidence['vitals'].append(dict(actor='owner', field=name, initial=start, previous=prev,
                                           current=value, source='passive_increase_observed'))
        now['player']['stats'][i] = start
        if name in a['player']:
            now['player'][name] = a['player'][name]
    require(now == a, 'Unclassified protected asset difference; root review required')
    return evidence


def gate_transition(before, after, arrival):
    """T615 barrier with dynamic fresh pet count and the reviewed route suffix."""
    source = before['world']['map']; target = GATES[source][2]
    a, b = transport(before), transport(after)
    delta = lambda key: after['packet_counts'].get(key, 0) - before['packet_counts'].get(key, 0)
    b1 = delta('zone:receive:177')
    require(after['world']['map'] == target and after['epoch'] == before['epoch']+1
            and after['retry'] == before['retry'] and delta('zone:receive:176') == 1 and b1 in (0, 1),
            'Exact current gate B0/B1/epoch required')
    require(all(delta(k) == 1 for k in ('zone:receive:102', 'zone:receive:104',
                                      'zone:receive:67', 'zone:send:105'))
            and delta('zone:receive:103') == len(before['world']['pets'])
            and delta('zone:send:100') == delta('zone:receive:101') == b1,
            'Full new66/67/68/43 and corresponding authentication required')
    require(after['entry_generation'] > before['entry_generation']
            and after['world']['map_collision']['entry_generation'] > before['world']['map_collision']['entry_generation']
            and b['zone_connections'] == a['zone_connections']+b1 and b['last_close'] == a['last_close']
            and b['handoffs'][:len(a['handoffs'])] == a['handoffs']
            and len(b['handoffs']) == len(a['handoffs'])+b1, 'Current complete gate connection chain required')
    if b1:
        require(b['handoffs'][-1]['from_port'] == a['zone_port'] and b['zone_port'] != a['zone_port'],
                'B1 configured port handoff missing')
    else:
        require(b['zone_port'] == a['zone_port'], 'B0 unexpectedly changed port')
    rows = [r for r in after['transitions'] if r['epoch'] == after['epoch']]
    require(len(rows) == 1 and rows[0]['from_map'] == source and rows[0]['to_map'] == target
            and rows[0]['previous_epoch'] == before['epoch']
            and rows[0].get('new_zone_connection', False) == bool(b1), 'Current transition missing')
    if arrival is not None:
        require(box(after['world']['player']['cell'], arrival), 'Reviewed arrival box mismatch')
    return dict(source=source, target=target, b1=b1, pet_count=len(before['world']['pets']))


def receipt_proof(before, after, body, rows):
    ops = [o for o in after['quest_handoff']['operations'] if o['request_id'] == body['request_id']]
    require(len(ops) == 1, 'Unique handoff receipt missing')
    op = ops[0]
    require(op['status'] == 'reply_observed' and op['may_have_sent'] is True
            and op['delivery'] == 'may_have_sent' and not op['prior_session'] and not op['storage_fault']
            and op['original_epoch'] == before['epoch'] == after['epoch']
            and op['entry_generation'] == before['entry_generation'] == after['entry_generation']
            and op['npc_key'] == body['npc_key'] and op['candidate_revision'] == body['revision']
            and op['baseline_digest'] == body['baseline_digest']
            and op['npc'] == int(body['npc_key'][2:]) and op['kind'] == 'quest_handoff'
            and op['resource'] == 251 and op['choice'] == 1 and op['quest'] == 2,
            'Handoff is unknown/unexpected or belongs to another frozen intent; stop')
    require(op['hidden_count'] is None and op['hidden_write_verified'] is False
            and op['persistence_verified'] is False, 'Hidden result cannot be certified')
    require(all(type(op[k]) is int and op[k] >= 0 for k in ('initial_sequence', 'write_sequence'))
            and op['initial_sequence'] <= op['write_sequence'] < op['observed']['sequence'],
            'Actual write and new RX watermarks required')
    packets = [r for r in rows if r['epoch'] == before['epoch'] and r['data'].startswith('a7')
               and before['bridge_ms'] <= r['received_ms'] <= after['bridge_ms']]
    require(len(packets) == 1, 'Unique post-offset/time A7 required')
    pure = TreeHandoffIntent(body['request_id'], npc=int(body['npc_key'][2:]), sequence=op['initial_sequence'])
    pure.mark_write_started(sequence=op['write_sequence'])
    pure.observe(bytes.fromhex(packets[0]['data']), sequence=op['observed']['sequence'])
    require(pure.public()['status'] == 'reply_observed' and pure.public()['observed'] == op['observed']
            and op['observed']['texts'] == [HANDOFF_TEXT], 'Exact current original A7 text required')
    expected = dict(writes(before)); expected['zone:send:166'] = expected.get('zone:send:166', 0)+1
    require(writes(after) == expected, 'Handoff must send exactly one A6 and no other business')
    return deepcopy(op)


def historical_receipt(original, recovered):
    rows = [o for o in recovered['quest_handoff']['operations'] if o['request_id'] == original['request_id']]
    require(len(rows) == 1, 'Unique recovered history required')
    row = deepcopy(rows[0]); old = deepcopy(original)
    require(row.pop('prior_session') is True and old.pop('prior_session') is False
            and row.pop('journal_revision') >= old.pop('journal_revision'), 'History/revision regressed')
    require(row == old and recovered['quest_handoff']['prevents_repeat']
            and not recovered['quest_handoff']['blocks_actions'] and not recovered['quest_handoff']['storage_fault'],
            'Recovered receipt changed or permanently blocks general actions')


class HandoffFlow(Flow):
    def __init__(self, session, raw_path):
        require(isinstance(session, OwnedSession), 'Root-owned existing session required')
        super().__init__(session, Path(raw_path), '014')
        self.mode = dict(self.mode, gates=GATES, max_moves=MAX_MOVES, max_seconds=MAX_SECONDS)
        self.initial = self.previous = None
        self.used = dict(pre_resync=False, post_resync=False, confirm=False)
        self.ran = False

    def boundary(self, stage, before, after):
        hook = getattr(self.x, 'handoff_boundary', None)
        require(callable(hook) and hook(stage, deepcopy(before), deepcopy(after)) is True,
                'Root boundary proof required: '+stage)

    def check(self, s):
        require(time.monotonic()-self.started <= MAX_SECONDS, 'Finite flow time exhausted')
        current(s, GATES, '1707120702')
        w = s['world']
        require(w['quests'].get('2') == 2 and all(p['storage'] == 1 for p in w['pets'].values()),
                'Completed task2 and no active pets required')
        require(len(base64.b64decode(w['map_collision']['flags_b64'], validate=True)) == 65536,
                'Complete collision flags required')
        require(not s['latest'][0].get('attack') and not w['combat'].get('events'),
                'Combat contamination requires root review')
        require(set(writes(s)) <= {'zone:send:100', 'zone:send:105', 'zone:send:114', 'zone:send:166'}
                and (self.used['confirm'] or not writes(s).get('zone:send:166')), 'Unreviewed business write')
        if self.initial is not None:
            # Persist original observations even when the subsequent assertion fails.
            record = dict(state=deepcopy(s), initial_diff=differences(assets(self.initial['world']), assets(w)),
                          previous_diff=differences(assets(self.previous['world']), assets(w)))
            self.x.report.setdefault('handoff_asset_observations', []).append(record); self.x.save()
            record['classified'] = asset_observation(self.initial, self.previous, s)
            self.previous = deepcopy(s); self.x.save()
        return s

    def validate_gate_arrival(self, before, after, arrival):
        self.x.snapshot('gate_terminal_before_assertions', after)
        proof = gate_transition(before, after, arrival)
        self.boundary('transition', before, after)
        self.x.report.setdefault('handoff_gates', []).append(proof); self.x.save()

    def raw_rows(self, offset):
        require(self.raw.stat().st_size >= offset, 'Packet capture truncated')
        with self.raw.open('rb') as f:
            f.seek(offset)
            return [json.loads(line) for line in f if line.strip()]

    def module_ready(self):
        self.x.page.wait_for_function('''()=>window.worldPreview?.live.ready &&
          window.questHandoffUI?.bound && window.questActionUI?.handoff===questHandoffUI &&
          questHandoffUI.bound.epoch===worldPreview.live.epoch &&
          questHandoffUI.bound.stream===worldPreview.live.generation && !questHandoffUI.invalid''', timeout=20000)

    def candidate(self, s):
        self.check(s); n = npc(s, 251, near=True); m = s['latest'][0]; q = s['quest_handoff']
        require(s['world']['map'] == '017' and m['cell'] == m['target'], 'Current authoritative C=T required')
        require(q['profile'] == 'npc251-tree-handoff-v1' and q['available'] and not q['storage_fault']
                and not q['blocks_actions'] and not q['prevents_repeat']
                and not any(o['may_have_sent'] for o in q['operations']), 'Fresh eligible host handoff candidate required')
        require(len(q['candidates']) == 1, 'Unique current candidate required')
        c = q['candidates'][0]
        require(set(c) == CANDIDATE_FIELDS and c['epoch'] == s['epoch'] and c['npc_key'] == n['key']
                and c['expected_resource'] == 251 and c['revision'] == q['revision'], 'Current candidate differs')
        return deepcopy(c)

    def preview(self, c):
        p = self.x.page
        self.x.panel('quest'); self.module_ready()
        p.locator(ROLE.format('select')).select_option(c['npc_key'])
        p.locator(ROLE.format('preview')).click()
        require(p.evaluate('c=>questHandoffUI.draftValid() && questHandoffUI.busy && questActionUI.busy && Object.keys(c).every(k=>questHandoffUI.draft.candidate[k]===c[k])', c),
                'Normal UI frozen preview missing')

    def recover(self, stage):
        require(stage in ('pre_resync', 'post_resync') and not self.used[stage], 'Recovery budget exhausted')
        before = self.check(self.x.snapshot('before_'+stage))
        require(stage != 'pre_resync' or before['latest'][0]['cell'] != before['latest'][0]['target'],
                'Pre-write recovery only permitted for C!=T')
        path = saved_path(before); offset = self.raw.stat().st_size
        count = len(self.x.report['requests']); self.boundary(stage+'_before', before, before)
        self.used[stage] = True; self.x.report['handoff_attempts'] = deepcopy(self.used); self.x.save()
        self.x.write('/api/resync', {'epoch': before['epoch']},
                     lambda: self.x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', before['epoch']))
        after = self.x.wait(lambda s: complete(s) and s['epoch'] > before['epoch'], timeout=60)
        self.x.snapshot('after_'+stage+'_before_assertions', after)
        self.boundary(stage, before, after)
        require(after['world']['map'] == '017' and after['world']['player']['cell'] in path
                and after['entry_generation'] > before['entry_generation']
                and writes(after) == {'zone:send:100': 1, 'zone:send:105': 1}
                and [r['path'] for r in self.x.report['requests'][count:]] == ['/api/resync'],
                'Recovery entry/path/no-replay proof failed')
        self.raw_proof(offset, after, entry=True)
        self.check(after); return after

    def refresh(self, op):
        before = self.check(self.x.snapshot('before_hard_refresh')); count = len(self.x.report['requests'])
        self.x.page.reload(wait_until='domcontentloaded'); self.module_ready(); self.x.panel('quest')
        after = self.x.snapshot('after_hard_refresh_before_assertions'); self.check(after)
        require(len(self.x.report['requests']) == count and writes(after) == writes(before)
                and all(after[k] == before[k] for k in ('epoch', 'entry_generation', 'transport'))
                and op in after['quest_handoff']['operations'], 'Hard refresh replayed or changed receipt/context')
        require(self.x.page.locator(ROLE.format('confirm')).is_disabled()
                and '保存结果尚未核验' in self.x.page.locator(ROLE.format('status')).inner_text(),
                'Refresh receipt/safety text missing')
        self.x.shot('handoff_refreshed'); self.x.report['handoff_refresh_zero_POST'] = True; self.x.save()

    def run(self):
        require(not self.ran, 'Flow instance cannot be rerun'); self.ran = True
        require(self.raw.is_file() and not self.raw.is_symlink(), 'Root RX capture required')
        start_offset = self.raw.stat().st_size
        try:
            s = self.x.snapshot('handoff_fresh'); self.boundary('fresh', None, s); self.check(s)
            require(s['world']['map'] in ROUTE, 'Unreviewed fresh starting map')
            self.initial = self.previous = deepcopy(s); self.check(s)
            for source in ROUTE[:-1]:
                if s['world']['map'] == source:
                    s = self.walk(gate=True, limit=MAX_MOVES-self.moves)
            require(s['world']['map'] == '017', 'Finite route did not reach017')
            s = self.approach_tree()
            if s['latest'][0]['cell'] != s['latest'][0]['target']:
                s = self.recover('pre_resync')
            self.module_ready(); before = self.x.snapshot('before_cancel_preview'); c = self.candidate(before)
            n = len(self.x.report['requests']); self.preview(c); self.x.shot('handoff_cancel_preview')
            self.x.page.locator(ROLE.format('cancel')).click()
            after = self.x.snapshot('cancel_preview'); self.check(after)
            require(len(self.x.report['requests']) == n and writes(after) == writes(before)
                    and self.x.page.evaluate('()=>!questHandoffUI.draft && !questHandoffUI.busy && !questActionUI.busy'),
                    'Preview/cancel must release busy with zero POST')
            # Capture starts BEFORE the final watermarked state, never afterwards.
            offset = self.raw.stat().st_size
            before = self.x.snapshot('before_confirm'); c = self.candidate(before); self.preview(c)
            final = self.x.snapshot('final_frozen_preview'); require(self.candidate(final) == c, 'Candidate changed after preview')
            self.boundary('confirm_before', before, final)
            self.used['confirm'] = True
            self.x.report['handoff_attempt'] = dict(candidate=c, entry_generation=final['entry_generation'],
                identity=deepcopy(final['world']['player']), raw_offset=offset, attempted=True)
            self.x.save()  # durable attempt precedes the single normal confirm click
            self.x.click(ROLE.format('confirm'), PATH, c, fresh=True)
            body = deepcopy(self.x.report['requests'][-1]['body'])
            terminal = self.x.wait(lambda s: any(o['request_id'] == body['request_id'] and o['status'] != 'pending'
                for o in s.get('quest_handoff', {}).get('operations', [])), timeout=40)
            self.x.snapshot('handoff_terminal_before_assertions', terminal)
            self.check(terminal)
            rows = self.raw_rows(offset); self.x.report['handoff_reply_raw'] = rows; self.x.save()
            op = receipt_proof(final, terminal, body, rows)
            self.x.report['handoff_receipt'] = op; self.x.save(); self.refresh(op)
            recovered = self.recover('post_resync')
            historical_receipt(op, recovered)
            self.module_ready(); self.x.panel('quest'); self.x.shot('handoff_recovered')
            self.x.report.update(handoff_status='observed_reply_and_public_recovery', handoff_moves=self.moves,
                                 hidden_write_verified=False, persistence_verified=False)
            self.x.save(); return recovered
        except Exception as error:
            self.x.report['handoff_status'] = 'root_review_required'
            self.x.report['handoff_failure'] = dict(type=type(error).__name__, message=str(error)[:500])
            try:
                self.x.snapshot('handoff_failed_current')
            except Exception:
                pass
            self.x.save(); raise
        finally:
            try:
                self.x.report['handoff_raw'] = self.raw_rows(start_offset)
            except Exception as capture_error:
                self.x.report['handoff_capture_error'] = type(capture_error).__name__
                # Preserve an earlier failure; root owns the raw file and cleanup.
                if self.x.report.get('handoff_status') != 'root_review_required':
                    self.x.report['handoff_status'] = 'root_review_required'
                    self.x.save(); raise
            self.x.save()

    def approach_tree(self):
        """Read-only finite goal previews; every move retains Flow/PLAN proofs."""
        s = self.idle()
        visible = [n for n in s['world']['entities'].values() if n.get('kind') == 5 and n.get('resource') == 251]
        require(len(visible) <= 1, 'Ambiguous current tree NPC')
        if visible:
            try:
                npc(s, 251, near=True); return s
            except AssertionError:
                pass
        hint = npc(s, 251)['cell'] if visible else [125, 87]
        goal = None
        for dx, dy in ((0, 7), (7, 0), (0, -7), (-7, 0), (7, 7), (7, -7), (-7, 7), (-7, -7)):
            candidate = [hint[0]+dx, hint[1]+dy]
            plan = self.x.page.evaluate('v=>{try{return ('+PLAN+')(v)}catch(e){return null}}',
                                       dict(state=s, gate=None, bounds=None, goal=candidate))
            if plan is not None:
                goal = candidate; break
        require(goal is not None, 'No finite safe ordinary tree approach; root review required')
        s = self.walk(goal=goal, limit=min(12, MAX_MOVES-self.moves))
        npc(s, 251, near=True)
        return s


def run(session, raw_path):
    return HandoffFlow(session, raw_path).run()
