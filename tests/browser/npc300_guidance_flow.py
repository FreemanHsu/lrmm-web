"""T1060 finite synchronous composition; root supplies an authenticated session.

Import is inert. No CLI, browser/login/exit, credentials, process control or
retry. Root owns deployment/lease and captures full RX 66/67/68/43/42/A7/B0.
run() starts from a fresh explicitly allowed profile (slot2 by default).
Optional pre-write recovery requires explicit
allow_pre_write_resync=True and only runs once at current300 before its menus.
"""
from copy import deepcopy
import base64
import hashlib
import json
from pathlib import Path
import struct
import re
import sys
import time
from types import MappingProxyType
from typing import NamedTuple

from live_owned_session import ROOT, OwnedSession, require, npc
from test_map113_live import Flow, PLAN, GATES as MAP_GATES, assets, current, box
from test_pet_heal_live import complete, writes
from test_fireball_live import differences
from tree_handoff_flow import asset_observation, HandoffFlow, MAX_MOVES, MAX_SECONDS
from test_quest2_017_live import validate_pet
from quickbar_member_item_flow import packet_rows
from test_quest2_return_submit_live import transport

sys.path.insert(0, str(ROOT / 'gateway'))
try:
    from entry import map_entry
    from gameplay import inventory_entry
    from npc import npc_dialog
    from npc300_guidance import GuidanceIntent, expected_quests
    from quest_state import parse_quest_snapshot, parse_quest_update
finally:
    sys.path.pop(0)

GATES = {'017': (102, (26, 30, 132, 143), '003', (226, 230, 29, 39)),
         '003': (103, (19, 21, 179, 187), '057', (173, 177, 81, 89)),
         '057': (None, None, '111', (125, 138, 109, 119)),
         '111': MAP_GATES['111'], '113': MAP_GATES['113']}
ROUTE = ('017', '003', '057', '111', '113')
PATH = '/api/quests/npc300-guidance'
ROLE = '[data-role="npc300-guidance-{}"]'
CANDIDATE_FIELDS = {'epoch', 'npc_key', 'expected_resource', 'revision', 'action', 'expected'}
READ_TEXT = {1: ('最后一战。这个地方是很危险的，你确定你想要去那里？', 2, '是的，我想'),
             12: ('您可以从布买的沃普那里获得。', 32, '我要怎么做呢？')}


class CharacterProfile(NamedTuple):
    slot: int
    name: str
    owner_type: int
    level: int | None
    pets: int


CHARACTER_PROFILES = MappingProxyType({
    'slot2-pocket6': CharacterProfile(2, '1707120702', 0, None, 6),
    'slot0-pocket8': CharacterProfile(0, 'arlen1707', 0, 200, 8),
})


def character_profile_spec(character_profile):
    require(type(character_profile) is str and character_profile in CHARACTER_PROFILES,
            'Only frozen slot2-pocket6 or slot0-pocket8 profiles are allowed')
    return CHARACTER_PROFILES[character_profile]


def profile_owner(player, profile):
    require(player['name'] == profile.name and type(player['type']) is int
            and player['type'] == profile.owner_type
            and (profile.level is None or type(player['level']) is int and player['level'] == profile.level),
            'Fresh profile owner/name/type/level differs')


def roster_records(world, profile):
    require(len(world['pets']) == profile.pets, 'Frozen profile pocket pet count differs')
    for key, pet in world['pets'].items():
        validate_pet(key, pet)
        require(type(pet['slot']) is int and 0 <= pet['slot'] < 20 and pet['storage'] == 1,
                'Only complete uniquely addressed pocket pets allowed')
    return {key: pet['record_hex'] for key, pet in sorted(world['pets'].items())}


def captured(rows, s, before=None):
    """Keep raw originals; exclude other epochs and packets after this snapshot."""
    return [r for r in rows if r['epoch'] == s['epoch'] and r['received_ms'] <= s['bridge_ms']
            and (before is None or r['received_ms'] >= before['bridge_ms'])]


def locked_roster_matches(roster, baseline, epoch, baseline_epoch=None):
    """Keep the original roster lock; explicit new entries use T373/T530 only."""
    if baseline is None:return True
    if baseline_epoch is None or epoch == baseline_epoch:return roster == baseline
    require(type(baseline_epoch) is int and baseline_epoch > 0 and type(epoch) is int and epoch > baseline_epoch,
            'Explicit forward baseline entry required')
    from storage_pet import matches_transfer_record
    return roster.keys() == baseline.keys() and all(matches_transfer_record(baseline[k],roster[k]) for k in roster)


