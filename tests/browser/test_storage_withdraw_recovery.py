"""T482 root-only new ordinary5904 withdrawal; import/help/preflight are offline.

Cut after production 85 destination application, before buffered F8 source removal.
The new request is independent of T477; recovery does not confirm either old ACK.
"""
import argparse
import asyncio
import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t482_deposit_helpers', ROOT / 'tests/browser/test_storage_deposit_recovery.py')
deposit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deposit)
base, storage = deposit.base, deposit.storage
require, sha, read_json, save_json = base.require, base.sha, base.read_json, base.save_json
source_digest, commit = base.source_digest, base.commit
persistent_epoch, cleanup_owned = base.persistent_epoch, base.cleanup_owned
IDENTITY, BoundaryError = base.IDENTITY, base.BoundaryError
complete, wait_for, verify_history = deposit.complete, deposit.wait_for, deposit.verify_history
OWN = ('tests/browser/test_storage_withdraw_recovery.py', 'tests/unit/test_storage_withdraw_recovery_driver.py',
       'scripts/check_storage_withdraw_recovery.sh', 'docs/tasks/T482-storage-withdraw-recovery.md')
PINS = dict(zip(('docs/evidence/t477-deposit-01/report.json', 'docs/evidence/t477-deposit-01/cut.json',
                 'docs/evidence/t477-deposit-01/events.ndjson', 'docs/evidence/t477-root-verification.json'),
    ('f6d32e4125470a8a1854cef130a9c9990f2e703c639410d5a9965b1ada70930c',
     '2047c976411d80059fe5b085755289ed60f01de0d96e5168aec3a655d4f49eb4',
     '9a30ff58e17d6ffa2454bf0f13735d06247d230d9b50425c472e56cd471a1fcb',
     'fce11cd6124833d05e039f2c82fb95f774d8ef152c2738ad1884e9fcbb7b4dd8')))
DEPOSIT_ID = '532dc2ce-f98a-431b-ad0d-d17a1b4dec64'
OLD_IDS = deposit.OLD_IDS | {DEPOSIT_ID}
EMPTY_CATALOG = deepcopy(deposit.CATALOG)
CATALOG = dict(deepcopy(EMPTY_CATALOG), items={'0':dict(slot=0,item=5904,count=1)})


def ordinary(slot):
    return dict(slot=slot,item=5904,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)


def hashes():
    paths = {p for p in deposit.HELPERS if p.suffix == '.py' and 'tests/unit' not in str(p)}
    paths |= {Path(deposit.__file__)} | set((ROOT / 'gateway').glob('*.py')) | {ROOT / n for n in (*OWN,*PINS)}
    result = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    require(all(result[n] == digest for n,digest in PINS.items()), 'Pinned T477 actual evidence changed')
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
    require(all(sha(ROOT/n) == digest for n,digest in PINS.items()), 'Pinned T477 actual evidence changed')
    r = read_json(ROOT/'docs/evidence/t477-deposit-01/report.json')
    cut = read_json(ROOT/'docs/evidence/t477-deposit-01/cut.json')
    verified = read_json(ROOT/'docs/evidence/t477-root-verification.json')
    require(r['tool'] == 'T477' and r['status'] == 'passed' and r['actual_game_server'] is True
            and r['synthetic_events'] is False and r['ended_offline'] is True and r['normal_close_verified'] is True
            and r['source_hashes_stable'] is True and r['final_budget_verified'] is True
            and r['commit_start'] == r['commit_end'] == verified['source_commit'] == 'c83188b6be2ed2dd994ec21169cddf860697a0f0'
            and verified['status'] == 'verified_single_deposit_recovery'
            and verified['report_sha256'] == PINS['docs/evidence/t477-deposit-01/report.json']
            and verified['cut_sha256'] == PINS['docs/evidence/t477-deposit-01/cut.json']
            and verified['events_sha256'] == PINS['docs/evidence/t477-deposit-01/events.ndjson'],
            'Actual independently verified T477 required')
    require(r['cut'] == cut and cut['operation']['request_id'] == DEPOSIT_ID
            and cut['operation']['status'] == 'pending' and cut['operation']['destination_observed'] is True
            and cut['operation']['source_observed'] is False and cut['operation']['target_slot'] == 0
            and r['final_item_location'] == dict(domain='store',slot=0,item=5904,count=1)
            and r['close'] == dict(epoch=108,complete=True,roles=['login','manager','zone']), 'T477 single-side cut/close differs')
    verify_offline(r['terminal_state'],109,108)
    rows = {row['step']:row for row in r['steps']}
    latest = rows['before_normal_close']
    require(latest['public'] == rows['late_timers_inert']['public']
            and latest['operation'] == dict(cut['operation'],status='unconfirmed',prior_session=True)
            and latest['storage']['state']['catalog'] == CATALOG
            and latest['storage']['state']['item_details'] == {'0':ordinary(0)}, 'Latest actual selected assets differ')
    reference = deepcopy(latest['public'])
    require(reference['player']['cell'] == [75,92] and reference['player']['gold'] == 9000
            and len(reference['inventory']['pocket']) == 11 and '3' not in reference['inventory']['pocket']
            and not any(row['item'] == 5904 for row in reference['inventory']['pocket'].values())
            and all(reference[k] is True for k in storage.base.FIELDS[-3:]), 'Current T477 preimage required')
    protected = deepcopy(r['protected_full_rows'])
    require(len(protected) == 2, 'Protected original characters required')
    return reference, protected


