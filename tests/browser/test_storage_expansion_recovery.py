"""T489 root-only single 2500000GP expansion recovery. Offline help/preflight.

Production F803 old50 reply applies first; abort and raise before buffered BE.
Fresh66/68 and explicit08 verify current60; old partial receipt stays conflict.
"""
import argparse
import asyncio
import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import math
import time
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t489_deposit_helpers', ROOT / 'tests/browser/test_storage_deposit_recovery.py')
deposit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deposit)
base, storage = deposit.base, deposit.storage
require, sha, read_json, save_json = base.require, base.sha, base.read_json, base.save_json
source_digest, commit = base.source_digest, base.commit
persistent_epoch, cleanup_owned = base.persistent_epoch, base.cleanup_owned
BoundaryError = base.BoundaryError
complete, wait_for = deposit.complete, deposit.wait_for
import check_storage_expansion_live as expansion
from pet_view import PetView
IDENTITY = dict(slot=0,name='arlen1707')
PRICE, GOLD_BEFORE = 2500000, 4171724835
OLD_PURCHASE_ID = '3d3c2e79-9a7e-4061-8673-e620d0f443fc'
OLD_IDS = deposit.OLD_IDS | {OLD_PURCHASE_ID, '532dc2ce-f98a-431b-ad0d-d17a1b4dec64', '404882a1-6245-45e8-8345-832d849229f5'}
OWN = ('tests/browser/test_storage_expansion_recovery.py','tests/unit/test_storage_expansion_recovery_driver.py',
       'scripts/check_storage_expansion_recovery.sh','docs/tasks/T489-storage-expansion-recovery.md',
       'docs/tasks/T493-expansion-duration-recovery.md')
PINS = {
 'docs/evidence/t483-storage-expansion-02/report.json':'409870810fec728ca79d14ff46740f1b49b5ef13c02041f9ff6a80cf7ff074fd',
 'docs/evidence/t483-root-verification-02.json':'209d86353d6883ed5f979f6d49b4dbcf0899a4768a7dde6760b25e3458525209',
}
DURATION_PINS = {
 'docs/evidence/t489-timed-profile-source.json':'109f479488a1391d194b4a08693971f1d8377e4347894783ba378f57375b0367',
 'docs/evidence/t489-expansion-recovery-01/report.json':'a89972c713d2805acd32316588c05002f1c8fcec2203ee35a8f24ba117e0319d',
 'docs/evidence/t489-root-verification-01.json':'e6146fe146caaefb866d9a7568e7c84b3b8c8ccf264370c55b4bc25d720f9280',
 'docs/tasks/T252-item-duration-semantics.md':'765e8e2fa665051d69ab27c569def2e34e0d8d78401cf87ae7c90d15a5a190e3',
 'tools/research_item_duration.py':'a3ba87303d070977dcc2d879ad3eeca551e4ebdbf90fdd9ea31a5e80de93eb34',
}
TIMED_TYPES = {940:2,1411:2,1412:2,1050:2,4225:2,1051:2,3746:1,4515:1,3709:1,9315:1,9001:1,9485:1}
CATALOG = dict(unowned=0,pet_capacity=50,pets={},item_capacity=50,items={},stored_gold=4200000000)
AFTER_CATALOG = dict(CATALOG,pet_capacity=60,item_capacity=60)


def hashes():
    paths = {p for p in deposit.HELPERS if p.suffix == '.py' and 'tests/unit' not in str(p)}
    paths |= {Path(deposit.__file__),Path(expansion.__file__),Path(expansion.reentry.__file__)} | set((ROOT / 'gateway').glob('*.py')) | {ROOT / n for n in (*OWN,*PINS,*DURATION_PINS,'docs/tasks/T460-storage-server-contract.md','docs/evidence/t460-storage-source.json','docs/tasks/T270-pet-recall-confirmation.md')}
    result = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    require(all(result[n] == digest for n,digest in (PINS|DURATION_PINS).items()), 'Pinned actual/static evidence changed')
    return result


def verify_offline(state,epoch,close_epoch):
    # A finished recovery Probe retains retry=1 after normal logout. Keep its
    # actual value; offline validity depends on complete close, not retry reset.
    require(type(epoch) is int and epoch > 0 and type(close_epoch) is int and close_epoch == epoch-1,
            'Exact prior offline/close epochs required')
    require(state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('epoch') == epoch and state.get('connected') is False
            and state.get('ready') is False and state.get('world',object()) is None
            and type(state.get('retry')) is int and state['retry'] >= 0
            and type(state.get('transport')) is dict
            and state['transport'].get('last_close') == dict(epoch=close_epoch,complete=True,roles=['login','manager','zone']),
            'Pinned root complete offline state differs')


