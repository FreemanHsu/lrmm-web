"""T517 root-only one new gold100 withdrawal; import/help/preflight are offline.

Cut after production BE carried balance application, before buffered F8/0B.
The new request never replays T514; recovery cannot complete the old receipt.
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
def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

withdraw = load('t517_withdraw_helpers', 'tests/browser/test_storage_withdraw_recovery.py')
stack_deposit = load('t517_stack_helpers', 'tests/browser/test_storage_stack_deposit_recovery.py')
deposit, base, storage, stack = withdraw.deposit, withdraw.base, withdraw.storage, stack_deposit.stack
require, sha, read_json, save_json = base.require, base.sha, base.read_json, base.save_json
source_digest, commit = base.source_digest, base.commit
persistent_epoch, cleanup_owned = base.persistent_epoch, base.cleanup_owned
IDENTITY, BoundaryError = base.IDENTITY, base.BoundaryError
complete, wait_for = deposit.complete, deposit.wait_for
gold = load('t517_gold_helpers', 'tools/check_storage_gold_live.py')
OWN = ('tests/browser/test_storage_gold_recovery.py', 'tests/unit/test_storage_gold_recovery_driver.py',
       'scripts/check_storage_gold_recovery.sh', 'docs/tasks/T517-storage-gold-recovery.md')
REPORT = 'docs/evidence/t514-gold-01/report.json'
PROOF = 'docs/evidence/t514-root-verification.json'
PINS = {REPORT:'053e2691cbffc545ad50089cec458670a3c217c2fa4214378f1ac803884db1e1',
        PROOF:'16f3bea649107928a3e525a76fa95fed6bba25c86cc5bc6d807a135547fc9157'}
OFFLINE_SHA = '9c458ceb4878a8ceb44a6102e79d2f2f8d21677f3a60904d0836607b1b89d6da'
OLD_IDS = {'727e6d5f-95fc-45b4-b071-71e16be6be9d','f6dfe978-2f2a-409b-a939-6bb465d6e095',
           '3fbccd49-a8e4-4891-9154-c15a3354074f','51f894bc-7936-4691-a2c9-d2095321a30b'}
ordinary = stack.ordinary
CATALOG = gold.catalog(4200000000)
AFTER_CATALOG = gold.catalog(4199999900)


def hashes():
    pending,seen,paths = [gold,withdraw,stack_deposit],set(),set()
    while pending:
        module = pending.pop()
        if id(module) in seen: continue
        seen.add(id(module))
        filename = getattr(module,'__file__',None)
        if not filename or not Path(filename).resolve().is_relative_to(ROOT): continue
        paths.add(Path(filename).resolve())
        pending.extend(v for v in vars(module).values() if isinstance(v,ModuleType))
    paths = {p for p in paths if p.suffix == '.py' and 'tests/unit' not in str(p)}
    paths |= set((ROOT / 'gateway').glob('*.py')) | {ROOT / n for n in (*OWN,*PINS)}
    result = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    require(all(result[n] == digest for n,digest in PINS.items()), 'Pinned T514 actual evidence changed')
    return result


def verify_offline(state,epoch,close_epoch):
    require(type(epoch) is int and epoch == 131 and type(close_epoch) is int and close_epoch == 130,
            'Only current offline131/close130 required')
    # Full HTTP snapshot is frozen separately from the report: timestamps and
    # metrics may legitimately differ. Never rewrite either into apparent equality.
    require(type(state) is dict and {'metrics','packet_counts','storage_gold_operation',
            'storage_gold_operations','starter_reward','characters','transport'} <= state.keys()
            and state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('epoch') == epoch and state.get('connected') is False
            and state.get('ready') is False and state.get('world',object()) is None
            and type(state.get('retry')) is int and state['retry'] == 0
            and type(state.get('transport')) is dict and state['transport'].get('zone_connections') == 0
            and state['transport'].get('last_close') == dict(epoch=close_epoch,complete=True,roles=['login','manager','zone']),
            'Pinned root complete offline state differs')


def baseline():
    require(all(sha(ROOT/n) == digest for n,digest in PINS.items()), 'Pinned T514 actual evidence changed')
    r, verified = read_json(ROOT/REPORT), read_json(ROOT/PROOF)
    require(r['tool'] == 'T514' and r['status'] == 'observed' and r['actual_game_server'] is True
            and r['synthetic_events'] is False and r['ended_offline'] is True and r['normal_close_verified'] is True
            and r['source_hashes_stable'] is True and r['assets_stable'] is True and r['errors'] == []
            and r['commit_start'] == r['commit_end'] == verified['source_commit'] == 'c0a05294484ceb5f7929c6134de3062b4f0595fd'
            and verified['status'] == 'verified_normal_gold_browser_four_intents'
            and verified['files_sha256']['report.json'] == PINS[REPORT]
            and verified['source_current_verified'] is True
            and verified['full_public_before_after_exact'] is True, 'Verified actual T514 required')
    verify_offline(r['terminal_state'],131,130)
    require({v['request_id'] for v in r['intents'].values()} == OLD_IDS
            and set(verified['four_intents'].values()) == OLD_IDS
            and r['f7_classification'] == {'/api/storage/open':1,'/api/storage/gold':4},
            'The four completed T514 intents must never replay')
    rows = {row['step']:row for row in r['steps']}
    reference = deepcopy(r['last_public'])
    require(reference == rows['storage_closed']['public'] == rows['fresh_slot2_full_baseline']['public']
            and r['warehouse_after']['state']['catalog'] == CATALOG
            and r['warehouse_after']['state']['item_details'] == {}
            and reference['player']['cell'] == [75,91] and reference['player']['gold'] == 9000
            and len(reference['inventory']['pocket']) == 12 and reference['inventory']['pocket']['2'] == ordinary(2,10)
            and reference['inventory']['pocket']['0']['duration'] == 10800
            and len(reference['pets']) == 6
            and all(reference[k] is True for k in storage.base.FIELDS[-3:]), 'Current T514 preimage required')
    protected = deepcopy(r['protected_full_rows'])
    require(len(protected) == 2 and protected == r['listed_full_rows'][:2], 'Protected original rows differ')
    return reference, protected


def verify_assets(bridge, reference, *, withdrawn=False):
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
    require(type(withdrawn) is bool,'Explicit before/after asset stage required')
    expected = deepcopy(reference)
    expected['player']['gold'] = 9100 if withdrawn else 9000
    # Use the established cross-entry projection only for historical raw entry
    # metadata; the actual gold stays in the comparison, never zeroed/removed.
    gold.stable(expected, value, historical=True)
    require(all(value['pets'][key].get(field) == pet.get(field)
                for key,pet in reference['pets'].items() for field in ('record_hex','raw_hash')),
            'Cross-entry original pet bytes changed')
    require(value['player']['cell'] == [75,91] and value['player']['gold'] == (9100 if withdrawn else 9000)
            and bridge.pending is None and value['player'].get('effects') == []
            and 0 <= value['player']['stats'][11] <= value['player']['stats'][13]
            and len(value['inventory']['pocket']) == 12,
            'Fixed stationary healthy assets required; no passive preparation cast')
    require(value['inventory']['pocket']['2'] == ordinary(2,10)
            and value['inventory']['pocket']['0']['duration'] == 10800, 'Exact quantity/type1 pocket duration required')
    ops = [r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require(ops.count(0x66) == 1 and ops.count(0x67) == 6 and ops.count(0x68) == 1, 'Fresh66/six67/68 required')
    # Historical/cross-entry comparison uses the established durable projection.
    # Within one entry freeze every public field, including actual raw67 metadata.
    snapshots = getattr(bridge,'asset_snapshots',None)
    if snapshots is None:
        bridge.asset_snapshots = snapshots = {}
    if bridge.epoch in snapshots:
        same_entry = deepcopy(snapshots[bridge.epoch])
        same_entry['player']['gold'] = 9100 if withdrawn else 9000
        require(same_entry == value,'Same-entry full raw assets changed')
    else:
        snapshots[bridge.epoch] = deepcopy(value)
    return value

def verify_store(bridge,npc,*,withdrawn=False):
    f = storage.flow(bridge.state(),npc,details=True)
    require(f['state']['catalog'] == (AFTER_CATALOG if withdrawn else CATALOG)
            and f['state']['item_details'] == {},
            'Exact full warehouse assets/capacities/gold required')
    return f


class Probe(deposit.Probe):
    # Reuse lifecycle, selection, logging, abort ownership and failure sealing;
    # all direction-dependent paths are explicit overrides, never rewritten code.
    def __init__(self,*args,**kwargs):
        self.f7_writes = dict(open=0,withdraw=0)
        self.f7_sends = dict(open=0,withdraw=0)
        self.read_attempts = dict(open=0)
        self.request_ids, self.trace_queue = set(OLD_IDS), []
        self.withdraw_retry = self.before_catalog = None
        self.entry_packets = []
        base.Probe.__init__(self,*args,**kwargs)

    def install_send_guard(self,client):
        original = client.send_guarded
        async def guarded(payload,guard):
            def checked():
                if not guard(): return False
                if payload == b'\x69':
                    require(self.zone_sends.get('105',0) < 2, 'Only two entry69 sends allowed')
                    return True
                require(self.client is client and payload[0] == 0xf7,'Forbidden guarded Zone action')
                key = ('open' if len(payload) == 3 and payload[2] == 8 else
                       'withdraw' if payload[2:] == bytes.fromhex('0a0264000000') and len(payload) == 8 else None)
                require(key is not None and payload[1] == int(self.storage_npc_key[2:]),'Forbidden F7 action/NPC')
                require(self.f7_writes[key] < dict(open=2,withdraw=1)[key],'Lifetime F7 write budget exhausted')
                if key == 'withdraw':
                    require(self.armed and self.attempted,'Only fixed gold100 withdraw allowed')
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

    def emit(self,kind,**data):
        event = super().emit(kind,**data)
        if kind == 'storage_gold_operation' and self.output:
            with (self.output/'events.ndjson').open('a') as stream:
                stream.write(base.json.dumps(dict(event,**deepcopy(data)),ensure_ascii=False)+'\n')
        return event

    async def storage_action(self,path,obj):
        if hasattr(self,'frozen_check'): self.frozen_check()
        self.checkpoint()
        action = path.removeprefix('/api/storage/')
        require(action in self.read_attempts and not self.boundary_failure,'Only bounded open reads allowed')
        rid = obj.get('request_id')
        require(type(rid) is str and str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'Fresh read UUID required')
        count = self.read_attempts[action]
        require(count < 2,'Read attempt budget exhausted')
        if action == 'open':
            require((count == 0 and not self.attempted) or (count == 1 and self.cut is not None
                    and self.epoch == self.cut['epoch']+1),'No repeat read before/after unknown result')
        self.request_ids.add(rid)
        self.read_attempts[action] += 1
        return await base.StandaloneBridge.storage_action(self,path,obj)

    def arm(self,intent):
        if hasattr(self,'asset_reference'): verify_assets(self,self.asset_reference)
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None,
                'Single lifetime economic intent already consumed')
        require(intent == dict(epoch=self.epoch,request_id=intent.get('request_id'),session_id=self.storage_session_id,
                generation=self.storage_generation,revision=self.storage_state.revision,direction='withdraw',
                amount=100,expected_gold=9000,expected_stored_gold=4200000000),'Fixed current gold100 withdraw required')
        require(str(uuid.UUID(intent['request_id'])) == intent['request_id'] and intent['request_id'] not in self.request_ids,
                'New economic UUID required; no prior request reuse')
        require(self._selected_character == IDENTITY and self._storage_character() == (2,IDENTITY['name'],0), 'Dedicated identity required')
        require(self.storage_state.catalog == CATALOG and self.storage_state.item_details == {}
                and self.read_attempts == dict(open=1), 'Complete explicit source preimage required')
        require(self.storage_gold_operation_view() is None and self.storage_gold_operations_view() == [],
                'Fresh process must not fabricate inherited T514 receipt')
        require(self.world['player']['gold'] == 9000 and self.world['inventory']['pocket'].get('2') == ordinary(2,10), 'Exact gold/bag2 preimage required')
        self.arm_context = self._storage_context
        require(self._storage_current(self.arm_context),'Current storage context required')
        self.request_ids.add(intent['request_id'])
        self.intent,self.armed = deepcopy(intent),True
        self.withdraw_retry = self.retry
        self.before_catalog = deepcopy(self.storage_state.catalog)

    async def transfer_storage_gold(self,obj):
        require(self.armed and not self.attempted and obj == self.intent,'Only one armed withdraw invocation allowed')
        self.attempted = True  # Before any validation/lock/I/O await.
        return await base.StandaloneBridge.transfer_storage_gold(self,obj)

    async def on_packet(self,body,received):
        operation = self.storage_gold_pending
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and operation is not None and self._storage_current(self.arm_context)
            and operation['context'] is self.arm_context and self._storage_character() == operation['character']
            and operation['barrier'] is not None and operation['receipt']['result']['status'] == 'pending'
            and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible: self.fail_boundary('Pending withdraw identity/context lost',operation)
        sequence_before = self.skill_rx_seq
        try:
            await base.StandaloneBridge.on_packet(self,body,received)
        except (ValueError,IndexError):
            if watching: self.fail_boundary('Invalid packet before boundary',operation)
            raise
        if body[0] in (0x66,0x67,0x68):
            self.entry_packets.append(dict(opcode=body[0],epoch=self.epoch,entry_generation=self.entry_generation,
                receive_sequence=self.skill_rx_seq,received_ms=received,body_hex=body.hex()))
        if not eligible: return
        receipt = deepcopy(operation['receipt']['result'])
        if (self.storage_gold_pending is not operation or not self._storage_current(self.arm_context)
                or self._storage_character() != operation['character'] or receipt['status'] != 'pending'
                or receipt['stored_gold_observed']):
            self.fail_boundary('Withdraw ended or F8 arrived before exact BE-only boundary',operation)
        if hasattr(self,'asset_reference'):
            try:
                verify_assets(self,self.asset_reference,withdrawn=receipt['gold_observed'])
            except (AssertionError,ValueError,KeyError,TypeError):
                self.fail_boundary('Non-target full assets changed before cut',operation)
        if not receipt['gold_observed']: return
        if not (body == bytes.fromhex('be8c230000')
                and self.f7_writes['withdraw'] == self.f7_sends['withdraw'] == 1
                and self.skill_rx_seq == sequence_before+1 == operation['last_rx'] > operation['barrier']
                and self.world['player']['gold'] == 9100
                and self._gold_assets() == operation['assets']
                and self.storage_state.catalog == self.before_catalog == CATALOG
                and self.storage_state.item_details == operation['details'] == {}):
            self.fail_boundary('No exact production-applied BE-only result',operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch,entry_generation=self.entry_generation,opcode=body[0],received_ms=received,
            operation=receipt,inventory=deepcopy(self.world['inventory']),storage=self.storage_session_view(),
            public={k:deepcopy(self.world[k]) for k in storage.base.FIELDS},
            receive_sequence=self.skill_rx_seq,receive_sequence_before=sequence_before,write_barrier=operation['barrier'],
            body_hex=body.hex(),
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
        raise ConnectionResetError('Controlled cut after BE, before F8/0B')


async def read_store(bridge,timeout):
    epoch,generation = bridge.epoch,bridge.entry_generation
    await wait_for(bridge,lambda:any(e.get('kind') == 5 and e.get('resource') == 84
                   for e in bridge.world.get('entities',{}).values()),timeout)
    require(bridge.epoch == epoch and bridge.entry_generation == generation,'Entry changed while awaiting NPC84')
    npc = gold.npc_target(bridge.state(),near=True)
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
    require(f['state']['catalog'] == (AFTER_CATALOG if bridge.cut else CATALOG),'Unexpected fresh catalog; no further action')
    return npc


def verify_final_budget(bridge):
    expected = dict(open=2,withdraw=1)
    require(bridge.attempted and bridge.cut is not None and bridge.f7_writes == bridge.f7_sends == expected
            and bridge.read_attempts == dict(open=2) and not bridge.trace_queue
            and bridge.send_epochs == [bridge.cut['epoch']] and bridge.zone_sends == {'105':2,'247':3},
            'Final lifetime budget must be two08, one goldwithdraw100, zero deposit/purchase/move')


def verify_recovered(bridge,reference,npc):
    old = bridge.cut['epoch']
    require(bridge.epoch == old+1 and bridge.retry == bridge.withdraw_retry+1
            and bridge.entry_generation > bridge.cut['entry_generation']
            and bridge.last_connection_close == dict(epoch=old,complete=True,roles=['login','manager','zone'])
            and len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,
            'Exactly one automatic recovery with complete old close required')
    opcodes = [r['opcode'] for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require(opcodes.count(0x66) == opcodes.count(0x68) == 1,'Actual fresh full66/68 recovery packets required')
    verify_assets(bridge,reference,withdrawn=True)
    require(gold.npc_target(bridge.state(),near=True) == npc,'Current NPC identity changed')
    verify_store(bridge,npc,withdrawn=True)
    require(bridge.world['player']['gold'] + bridge.storage_state.catalog['stored_gold'] == 4200009000, 'Exact conserved total4200009000 required')
    verify_history(bridge)
    verify_final_budget(bridge)


def verify_history(bridge):
    expected = dict(bridge.cut['operation'],status='unconfirmed',reason='incomplete_evidence',prior_session=True)
    require(bridge.storage_gold_pending is None and bridge.storage_gold_operation_view() == expected
            and bridge.storage_gold_operations_view() == [],
            'Old gold receipt backfilled or current-entry history fabricated')
    require(bridge.storage_operation_view() is None and bridge.storage_operations_view() == []
            and bridge.storage_purchase_operation_view() is None and bridge.storage_purchase_operations_view() == [],
            'Unexpected item/purchase operation')


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest','exclusive-root-lease','allow-one-real-withdraw','gateway-stopped','preflight-only'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','offline-state-sha256'): p.add_argument('--'+name)
    for name in ('offline-state','output'): p.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch'): p.add_argument('--'+name,type=int)
    p.add_argument('--stopped-gateway-pid',type=int)
    p.add_argument('--timeout',type=int,default=45)
    return p


def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_withdraw and args.gateway_stopped
            and type(args.stopped_gateway_pid) is int and args.stopped_gateway_pid == 84394,
            'Explicit root lease, one-withdraw opt-in and stopped gateway required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,'Pinned source digest/commit differs')
    for name,digest in sources.items():
        raw = subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == digest,'Committed source bytes differ')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state,'Bounded timeout/output/offline state required')
    require(sha(args.offline_state) == args.offline_state_sha256 == OFFLINE_SHA,'Pinned latest offline state SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    require(args.expected_offline_epoch == 131 and args.expected_close_epoch == 130
            and read_json(args.offline_state)['retry'] == 0, 'Only current offline131/close130/retry0 allowed')
    reference,protected = baseline()
    path = ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    output = path.resolve()
    require(output.parent == ROOT/'var' and output.name.startswith('t517-') and not output.exists(),'Fresh var/t517-* required')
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
    report = dict(tool='T517',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
        actual_game_server=True,synthetic_events=False,real_browser=False,ended_offline=False,
        normal_close_verified=False,source_sha256_start=sources,source_digest=args.source_digest,commit_start=head,
        prior_evidence_sha256=PINS,offline_state_sha256=args.offline_state_sha256,
        expected_offline_epoch=args.expected_offline_epoch,expected_close_epoch=args.expected_close_epoch,
        exclusive_root_lease_attested=True,gateway_stopped_attested=True,stopped_gateway_pid=args.stopped_gateway_pid,protected_full_rows=protected,
        steps=[],root_action_required=True,final_balances=None,
        prior_t514_request_ids=sorted(OLD_IDS),prior_receipts_inherited=False,
        limits=['One new gold100 withdrawal, never replay of the four T514 intents or compensation.',
            'Cut stops later buffered dispatch, not network receipt; missing cut/rejection/confirmation/identity loss stops.',
            'Fresh66/68 and explicit08 verify current assets, never old ACK confirmation.',
            'Final P9100/S4199999900;100 remains carried. No SQL/browser/crash/atomicity claim.',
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
            operation=bridge.storage_gold_operation_view(),operations=bridge.storage_gold_operations_view())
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
        bridge.frozen_check = frozen
        require(bridge.epoch == args.expected_offline_epoch and bridge.starter_reward_epoch_high_water == args.expected_offline_epoch
                and bridge._starter_reward_init_error is None,'Bridge persistent epoch/init differs')
        stage = 'login_and_explicit_slot2'
        await bridge.login(select_character=True)
        await wait_for(bridge,lambda:bridge.character_selection is not None,args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch,selection_id=bridge.character_selection['selection_id'],**IDENTITY))
        await wait_for(bridge,lambda:complete(bridge),args.timeout)
        reference = deepcopy(verify_assets(bridge,reference))
        bridge.asset_reference = reference
        require(bridge.retry == 0 and bridge.epoch == args.expected_offline_epoch+1
                and len(bridge.selections) == 1 and bridge.zone_sends == {'105':1},'Single fresh entry required')
        require(bridge.storage_gold_operations_view() == [],'New process has no inherited T514 receipt')
        record('complete_entry')
        stage = 'bounded_npc_and_explicit_catalog'
        npc = await read_store(bridge,args.timeout)
        verify_assets(bridge,reference)
        f = verify_store(bridge,npc)
        record('before_withdraw')
        intent = dict(epoch=bridge.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='withdraw',amount=100,expected_gold=9000,expected_stored_gold=4200000000)
        frozen()
        stage = 'one_goldwithdraw_and_BE_only_cut'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        checkpoint()
        report['withdraw_response'] = await asyncio.wait_for(bridge.api_post('/api/storage/gold',intent),5)
        checkpoint()
        await wait_for(bridge,lambda:bridge.cut is not None and complete(bridge) and bridge.epoch > intent['epoch'],args.timeout)
        stage = 'automatic_reentry_and_explicit_empty_catalog'
        verify_assets(bridge,reference,withdrawn=True)
        verify_history(bridge)
        record('complete_recovery68_before_catalog')
        npc = await read_store(bridge,args.timeout)
        verify_recovered(bridge,reference,npc)
        record('current_two_balances_old_receipt_unconfirmed')
        await asyncio.sleep(3.2)
        verify_recovered(bridge,reference,npc)
        record('late_timers_inert')
        report.update(status='passed',final_balances=dict(carried=9100,stored=4199999900,total=4200009000))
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