def verify_assets(bridge, reference, target=None):
    require(complete(bridge) and bridge._selected_character == IDENTITY
            and all(bridge.client.character.get(k) == v for k,v in dict(**IDENTITY,type=0).items()),
            'Complete selected slot2 with actual66/68 required')
    world = bridge.world
    value = {k:deepcopy(world[k]) for k in storage.base.FIELDS}
    p = value['player']
    storage.base.stats(p)
    storage.reward._inventory(value['inventory'])
    storage.reward._pets(value['pets'])
    storage.reward._quests(value['quests'])
    expected = deepcopy(reference)
    if target is not None:
        require(type(target) is int and 0 <= target <= 79 and str(target) not in expected['inventory']['pocket'],
                'Valid actual server-chosen empty pocket target required')
        expected['inventory']['pocket'][str(target)] = ordinary(target)
    storage.stable(expected,value)
    require(p['name'] == IDENTITY['name'] and p['type'] == 0 and p['level'] == 6 and p['free_points'] == 24
            and value['map'] == '057' and p['cell'] == [75,92] and p['gold'] == 9000
            and storage.reward.walk.healthy(dict(player=p)) and not world.get('pickup_pending')
            and world['combat']['target'] is None and bridge.pending is None and p.get('effects') == []
            and not value['inventory']['equipment'] and len(value['pets']) == 6
            and all(row['storage'] == 1 for row in value['pets'].values())
            and 0 <= p['stats'][11] <= p['stats'][13]
            and len(value['inventory']['pocket']) == (11 if target is None else 12),
            'Healthy stationary selected assets required')
    return value


def verify_store(bridge,npc,*,withdrawn=False):
    f = storage.flow(bridge.state(),npc,details=True)
    require(f['state']['catalog'] == (EMPTY_CATALOG if withdrawn else CATALOG)
            and f['state']['item_details'] == ({} if withdrawn else {'0':ordinary(0)}),
            'Exact full warehouse assets/capacities/gold required')
    return f