def baseline():
    require(all(sha(ROOT/n) == digest for n,digest in PINS.items()),'Pinned T483 actual evidence changed')
    r,v = [read_json(ROOT/n) for n in PINS]
    require(r['tool'] == 'T483' and r['status'] == 'observed' and r['actual_game_server'] is True
        and r['synthetic_events'] is False and r['ended_offline'] is True
        and r['source_hashes_stable'] is True and r['assets_stable'] is True
        and r['commit_start'] == r['commit_end'] == v['source_commit'] == '2d86cee681edcbb96994ac9dac40acdda01b4a5a'
        and v['status'] == 'verified_single_normal_expansion'
        and v['report_sha256'] == PINS[next(iter(PINS))], 'Verified actual T48302 required')
    op = r['receipts']['purchase']
    require(op['request_id'] == OLD_PURCHASE_ID and op['status'] == 'confirmed'
        and op['reply_observed'] is True and op['gold_observed'] is True
        and op['expected_gold_after'] == GOLD_BEFORE
        and r['warehouse_after']['state']['catalog'] == CATALOG,'Existing confirmed purchase must never repeat')
    verify_offline(r['last_terminal_state'],116,115)
    reference = deepcopy(r['last_public'])
    motion = [m for m in r['last_motion'] if m['slot'] == 0]
    require(len(motion) == 1 and motion[0]['position_valid'] is True
        and motion[0]['target'] == [144,127] and reference['player']['gold'] == GOLD_BEFORE
        and reference['map'] == '111' and len(reference['inventory']['pocket']) == 20
        and len(reference['inventory']['equipment']) == 11 and len(reference['pets']) == 8,
        'Pinned complete current assets/last authoritative movement required')
    # Public player.cell is the old projection. The last server75 target is the
    # expected saved endpoint, to be checked against actual fresh66 (never moved).
    reference['player']['cell'] = deepcopy(motion[0]['target'])
    protected = deepcopy(r['protected_full_rows'])
    require(protected == r['listed_full_rows'][1:] and len(protected) == 2,'Protected slot1/2 full rows required')
    reference['_duration_clock'] = historical_clock()
    return reference,protected


def utc_seconds(value):
    parsed = datetime.fromisoformat(value)
    require(parsed.tzinfo is not None and parsed.utcoffset().total_seconds() == 0, 'UTC observation required')
    return parsed.timestamp()


def observed_clock():
    return dict(utc=datetime.now(timezone.utc).isoformat(),monotonic_ms=time.monotonic_ns()/1e6)


def historical_clock():
    require(all(sha(ROOT/n) == digest for n,digest in DURATION_PINS.items()), 'Pinned duration evidence changed')
    prior = read_json(ROOT/'docs/evidence/t483-storage-expansion-02/report.json')
    failed = read_json(ROOT/'docs/evidence/t489-expansion-recovery-01/report.json')
    require(failed['attempted'] is False and failed['cut'] is None
        and failed['f7_writes'] == dict(open=0,quote=0,purchase=0)
        and failed['ended_offline'] and failed['normal_close_verified'], 'Verified no-purchase T48901 required')
    intervals = [dict(start=r['started_utc'],end=r['finished_utc'],source=name)
        for r,name in ((prior,'T48302'),(failed,'T48901'))]
    return dict(kind='historical_reports',intervals=intervals)


def duration_budget(old,new,start=None):
    """Observed upper bounds, never an inferred SQL commit/packet timestamp.

    One extra second per interval bounds time(NULL) endpoint quantization.
    Historical reports bound entire online runs; gaps are excluded for type1.
    Current UTC is cross-checked against monotonic elapsed (<=1s drift).
    """
    def span(a,b):
        seconds = utc_seconds(b)-utc_seconds(a)
        require(seconds >= 0, 'Reversed duration clock')
        return seconds
    if old.get('kind') == 'historical_reports':
        require(start is not None, 'Current run start observation required')
        intervals = deepcopy(old['intervals'])
        require(len(intervals) == 2 and [r['source'] for r in intervals] == ['T48302','T48901'],
            'Unknown historical online intervals')
        for i,row in enumerate(intervals):
            span(row['start'],row['end'])
            if i:span(intervals[i-1]['end'],row['start'])
        span(intervals[-1]['end'],start['utc'])
        anchor = start
    else:
        anchor = old
        intervals = []
    current = span(anchor['utc'],new['utc'])
    mono = (new['monotonic_ms']-anchor['monotonic_ms'])/1000
    require(math.isfinite(mono) and mono >= 0 and abs(current-mono) <= 1,
        'Unknown or drifting duration clock')
    intervals.append(dict(start=anchor['utc'],end=new['utc'],source='current_observed_interval'))
    return interval_budget(intervals,monotonic_seconds=mono)