def entry_proof(rows, state, character_profile='slot2-pocket6', roster_baseline=None, *, roster_baseline_epoch=None):
    """Decode complete original entry packets, not just projected map/name."""
    profile = character_profile_spec(character_profile)
    selected = captured(rows, state)
    packets = [bytes.fromhex(r['data']) for r in selected]
    require(all(p for p in packets), 'Empty captured packet')
    entries = [map_entry(p, 0) for p in packets if p[0] == 0x66]
    require(len(entries) == 1, 'Exactly one fresh complete original66 required')
    old, now = entries[0]['player'], state['world']['player']
    profile_owner(old, profile)
    profile_owner(now, profile)
    require(entries[0]['map'] == state['world']['map'], 'Fresh66 owner/map differs')
    for key, value in old.items():
        if key != 'stats':
            require(now.get(key) == value, 'Complete original66 field differs: '+key)
    require(len(now['stats']) == 14 and all(
        value <= now['stats'][i] <= now['stats'][i+2] if i in (10, 11) else value == now['stats'][i]
        for i, value in enumerate(old['stats'])), 'Original66 stats differ beyond passive vitals')
    world = state['world']
    require([inventory_entry(p) for p in packets if p[0] == 0x68] == [world['inventory']],
            'One full original68 must match all inventory fields')
    pets = [p[1:].hex() for p in packets if p[0] == 0x67]
    roster = roster_records(world, profile)
    require(len(pets) == profile.pets and sorted(pets) == sorted(roster.values()),
            'All frozen profile complete original67 records required')
    require(locked_roster_matches(roster, roster_baseline, state['epoch'], roster_baseline_epoch),
            'Original67 roster differs from locked fresh baseline')
    require([parse_quest_snapshot(p) for p in packets if p[0] == 0x43] == [world['quests']],
            'One complete original43 required; no partial quest baseline')
    return dict(epoch=state['epoch'], player66=old, pets67=len(pets), full68=True,
                quests43=deepcopy(world['quests']), raw=selected, character_profile=character_profile,
                roster_baseline=roster)


def transition_proof(before, after, arrival, character_profile='slot2-pocket6', roster_baseline=None, *, roster_baseline_epoch=None):
    """Same T1045 complete handoff checks with this route's destination table."""
    profile = character_profile_spec(character_profile)
    require(len(before['world']['pets']) == len(after['world']['pets']) == profile.pets,
            'Gate roster count differs from frozen profile')
    if roster_baseline is not None:
        for state in (before, after):
            profile_owner(state['world']['player'], profile)
            require(locked_roster_matches(roster_records(state['world'], profile), roster_baseline, state['epoch'], roster_baseline_epoch),
                    'Gate roster differs from locked fresh baseline')
    source = before['world']['map']; target = GATES[source][2]
    a, b = transport(before), transport(after)
    delta = lambda key: after['packet_counts'].get(key, 0)-before['packet_counts'].get(key, 0)
    b1 = delta('zone:receive:177')
    require(after['world']['map'] == target and after['epoch'] == before['epoch']+1
            and after['retry'] == before['retry'] and delta('zone:receive:176') == 1 and b1 in (0, 1),
            'Exact current B0/B1/epoch required')
    require(all(delta(k) == 1 for k in ('zone:receive:102', 'zone:receive:104',
                                       'zone:receive:67', 'zone:send:105'))
            and delta('zone:receive:103') == profile.pets
            and delta('zone:send:100') == delta('zone:receive:101') == b1,
            'Complete new66/67/68/43 and authentication counts required')
    require(after['entry_generation'] > before['entry_generation']
            and after['world']['map_collision']['entry_generation'] > before['world']['map_collision']['entry_generation']
            and b['zone_connections'] == a['zone_connections']+b1 and b['last_close'] == a['last_close']
            and b['handoffs'][:len(a['handoffs'])] == a['handoffs']
            and len(b['handoffs']) == len(a['handoffs'])+b1, 'Complete current handoff chain required')
    require((b1 and b['handoffs'][-1]['from_port'] == a['zone_port'] and b['zone_port'] != a['zone_port'])
            or (not b1 and b['zone_port'] == a['zone_port']), 'Handoff port differs')
    transitions = [r for r in after['transitions'] if r['epoch'] == after['epoch']]
    require(len(transitions) == 1 and transitions[0]['from_map'] == source
            and transitions[0]['to_map'] == target and transitions[0]['previous_epoch'] == before['epoch']
            and transitions[0].get('new_zone_connection', False) == bool(b1)
            and box(after['world']['player']['cell'], arrival), 'Transition/arrival differs')
    return dict(source=source, target=target, b1=b1, pets67=profile.pets,
                character_profile=character_profile)


def one_a6(before, after):
    require(before['epoch'] == after['epoch'] and before['entry_generation'] == after['entry_generation'],
            'NPC transaction changed entry')
    expected = dict(writes(before)); expected['zone:send:166'] = expected.get('zone:send:166', 0)+1
    require(writes(after) == expected, 'Exactly one A6 and no other business required')