class Probe(deposit.Probe):
    # Reuse lifecycle, selection, logging, abort ownership and failure sealing;
    # all direction-dependent paths are explicit overrides, never rewritten code.
    def __init__(self,*args,**kwargs):
        self.f7_writes = dict(open=0,detail=0,withdraw=0)
        self.f7_sends = dict(open=0,detail=0,withdraw=0)
        self.read_attempts = dict(open=0,detail=0)
        self.request_ids, self.trace_queue = set(OLD_IDS), []
        self.withdraw_retry = self.before_catalog = None
        self.entry_packets = []
        base.Probe.__init__(self,*args,**kwargs)

    def install_send_guard(self,client):
        original = client.send_guarded
        async def guarded(payload,guard):
            def checked():
                if not guard(): return False
                if payload == b'\x69': return True
                require(self.client is client and payload[0] == 0xf7,'Forbidden guarded Zone action')
                key = ('open' if len(payload) == 3 and payload[2] == 8 else
                       'detail' if len(payload) == 7 and payload[2:4] == b'\x04\x03' else
                       'withdraw' if len(payload) == 7 and payload[2:4] == b'\x04\x02' else None)
                require(key is not None and payload[1] == int(self.storage_npc_key[2:]),'Forbidden F7 action/NPC')
                require(self.f7_writes[key] < dict(open=2,detail=1,withdraw=1)[key],'Lifetime F7 write budget exhausted')
                if key == 'withdraw':
                    require(self.armed and self.attempted and payload[4:] == b'\x00\x01\x00','Only fixed store0 withdraw allowed')
                if key == 'detail':
                    require(not self.attempted and self.cut is None and self.f7_sends['open'] == 1
                            and payload[4:] == b'\x00\x01\x00','Only initial store0 detail allowed')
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
            if key == 'withdraw': self.send_epochs.append(epoch)
        base.Probe.trace(self,direction,role,opcode,size)

    async def storage_action(self,path,obj):
        action = path.removeprefix('/api/storage/')
        require(action in self.read_attempts and not self.boundary_failure,'Only bounded open/detail reads allowed')
        rid = obj.get('request_id')
        require(type(rid) is str and str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'Fresh read UUID required')
        count = self.read_attempts[action]
        require(count < (2 if action == 'open' else 1),'Read attempt budget exhausted')
        if action == 'open':
            require((count == 0 and not self.attempted) or (count == 1 and self.cut is not None
                    and self.epoch == self.cut['epoch']+1),'No repeat read before/after unknown result')
        else:
            require(not self.attempted and self.cut is None and self.read_attempts['open'] == 1
                    and obj.get('slot') == 0,'Detail only for initial source preimage')
        self.request_ids.add(rid)
        self.read_attempts[action] += 1
        return await base.StandaloneBridge.storage_action(self,path,obj)

    def arm(self,intent):
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None,
                'Single lifetime economic intent already consumed')
        require(intent == dict(epoch=self.epoch,request_id=intent.get('request_id'),session_id=self.storage_session_id,
                generation=self.storage_generation,revision=self.storage_state.revision,direction='withdraw',
                source_slot=0,quantity=1,expected_source=ordinary(0)),'Fixed current ordinary5904 store0 withdraw required')
        require(str(uuid.UUID(intent['request_id'])) == intent['request_id'] and intent['request_id'] not in self.request_ids,
                'New economic UUID required; no prior request reuse')
        require(self._selected_character == IDENTITY and self._storage_character() == (2,IDENTITY['name'],0), 'Dedicated identity required')
        require(self.storage_state.catalog == CATALOG and self.storage_state.item_details == {'0':ordinary(0)}
                and self.read_attempts == dict(open=1,detail=1), 'Complete explicit source preimage required')
        require(self.storage_operation_view() is None and self.storage_operations_view() == [],
                'Fresh process must not fabricate inherited T477 receipt')
        self.arm_context = self._storage_context
        require(self._storage_current(self.arm_context),'Current storage context required')
        self.request_ids.add(intent['request_id'])
        self.intent,self.armed = deepcopy(intent),True
        self.withdraw_retry = self.retry
        self.before_catalog = deepcopy(self.storage_state.catalog)

    async def transfer_storage_item(self,obj):
        require(self.armed and not self.attempted and obj == self.intent,'Only one armed withdraw invocation allowed')
        self.attempted = True  # Before any validation/lock/I/O await.
        return await base.StandaloneBridge.transfer_storage_item(self,obj)

    async def on_packet(self,body,received):
        operation = self.storage_item_pending
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and operation is not None and self._storage_current(self.arm_context)
            and operation['context'] is self.arm_context and self._storage_character() == operation['character']
            and operation['write_started'] and operation['receipt']['result']['status'] == 'pending'
            and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible: self.fail_boundary('Pending withdraw identity/context lost',operation)
        try:
            await base.StandaloneBridge.on_packet(self,body,received)
        except (ValueError,IndexError):
            if watching: self.fail_boundary('Invalid packet before boundary',operation)
            raise
        if body[0] in (0x66,0x68):
            self.entry_packets.append(dict(opcode=body[0],epoch=self.epoch,entry_generation=self.entry_generation))
        if not eligible: return
        receipt = deepcopy(operation['receipt']['result'])
        if (self.storage_item_pending is not operation or not self._storage_current(self.arm_context)
                or self._storage_character() != operation['character'] or receipt['status'] != 'pending'
                or receipt['source_observed']):
            self.fail_boundary('Withdraw ended or source arrived before exact destination-only boundary',operation)
        if not receipt['destination_observed']: return
        target = receipt['target_slot']
        expected_pocket = deepcopy(operation['before'][0])
        valid_target = type(target) is int and 0 <= target <= 79 and str(target) not in expected_pocket
        expected_pocket[str(target)] = ordinary(target)
        if not (valid_target and body[:3] == bytes((0x85,target,1))
                and self.f7_writes['withdraw'] == self.f7_sends['withdraw'] == 1
                and self.world['inventory']['pocket'] == expected_pocket
                and self._storage_item_assets() == operation['assets']
                and self.storage_state.catalog == self.before_catalog
                and self.storage_state.item_details == operation['before'][1] == {'0':ordinary(0)}):
            self.fail_boundary('No exact production-applied destination-only result',operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch,entry_generation=self.entry_generation,opcode=body[0],received_ms=received,
            operation=receipt,inventory=deepcopy(self.world['inventory']),storage=self.storage_session_view(),
            gold=self.world['player']['gold'],boundary='post_production_apply_before_next_buffered_frame')
        try:
            if self.output: save_json(self.output/'cut.json',self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False
            self.boundary_failure = dict(reason='Cut checkpoint failed',epoch=self.epoch)
            raise
        finally:
            self.abort_owned()
        raise ConnectionResetError('Controlled cut after85 destination, before F8 source')


async def read_store(bridge,timeout):
    epoch,generation = bridge.epoch,bridge.entry_generation
    await wait_for(bridge,lambda:any(e.get('kind') == 5 and e.get('resource') == 84
                   for e in bridge.world.get('entities',{}).values()),timeout)
    require(bridge.epoch == epoch and bridge.entry_generation == generation,'Entry changed while awaiting NPC84')
    npc = storage.npc_target(bridge.state(),near=True)
    async def read(action,obj):
        await asyncio.wait_for(bridge.api_post('/api/storage/'+action,obj),5)
        def finished():
            require(bridge.epoch == epoch and bridge.entry_generation == generation
                    and not bridge.storage_uncertain,'Read identity lost; no retry')
            receipt = bridge.storage_requests.get(obj['request_id'],{}).get('result',{})
            require(receipt.get('status') in ('pending','received'),'Read rejected/unknown; no retry')
            return receipt.get('status') == 'received'
        await wait_for(bridge,finished,timeout)
    await read('open',dict(epoch=epoch,request_id=str(uuid.uuid4()),npc_key=npc['key'],expected_resource=84))
    f = storage.flow(bridge.state(),npc)
    require(f['state']['catalog'] == (EMPTY_CATALOG if bridge.cut else CATALOG),'Unexpected fresh catalog; no further action')
    if bridge.cut is None:
        await read('detail',dict(epoch=epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],slot=0,expected=dict(item=5904,count=1)))
    return npc