def interval_budget(intervals,*,monotonic_seconds=None):
    """Use documented inclusive observation windows, also for old report regression."""
    require(bool(intervals), 'No duration observation intervals')
    seconds = []
    for i,row in enumerate(intervals):
        a,b = utc_seconds(row['start']),utc_seconds(row['end'])
        require(b >= a and (not i or a >= utc_seconds(intervals[i-1]['end'])), 'Reversed/overlapping observation intervals')
        seconds.append(b-a)
    wall = utc_seconds(intervals[-1]['end'])-utc_seconds(intervals[0]['start'])
    return dict(wall_seconds=math.ceil(wall)+1,
        online_seconds=sum(math.ceil(s)+1 for s in seconds),
        intervals=deepcopy(intervals),wall_start=intervals[0]['start'],wall_end=intervals[-1]['end'],
        monotonic_seconds=monotonic_seconds,quantization_seconds_per_interval=1)


def compare_inventory(before,after,*,fresh_entry,budget=None):
    """Only known positive timers can decrease; every other field is exact."""
    require(before.keys() == after.keys() == {'pocket','equipment'}, 'Inventory domains changed')
    profile = read_json(ROOT/'docs/evidence/t489-timed-profile-source.json')
    require(sha(ROOT/'docs/evidence/t489-timed-profile-source.json') == DURATION_PINS['docs/evidence/t489-timed-profile-source.json']
        and {r['fields']['idx']:r['fields']['duration_type'] for r in profile['rows']} == TIMED_TYPES,
        'Known static duration profile changed')
    differences = []
    for domain,rows in before.items():
        require(rows.keys() == after[domain].keys(), 'Inventory slots removed/added')
        for slot,old in rows.items():
            new = after[domain][slot]
            require(old.keys() == new.keys() and all(new[k] == v for k,v in old.items() if k != 'duration'),
                'Inventory identity/count/attributes changed')
            a,b = old['duration'],new['duration']
            require(type(a) is int and type(b) is int and 0 <= a <= 0xffffffff and 0 <= b <= 0xffffffff,
                'Invalid duration value')
            if a == b:continue
            kind = TIMED_TYPES.get(old['item'])
            require(fresh_entry and budget is not None, 'Same-entry duration changed or missing time evidence')
            require(kind in (1,2) and (kind == 2 or domain == 'equipment'), 'Unknown/untimed or pocket type1 duration changed')
            seconds = budget['wall_seconds' if kind == 2 else 'online_seconds']
            require(0 < b < a and a-b <= seconds, 'Duration increased/expired/exceeded observed time budget')
            differences.append(dict(domain=domain,slot=slot,item=old['item'],duration_type=kind,
                before=a,after=b,delta_seconds=a-b,maximum_seconds=seconds,
                reason='type2_wall_clock' if kind == 2 else 'type1_equipped_online'))
    return differences


def validated_record(row):
    """Verify actual source bytes/hash; never fabricate a new67 from projection."""
    raw = bytes.fromhex(row['record_hex'])
    decoded = PetView.from_packet(b'\x67'+raw).public()
    require(decoded['origin'] == row['origin']
        and decoded['origin']['raw_hash'] == row['raw_hash']
        and decoded['origin']['record_hex'] == row['record_hex'], 'Actual raw67 hash/origin mismatch')
    view = decoded['view']
    growth_fields = ('experience', 'base_experience', 'next_experience')
    if not any(field in row for field in growth_fields):
        for field in growth_fields:view.pop(field)
    for stats in (view['stats'],row['stats']):
        require(0 <= stats[10] <= stats[12] and 0 <= stats[11] <= stats[13], 'Pet raw/projected HP/MP out of bounds')
    for key,value in view.items():
        if key == 'hp':continue
        if key == 'stats':
            require(value[:10]+value[12:] == row[key][:10]+row[key][12:], 'Raw67 stable stats disagree with projection')
        else:require(value == row[key], 'Raw67 fields disagree with projection')
    require(row['hp'] == row['stats'][10], 'Pet HP projection inconsistent')
    return raw