def receipt_proof(before, after, body, rows):
    """Replay captured A7/42 in wire order, then compare the entire public receipt.

    Capture has timestamps but no session skill_rx_seq: replay ordinal is NOT
    claimed as a captured sequence. The public actual-write floors are checked
    separately; same epoch/time window, unique request and one A6 bind the proof.
    """
    require(set(body) == CANDIDATE_FIELDS | {'request_id'}, 'Exact seven-field intent required')
    op = after['npc300_guidance']['operation']
    require(op and not op.get('prior_session') and op['status'] in ('confirmed', 'reply_observed')
            and op['write_started'] is True and op['may_have_sent'] is True,
            'Current completed receipt required, not HTTP success')
    require(all(op[k] == body[k] for k in ('epoch', 'request_id', 'npc_key', 'revision', 'action', 'expected'))
            and body['expected_resource'] == op['resource'] == 300
            and body['epoch'] == before['epoch'] == after['epoch']
            and op['npc'] == int(body['npc_key'][2:]) and op['persistence_verified'] is False,
            'Receipt differs from frozen intent')
    require(type(op['initial_sequence']) is int and type(op['write_sequence']) is int
            and 0 <= op['initial_sequence'] <= op['write_sequence'], 'Actual-write floor missing')
    require(body['expected'] == dict(quests=before['world']['quests'], gold=before['world']['player']['gold'],
                                     inventory=before['world']['inventory']), 'Frozen full asset baseline differs')
    selected = captured(rows, after, before)
    packets = [bytes.fromhex(r['data']) for r in selected]
    relevant = [p for p in packets if p and p[0] in (0x42, 0x43, 0xa7)]
    require(sum(p[0] == 0xa7 for p in relevant) == 1 and not any(p[0] == 0x43 for p in relevant),
            'Unique original A7; new43 cannot confirm an old action')
    pure = GuidanceIntent(body['request_id'], body['action'], body['expected'],
                          npc=op['npc'], sequence=op['initial_sequence'])
    pure.mark_write_started(sequence=op['write_sequence'])
    # Even after a pure terminal, check every captured42 for late contradictions.
    observed = {}
    for i, p in enumerate(relevant, op['write_sequence']+1):
        if p[0] == 0x42:
            row = parse_quest_update(p); key = str(row['quest'])
            allowed = ({k: 2 for k in ('165', '167') if body['expected']['quests'].get(k) == 1}
                       if body['action'] == 'check_passage' else
                       ({} if body['expected']['quests'].get('165') == 1 else {'165': 1}))
            require(allowed.get(key) == row['state'], 'Unexpected or contradictory original42')
            observed[key] = row['state']
        pure.observe(p, sequence=i)
    result = pure.public()
    require(result['status'] in ('confirmed', 'reply_observed')
            and result['observed']['quests'] == observed
            and all(op[k] == v for k, v in result.items()), 'Original A7/42 do not prove public receipt')
    final = expected_quests(body['action'], body['expected'], result['branch'])
    require(after['world']['quests'] == final
            and after['world']['player']['gold'] == body['expected']['gold']
            and after['world']['inventory'] == body['expected']['inventory'], 'Complete transaction assets differ')
    one_a6(before, after)
    return deepcopy(op)


def historical_receipt(original, state):
    row = deepcopy(state['npc300_guidance']['operation'])
    require(row and row.pop('prior_session', None) is True and row == original,
            'Recovered last receipt must be unchanged history, never a new ACK')