def verify_final_budget(bridge):
    expected = dict(open=2,detail=1,withdraw=1)
    require(bridge.attempted and bridge.cut is not None and bridge.f7_writes == bridge.f7_sends == expected
            and bridge.read_attempts == dict(open=2,detail=1) and not bridge.trace_queue
            and bridge.send_epochs == [bridge.cut['epoch']] and bridge.zone_sends == {'105':2,'247':4},
            'Final lifetime budget must be two08, one detail3, one withdraw2, zero deposit/purchase/move')


def verify_recovered(bridge,reference,npc):
    old = bridge.cut['epoch']
    require(bridge.epoch == old+1 and bridge.retry == bridge.withdraw_retry+1
            and bridge.entry_generation > bridge.cut['entry_generation']
            and bridge.last_connection_close == dict(epoch=old,complete=True,roles=['login','manager','zone'])
            and len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,
            'Exactly one automatic recovery with complete old close required')
    opcodes = [r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require(opcodes.count(0x66) == opcodes.count(0x68) == 1,'Actual fresh full66/68 recovery packets required')
    verify_assets(bridge,reference,bridge.cut['operation']['target_slot'])
    require(storage.npc_target(bridge.state(),near=True) == npc,'Current NPC identity changed')
    verify_store(bridge,npc,withdrawn=True)
    verify_history(bridge)
    verify_final_budget(bridge)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest','exclusive-root-lease','allow-one-real-withdraw','gateway-stopped','preflight-only'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','offline-state-sha256'): p.add_argument('--'+name)
    for name in ('offline-state','output'): p.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch'): p.add_argument('--'+name,type=int)
    p.add_argument('--timeout',type=int,default=45)
    return p


