"""Reuse a pinned, root-accepted six-pocket endpoint for entry.

No transport, authentication or business actions. Earlier opaque archives are
historical inputs to the accepted run, not executable dependencies of this one.
The accepted run's report, raw, source archive, replay and release remain pinned.
"""
from copy import deepcopy
from pathlib import Path
from collections import Counter
import gzip
import hashlib
import json
import counter_learning_assets as c
import slot2_exit_assets as route
import slot2_route023_assets as travel
from single7_assets import _protect
from test_pet_target_live import preparation_lifecycle, positive_lifecycle, origin_bytes
from dye807_assets import command_writes, heartbeat_count
from test_storage_expansion_recovery import utc_seconds
from owner_pet_positive_assets import _remote_monster_tail

require, equal = c.require, c.raw_equal
ROOT = Path(__file__).resolve().parents[2]
KEYS = {f'1:{i}' for i in range(6)}


def entry(state, rows):
    """Existing full023 entry proof, including the absent-empty entity seed."""
    w = state['world']; visible = route.remote_visibility(state['epoch'], c.prefix(state, rows))
    candidate = deepcopy(state)
    if 'entity_generation' not in w:
        require(visible['entity_generation'] == 0 and type(w['entities']) is dict and not w['entities'], 'Only empty initial visibility may omit generation')
        candidate['world']['entity_generation'] = 0
    else:
        require(type(w['entity_generation']) is int and 0 <= w['entity_generation'] <= 2**53-1 and w['entity_generation'] == visible['entity_generation'], 'Exact current visibility generation')
    proof = route.entry(candidate, rows, map_id='023')
    require(set(w['pets']) == KEYS and len(w['inventory']['pocket']) == 18, 'Six pockets and complete18 inventory')
    pet = w['pets']['1:1']
    require(pet['resource'] == 208 and pet['variant'] == 0 and type(pet['budget']) is int and pet['budget'] == 3, 'Ordinary recalled208 in pocket1')
    require(w['pet_operation'] is None and equal(w['combat'], dict(target=None, events=[])), 'New entry has no inherited business')
    require(equal(command_writes(state), {'zone:send:100':1, 'zone:send:105':1}), 'Zero-business authenticated entry')
    heartbeat_count(state, 7)
    life = preparation_lifecycle(state, rows)
    require(len(state['latest']) == 1 and type(state['latest'][0].get('generation')) is int and state['latest'][0]['generation'] == 0, 'New owner-only motion seed')
    proof.update(lifecycle_revision=life.snapshot()['revision'], missing_empty_entity_generation='entity_generation' not in w, original_snapshot_modified=False)
    return proof


