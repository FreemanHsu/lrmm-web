"""T503 root-only ordinary8115 quantity2 deposit recovery. Offline import/help/digest.

Cut after production F8 destination-only evidence, before buffered 85 dispatch.
Production reconnects; explicit reads verify current assets, never the old ACK.
No HTTP listener, browser, SQL, process control, withdrawal or compensation.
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
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t503_deposit', ROOT / 'tests/browser/test_storage_deposit_recovery.py')
deposit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deposit)
base = deposit.base
import check_storage_stack_live as stack
import check_storage_live as storage
require, sha, read_json, save_json = base.require, base.sha, base.read_json, base.save_json
source_digest, commit = base.source_digest, base.commit
verify_offline, persistent_epoch, cleanup_owned = base.verify_offline, base.persistent_epoch, base.cleanup_owned
IDENTITY, BoundaryError = base.IDENTITY, base.BoundaryError
OWN = ('tests/browser/test_storage_stack_deposit_recovery.py', 'tests/unit/test_storage_stack_deposit_recovery_driver.py',
       'scripts/check_storage_stack_deposit_recovery.sh', 'docs/tasks/T503-stack-deposit-recovery.md')
PINS = {
 'docs/evidence/t499-quantity-01/report.json': 'f1bfd1d172dab95e4dfe5c19da180a501eceea68afa0ea8fd00a62600afec884',
 'docs/evidence/t499-root-verification.json': 'fa9f876767e0dc27a6f8893eecadd45fce06f6e2b3903792e02524cd79a24ec4',
 'docs/evidence/t494-storage-stack-profile-01.json': 'a8f001a9a8fb9b5b9694c513e39afae25f97f16a95b8890139bbe76296718364'}
CATALOG = dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,items={},stored_gold=4200000000)
OLD_IDS = {'0c902a1c-f716-4b11-b484-5cef50304223','809dbd49-6f2f-42af-b73e-bed6fc45a5be',
 'a2a1a7e2-0a65-4932-89ff-fbce624fe6f6','8814e3ef-4989-4fae-a8b7-7471003a1508'} | deposit.OLD_IDS
ordinary = stack.ordinary
complete,wait_for,verify_history,verify_final_budget = deposit.complete,deposit.wait_for,deposit.verify_history,deposit.verify_final_budget

def helper_paths():
    pending, visited, paths = [deposit, stack], set(), set()
    while pending:
        module = pending.pop()
        if id(module) in visited:
            continue
        visited.add(id(module))
        filename = getattr(module, '__file__', None)
        if not filename or not Path(filename).resolve().is_relative_to(ROOT):
            continue
        paths.add(Path(filename).resolve())
        pending.extend(v for v in vars(module).values() if isinstance(v, ModuleType))
    return paths

HELPERS = helper_paths()

def hashes():
    paths = {p for p in HELPERS if p.suffix == '.py' and 'tests/unit' not in str(p)}
    paths |= set((ROOT / 'gateway').glob('*.py')) | {ROOT / n for n in (*OWN, *PINS)}
    result = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}
    require(all(result[n] == digest for n, digest in PINS.items()), 'Pinned T499/T494 evidence changed')
    return result

def baseline():
    require(all(sha(ROOT/n)==digest for n,digest in PINS.items()),'Pinned T499/T494 actual evidence changed')
    r,v,p = [read_json(ROOT/n) for n in PINS]
    require(r['tool']=='T499' and r['status']=='observed' and r['actual_game_server'] is True
        and r['synthetic_events'] is False and r['ended_offline'] is True and r['source_hashes_stable'] is True
        and r['assets_stable'] is True and r['errors']==[] and v['status']=='verified_normal_quantity_roundtrip'
        and v['report_sha256']==PINS['docs/evidence/t499-quantity-01/report.json']
        and v['all_current_git_loaded_http_bytes_verified'] is True,'Verified actual T499 required')
    verify_offline(r['last_terminal_state'],123,122)
    require({x['request_id'] for x in r['intents'].values()}==OLD_IDS-deposit.OLD_IDS
        and all(x['status']=='confirmed' and x['source_observed'] is True and x['destination_observed'] is True for x in r['receipts'].values())
        and r['warehouse_after']['state']['catalog']==CATALOG and r['warehouse_after']['state']['item_details']=={},'Old four confirmed intents must never replay')
    require(all(p[k] is True for k in ('configuration_eligible','inspection_complete','console_logged_out'))
        and p['configuration']['observed_row']==[8115,4,999,0,0,262,0,0],'Exact actual T494 profile required')
    # Preserve historical records/cell. Actual last75 target gates fresh66.
    reference=deepcopy(r['last_public'])
    require(r['steps'][-1]['latest'][0]['target']==[75,91]
        and r['movement'][-1]['authoritative_latest'][0]['target']==[75,91]
        and reference['inventory']['pocket']['2']==ordinary(2,10)
        and reference['inventory']['pocket']['0']['duration']==10800
        and reference['player']['gold']==9000,'Actual latest target/assets differ')
    protected=deepcopy(r['protected_full_rows'])
    require(len(protected)==2 and protected==r['listed_full_rows'][:2],'Protected original rows differ')
    return reference,protected

def verify_assets(bridge, reference, *, deposited=False):
    require(complete(bridge) and bridge._selected_character == IDENTITY
            and all(bridge.client.character.get(k) == v for k,v in dict(**IDENTITY,type=0).items()),
            'Complete current selected slot2 with actual66/68 required')
    # T471 public() deliberately pins retry=0 for its normal browser run.
    # Recovery verifies the real retry separately; never mask it in a snapshot.
    world = bridge.world
    value = {k:deepcopy(world[k]) for k in storage.base.FIELDS}
    p = value['player']
    storage.base.stats(p)
    storage.reward._inventory(value['inventory'])
    storage.reward._pets(value['pets'])
    storage.reward._quests(value['quests'])
    require(p['name'] == IDENTITY['name'] and p['type'] == 0 and p['level'] == 6
            and p['free_points'] == 24 and value['map'] == '057'
            and storage.reward.walk.healthy(dict(player=p)) and not world.get('pickup_pending')
            and world['combat']['target'] is None and not value['inventory']['equipment']
            and len(value['pets']) == 6 and all(row['storage'] == 1 for row in value['pets'].values()),
            'Healthy dedicated role with no equipment/deployed pets required')
    expected = deepcopy(reference)
    if deposited:
        expected['inventory']['pocket']['2'] = ordinary(2,8)
    stack.stable(expected, value, historical=True)
    require(value['player']['cell'] == [75,91] and value['player']['gold'] == 9000
            and bridge.pending is None and value['player'].get('effects') == []
            and 0 <= value['player']['stats'][11] <= value['player']['stats'][13]
            and len(value['inventory']['pocket']) == 12,
            'Fixed stationary healthy assets required; no passive preparation cast')
    require(value['inventory']['pocket']['2'] == ordinary(2,8 if deposited else 10)
            and value['inventory']['pocket']['0']['duration'] == 10800, 'Exact quantity/type1 pocket duration required')
    ops = [r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require(ops.count(0x66) == 1 and ops.count(0x67) == 6 and ops.count(0x68) == 1, 'Fresh66/six67/68 required')
    # Historical/cross-entry comparison uses the established durable projection.
    # Within one entry freeze every public field, including actual raw67 metadata.
    snapshots = getattr(bridge,'asset_snapshots',None)
    if snapshots is None:
        bridge.asset_snapshots = snapshots = {}
    if bridge.epoch in snapshots:
        stack.stable(snapshots[bridge.epoch],value)
    else:
        snapshots[bridge.epoch] = deepcopy(value)
    return value

def verify_store(bridge, npc, target=None):
    f = storage.flow(bridge.state(), npc, details=True)
    expected = deepcopy(CATALOG)
    rows = {}
    if target is not None:
        require(type(target) is int and target == 0, 'Valid actual server-chosen target required')
        row = ordinary(target,2)
        rows[str(target)] = row
        expected['items'][str(target)] = {k:row[k] for k in ('slot','item','count')}
    require(f['state']['catalog'] == expected and f['state']['item_details'] == rows,
            'Exact full warehouse assets/capacities/gold required')
    return f

class Probe(deposit.Probe):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.request_ids.update(OLD_IDS)

    def install_send_guard(self, client):
        original = client.send_guarded
        async def guarded(payload, guard):
            def checked():
                if not guard():
                    return False
                if payload == b'\x69':
                    require(self.zone_sends.get('105',0) < 2, 'Only two entry69 sends allowed')
                    return True
                require(self.client is client and payload[0] == 0xf7, 'Forbidden guarded Zone action')
                key = ('open' if len(payload) == 3 and payload[2] == 8 else
                       'detail' if len(payload) == 7 and payload[2:4] == b'\x04\x03' else
                       'deposit' if len(payload) == 7 and payload[2:4] == b'\x04\x01' else None)
                require(key is not None and payload[1] == int(self.storage_npc_key[2:]), 'Forbidden F7 action/NPC')
                cap = dict(open=2, detail=1, deposit=1)[key]
                require(self.f7_writes[key] < cap, 'Lifetime F7 write budget exhausted')
                if key == 'deposit':
                    require(self.armed and self.attempted and payload[4:] == b'\x02\x02\x00', 'Only fixed bag2 quantity2 deposit allowed')
                if key == 'detail':
                    require(self.cut is not None and self.epoch == self.cut['epoch'] + 1
                            and payload[4:] == bytes((self.cut['operation']['target_slot'],2,0)), 'Only recovered target detail allowed')
                self.f7_writes[key] += 1
                self.trace_queue.append((key, self.epoch))
                return True
            return await original(payload, checked)
        client.send_guarded = guarded

    def arm(self, intent):
        if hasattr(self,'asset_reference'): verify_assets(self,self.asset_reference)
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None,
                'Single lifetime economic intent already consumed')
        require(intent == dict(epoch=self.epoch, request_id=intent.get('request_id'),
                session_id=self.storage_session_id, generation=self.storage_generation,
                revision=self.storage_state.revision, direction='deposit', source_slot=2, quantity=2,
                expected_source=self.world['inventory']['pocket'].get('2'))
                and intent['expected_source'] == ordinary(2,10), 'Fixed current ordinary8115 quantity2 deposit required')
        require(str(uuid.UUID(intent['request_id'])) == intent['request_id'] and intent['request_id'] not in self.request_ids,
                'New economic UUID required; no prior confirmed ID')
        require(self._selected_character == IDENTITY and self._storage_character() == (2,IDENTITY['name'],0), 'Dedicated identity required')
        require(self.storage_state.catalog == CATALOG and self.storage_state.item_details == {}, 'Exact empty preimage required')
        self.arm_context = self._storage_context
        require(self._storage_current(self.arm_context), 'Current storage context required')
        self.request_ids.add(intent['request_id'])
        self.intent, self.armed = deepcopy(intent), True
        self.deposit_retry = self.retry
        self.before_catalog = deepcopy(self.storage_state.catalog)

    async def on_packet(self, body, received):
        operation = self.storage_item_pending
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and operation is not None and self._storage_current(self.arm_context)
            and operation['context'] is self.arm_context and self._storage_character() == operation['character']
            and operation['write_started'] and operation['receipt']['result']['status'] == 'pending'
            and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible:
            self.fail_boundary('Pending deposit identity/context lost', operation)
        try:
            await base.StandaloneBridge.on_packet(self, body, received)
        except (ValueError, IndexError):
            if watching:
                self.fail_boundary('Invalid packet before boundary', operation)
            raise
        if body[0] in (0x66,0x67,0x68):
            self.entry_packets.append(dict(opcode=body[0], epoch=self.epoch, entry_generation=self.entry_generation))
        if not eligible:
            return
        receipt = deepcopy(operation['receipt']['result'])
        if (self.storage_item_pending is not operation or not self._storage_current(self.arm_context)
                or self._storage_character() != operation['character'] or receipt['status'] != 'pending'
                or receipt['source_observed']):
            self.fail_boundary('Deposit ended or source arrived before exact destination-only boundary', operation)
        if hasattr(self,'asset_reference'):
            try:
                verify_assets(self,self.asset_reference)
            except AssertionError:
                self.fail_boundary('Non-target full assets changed before cut',operation)
        if not receipt['destination_observed']:
            return
        target = receipt['target_slot']
        expected_catalog = deepcopy(self.before_catalog)
        expected_catalog['items'] = {str(target):dict(slot=target,item=8115,count=2)}
        expected_rows = {str(target):ordinary(target,2)}
        if not (target == 0 and body[:3] == b'\xf8\x05\x01' and body[3] == target
                and self.f7_writes['deposit'] == self.f7_sends['deposit'] == 1
                and self.world['inventory']['pocket'] == operation['before'][0]
                and self._storage_item_assets() == operation['assets']
                and self.storage_state.catalog == expected_catalog and self.storage_state.item_details == expected_rows):
            self.fail_boundary('No exact production-applied destination-only result', operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch,entry_generation=self.entry_generation,opcode=body[0],received_ms=received,
            operation=receipt,inventory=deepcopy(self.world['inventory']),storage=self.storage_session_view(),
            gold=self.world['player']['gold'],boundary='post_production_apply_before_next_buffered_frame')
        try:
            if self.output:
                save_json(self.output / 'cut.json', self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False
            self.boundary_failure = dict(reason='Cut checkpoint failed',epoch=self.epoch)
            raise
        finally:
            self.abort_owned()
        raise ConnectionResetError('Controlled cut after F8 destination, before85 source')

    async def storage_action(self,path,obj):
        if hasattr(self,'frozen_check'): self.frozen_check()
        self.checkpoint()
        return await super().storage_action(path,obj)

async def read_store(bridge, timeout):
    # Ready/complete68 does not imply all NPC entities have arrived.
    epoch, generation = bridge.epoch, bridge.entry_generation
    await wait_for(bridge, lambda: any(e.get('kind') == 5 and e.get('resource') == 84
                   for e in bridge.world.get('entities',{}).values()), timeout)
    require(bridge.epoch == epoch and bridge.entry_generation == generation, 'Entry changed while awaiting NPC84')
    npc = stack.npc_target(bridge.state(), near=True)
    async def read(action, obj):
        await asyncio.wait_for(bridge.api_post('/api/storage/'+action, obj), 5)
        def finished():
            require(bridge.epoch == epoch and bridge.entry_generation == generation
                    and not bridge.storage_uncertain, 'Read identity lost; no retry')
            receipt = bridge.storage_requests.get(obj['request_id'],{}).get('result',{})
            require(receipt.get('status') in ('pending','received'), 'Read rejected/unknown; no retry')
            return receipt.get('status') == 'received'
        await wait_for(bridge, finished, timeout)
    await read('open', dict(epoch=epoch,request_id=str(uuid.uuid4()),npc_key=npc['key'],expected_resource=84))
    f = storage.flow(bridge.state(),npc)
    expected = deepcopy(CATALOG)
    if bridge.cut:
        target = bridge.cut['operation']['target_slot']
        expected['items'] = {str(target):dict(slot=target,item=8115,count=2)}
    require(f['state']['catalog'] == expected, 'Unexpected fresh catalog; no further action')
    for slot, row in f['state']['catalog']['items'].items():
        current = bridge.storage_session_view()
        await read('detail', dict(epoch=epoch,request_id=str(uuid.uuid4()),session_id=current['session_id'],
            generation=current['generation'],revision=current['state']['revision'],slot=int(slot),
            expected={k:row[k] for k in ('item','count')}))
    return npc

def verify_recovered(bridge, reference, npc):
    old = bridge.cut['epoch']
    require(bridge.epoch == old + 1 and bridge.retry == bridge.deposit_retry + 1
            and bridge.entry_generation > bridge.cut['entry_generation']
            and bridge.last_connection_close == dict(epoch=old,complete=True,roles=['login','manager','zone'])
            and len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,
            'Exactly one production automatic recovery with complete old close required')
    require([r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch].count(0x68) == 1
            and [r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch].count(0x66) == 1,
            'Actual fresh full66/68 recovery packets required')
    verify_assets(bridge, reference, deposited=True)
    require(stack.npc_target(bridge.state(),near=True) == npc, 'Current NPC identity changed')
    f = verify_store(bridge,npc,bridge.cut['operation']['target_slot'])
    require(bridge.world['inventory']['pocket']['2']['count'] + f['state']['item_details']['0']['count'] == 10,
            'Exact bag/store total10 required')
    verify_history(bridge)
    verify_final_budget(bridge)

def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest','exclusive-root-lease','allow-one-real-deposit','gateway-stopped','preflight-only'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','offline-state-sha256'):
        p.add_argument('--'+name)
    for name in ('offline-state','output'):
        p.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch'):
        p.add_argument('--'+name,type=int)
    p.add_argument('--stopped-gateway-pid',type=int)
    p.add_argument('--timeout',type=int,default=45)
    return p

def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_deposit and args.gateway_stopped and type(args.stopped_gateway_pid) is int and args.stopped_gateway_pid > 0,
            'Explicit root lease, one-deposit opt-in and stopped gateway required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,'Pinned source digest/commit differs')
    # All executable helpers and evidence must be committed byte-for-byte.
    for name, digest in sources.items():
        raw = subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == digest,'Committed source bytes differ')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state,'Bounded timeout/output/offline state required')
    require(sha(args.offline_state) == args.offline_state_sha256,'Pinned latest offline state SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    require(args.expected_offline_epoch == 123 and args.expected_close_epoch == 122,'Only current offline123/close122 allowed')
    reference,protected = baseline()
    path = ROOT / args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    output = path.resolve()
    require(output.parent == ROOT / 'var' and output.name.startswith('t503-') and not output.exists(),'Fresh var/t503-* required')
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
    if args.preflight_only:
        return
    output.mkdir(parents=True,exist_ok=False)
    report = dict(tool='T503',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
        actual_game_server=True,synthetic_events=False,real_browser=False,ended_offline=False,
        normal_close_verified=False,source_sha256_start=sources,source_digest=args.source_digest,commit_start=head,
        prior_evidence_sha256=PINS,offline_state_sha256=args.offline_state_sha256,
        expected_offline_epoch=args.expected_offline_epoch,expected_close_epoch=args.expected_close_epoch,
        exclusive_root_lease_attested=True,gateway_stopped_attested=True,stopped_gateway_pid=args.stopped_gateway_pid,protected_full_rows=protected,
        steps=[],root_action_required=True,final_item_location=None,
        limits=['One new deposit intent; missing cut/rejection/confirmation/identity loss stops without retry.',
            'Cut stops later buffered packet dispatch, not network receipt.',
            'Current full68 and explicit08/detail are current assets, never old receipt confirmation.',
            'Final ordinary8115 quantity2 remains in warehouse. No withdrawal/compensation, SQL, browser or crash claim.',
            'Exclusive root lease/stopped gateway are attestations; wrapper owns only its SSH forwards.'])
    bridge,stage = None,'persistent_epoch_preflight'
    def checkpoint():
        if bridge:
            report.update(cut=bridge.cut,boundary_failure=bridge.boundary_failure,attempted=bridge.attempted,
                deposit_retry=bridge.deposit_retry,selections=bridge.selections,entry_packets=bridge.entry_packets,
                f7_writes=bridge.f7_writes,f7_completed_sends=bridge.f7_sends,zone_sends=bridge.zone_sends,
                read_attempts=bridge.read_attempts,send_epochs=bridge.send_epochs)
        save_json(output/'report.json',report)
    def record(label):
        row = dict(step=label,epoch=bridge.epoch,phase=bridge.phase,ready=bridge.ready,
            last_connection_close=deepcopy(bridge.last_connection_close),storage=bridge.storage_session_view(),
            operation=bridge.storage_operation_view(),operations=bridge.storage_operations_view())
        if bridge.world:
            row['complete'] = bool(complete(bridge))
            if row['complete']:
                row['public'] = {k:deepcopy(bridge.world[k]) for k in storage.base.FIELDS}
        report['steps'].append(row)
        checkpoint()
    def frozen(): frozen_inputs(args,sources,head)
    checkpoint()
    try:
        frozen()
        report['persistent_preflight'] = persistent_epoch(args.expected_offline_epoch)
        bridge = Probe(output,checkpoint,protected)
        bridge.frozen_check = frozen
        require(bridge.epoch == args.expected_offline_epoch and bridge.starter_reward_epoch_high_water == args.expected_offline_epoch
                and bridge._starter_reward_init_error is None,'Bridge persistent epoch/init differs')
        stage = 'login_and_explicit_slot2'
        await bridge.login(select_character=True)
        await wait_for(bridge,lambda: bridge.character_selection is not None,args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch,selection_id=bridge.character_selection['selection_id'],**IDENTITY))
        await wait_for(bridge,lambda: complete(bridge),args.timeout)
        fresh_reference = verify_assets(bridge,reference)
        report['historical_reference_sha256'] = PINS['docs/evidence/t499-quantity-01/report.json']
        reference = deepcopy(fresh_reference)
        bridge.asset_reference = reference
        require(bridge.retry == 0 and bridge.epoch == args.expected_offline_epoch+1
                and len(bridge.selections) == 1 and bridge.zone_sends == {'105':1},'Single fresh entry required')
        record('complete_entry')
        stage = 'bounded_npc_and_before_catalog'
        npc = await read_store(bridge,args.timeout)
        verify_assets(bridge,reference)
        f = verify_store(bridge,npc)
        record('before_deposit')
        intent = dict(epoch=bridge.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='deposit',source_slot=2,quantity=2,
            expected_source=deepcopy(bridge.world['inventory']['pocket']['2']))
        frozen()
        stage = 'one_deposit_and_destination_only_cut'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        checkpoint()
        report['deposit_response'] = await asyncio.wait_for(bridge.api_post('/api/storage/item',intent),5)
        checkpoint()
        await wait_for(bridge,lambda: bridge.cut is not None and complete(bridge)
                       and bridge.epoch > intent['epoch'],args.timeout)
        stage = 'automatic_reentry_and_explicit_current_reads'
        verify_assets(bridge,reference,deposited=True)
        verify_history(bridge)
        record('complete_recovery68_before_catalog')
        npc = await read_store(bridge,args.timeout)
        verify_recovered(bridge,reference,npc)
        record('current_assets_item_in_store_old_receipt_unconfirmed')
        await asyncio.sleep(3.2)
        verify_recovered(bridge,reference,npc)
        record('late_timers_inert')
        report.update(status='passed',final_item_location=dict(domain='store',slot=bridge.cut['operation']['target_slot'],item=8115,count=2))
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
        if not report['ended_offline']:
            report['status'] = 'failed'
        report['root_action_required'] = report['status'] != 'passed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        checkpoint()
    require(report['status'] == 'passed','Recovery/final cleanup failed')

if __name__ == '__main__':
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            asyncio.run(main())
    except (Exception,KeyboardInterrupt):
        sys.exit(1)