def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_withdraw and args.gateway_stopped,
            'Explicit root lease, one-withdraw opt-in and stopped gateway required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,'Pinned source digest/commit differs')
    for name,digest in sources.items():
        raw = subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == digest,'Committed source bytes differ')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state,'Bounded timeout/output/offline state required')
    require(sha(args.offline_state) == args.offline_state_sha256,'Pinned latest offline state SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    require(args.expected_offline_epoch >= 109,'Latest complete close/offline at least109 required')
    reference,protected = baseline()
    path = ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    output = path.resolve()
    require(output.parent == ROOT/'var' and output.name.startswith('t482-') and not output.exists(),'Fresh var/t482-* required')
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
    report = dict(tool='T482',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
        actual_game_server=True,synthetic_events=False,real_browser=False,ended_offline=False,
        normal_close_verified=False,source_sha256_start=sources,source_digest=args.source_digest,commit_start=head,
        prior_evidence_sha256=PINS,offline_state_sha256=args.offline_state_sha256,
        expected_offline_epoch=args.expected_offline_epoch,expected_close_epoch=args.expected_close_epoch,
        exclusive_root_lease_attested=True,gateway_stopped_attested=True,protected_full_rows=protected,
        steps=[],root_action_required=True,final_item_location=None,
        prior_deposit_request_id=DEPOSIT_ID,prior_deposit_receipt_inherited=False,
        limits=['One independent new withdrawal, never replay/compensation of T477 deposit.',
            'Cut stops later buffered dispatch, not network receipt; missing cut/rejection/confirmation/identity loss stops.',
            'Fresh66/68 and explicit08 verify current assets, never old ACK confirmation.',
            'Final ordinary5904 remains in actual returned pocket slot. No SQL/browser/crash/atomicity claim.',
            'Root lease/stopped gateway are attestations; wrapper owns only its SSH forwards.'])
    bridge,stage = None,'persistent_epoch_preflight'
    def checkpoint():
        if bridge:
            report.update(cut=bridge.cut,boundary_failure=bridge.boundary_failure,attempted=bridge.attempted,
                withdraw_retry=bridge.withdraw_retry,selections=bridge.selections,entry_packets=bridge.entry_packets,
                f7_writes=bridge.f7_writes,f7_completed_sends=bridge.f7_sends,zone_sends=bridge.zone_sends,
                read_attempts=bridge.read_attempts,send_epochs=bridge.send_epochs)
        save_json(output/'report.json',report)
    def record(label):
        row = dict(step=label,epoch=bridge.epoch,phase=bridge.phase,ready=bridge.ready,
            last_connection_close=deepcopy(bridge.last_connection_close),storage=bridge.storage_session_view(),
            operation=bridge.storage_operation_view(),operations=bridge.storage_operations_view())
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
        require(bridge.epoch == args.expected_offline_epoch and bridge.starter_reward_epoch_high_water == args.expected_offline_epoch
                and bridge._starter_reward_init_error is None,'Bridge persistent epoch/init differs')
        stage = 'login_and_explicit_slot2'
        await bridge.login(select_character=True)
        await wait_for(bridge,lambda:bridge.character_selection is not None,args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch,selection_id=bridge.character_selection['selection_id'],**IDENTITY))
        await wait_for(bridge,lambda:complete(bridge),args.timeout)
        verify_assets(bridge,reference)
        require(bridge.retry == 0 and bridge.epoch == args.expected_offline_epoch+1
                and len(bridge.selections) == 1 and bridge.zone_sends == {'105':1},'Single fresh entry required')
        require(bridge.storage_operations_view() == [],'New process has no inherited T477 receipt')
        record('complete_entry')
        stage = 'bounded_npc_and_explicit_source_detail'
        npc = await read_store(bridge,args.timeout)
        verify_assets(bridge,reference)
        f = verify_store(bridge,npc)
        record('before_withdraw')
        intent = dict(epoch=bridge.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='withdraw',source_slot=0,quantity=1,
            expected_source=deepcopy(f['state']['item_details']['0']))
        frozen()
        stage = 'one_withdraw_and_destination_only_cut'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        checkpoint()
        report['withdraw_response'] = await asyncio.wait_for(bridge.api_post('/api/storage/item',intent),5)
        checkpoint()
        await wait_for(bridge,lambda:bridge.cut is not None and complete(bridge) and bridge.epoch > intent['epoch'],args.timeout)
        stage = 'automatic_reentry_and_explicit_empty_catalog'
        verify_assets(bridge,reference,bridge.cut['operation']['target_slot'])
        verify_history(bridge)
        record('complete_recovery68_before_catalog')
        npc = await read_store(bridge,args.timeout)
        verify_recovered(bridge,reference,npc)
        record('current_assets_item_in_pocket_old_receipt_unconfirmed')
        await asyncio.sleep(3.2)
        verify_recovered(bridge,reference,npc)
        record('late_timers_inert')
        report.update(status='passed',final_item_location=dict(domain='pocket',slot=bridge.cut['operation']['target_slot'],item=5904,count=1))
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