def stable_assets(before,after,*,fresh_entry,budget=None):
    """Across fresh67 only active current HP/MP bytes82..85 may differ.

    Validate each unchanged original record and SHA first, compare the other
    116 bytes directly, then omit validated raw fields from comparison copies.
    No record or hash is rewritten, including nested origin in the actual report.
    """
    a,b = deepcopy(before),deepcopy(after)
    a.pop('_duration_clock',None);b.pop('_duration_clock',None)
    differences = compare_inventory(a['inventory'],b['inventory'],fresh_entry=fresh_entry,budget=budget)
    # Only comparison copies are normalized after each full row passes.
    for change in differences:
        a['inventory'][change['domain']][change['slot']]['duration'] = change['after']
    require(set(a['pets']) == set(b['pets']), 'Pet ownership keys changed')
    for key,old in a['pets'].items():
        new = b['pets'][key]
        raw_before,raw_after = validated_record(old),validated_record(new)
        if fresh_entry and old['storage'] == new['storage'] == 0:
            require(raw_before[:82] == raw_after[:82] and raw_before[86:] == raw_after[86:],
                'Active raw67 changed outside current HP/MP')
            for row in (old,new):
                for field in ('record_hex','raw_hash'):
                    del row[field];del row['origin'][field]
        else:require(raw_before == raw_after, 'Same-entry or pocket raw67 changed')
        # Both raw records have just been validated and their XP bytes compared
        # above, including across active HP/MP-only entry changes. Preserve old
        # comparison schemas without discarding any growth-byte check.
        for row in (old,new):
            for field in ('experience','base_experience','next_experience'):row.pop(field,None)
    expansion.stable(a,b)
    return differences