class CompletedGrowthReference:
    """Explicit growth or one recall-only completion, pinned by the caller."""
    def __init__(self, config, *, root=ROOT, flow='growth'):
        require(flow in ('growth', 'bounded_growth', 'recall_only', 'recovery_only'), 'Explicit completed growth, recall-only or recovery-only reference')
        self.flow = flow
        require(type(config) is dict and set(config) == {'files', 'pins', 'audit_status', 'online_epoch', 'offline_epoch'}, 'Explicit complete reference configuration')
        self.root = Path(root); self.config = deepcopy(config); self.PINS = deepcopy(config['pins'])
        self.files = deepcopy(config['files'])
        require(set(self.files) == {'report', 'raw', 'archive', 'audit', 'replay', 'lease'}, 'Exactly six accepted evidence artifacts')
        require(set(self.PINS) == set(self.files.values()), 'Pin every artifact; no implicit external input')
        for path, digest in self.PINS.items():
            require(type(path) is str and not Path(path).is_absolute() and '..' not in Path(path).parts, 'Repository-relative evidence path')
            require(type(digest) is str and len(digest) == 64 and all(v in '0123456789abcdef' for v in digest), 'Exact SHA256 pin')
        require(all(type(config[k]) is int and config[k] > 0 for k in ('online_epoch', 'offline_epoch')) and config['offline_epoch'] > config['online_epoch'], 'Exact closed prior epochs')
        require(type(config['audit_status']) is str and config['audit_status'].startswith('root_actual'), 'Explicit root acceptance status')
        self.OPAQUE_EVIDENCE = (self.files['archive'],)
        self.EXTRA = (__file__, *[p for p in self.PINS if p not in self.OPAQUE_EVIDENCE])

    def fixed_bytes(self, path):
        data = (self.root / path).read_bytes()
        require(hashlib.sha256(data).hexdigest() == self.PINS[path], 'Pinned reference changed: ' + path)
        return gzip.decompress(data) if path.endswith(('.json.gz', '.ndjson.gz')) else data

    def fixed(self, path):
        return json.loads(self.fixed_bytes(path))

    def load_reference(self):
        f = self.files
        archive = self.root / f['archive']
        with archive.open('rb') as stream:
            archive_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
        require(archive_hash == self.PINS[f['archive']], 'Accepted execution archive changed')
        report_bytes, raw_bytes = self.fixed_bytes(f['report']), self.fixed_bytes(f['raw'])
        r = json.loads(report_bytes); a = self.fixed(f['audit']); replay = self.fixed(f['replay']); lease = self.fixed(f['lease'])
        online, offline = self.config['online_epoch'], self.config['offline_epoch']
        require(r['status'] == a['original_status'] == 'observed_requires_root_review' and not r.get('failure') and not r['errors'], 'Only fully successful observed growth batches')
        require(r['actual_game_server'] is True and r['synthetic_events'] is False and a['status'] == self.config['audit_status'], 'Exact actual root acceptance')
        require(all(a[k] is True for k in ('full_assets_verified', 'full_motion_verified', 'normal_recall_performed', 'complete_six_pockets')), 'Complete accepted assets/motion/recall')
        require(a['report_sha256'] == lease['report_sha256'] == hashlib.sha256(report_bytes).hexdigest() and a['raw_sha256'] == lease['raw_sha256'] == r['raw_sha256'] == hashlib.sha256(raw_bytes).hexdigest(), 'Exact original report and raw binding')
        require(a['source_count'] == len(r['source_sha256']) and a['source_archive_sha256'] == archive_hash, 'Original source archive bound to root audit')
        require(lease['status'] == 'released' and lease['slot'] == 2 and lease['offline_epoch'] == a['offline_epoch'] == offline and lease['normal_close_verified'] is True, 'Root released exact prior entry')
        require(lease['root_audit_sha256'] == hashlib.sha256(self.fixed_bytes(f['audit'])).hexdigest(), 'Release binds exact root audit')
        cycles = r['growth_cycles']; count = len(cycles)
        growth_flow = self.flow in ('growth', 'bounded_growth')
        require(1 <= count <= 3 and all(v['cycle_index'] == i and v['status'] == 'business_segment_observed' and type(v['attack_count']) is int and v['attack_count'] in (0, 1) for i, v in enumerate(cycles)), 'Complete cycles with exact single-attack counts')
        attacks = sum(v['attack_count'] for v in cycles)
        moves = 0
        if growth_flow:
            require(type(r.get('growth_batch')) is dict, 'Explicit completed growth batch required')
            batch = r['growth_batch']
            moves = batch['moves']
            require(type(moves) is int and 0 <= moves <= (4 if self.flow == 'bounded_growth' else 0), 'Explicit bounded pre-growth navigation only')
            require(batch['cycles'] == count and batch['attacks'] == batch['settled'] == attacks and batch['poisoned'] is False, 'Every attempted attack settled in a complete unpoisoned batch')
            require(all(a[k] == count for k in ('cycles', 'summons', 'recalls')) and a['attacks'] == attacks and a['moves'] == moves, 'Accepted actual business counts')
            require(a['settlement_proofs'] == attacks, 'Every attack has an accepted settlement')
            for i, cycle in enumerate(cycles):
                if cycle['attack_count'] == 0:
                    require(self.flow == 'bounded_growth' and i == count-1 and not cycle.get('attack') and (cycle.get('no_current_reachable_target') is True or cycle.get('passive_recovery_status') == 'deadline_without_attack'), 'Only explicit final no-target or recovery-timeout recall may omit attack')
            business = [path for cycle in cycles for path in (['/api/pets/summon'] + (['/api/attack'] if cycle['attack_count'] else []) + ['/api/pets/recall'])]
        elif self.flow == 'recall_only':
            require(count == 1 and attacks == 0 and not r.get('growth_batch') and not cycles[0].get('summon') and not cycles[0].get('attack'), 'Exactly one completed recall, no growth business')
            business = ['/api/pets/recall']
        else:
            require(count == 1 and attacks == 0 and not r.get('growth_batch') and cycles[0].get('summon')
                    and not cycles[0].get('attack') and cycles[0].get('recovery_only') is True,
                    'Exactly one completed noncombat summon/recovery/recall')
            require(cycles[0].get('passive_recovery_status') in ('full_from_server', 'deadline_without_attack')
                    and a.get('recovery_only') is True and a.get('summons') == a.get('recalls') == 1
                    and a.get('attacks') == a.get('moves') == 0,
                    'Explicit accepted noncombat result and counts')
            require(all(v['proof'].get('recovery_only') is True and type(v['proof'].get('pet_recovery_history')) is dict
                        for v in r['root_growth_checks']), 'Every accepted prefix retains noncombat recovery history')
            business = ['/api/pets/summon', '/api/pets/recall']
        require(equal(replay['checks'], r['root_growth_checks']) and equal(replay.get('settlement', []), r.get('root_settlement_checks', [])) and equal(replay['registration'], r['motion_http_registration']) and equal(replay.get('checkpoints', []), r.get('cycle_checkpoints', [])), 'Root replay of every actual recorded proof')
        require(a['root_growth_proofs'] == len(replay['checks']) and a['prewrite_proofs'] == len(r['business_prewrite_checks']) and len(replay.get('settlement', [])) == attacks and len(replay['registration']) == len(business) and len(replay.get('checkpoints', [])) == count-1, 'Exact accepted proof boundaries')
        require([q['path'] for q in r['requests']] == ['/api/login', '/api/characters/select'] + ['/api/move']*moves + business + ['/api/logout'] and all(type(q['http_status']) is int and q['http_status'] == 200 for q in r['requests']), 'Only bounded preparation then actual normal lifecycle and attacks')
        states = [v['state'] for v in r['steps'] if v['step'] == 'growth_before_close']; require(len(states) == 1, 'Unique actual completed endpoint')
        last = deepcopy(states[0]); w = last['world']; rows = [json.loads(v) for v in raw_bytes.splitlines() if v.strip()]
        require(last['epoch'] == online and w['map'] == '023' and w['player']['name'] == '1707120702' and set(w['pets']) == KEYS, 'Current accepted slot2 six-pocket endpoint')
        require(len(rows) == a['raw_count'] and {q['epoch'] for q in rows} == {online}, 'Complete original single-entry raw capture')
        owner = deepcopy(w['player']); last75 = None
        if moves:
            owner, last75 = self._navigation(r, replay, a, rows, last, moves)
        else:
            require(not r.get('dispatch_moves') and not r.get('route_proofs') and not r.get('move_prewrite_checks'), 'No uncounted owner movement')
            require(len(last['latest']) == 1 and last['latest'][0]['cell'] == last['latest'][0]['target'] == w['player']['cell'], 'Stationary owner endpoint without navigation')
        life = preparation_lifecycle(last, rows)
        dispatch = r['dispatch_business'][-1]; body = dispatch['body']
        require(dispatch['kind'] == 'recall' and equal(body, cycles[-1]['recall']['body']) and equal(body, r['requests'][-2]['body']), 'Final actual recall HTTP/body binding')
        recall = positive_lifecycle(dispatch['before'], last, body, body['request_id'], preparation_lifecycle(dispatch['before'], rows), rows, summon=False, pocket_slot=1, active_slot=0)
        require(recall['receipt']['status'] == 'confirmed' and equal(cycles[-1]['recall']['after']['world']['pets'], w['pets']), 'Actual complete recall and canonical six-pet endpoint')
        final = replay['last_full_proof'] if growth_flow else replay['checks'][-1]['proof']
        require(final['stage'] == 'complete' and final['epoch'] == online and final['full_assets_verified'] is True and final['motion']['full_motion_verified'] is True and final['raw_count'] == len(c.prefix(last, rows)), 'Pinned root complete endpoint proof')
        endpoint = [a['owner_xp'][-1], a['pet_xp'][-1], a['gold'][-1]] if growth_flow else [a['owner_XP'], a['pet_XP'], a['gold']]
        require([int(w['player']['experience']), int(w['pets']['1:1']['experience']), w['player']['gold']] == endpoint, 'Actual accepted completed endpoint')
        tail = [q for q in rows if q['received_ms'] > last['bridge_ms']]
        require(equal(tail, a['tail']), 'Exact original captured tail')
        entities = deepcopy(w['entities']); generation = w['entity_generation']; tailproof = []
        for row in tail:
            generation, proof = _remote_monster_tail(entities, generation, online, row); tailproof.append(proof)
        require(equal(tailproof, a['tailproof']) and a['tail_owned_assets_changed'] is False, 'Only proved remote tail changes')
        terminal = r['terminal_state']
        require(terminal['epoch'] == offline and terminal['phase'] == 'offline' and terminal['world'] is None and terminal['pending'] is None and not terminal['latest'] and terminal['ready'] is False and terminal['connected'] is False, 'Original complete offline endpoint')
        require(equal(terminal['transport'], dict(last_close=dict(epoch=online, complete=True, roles=['login', 'manager', 'zone']), manager_login_result=None, zone_port=None, zone_connections=0, handoffs=[])) and all(r[k] is True for k in ('normal_close_verified', 'ended_offline', 'source_hashes_stable', 'within_root_budget')), 'Original normal close and finite source stability')
        counts = Counter(int(q['data'][:2], 16) for q in c.logical_rows(rows)); rx = {int(k[13:]):v for k,v in terminal['packet_counts'].items() if k.startswith('zone:receive:')}
        require({k:rx.get(k,0)-counts.get(k,0) for k in set(rx)|set(counts) if rx.get(k,0)!=counts.get(k,0)} == {0x65:1, 0xce:1}, 'Known initial metadata-only payload boundary')
        return dict(state=last, rows=rows, owner=owner, prior_pet_operation=deepcopy(w['pet_operation']), prior_combat=deepcopy(w['combat']), tail=tail, offline_epoch=offline, online_interval={'start':r['clock_start']['utc'], 'end':r['clock_end']['utc']}, source_sha256=deepcopy(self.PINS), last75=last75, recall_proof=recall, lifecycle_revision=life.snapshot()['revision'], historical_opaque_sha256=deepcopy(r['opaque_evidence_sha256']), historical_opaque_rehashed=False, root_acceptance_verified=True, persistence_verified=False)

    def _navigation(self, report, replay, audit, rows, last, count):
        """Replay existing route proofs; only the accepted75 target predicts new66."""
        checks = report['root_asset_checks']; fresh = next(v['state'] for v in report['steps'] if v['step'] == 'fresh_entry')
        guard = travel.Route023Assets(fresh, rows, allow_terminal_interior=True); moves = []
        require(equal(checks, replay['route_checks']), 'Root replay binds original navigation observations')
        for item in checks:
            proof = item['proof']
            if proof.get('kind') == 'ordinary_route72':
                got = guard.accept_move(item['state'], proof['body'], report['requests'], rows, proof['geometry']); moves.append(got)
            else:
                got = guard.observe(item['state'], rows)
            require(equal(got, proof), 'Original complete navigation proof differs')
        require(len(moves) == len(report['dispatch_moves']) == count and equal(moves, report['route_proofs']) and equal(moves, replay['moves']), 'All bounded original route moves')
        pre = report['move_prewrite_checks']
        require(len(pre) == 2*count and [p['dispatch'] for p in pre] == [False, True]*count, 'Actual arm/dispatch pair per move')
        for i, dispatch in enumerate(report['dispatch_moves']):
            require(dispatch['final_gate'] is False and dispatch['budget_moves'] == i+1 and equal(dispatch['body'], moves[i]['body']) and equal(dispatch['geometry'], moves[i]['geometry']), 'Original ordinary move dispatch')
            for item in pre[2*i:2*i+2]:
                travel.intent(item['before'], item['body'], item['geometry'], allow_terminal_interior=True)
                require(equal(item['body'], dispatch['body']), 'Paired current movement intent')
            require(equal(pre[2*i+1]['before'], dispatch['before']) and equal(pre[2*i+1]['geometry'], dispatch['geometry']), 'Exact dispatch preimage and geometry')
        require(equal(replay['navigation'], audit['navigation']) and equal(replay['navigation'], report['growth_navigation_boundary']), 'Root original journal navigation boundary retained')
        boundary = report['navigation_boundary']
        require(guard.previous['bridge_ms'] <= boundary['bridge_ms'] <= report['growth_cycles'][0]['summon']['before']['bridge_ms'], 'All owner moves precede first summon')
        updates = [v for v in c.prefix(last, rows) if v['data'].startswith('75')]
        require(len(updates) == count and equal(updates[-1], moves[-1]['raw75']) and equal(updates[-1], audit['last75']), 'Exact final accepted original75')
        motion = last['latest']
        require(len(motion) == 1 and motion[0]['slot'] == 0 and motion[0]['position_valid'] is True and motion[0].get('position_requires_resync') is False, 'Current accepted owner motion')
        decoded = c.decode_update(bytes.fromhex(updates[-1]['data']))
        require(all(equal(motion[0][k], decoded[k]) for k in ('slot', 'cell', 'target', 'deadline')) and equal(decoded['target'], audit['expected_saved_cell']), 'Last75 decoded motion matches current endpoint')
        # Original75 carries no budget; the production decoder returns None.
        require(decoded['budget'] is None and equal(motion[0]['budget'], fresh['latest'][0]['budget']) and equal(motion[0]['generation'], report['dispatch_moves'][-1]['body']['actors'][0]['generation']), 'Inherited owner budget and current movement generation')
        owner = deepcopy(last['world']['player']); owner['cell'] = deepcopy(decoded['target'])
        return owner, deepcopy(updates[-1])

    def compare_fresh(self, fresh, rows, *, current_start, current_fresh):
        ref = self.load_reference(); old = ref['state']
        for clock in (current_start, current_fresh):
            require(type(clock) is dict and set(clock) == {'utc', 'monotonic_ms'}, 'Exact actual clocks'); c.clock(clock['monotonic_ms'])
        wall = utc_seconds(current_fresh['utc'])-utc_seconds(current_start['utc']); mono = (current_fresh['monotonic_ms']-current_start['monotonic_ms'])/1000
        require(0 <= wall <= 180 and 0 <= mono <= 180 and abs(wall-mono) <= 1 and utc_seconds(current_start['utc']) >= utc_seconds(ref['online_interval']['end']), 'Forward bounded180s entry')
        require(type(fresh['epoch']) is int and fresh['epoch'] > ref['offline_epoch'], 'New entry after the exact released predecessor')
        proof = entry(fresh, rows); prefix = c.prefix(fresh, rows)
        require(current_start['monotonic_ms'] <= min(v['received_ms'] for v in prefix) <= fresh['bridge_ms'] <= current_fresh['monotonic_ms'], 'Original complete entry within actual time window')
        want, got = deepcopy(ref['owner']), deepcopy(proof['player66'])
        for player in (want, got):
            for key in ('entity_id', 'hp', 'max_hp', 'mp', 'max_mp'): player.pop(key, None)
        require(equal(want, got), 'New original66 equals complete saved owner, including raw HP/MP')
        expected = deepcopy(old); expected['world']['player']['cell'] = deepcopy(ref['owner']['cell'])
        _protect(expected, fresh, cross=True)
        changes = []
        for key, pet in old['world']['pets'].items():
            before, after = origin_bytes(pet), origin_bytes(fresh['world']['pets'][key])
            changes.append(dict(key=key, before=before.hex(), after=after.hex(), offsets=[i for i in range(120) if before[i]!=after[i]]))
        return dict(status='strict_slot2_six_pocket_fresh_assets_verified', prior_epoch=old['epoch'], fresh_epoch=fresh['epoch'], full_assets=True, full_assets_verified=True, entry_proof=proof, raw_changes=changes, prior_pet_operation=ref['prior_pet_operation'], tail=ref['tail'], original_snapshots_modified=False, previous_cached_cell=old['world']['player']['cell'], expected_saved_cell=ref['owner']['cell'], original_last75=ref['last75'], owner_position_exception_used=ref['last75'] is not None, persistence_verified=False, global_vital_rollback_resolved=False, authorization_granted=False)