class Npc300GuidanceFlow(Flow):
    def __init__(self, page, owned, report, *, raw_path, entry_offset, allow_pre_write_resync=False,
                 npc300_observation=None, character_profile='slot2-pocket6'):
        require(isinstance(owned, OwnedSession) and owned.page is page and owned.report is report,
                'The same root-owned page/session/report required')
        self.profile = character_profile_spec(character_profile)
        self.character_profile = character_profile
        self.roster_baseline = None
        super().__init__(owned, Path(raw_path), '014')
        self.mode = dict(self.mode, gates=GATES, max_moves=MAX_MOVES, max_seconds=MAX_SECONDS,
                         character=(self.profile.slot, self.profile.name), no_active_pets=True)
        require(type(entry_offset) is int and entry_offset >= 0 and type(allow_pre_write_resync) is bool,
                'Explicit capture offset and recovery authorization required')
        self.entry_offset = entry_offset
        self.allow_pre_write_resync = allow_pre_write_resync
        if npc300_observation is not None:
            require(type(npc300_observation) is dict
                    and set(npc300_observation) == {'map','resource','cell','source_sha256'}
                    and type(npc300_observation['map']) is str and npc300_observation['map'] == '113'
                    and type(npc300_observation['resource']) is int and npc300_observation['resource'] == 300
                    and type(npc300_observation['cell']) is list and len(npc300_observation['cell']) == 2
                    and all(type(v) is int and 0 <= v <= 255 for v in npc300_observation['cell'])
                    and type(npc300_observation['source_sha256']) is str
                    and re.fullmatch(r'[0-9a-fA-F]{64}', npc300_observation['source_sha256']) is not None,
                    'Exact root-bound current NPC300 observation proof required')
        self.npc300_observation = deepcopy(npc300_observation)
        self.observation_attempted = False
        self.initial = self.previous = None
        self.quest_expected = None
        self.context = self.transition_target = self.tracked = None
        self.ran = False
        self.used = dict(pre_resync=False, post_resync=False, check_passage=False, ask_guidance=False)
        self.allowed_a6 = 0
        self.receipts = []
        report['npc300_character_profile'] = character_profile

    raw_rows = HandoffFlow.raw_rows

    def boundary(self, stage, before, after):
        hook = getattr(self.x, 'npc300_boundary', None)
        if hook is not None:
            require(callable(hook) and hook(stage, deepcopy(before), deepcopy(after)) is True,
                    'Root additional boundary rejected: '+stage)

    def check(self, state):
        require(time.monotonic()-self.started <= MAX_SECONDS and self.moves <= MAX_MOVES,
                'Finite total flow budget exhausted')
        current(state, GATES, self.profile.name)
        w = state['world']; context = (state['epoch'], w['map'])
        if self.context is not None and context != self.context:
            require(self.transition_target == context, 'Unplanned epoch/map change')
        profile_owner(w['player'], self.profile)
        roster = roster_records(w, self.profile)
        require(locked_roster_matches(roster, self.roster_baseline, state['epoch'], self.initial['epoch'] if self.initial is not None else None),
                'Current roster differs from locked fresh baseline')
        require(len(base64.b64decode(w['map_collision']['flags_b64'], validate=True)) == 65536
                and not state['latest'][0].get('attack') and not w['combat'].get('events'),
                'Current full collision and peaceful owner required')
        require(not state['npc_session']['pending'] and not state['npc_session']['uncertain'],
                'Unresolved NPC operation; stop')
        operation = state.get('npc300_guidance', {}).get('operation')
        require(not operation or operation.get('prior_session') is True
                or operation['status'] in ('confirmed', 'reply_observed'), 'Unresolved NPC300 result; stop')
        require(set(writes(state)) <= {'zone:send:100', 'zone:send:105', 'zone:send:114', 'zone:send:166'}
                and writes(state).get('zone:send:166', 0) == self.allowed_a6, 'Unexpected business write')
        if self.tracked and context == self.context:
            n = npc(state, self.tracked['resource'])
            require(all(n.get(k) == self.tracked.get(k) for k in ('key', 'id', 'resource', 'cell', 'entry_generation')),
                    'Current NPC disappeared or changed while approaching')
        if self.initial is not None:
            record = dict(state=deepcopy(state), initial_diff=differences(assets(self.initial['world']), assets(w)),
                          previous_diff=differences(assets(self.previous['world']), assets(w)))
            self.x.report.setdefault('npc300_assets', []).append(record); self.x.save()
            require(w['quests'] == self.quest_expected, 'Unobserved quest change')
            # Only quests are normalized, and only to the original table AFTER
            # proof of the exact observed transaction. Every other field remains.
            normalized = []
            for s in (self.initial, self.previous, state):
                copy = deepcopy(s); copy['world']['quests'] = deepcopy(self.initial['world']['quests'])
                normalized.append(copy)
            record['classified'] = asset_observation(*normalized)
            self.previous = deepcopy(state); self.x.save()
        return state

    def initialize(self):
        require(self.initial is None and self.roster_baseline is None, 'Fresh initialization cannot be repeated')
        s = self.x.snapshot('npc300_fresh')
        require(s['world']['map'] in ROUTE and writes(s) == {'zone:send:100': 1, 'zone:send:105': 1},
                'Fresh already selected profile entry without business required')
        selections = [r['body'] for r in self.x.report['requests'] if r['path'] == '/api/characters/select']
        require(selections and type(selections[-1].get('slot')) is int
                and selections[-1]['slot'] == self.profile.slot and selections[-1].get('name') == self.profile.name
                and type(selections[-1].get('epoch')) is int and selections[-1]['epoch'] == s['epoch'],
                'Root same-entry fresh profile selection evidence required')
        self.check(s)
        proof = entry_proof(packet_rows(self.raw, self.entry_offset, self.raw.stat().st_size), s,
                            self.character_profile)
        self.roster_baseline = deepcopy(proof['roster_baseline'])
        self.x.report['npc300_roster_baseline'] = dict(
            character_profile=self.character_profile, epoch=s['epoch'], entry_offset=self.entry_offset,
            records=deepcopy(self.roster_baseline),
            sha256=hashlib.sha256(json.dumps(self.roster_baseline, sort_keys=True,
                                            separators=(',', ':')).encode()).hexdigest())
        self.x.report.setdefault('npc300_entries', []).append(proof); self.x.save()
        if self.initial is None:
            self.initial = self.previous = deepcopy(s); self.quest_expected = deepcopy(s['world']['quests'])
        self.context = (s['epoch'], s['world']['map'])
        self.check(s); self.boundary('fresh', None, s)
        return s

    def validate_gate_arrival(self, before, after, arrival):
        self.x.snapshot('npc300_gate_before_assertions', after)
        require(self.roster_baseline is not None, 'Fresh roster must be locked before a gate')
        proof = transition_proof(before, after, arrival, self.character_profile, self.roster_baseline, roster_baseline_epoch=self.initial['epoch'] if self.initial is not None else None)
        self.x.report.setdefault('npc300_gates', []).append(proof); self.x.save()
        self.boundary('transition', before, after)

    def raw_proof(self, offset, state, *, entry):
        inherited = super().raw_proof(offset, state, entry=entry)
        if entry:
            rows = packet_rows(self.raw, offset, self.raw.stat().st_size)
            if self.transition_target is not None:
                require(sum(r['epoch'] == state['epoch']-1 and r['data'].startswith('b0') for r in rows) == 1,
                        'One actual original B0 from the outgoing entry required')
            require(self.roster_baseline is not None, 'Fresh roster must be locked before a new entry')
            proof = entry_proof(rows, state, self.character_profile, self.roster_baseline, roster_baseline_epoch=self.initial['epoch'] if self.initial is not None else None)
            self.x.report.setdefault('npc300_entries', []).append(proof); self.x.save()
        return inherited

    def cross_gate(self):
        s = self.idle(); source = s['world']['map']; attr, bounds, target, _ = GATES[source]
        require(attr is not None, 'NPC transport cannot be replaced with a gate')
        meta = struct.unpack('<65536H', base64.b64decode(s['world']['map_collision']['metadata_b64']))
        cells = [divmod(i, 256) for i, v in enumerate(meta) if v == attr]
        require(cells and (min(x for x,y in cells), max(x for x,y in cells),
                          min(y for x,y in cells), max(y for x,y in cells)) == bounds,
                'Current original gate metadata differs from reviewed bounds')
        self.transition_target = (s['epoch']+1, target); self.tracked = None
        result = self.walk(gate=True, limit=MAX_MOVES-self.moves)
        self.context = self.transition_target; self.transition_target = None
        return result

    def observe_300(self):
        """One bounded visibility observation from root's fresh configuration.

        The configured cell is never an entity or interaction target. Root owns
        the SHA/report-row/fresh-window binding; this component validates only
        the exact proof shape and uses current non-gate navigation. No A6 here.
        """
        before = self.idle()
        require(before['world']['map'] == '113', 'NPC300 observation requires current113')
        visible = [n for n in before['world']['entities'].values()
                   if n.get('kind') == 5 and n.get('resource') == 300]
        require(len(visible) <= 1, 'Ambiguous current NPC300; no observation search')
        if visible:
            actual = npc(before, 300)
            self.x.report.setdefault('npc300_observations', []).append(dict(
                status='skipped_already_visible', actual=deepcopy(actual), moves=0))
            self.x.save(); return before
        require(not self.observation_attempted, 'NPC300 observation cannot be retried')
        require(self.npc300_observation is not None,
                'Current NPC300 missing; no root-bound observation proof')
        require(not any(self.used[k] for k in ('check_passage','ask_guidance'))
                and before['npc_session']['dialog'] is None, 'Observation only before NPC300 menus or writes')
        remaining = min(32, MAX_MOVES-self.moves)
        require(remaining > 0, 'NPC300 observation movement budget exhausted')
        self.observation_attempted = True
        record = dict(proof=deepcopy(self.npc300_observation), before=deepcopy(before),
                      start_moves=self.moves, limit=remaining, attempted=True, status='planning')
        self.x.report.setdefault('npc300_observations', []).append(record); self.x.save()
        try:
            c = before['world']['map_collision']
            flags = base64.b64decode(c['flags_b64'], validate=True)
            meta = struct.unpack('<65536H', base64.b64decode(c['metadata_b64'], validate=True))
            require(len(flags) == 65536, 'Complete current observation flags required')
            x, y = self.npc300_observation['cell']; goal = None
            for dx, dy in ((0,7),(7,0),(0,-7),(-7,0),(7,7),(7,-7),(-7,7),(-7,-7)):
                candidate = [x+dx,y+dy]
                if not all(0 <= v <= 255 for v in candidate):
                    continue
                index = candidate[0]*256+candidate[1]
                if meta[index] >= 100 or flags[index] & 7:
                    continue
                plan = self.x.page.evaluate('v=>{try{return ('+PLAN+')(v)}catch(e){return null}}',
                    dict(state=before, gate=None, bounds=None, goal=candidate))
                if plan is not None:
                    goal = candidate; break
            require(goal is not None, 'No bounded non-gate observation goal/native route')
            record.update(goal=goal, status='walking'); self.x.save()
            # Inherited walk independently rechecks each current PLAN/flags and
            # native feedback. No second movement/retry or entity driver.
            self.tracked = None
            self.walk(goal=goal, limit=remaining)
            after = self.idle()
            record.update(after=deepcopy(after), moves=self.moves-record['start_moves'])
            self.x.save()  # Missing/mismatched entities retain the actual endpoint.
            require(after['epoch'] == before['epoch'] and after['world']['map'] == '113'
                    and 0 <= record['moves'] <= remaining, 'Observation changed entry or exceeded its budget')
            actual = npc(after, 300)
            record['actual'] = deepcopy(actual); self.x.save()
            require(actual['cell'] == self.npc300_observation['cell'],
                    'Observed NPC300 cell differs from current configuration; root review required')
            require(writes(after).get('zone:send:166',0) == writes(before).get('zone:send:166',0),
                    'Visibility observation must not send A6')
            record['status'] = 'actual_npc_observed'; self.x.save()
            return after
        except Exception as error:
            record.update(status='root_review_required', failure=dict(type=type(error).__name__, message=str(error)[:500]),
                          moves=self.moves-record['start_moves'])
            self.x.save(); raise

    def approach(self, resource, limit):
        s = self.idle(); self.tracked = deepcopy(npc(s, resource))  # No historical fallback.
        require(self.tracked.get('target', self.tracked['cell']) == self.tracked['cell'], 'Static current NPC required')
        try:
            npc(s, resource, near=True); return s
        except AssertionError:
            pass
        target = self.tracked['cell']; goal = None
        for dx, dy in ((0,7),(7,0),(0,-7),(-7,0),(7,7),(7,-7),(-7,7),(-7,-7)):
            candidate = [target[0]+dx, target[1]+dy]
            plan = self.x.page.evaluate('v=>{try{return ('+PLAN+')(v)}catch(e){return null}}',
                                       dict(state=s, gate=None, bounds=None, goal=candidate))
            if plan is not None:
                goal = candidate; break
        require(goal is not None, 'No safe native path to current visible NPC')
        s = self.walk(goal=goal, limit=min(limit, MAX_MOVES-self.moves))
        npc(s, resource, near=True)
        return s

    def read_menu(self, resource, choice):
        require((resource, choice) in ((283,1),(300,1),(300,12)), 'Unreviewed read menu')
        before = self.check(self.x.snapshot('npc300_before_read_'+str(resource)+'_'+str(choice)))
        n = npc(before, resource, near=True); d = before['npc_session']['dialog']
        self.x.panel('npc'); offset = self.raw.stat().st_size
        expected = dict(epoch=before['epoch'], npc_key=n['key'], expected_resource=resource)
        if choice == 1:
            require(d is None, 'Existing dialog requires root review')
            self.x.page.locator('#npc-list').select_option(n['key'])
            path, selector = '/api/npc/open', '#npc-open'
        else:
            require(d and d['npc'] == n['id'] and d['resource'] == resource
                    and [o['id'] for o in d['options']] == [12]
                    and self.receipts and self.receipts[-1]['branch'] == 'no_pass', 'Actual current no-pass menu required')
            expected.update(choice=12, revision=d['revision'])
            path, selector = '/api/npc/select', '#npc-options [data-choice="12"]'
        self.allowed_a6 += 1
        self.x.click(selector, path, expected, fresh=True)
        body = self.x.report['requests'][-1]['body']
        after = self.x.wait(lambda s: s['epoch'] != before['epoch'] or s['npc_session']['uncertain'] or
            not s['npc_session']['pending'] and s['npc_session']['dialog'] and
            s['npc_session']['dialog']['request_id'] == body['request_id'])
        self.x.snapshot('npc300_after_read_before_assertions', after)
        self.check(after); one_a6(before, after)
        packets = [bytes.fromhex(r['data']) for r in captured(self.raw_rows(offset), after, before)]
        replies = [npc_dialog(p) for p in packets if p and p[0] == 0xa7]
        require(len(replies) == 1 and not any(p and p[0] in (0x42,0x43) for p in packets), 'Unique original read A7 required')
        d = after['npc_session']['dialog']; raw = replies[0]
        require(d and d['request_id'] == body['request_id'] and d['resource'] == resource
                and all(d.get(k) == raw[k] for k in ('npc','text','text_encoding_valid','options'))
                and raw['npc'] == n['id'] and all(r['text_encoding_valid'] for r in raw['items']),
                'Actual current full read menu differs')
        if choice == 12:
            require(d['revision'] == expected['revision']+1, 'Read12 menu revision differs')
        if resource == 300:
            text, option, label = READ_TEXT[choice]
            require([(i['id'], i['text']) for i in raw['items']] == [(0,text),(option,label)],
                    'Original300 read menu differs')
        else:
            require(sum(o['id'] == 2 for o in raw['options']) == 1, 'Current283 choice2 missing/ambiguous')
        self.x.report.setdefault('npc300_read_menus', []).append(dict(body=deepcopy(body), raw=packets_to_hex(packets)))
        self.x.save()
        self.x.page.wait_for_function('id=>npcUI.flow.dialog?.request_id===id&&!npcUI.busy', arg=body['request_id'])
        return after

    def transfer_283(self):
        s = self.approach(283, 12)
        require(s['world']['map'] == '057' and 0 < s['world']['player']['level'] < 201, 'Original283 level/map condition')
        before = self.read_menu(283, 1); n = npc(before, 283, near=True); d = before['npc_session']['dialog']
        expected = dict(epoch=before['epoch'], npc_key=n['key'], expected_resource=283, revision=d['revision'], choice=2)
        offset = self.raw.stat().st_size; self.transition_target = (before['epoch']+1, '111'); self.tracked = None
        self.allowed_a6 += 1
        self.x.click('#npc-options [data-choice="2"]', '/api/npc/select', expected, fresh=True)
        after = self.x.wait(lambda s: complete(s) and s['epoch'] != before['epoch'], timeout=60)
        self.x.snapshot('npc283_transfer_before_assertions', after)
        self.check(after); self.validate_gate_arrival(before, after, GATES['057'][3]); self.raw_proof(offset, after, entry=True)
        require(writes(after).get('zone:send:166',0) == writes(before).get('zone:send:166',0)+1,
                'Exactly one actual283 choice2 required')
        self.context = self.transition_target; self.transition_target = None
        return after

    def module_ready(self):
        self.x.page.wait_for_function('''()=>window.worldPreview?.live.ready&&window.npc300GuidanceUI?.bound&&
            questActionUI?.guidance===npc300GuidanceUI&&npc300GuidanceUI.bound.epoch===worldPreview.live.epoch&&
            npc300GuidanceUI.bound.stream===worldPreview.live.generation&&!npc300GuidanceUI.invalid''', timeout=20000)

    def candidate(self, state, action):
        self.check(state); n = npc(state, 300, near=True); m = state['latest'][0]
        c = state['npc300_guidance']['candidate']; d = state['npc_session']['dialog']
        require(state['world']['map'] == '113' and m['cell'] == m['target'],
                'Stationary authoritative owner required; no automatic pre-write resync')
        require(c and set(c) == CANDIDATE_FIELDS and c['action'] == action and c['epoch'] == state['epoch']
                and c['npc_key'] == n['key'] and c['expected_resource'] == 300
                and d and d['npc'] == n['id'] and d['resource'] == 300 and d['revision'] == c['revision']
                and [o['id'] for o in d['options']] == [2 if action == 'check_passage' else 32]
                and c['expected'] == dict(quests=state['world']['quests'], gold=state['world']['player']['gold'],
                                         inventory=state['world']['inventory']), 'Fresh exact menu/candidate required')
        GuidanceIntent('offline-validation', action, c['expected'], npc=n['id'], sequence=0)
        return deepcopy(c)

    def preview(self, candidate):
        self.module_ready(); self.x.panel('npc')
        choice = 2 if candidate['action'] == 'check_passage' else 32
        self.x.page.locator('#npc-options [data-choice="'+str(choice)+'"]').click()
        require(self.x.page.evaluate('c=>npc300GuidanceUI.draftValid()&&npc300GuidanceUI.busy&&questActionUI.busy&&JSON.stringify(npc300GuidanceUI.draft.candidate)===JSON.stringify(c)', candidate),
                'Normal menu preview must freeze the exact current candidate')

    def transact(self, action):
        require(not self.used[action], 'Each NPC300 action may be attempted only once')
        before = self.x.snapshot('npc300_before_cancel_'+action); c = self.candidate(before, action)
        count = len(self.x.report['requests']); self.preview(c); self.x.shot('npc300_cancel_'+action)
        self.x.page.locator(ROLE.format('cancel')).click()
        after = self.check(self.x.snapshot('npc300_cancel_'+action))
        require(len(self.x.report['requests']) == count and writes(after) == writes(before)
                and self.x.page.evaluate('()=>!npc300GuidanceUI.draft&&!npc300GuidanceUI.busy&&!questActionUI.busy'),
                'Preview/cancel must produce zero POST')
        offset = self.raw.stat().st_size; before = self.x.snapshot('npc300_before_confirm_'+action)
        c = self.candidate(before, action); self.preview(c)
        final = self.x.snapshot('npc300_frozen_'+action)
        require(self.candidate(final, action) == c, 'Frozen preview changed')
        self.boundary('confirm_before', before, final)
        self.used[action] = True; self.allowed_a6 += 1
        self.x.report.setdefault('npc300_attempts', []).append(dict(candidate=c, raw_offset=offset, attempted=True))
        self.x.save()
        self.x.click(ROLE.format('confirm'), PATH, c, fresh=True)
        body = deepcopy(self.x.report['requests'][-1]['body'])
        terminal = self.x.wait(lambda s: s['epoch'] != before['epoch'] or
            bool((s.get('npc300_guidance') or {}).get('operation')) and
            s['npc300_guidance']['operation']['request_id'] == body['request_id'] and
            s['npc300_guidance']['operation']['status'] != 'pending', timeout=40)
        self.x.snapshot('npc300_terminal_before_assertions_'+action, terminal)
        raw = self.raw_rows(offset); self.x.report.setdefault('npc300_transaction_raw', []).append(raw); self.x.save()
        op = receipt_proof(final, terminal, body, raw)
        # Do not reset the asset baseline: accept ONLY the actually proven rows.
        accepted = deepcopy(self.quest_expected); accepted.update(op['observed']['quests'])
        require(accepted == terminal['world']['quests'], 'Only actually observed quest rows may advance')
        self.quest_expected = accepted
        self.check(terminal); self.receipts.append(op)
        self.x.report['npc300_receipts'] = deepcopy(self.receipts); self.x.save()
        self.module_ready()
        self.x.page.wait_for_function('o=>{const u=npc300GuidanceUI,r=u.state.operation;return r?.request_id===o.request_id&&r.status===o.status&&r.branch===o.branch&&r.result===o.result&&!u.busy}', arg=op, timeout=20000)
        self.x.shot('npc300_reply_'+action)
        return terminal

    def refresh(self):
        before = self.check(self.x.snapshot('npc300_before_refresh')); count = len(self.x.report['requests'])
        self.x.page.reload(wait_until='domcontentloaded'); self.module_ready()
        after = self.check(self.x.snapshot('npc300_after_refresh'))
        require(len(self.x.report['requests']) == count and writes(after) == writes(before)
                and all(after[k] == before[k] for k in ('epoch','entry_generation','transport','npc300_guidance')),
                'Hard refresh replayed or changed current receipt/context')
        self.x.panel('quest')
        require(self.x.page.locator(ROLE.format('confirm')).is_disabled()
                and '保存结果尚未核验' in self.x.page.locator(ROLE.format('status')).inner_text(),
                'Refreshed receipt must disable confirmation and retain the save limitation')
        self.x.shot('npc300_refreshed'); self.x.report['npc300_refresh_zero_POST'] = True; self.x.save()
        return after

    def recover(self, stage):
        require(stage in ('pre_resync','post_resync') and not self.used[stage], 'Recovery budget exhausted')
        require(callable(getattr(self.x, 'npc300_boundary', None)),
                'Root trusted attempt/authentication boundary required before recovery')
        before = self.check(self.x.snapshot('npc300_before_'+stage))
        if stage == 'pre_resync':
            require(self.allow_pre_write_resync and before['world']['map'] == '113'
                    and not any(self.used[k] for k in ('check_passage','ask_guidance'))
                    and before['npc_session']['dialog'] is None
                    and before['latest'][0]['cell'] != before['latest'][0]['target'],
                    'Explicit pre-write resync only before300 menus for current C!=T')
            npc(before, 300, near=True)
        else:
            require(self.receipts and not self.used['post_resync'], 'Only one completed terminal recovery')
        m = before['latest'][0]; c = before['world']['map_collision']
        # saved_path's original collision wrapper only permits017/059/023.
        # Use the SAME production native algorithm and all non-gate checks here.
        path = self.x.page.evaluate('v=>new WorldNavigation.Navigation(256,256,Uint8Array.from(atob(v.flags),x=>x.charCodeAt(0))).findNative({x:v.a[0],y:v.a[1]},{x:v.b[0],y:v.b[1]})',
                                    dict(flags=c['flags_b64'], a=m['cell'], b=m['target']))
        meta = struct.unpack('<65536H', base64.b64decode(c['metadata_b64']))
        require(path['status'] == 'ok' and 1 <= len(path['path']) <= 49
                and all(meta[p['x']*256+p['y']] < 100 for p in path['path']), 'Bounded saved native non-gate path required')
        saved = [[p['x'],p['y']] for p in path['path']]
        offset = self.raw.stat().st_size; count = len(self.x.report['requests'])
        self.used[stage] = True; self.x.report['npc300_recovery_attempts'] = deepcopy(self.used); self.x.save()
        self.boundary(stage+'_before', before, before)
        self.x.write('/api/resync', {'epoch':before['epoch']},
                     lambda:self.x.page.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})', before['epoch']))
        after = self.x.wait(lambda s: complete(s) and s['epoch'] != before['epoch'], timeout=60)
        self.x.snapshot('npc300_after_'+stage+'_before_assertions', after)
        # Public epochs advance at ordinary gates; a GameClient attempt does
        # not. Root captured origin_close from its trusted attempt at dispatch
        # and independently checked auth_progress plus accepted latest_state.
        # Require that proof BEFORE adoption here; never infer it from last_close.
        self.boundary(stage, before, after)
        close = after['transport']['last_close']
        require(type(close) is dict and set(close) == {'epoch','complete','roles'}
                and type(close['epoch']) is int and close['epoch'] >= 0 and close['complete'] is True
                and close['roles'] == ['login','manager']+['zone']*before['transport']['zone_connections'],
                'Complete original owned connection roles required')
        require(after['epoch'] == before['epoch']+1 and after['retry'] == before['retry']+1
                and after['entry_generation'] > before['entry_generation']
                and after['world']['map'] == before['world']['map'] and after['world']['player']['cell'] in saved
                and writes(after) == {'zone:send:100':1,'zone:send:105':1}
                and after['transport']['zone_connections'] == 1 and not after['transport']['handoffs']
                and [r['path'] for r in self.x.report['requests'][count:]] == ['/api/resync'],
                'Complete recovery/path/owned close/no-replay proof failed')
        self.allowed_a6 = 0; self.context = (after['epoch'],after['world']['map']); self.tracked = None
        self.raw_proof(offset, after, entry=True); self.check(after)
        if stage == 'post_resync': historical_receipt(self.receipts[-1], after)
        else:
            self.tracked = deepcopy(npc(after, 300, near=True))
            require(after['latest'][0]['cell'] == after['latest'][0]['target'], 'Recovered stationary owner required')
        self.module_ready(); self.x.panel('quest'); self.x.shot('npc300_'+stage)
        return after

    def run(self):
        require(not self.ran, 'Flow instance cannot be rerun'); self.ran = True
        require(self.raw.is_file() and not self.raw.is_symlink(), 'Root full RX capture required')
        try:
            s = self.initialize()
            for source in ('017','003'):
                if s['world']['map'] == source: s = self.cross_gate()
            if s['world']['map'] == '057': s = self.transfer_283()
            if s['world']['map'] == '111': s = self.cross_gate()
            require(s['world']['map'] == '113', 'Finite route must reach113')
            npc300_start_moves = self.moves
            self.observe_300()
            s = self.approach(300, 32-(self.moves-npc300_start_moves))
            require(s['npc_session']['dialog'] is None, 'No prior300 dialog permitted')
            if s['latest'][0]['cell'] != s['latest'][0]['target']:
                require(self.allow_pre_write_resync, 'C!=T needs explicitly authorized pre-write recovery')
                self.recover('pre_resync')
            self.read_menu(300, 1); self.transact('check_passage')
            if self.receipts[-1]['branch'] == 'no_pass':
                self.read_menu(300, 12); self.transact('ask_guidance')
            else:
                require(self.receipts[-1]['branch'] == 'pass', 'Unknown branch; no further service writes')
                require(self.x.page.locator('#npc-options [data-choice="22"]').is_disabled(), '22 must remain disabled')
            self.refresh(); self.recover('post_resync'); result = self.cross_gate()
            require(result['world']['map'] == '111', 'Normal return111 required')
            self.x.report.update(npc300_status='observed_public_reply_recovery_and_return', npc300_moves=self.moves,
                                 persistence_verified=False, npc300_seconds=time.monotonic()-self.started)
            self.x.save(); return result
        except Exception as error:
            self.x.report.update(npc300_status='root_review_required',
                npc300_failure=dict(type=type(error).__name__, message=str(error)[:500]), npc300_moves=self.moves)
            try: self.x.snapshot('npc300_failed_current')
            except Exception: pass
            self.x.save(); raise
        finally:
            # Root retains the file itself, including entry packets before run.
            self.x.report['npc300_used'] = dict(self.used, observation=self.observation_attempted); self.x.save()


def packets_to_hex(packets):
    return [p.hex() for p in packets]