def verify_assets(bridge,reference,*,purchased=False):
    require(complete(bridge) and bridge._selected_character == IDENTITY
        and all(bridge.client.character.get(k) == v for k,v in dict(**IDENTITY,type=0).items()),
        'Complete selected slot0 with actual66/68 required')
    value = {k:deepcopy(bridge.world[k]) for k in storage.base.FIELDS}
    p = value['player']
    expected = deepcopy(reference)
    if purchased: expected['player']['gold'] -= PRICE
    fresh = reference.get('epoch') != bridge.epoch
    entries = [r for r in bridge.entry_packets if r['epoch'] == bridge.epoch and r['opcode'] == 0x68]
    require(len(entries) == 1, 'One actual complete68 observation required')
    observed = entries[0]
    require(observed['inventory'] == value['inventory'], 'Inventory changed after actual complete68')
    budget = duration_budget(reference['_duration_clock'],observed['clock'],bridge.duration_start) if fresh else None
    differences = stable_assets(expected,value,fresh_entry=fresh,budget=budget)
    if fresh:
        audit = dict(from_epoch=reference.get('epoch'),to_epoch=bridge.epoch,
            observation=deepcopy(observed['clock']),received_ms=observed['received_ms'],
            budget=budget,differences=differences)
        if audit not in bridge.duration_comparisons:bridge.duration_comparisons.append(audit)
    storage.reward._inventory(value['inventory']);storage.reward._pets(value['pets']);storage.reward._quests(value['quests'])
    require(p['name'] == IDENTITY['name'] and p['type'] == 0 and p['level'] == 200
        and p['cell'] == [144,127] and p['gold'] == GOLD_BEFORE-(PRICE if purchased else 0)
        and value['map'] == '111' and storage.reward.walk.healthy(dict(player=p))
        and not bridge.world.get('pickup_pending') and bridge.world['combat']['target'] is None
        and bridge.pending is None and p.get('effects') == []
        and len(value['inventory']['pocket']) == 20 and len(value['inventory']['equipment']) == 11
        and len(value['pets']) == 8 and sum(pet['storage'] == 0 for pet in value['pets'].values()) == 3
        and sum(pet['storage'] == 1 for pet in value['pets'].values()) == 5
        and 0 <= p['stats'][11] <= p['stats'][13], 'Exact stationary main-role assets required')
    packets = [r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require(packets.count(0x66) == packets.count(0x68) == 1 and packets.count(0x67) == 8,
        'One fresh66/68 and eight actual full67 required')
    return dict(value,epoch=bridge.epoch,_duration_clock=deepcopy(observed['clock']))


def verify_store(bridge,npc,*,purchased=False):
    f = expansion.flow(bridge.state(),npc,details=True)
    require(f['state']['catalog'] == (AFTER_CATALOG if purchased else CATALOG)
        and f['state']['item_details'] == {}, 'Exact empty warehouse capacities/gold required')
    return f


def verify_history(bridge):
    expected = dict(bridge.cut['operation'],status='conflict',prior_session=True)
    require(bridge.storage_purchase_operation_view() == expected
        and bridge.storage_purchase_pending is None and bridge.storage_purchase_requests == {}
        and bridge.storage_purchase_operations_view() == []
        and bridge.storage_operation_view() is None and bridge.storage_operations_view() == [],
        'Old purchase receipt changed/backfilled or requests reactivated')


class Probe(deposit.Probe):
    def __init__(self,*args,**kwargs):
        self.f7_writes = dict(open=0,quote=0,purchase=0)
        self.f7_sends = dict(open=0,quote=0,purchase=0)
        self.read_attempts = dict(open=0,quote=0)
        self.request_ids,self.trace_queue = set(OLD_IDS),[]
        self.purchase_retry = self.before_catalog = self.reference = None
        self.entry_packets = []
        self.duration_start = observed_clock()
        self.duration_comparisons = []
        base.Probe.__init__(self,*args,**kwargs)

    async def choose_character(self,client,rows):
        require(self.protected is not None and len(rows) == 3 and rows[1:] == self.protected,
            'Protected full slot1/2 character02 rows changed')
        expected = read_json(ROOT/'docs/evidence/t483-storage-expansion-02/report.json')['listed_full_rows'][0]
        require(rows[0] == expected,'Pinned full slot0 lobby differs')
        prior = deepcopy(self._selected_character)
        require(prior is None or prior == IDENTITY,'Automatic selection changed owner')
        result = await base.StandaloneBridge.choose_character(self,client,rows)
        require(result == IDENTITY and self._selected_character == IDENTITY,'Production must bind slot0')
        self.selections.append(dict(epoch=self.epoch,automatic=prior is not None,
            protected_full_rows_unchanged=True,selected=deepcopy(result),selected_full_row=deepcopy(rows[0])))
        self.install_send_guard(client)
        self.checkpoint()
        return result

    def emit(self,kind,**data):
        event = base.Probe.emit(self,kind,**data)
        if kind in ('storage_purchase_operation','storage_session') and self.output:
            with (self.output/'events.ndjson').open('a') as stream:
                stream.write(base.json.dumps(dict(event,**deepcopy(data)),ensure_ascii=False)+'\n')
        return event

    def install_send_guard(self,client):
        original = client.send_guarded
        async def guarded(payload,guard):
            def checked():
                if not guard(): return False
                if payload == b'\x69': return True
                require(self.client is client and payload[0] == 0xf7,'Forbidden guarded Zone action')
                key = ('open' if payload[2:] == b'\x08' else 'quote' if payload[2:] == b'\x01\x00'
                    else 'purchase' if payload[2:] == b'\x01\x01' else None)
                require(key is not None and payload[1] == int(self.storage_npc_key[2:]),'Forbidden F7 action/NPC')
                require(self.f7_writes[key] < dict(open=2,quote=1,purchase=1)[key],'Lifetime F7 write budget exhausted')
                if key == 'purchase':
                    require(self.armed and self.attempted,'Only armed unique purchase allowed')
                    verify_assets(self,self.reference)
                    expansion.npc_target(self.state(),near=True)
                self.f7_writes[key] += 1
                self.trace_queue.append((key,self.epoch))
                return True
            return await original(payload,checked)
        client.send_guarded = guarded

    def trace(self,direction,role,opcode,size):
        if direction == 'send' and role == 'zone' and opcode == 0xf7:
            require(bool(self.trace_queue),'Unclassified actual F7 send')
            key,epoch = self.trace_queue.pop(0)
            self.f7_sends[key] += 1
            if key == 'purchase': self.send_epochs.append(epoch)
        base.Probe.trace(self,direction,role,opcode,size)

    async def storage_action(self,path,obj):
        action = path.removeprefix('/api/storage/')
        require(action in self.read_attempts and not self.boundary_failure,'Only bounded open/quote reads allowed')
        rid = obj.get('request_id')
        require(type(rid) is str and str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'Fresh read UUID required')
        count = self.read_attempts[action]
        require(count < (2 if action == 'open' else 1),'Read attempt budget exhausted')
        if action == 'open':
            require((count == 0 and not self.attempted) or (count == 1 and self.cut is not None
                and self.epoch == self.cut['epoch']+1),'No repeat read before/after unknown result')
        else:
            require(not self.attempted and self.cut is None and self.read_attempts['open'] == 1,
                'Quote only after initial explicit directory')
        self.request_ids.add(rid);self.read_attempts[action] += 1
        return await base.StandaloneBridge.storage_action(self,path,obj)

    def arm(self,intent):
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None,
            'Single lifetime economic intent already consumed')
        require(intent == dict(epoch=self.epoch,request_id=intent.get('request_id'),session_id=self.storage_session_id,
            generation=self.storage_generation,revision=self.storage_state.revision,
            expected_quote=self.storage_quote,expected_gold=GOLD_BEFORE),'Exact current expansion intent required')
        require(str(uuid.UUID(intent['request_id'])) == intent['request_id'] and intent['request_id'] not in self.request_ids,
            'New economic UUID required; no prior purchase reuse')
        q = self.storage_quote
        require(type(q) is dict and set(q) == {'request_id','current_state','price'}
            and q['current_state'] == 4 and q['price'] == PRICE
            and q['request_id'] in self.request_ids,'Fresh state4/2500000GP quote required')
        require(self._selected_character == IDENTITY and self._purchase_character() == (0,IDENTITY['name'],0),
            'Main slot0 identity required')
        require(self.reference is not None,'Pinned before assets required')
        verify_assets(self,self.reference);expansion.npc_target(self.state(),near=True)
        require(self.storage_state.catalog == CATALOG and self.storage_state.item_details == {}
            and self.read_attempts == dict(open=1,quote=1),'Complete explicit initial directory/quote required')
        require(self.storage_purchase_operation_view() is None and self.storage_purchase_operations_view() == []
            and self.storage_operation_view() is None and self.storage_operations_view() == [],
            'Fresh process must not fabricate inherited receipts')
        self.arm_context = self._storage_context
        require(self._storage_current(self.arm_context),'Current storage context required')
        self.request_ids.add(intent['request_id']);self.intent,self.armed = deepcopy(intent),True
        self.purchase_retry = self.retry;self.before_catalog = deepcopy(self.storage_state.catalog)

    async def purchase_storage(self,obj):
        require(self.armed and not self.attempted and obj == self.intent,'Only one armed purchase invocation allowed')
        self.attempted = True
        return await base.StandaloneBridge.purchase_storage(self,obj)

    async def on_packet(self,body,received):
        clock = observed_clock() if body[0] == 0x68 else None
        operation = self.storage_purchase_pending
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and self._purchase_current(operation) and operation['context'] is self.arm_context
            and operation['barrier'] is not None and operation['receipt']['result']['status'] == 'pending'
            and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible:self.fail_boundary('Pending purchase identity/context lost',operation)
        try: await base.StandaloneBridge.on_packet(self,body,received)
        except (ValueError,IndexError):
            if watching:self.fail_boundary('Invalid packet before boundary',operation)
            raise
        if body[0] in (0x66,0x67,0x68):
            row = dict(opcode=body[0],epoch=self.epoch,entry_generation=self.entry_generation)
            if body[0] == 0x68:
                require(type(received) in (int,float) and math.isfinite(received)
                    and 0 <= clock['monotonic_ms']-received <= 1000, 'Complete68 receive clock differs')
                row.update(clock=clock,received_ms=received,inventory=deepcopy(self.world['inventory']))
            self.entry_packets.append(row)
        if not eligible:return
        receipt = deepcopy(operation['receipt']['result'])
        if (not self._purchase_current(operation) or receipt['status'] != 'pending' or receipt['gold_received']):
            self.fail_boundary('Purchase ended or BE arrived before reply-only boundary',operation)
        if not receipt['reply_observed']:return
        try: verify_assets(self,self.reference)
        except (AssertionError,ValueError):self.fail_boundary('Assets changed before exact reply-only boundary',operation)
        if not (body == b'\xf8\x03\x01\x32\x32' and receipt['raw_result'] == 1
            and receipt['gold_observed'] is False and self.f7_writes['purchase'] == self.f7_sends['purchase'] == 1
            and self.world['inventory'] == operation['inventory'] and self.storage_state.catalog == self.before_catalog
            and self.storage_state.item_details == {}):
            self.fail_boundary('No exact production-applied F803 old50 single evidence',operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch,entry_generation=self.entry_generation,opcode=body[0],received_ms=received,
            operation=receipt,public={k:deepcopy(self.world[k]) for k in storage.base.FIELDS},
            storage=self.storage_session_view(),gold=self.world['player']['gold'],
            boundary='post_production_F803_old50_before_next_buffered_BE')
        try:
            if self.output:save_json(self.output/'cut.json',self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False;self.boundary_failure = dict(reason='Cut checkpoint failed',epoch=self.epoch)
            raise
        finally:self.abort_owned()
        raise ConnectionResetError('Controlled cut after F803 old50 before BE')


async def read_store(bridge,timeout):
    epoch,generation = bridge.epoch,bridge.entry_generation
    await wait_for(bridge,lambda:any(e.get('kind') == 5 and e.get('resource') == 89
        for e in bridge.world.get('entities',{}).values()),timeout)
    require(bridge.epoch == epoch and bridge.entry_generation == generation,'Entry changed while awaiting NPC89')
    npc = expansion.npc_target(bridge.state(),near=True)
    async def read(action):
        obj = dict(epoch=epoch,request_id=str(uuid.uuid4()),npc_key=npc['key'],expected_resource=89)
        await asyncio.wait_for(bridge.api_post('/api/storage/'+action,obj),5)
        def finished():
            require(bridge.epoch == epoch and bridge.entry_generation == generation
                and not bridge.storage_uncertain,'Read identity lost; no retry')
            receipt = bridge.storage_requests.get(obj['request_id'],{}).get('result',{})
            require(receipt.get('status') in ('pending','received'),'Read rejected/unknown; no retry')
            return receipt.get('status') == 'received'
        await wait_for(bridge,finished,timeout)
    await read('open')
    verify_store(bridge,npc,purchased=bridge.cut is not None)
    if bridge.cut is None:await read('quote')
    return npc


def verify_final_budget(bridge):
    expected = dict(open=2,quote=1,purchase=1)
    require(bridge.attempted and bridge.cut is not None and bridge.f7_writes == bridge.f7_sends == expected
        and bridge.read_attempts == dict(open=2,quote=1) and not bridge.trace_queue
        and bridge.send_epochs == [bridge.cut['epoch']] and bridge.zone_sends == {'105':2,'247':4},
        'Final lifetime budget must be two08, one quote, one purchase, zero transfer/move')


def verify_recovered(bridge,reference,npc):
    old = bridge.cut['epoch']
    require(bridge.epoch == old+1 and bridge.retry == bridge.purchase_retry+1
        and bridge.entry_generation > bridge.cut['entry_generation']
        and bridge.last_connection_close == dict(epoch=old,complete=True,roles=['login','manager','zone'])
        and len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,
        'Exactly one automatic recovery with complete old close required')
    verify_assets(bridge,reference,purchased=True)
    require(expansion.npc_target(bridge.state(),near=True) == npc,'Current NPC identity changed')
    verify_store(bridge,npc,purchased=True);verify_history(bridge);verify_final_budget(bridge)


def parser():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','exclusive-root-lease','allow-one-real-purchase','gateway-stopped','preflight-only'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','offline-state-sha256'): p.add_argument('--'+name)
    for name in ('offline-state','output'): p.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch','gateway-owner-pid'): p.add_argument('--'+name,type=int)
    p.add_argument('--timeout',type=int,default=45)
    return p


def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_purchase and args.gateway_stopped,
            'Explicit root lease, one-purchase opt-in and stopped gateway required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,'Pinned source digest/commit differs')
    for name,digest in sources.items():
        raw = subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == digest,'Committed source bytes differ')
    require(type(args.gateway_owner_pid) is int and args.gateway_owner_pid > 0,'Root stopped-gateway owner PID attestation required')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state,'Bounded timeout/output/offline state required')
    require(sha(args.offline_state) == args.offline_state_sha256,'Pinned latest offline state SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    require(args.expected_offline_epoch == 118 and args.expected_close_epoch == 117,
        'Known online history requires exact offline118/close117; re-audit any intervening entry')
    reference,protected = baseline()
    path = ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    output = path.resolve()
    require(output.parent == ROOT/'var' and output.name.startswith('t489-') and not output.exists(),'Fresh var/t489-* required')
    return reference,protected,output


def frozen_inputs(args,sources,head):
    require(hashes() == sources and commit() == head and sha(args.offline_state) == args.offline_state_sha256,'Frozen inputs changed')


async def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags) == len(set(flags)),'Duplicate option refused')
    args = parser().parse_args(argv)
    sources,head = hashes(),commit()
    if args.print_source_digest:
        require(argv == ['--print-source-digest'],'Digest cannot execute')
        print(base.json.dumps(dict(source_digest=source_digest(sources),commit=head)))
        return
    reference,protected,output = preflight(args,sources,head)
    if args.preflight_only: return
    output.mkdir(parents=True,exist_ok=False)
    report = dict(tool='T489',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
        actual_game_server=True,synthetic_events=False,real_browser=False,ended_offline=False,
        normal_close_verified=False,source_sha256_start=sources,source_digest=args.source_digest,commit_start=head,
        prior_evidence_sha256=PINS|DURATION_PINS,offline_state_sha256=args.offline_state_sha256,
        expected_offline_epoch=args.expected_offline_epoch,expected_close_epoch=args.expected_close_epoch,
        exclusive_root_lease_attested=True,gateway_stopped_attested=True,gateway_owner_pid=args.gateway_owner_pid,
        gateway_owner_pid_is_root_attestation=True,protected_full_rows=protected,
        steps=[],root_action_required=True,final_capacity=None,
        prior_purchase_request_id=OLD_PURCHASE_ID,prior_purchase_receipt_inherited=False,
        limits=['One new state4/2500000GP expansion; never replay the confirmed T483 purchase.',
            'F803 old50 cut blocks buffered BE dispatch; it does not undo server processing.',
            'Fresh66/68 plus explicit08 verify current60; old partial receipt remains production conflict/prior_session.',
            'No SQL/browser/crash/atomicity claim. Root lease/stopped gateway are attestations.'])
    bridge,stage = None,'persistent_epoch_preflight'
    def checkpoint():
        if bridge:
            report.update(cut=bridge.cut,boundary_failure=bridge.boundary_failure,attempted=bridge.attempted,
                purchase_retry=bridge.purchase_retry,selections=bridge.selections,entry_packets=bridge.entry_packets,
                duration_comparisons=bridge.duration_comparisons,duration_run_start=bridge.duration_start,
                f7_writes=bridge.f7_writes,f7_completed_sends=bridge.f7_sends,zone_sends=bridge.zone_sends,
                read_attempts=bridge.read_attempts,send_epochs=bridge.send_epochs)
        save_json(output/'report.json',report)
    def record(label):
        row = dict(step=label,epoch=bridge.epoch,phase=bridge.phase,ready=bridge.ready,
            last_connection_close=deepcopy(bridge.last_connection_close),storage=bridge.storage_session_view(),
            operation=bridge.storage_purchase_operation_view(),operations=bridge.storage_purchase_operations_view())
        if bridge.world:
            row['complete'] = bool(complete(bridge))
            if row['complete']: row['public'] = {k:deepcopy(bridge.world[k]) for k in storage.base.FIELDS}
        report['steps'].append(row)
        checkpoint()
    def frozen(): frozen_inputs(args,sources,head)
    checkpoint()
    try:
        frozen()
        report['persistent_preflight'] = persistent_epoch(args.expected_offline_epoch)
        bridge = Probe(output,checkpoint,protected)
        bridge.reference = deepcopy(reference)
        require(bridge.epoch == args.expected_offline_epoch and bridge.starter_reward_epoch_high_water == args.expected_offline_epoch
                and bridge._starter_reward_init_error is None,'Bridge persistent epoch/init differs')
        stage = 'login_and_explicit_slot0'
        await bridge.login(select_character=True)
        await wait_for(bridge,lambda:bridge.character_selection is not None,args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch,selection_id=bridge.character_selection['selection_id'],**IDENTITY))
        await wait_for(bridge,lambda:complete(bridge),args.timeout)
        reference = verify_assets(bridge,reference)
        bridge.reference = deepcopy(reference)
        require(bridge.retry == 0 and bridge.epoch == args.expected_offline_epoch+1
                and len(bridge.selections) == 1 and bridge.zone_sends == {'105':1},'Single fresh entry required')
        require(bridge.storage_purchase_operations_view() == [],'New process has no inherited T483 receipt')
        record('complete_entry')
        stage = 'bounded_npc_explicit_directory_quote'
        npc = await read_store(bridge,args.timeout)
        verify_assets(bridge,reference)
        f = verify_store(bridge,npc)
        record('before_purchase')
        intent = dict(epoch=bridge.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],expected_quote=deepcopy(f['quote']),expected_gold=GOLD_BEFORE)
        frozen()
        stage = 'one_purchase_and_F803_only_cut'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        checkpoint()
        report['purchase_response'] = await asyncio.wait_for(bridge.api_post('/api/storage/purchase',intent),5)
        checkpoint()
        await wait_for(bridge,lambda:bridge.cut is not None and complete(bridge) and bridge.epoch > intent['epoch'],args.timeout)
        stage = 'automatic_reentry_and_explicit_new60'
        verify_assets(bridge,reference,purchased=True)
        verify_history(bridge)
        record('complete_recovery68_before_catalog')
        npc = await read_store(bridge,args.timeout)
        verify_recovered(bridge,reference,npc)
        record('current_assets60_old_receipt_conflict')
        await asyncio.sleep(3.2)
        verify_recovered(bridge,reference,npc)
        record('late_timers_inert')
        report.update(status='passed',final_capacity=60)
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__)
        raise
    finally:
        if bridge:
            await cleanup_owned(bridge,report,record)
            report['terminal_state'] = deepcopy(bridge.state())
            try:
                verify_final_budget(bridge)
                report['final_budget_verified'] = True
            except BaseException as error:
                report.update(status='failed',final_budget_verified=False,final_budget_error_type=type(error).__name__)
        try:
            frozen()
            report.update(source_hashes_stable=True,source_sha256_end=hashes(),commit_end=commit())
        except BaseException as error:
            report.update(status='failed',source_hashes_stable=False,source_check_error_type=type(error).__name__)
        if not report['ended_offline']: report['status'] = 'failed'
        report['root_action_required'] = report['status'] != 'passed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        checkpoint()
    require(report['status'] == 'passed','Recovery/final cleanup failed')


if __name__ == '__main__':
    try:
        with contextlib.redirect_stderr(io.StringIO()): asyncio.run(main())
    except (Exception,KeyboardInterrupt): sys.exit(1)
