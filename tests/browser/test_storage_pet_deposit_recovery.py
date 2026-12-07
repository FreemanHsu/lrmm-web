"""T535 root-only pet5 -> store0 destination-only recovery; offline preflight.

Production applies F80701 before the owned zone cut blocks buffered91 dispatch.
One new intent, one reentry, fresh08 and real storage2 detail; no compensation.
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
from types import ModuleType
import uuid

ROOT = Path(__file__).resolve().parents[2]
def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT/filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

gold_recovery = load('t535_lifecycle', 'tests/browser/test_storage_gold_recovery.py')
pet = load('t535_pet', 'tools/check_storage_pet_live.py')
deposit, base, storage = gold_recovery.deposit, gold_recovery.base, gold_recovery.storage
require, sha, read_json, save_json = base.require, base.sha, base.read_json, base.save_json
source_digest, commit = base.source_digest, base.commit
persistent_epoch, cleanup_owned = base.persistent_epoch, base.cleanup_owned
IDENTITY, BoundaryError = base.IDENTITY, base.BoundaryError
complete, wait_for = deposit.complete, deposit.wait_for
from storage_pet import decode_storage_pet, matches_summary

OWN = ('tests/browser/test_storage_pet_deposit_recovery.py',
       'tests/unit/test_storage_pet_deposit_recovery_driver.py',
       'scripts/check_storage_pet_deposit_recovery.sh', 'docs/tasks/T535-storage-pet-deposit-recovery.md')
REPORT = 'docs/evidence/t531-pet-live-01/report.json'
PROOF = 'docs/evidence/t531-root-verification.json'
OFFLINE = 'docs/evidence/t531-offline-final-state.json'
OLD_REPORT = 'docs/evidence/t527-pet-live-01/report.json'
OFFLINE_SHA = 'd3d159ae142c288c8ff3291516ffe431ffee8cbba8b4e81b59ed18622f043bab'
PINS = {REPORT:'d9b16e7ef94a371fa380b9e5ebf6bc0a1236554f68a3ba0ec2d7c0aa59d140db',
        PROOF:'f820fc76333ab4e53bf86603c7befce8380bc1d8e933ae6f3489238cab3f88d3',
        OFFLINE:OFFLINE_SHA,
        OLD_REPORT:'74ee62586f4001f284a82229076b29e64365af192da759ee56972349b0d03d5c'}
# The original failed T527 report stays intact; these UUIDs are permanently spent.
OLD_IDS = {'af9faa27-6bba-4a51-8add-09590b49a4de','5176984e-2df3-4436-89b9-db7bda5c71d6',
           '4aa8ab78-7882-40a7-a09c-1713c429c241','5cbc2aef-8682-46ce-8eac-2e8b29c8d332'}
CATALOG = pet.catalog()


def hashes():
    pending, seen, paths = [gold_recovery,pet], set(), set()
    while pending:
        module = pending.pop()
        if id(module) in seen: continue
        seen.add(id(module))
        name = getattr(module,'__file__',None)
        if not name or not Path(name).resolve().is_relative_to(ROOT): continue
        paths.add(Path(name).resolve())
        pending.extend(v for v in vars(module).values() if isinstance(v,ModuleType))
    paths = {p for p in paths if p.suffix == '.py' and 'tests/unit' not in str(p)}
    paths |= set((ROOT/'gateway').glob('*.py')) | {ROOT/n for n in (*OWN,*PINS)}
    result = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    require(all(result[n] == digest for n,digest in PINS.items()), 'Pinned T531/T527 evidence changed')
    return result


def verify_offline(state, epoch, close_epoch):
    require(type(epoch) is int and epoch == 139 and type(close_epoch) is int and close_epoch == 138,
            'Only current offline139/close138 required')
    require(type(state) is dict and {'metrics','packet_counts','storage_pet_operation',
            'storage_pet_operations','starter_reward','characters','transport'} <= state.keys()
            and state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('epoch') == epoch and state.get('connected') is False and state.get('ready') is False
            and state.get('world',object()) is None and type(state.get('retry')) is int and state['retry'] == 0
            and state['transport'].get('zone_connections') == 0
            and state['transport'].get('last_close') == dict(epoch=close_epoch,complete=True,roles=['login','manager','zone']),
            'Pinned complete offline state differs')


def baseline():
    require(all(sha(ROOT/n) == digest for n,digest in PINS.items()), 'Pinned T531/T527 evidence changed')
    r,v,old = read_json(ROOT/REPORT),read_json(ROOT/PROOF),read_json(ROOT/OLD_REPORT)
    require(r['tool'] == 'T531' and r['status'] == 'failed' and r['failed_stage'] == 'refresh'
            and r['actual_game_server'] is True and r['synthetic_events'] is False and r['ended_offline'] is True
            and r['source_hashes_stable'] is True and r['assets_stable'] is True
            and r['commit_start'] == r['commit_end'] == v['source_commit'] == '16f7af5aec83c459ef56c9c067c66e59295745d0'
            and v['status'] == 'accepted_actual_roundtrip_limited_refresh_receipt_defect'
            and v['original_report_status'] == 'failed' and v['report_sha256'] == PINS[REPORT]
            and v['deposit_dual_verified'] is True and v['withdraw_dual_verified'] is True,
            'Accepted original T531 economics required; failed report unchanged')
    require({op['request_id'] for t in (r,old) for op in t['intents'].values()} == OLD_IDS
            and all(op['status'] == 'confirmed' and op['source_observed'] is True and op['destination_observed'] is True
                    for op in r['receipts'].values()), 'Spent T527/T531 UUIDs differ')
    verify_offline(read_json(ROOT/OFFLINE),139,138)
    last = r['steps'][-1]
    require(last['step'] == 'open' and last['state']['epoch'] == 138
            and last['state']['storage_session']['state']['catalog'] == CATALOG
            and last['state']['storage_session']['state']['pet_details'] == {}, 'Latest actual open preimage required')
    reference = {k:deepcopy(last['state']['world'][k]) for k in storage.base.FIELDS}
    pet.public(last['state'],138)
    require(set(reference['pets']) == {'1:'+str(i) for i in range(6)}, 'Six actual pocket pets required')
    protected = deepcopy(r['protected_full_rows'])
    require(len(protected) == 2 and protected == r['listed_full_rows'][:2], 'Full protected role rows differ')
    return reference,protected


def compare_assets(reference,value,*,deposited=False):
    require(type(deposited) is bool,'Explicit asset stage required')
    expected = deepcopy(reference)
    if deposited: del expected['pets']['1:5']
    # Existing durable projection permits natural owner MP and entry metadata.
    # Only target5 may have historical packet-time changes; other raw120 exact.
    comparisons = pet.stable(expected,value,historical=True)
    for key,row in expected['pets'].items():
        if key != '1:5':
            require(all(value['pets'][key][field] == row[field] for field in ('record_hex','raw_hash')),
                    'Non-target pet full raw changed')
    return comparisons


def verify_assets(bridge,reference,*,deposited=False):
    require(complete(bridge) and bridge._selected_character == IDENTITY
            and all(bridge.client.character.get(k) == v for k,v in dict(**IDENTITY,type=0).items()),
            'Complete current selected slot2 required')
    # Normal browser helper pins retry0; recovery must inspect its actual retry1.
    world = bridge.world
    value = {k:deepcopy(world[k]) for k in storage.base.FIELDS}
    p = value['player']
    storage.base.stats(p)
    storage.reward._inventory(value['inventory'])
    storage.reward._pets(value['pets'])
    storage.reward._quests(value['quests'])
    require(p['name'] == IDENTITY['name'] and p['type'] == 0 and p['level'] == 6
            and p['free_points'] == 24 and value['map'] == '057' and p['cell'] == [75,91]
            and p['gold'] == 9100 and p['effects'] == [] and p['stats'][10] == 22
            and 0 <= p['stats'][11] <= p['stats'][13] and storage.reward.walk.healthy(dict(player=p))
            and not world.get('pickup_pending') and world['combat']['target'] is None
            and not value['inventory']['equipment'] and len(value['inventory']['pocket']) == 12
            and all(r['storage'] == 1 for r in value['pets'].values()), 'Healthy fixed full assets required')
    require(bridge.pending is None and len(value['pets']) == (5 if deposited else 6), 'Exact pocket ownership required')
    compare_assets(reference,value,deposited=deposited)
    rows = [r for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require([r['opcode'] for r in rows].count(0x66) == 1
            and [r['opcode'] for r in rows].count(0x67) == (5 if deposited else 6)
            and [r['opcode'] for r in rows].count(0x68) == 1, 'Fresh66/full67/68 required')
    snapshots = bridge.asset_snapshots
    if bridge.epoch in snapshots:
        require(snapshots[bridge.epoch] == value,'Same-entry full raw assets changed')
    else: snapshots[bridge.epoch] = deepcopy(value)
    return value


def verify_store(bridge,npc,*,deposited=False,detail=False):
    f = pet.endpoints(bridge.state(),npc,stored=deposited,detail=detail)
    if deposited:
        summary = f['state']['catalog']['pets']['0']
        # Full summary is retained, but raw53/raw54 have no proven raw120 mapping.
        source = decode_storage_pet(bridge.intent['expected_source']['record_hex'])
        require(all(summary[k] == source['record91' if k == 'raw52' else k]
                    for k in ('resource','name_hex','level','sex','variant','raw52')), 'Recovered summary/source differs')
        if detail:
            row = f['state']['pet_details']['0']
            require(matches_summary(row,summary), 'Real storage2 detail/summary differs')
            comparison = pet.record_comparison(source['record_hex'],row['record_hex'],destination=(2,0))
            packets = [p for p in bridge.observed_packets if p['epoch'] == bridge.epoch and p['body_hex'].startswith('f8070800')]
            require(len(packets) == 1 and packets[0]['body_hex'] == 'f8070800'+row['record_hex'],
                    'Unique actual storage2 detail packet required')
            bridge.detail_comparison = comparison
    return f


class Probe(deposit.Probe):
    def __init__(self,*args,**kwargs):
        self.f7_writes = dict(open=0,deposit=0,pet_detail=0)
        self.f7_sends = dict(self.f7_writes)
        self.read_attempts = dict(open=0,pet_detail=0)
        self.request_ids,self.trace_queue = set(OLD_IDS),[]
        self.deposit_retry = self.before_state = self.source_public = None
        self.entry_packets,self.observed_packets = [],[]
        self.asset_snapshots = {}
        self.detail_comparison = None
        base.Probe.__init__(self,*args,**kwargs)

    def install_send_guard(self,client):
        original = client.send_guarded
        async def guarded(payload,guard):
            def checked():
                if not guard(): return False
                if payload == b'\x69':
                    require(self.zone_sends.get('105',0) < 2,'Only two entry69 sends allowed')
                    return True
                require(self.client is client and payload[0] == 0xf7,'Forbidden guarded Zone action')
                key = ('open' if len(payload) == 3 and payload[2] == 8 else
                       'deposit' if len(payload) == 5 and payload[2:] == b'\x06\x01\x05' else
                       'pet_detail' if len(payload) == 5 and payload[2:] == b'\x06\x03\x00' else None)
                require(key is not None and payload[1] == int(self.storage_npc_key[2:]),'Forbidden F7 action/NPC')
                require(self.f7_writes[key] < dict(open=2,deposit=1,pet_detail=1)[key],'Lifetime F7 budget exhausted')
                if key == 'deposit':
                    require(self.armed and self.attempted,'Only armed pet5 deposit allowed')
                    if hasattr(self,'asset_reference'): verify_assets(self,self.asset_reference)
                if key == 'pet_detail':
                    require(self.cut is not None and self.epoch == self.cut['epoch']+1
                            and self.read_attempts['open'] == 2,'Detail only after recovery08')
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
            if key == 'deposit': self.send_epochs.append(epoch)
        base.Probe.trace(self,direction,role,opcode,size)

    def emit(self,kind,**data):
        event = super().emit(kind,**data)
        if kind == 'storage_pet_operation' and self.output:
            with (self.output/'events.ndjson').open('a') as stream:
                stream.write(base.json.dumps(dict(event,**deepcopy(data)),ensure_ascii=False)+'\n')
        return event

    async def storage_action(self,path,obj):
        if hasattr(self,'frozen_check'): self.frozen_check()
        self.checkpoint()
        action = path.removeprefix('/api/storage/')
        require(action in self.read_attempts and not self.boundary_failure,'Only bounded open/pet_detail reads allowed')
        rid = obj.get('request_id')
        require(type(rid) is str and str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'Fresh read UUID required')
        count = self.read_attempts[action]
        require(count < (2 if action == 'open' else 1),'Read attempt budget exhausted')
        if action == 'open':
            require((count == 0 and not self.attempted) or (count == 1 and self.cut is not None
                    and self.epoch == self.cut['epoch']+1),'No repeat read after unknown result')
        else:
            require(self.cut is not None and self.epoch == self.cut['epoch']+1 and self.read_attempts['open'] == 2
                    and obj.get('slot') == 0,'Only recovered store0 detail allowed')
        self.request_ids.add(rid)
        self.read_attempts[action] += 1
        return await base.StandaloneBridge.storage_action(self,path,obj)

    def arm(self,intent):
        if hasattr(self,'asset_reference'): verify_assets(self,self.asset_reference)
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None,'Single lifetime intent consumed')
        row = self.world['pets']['1:5']
        pet.target(row,1,5)
        require(intent == dict(epoch=self.epoch,request_id=intent.get('request_id'),session_id=self.storage_session_id,
                generation=self.storage_generation,revision=self.storage_state.revision,direction='deposit',source_slot=5,
                expected_source={k:row[k] for k in ('record_hex','generation','projection_revision')}), 'Exact current pet5 source required')
        rid = intent['request_id']
        require(str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'New economic UUID required')
        require(self._selected_character == IDENTITY and self._storage_character() == (2,IDENTITY['name'],0),'Dedicated identity required')
        require(self.storage_state.catalog == CATALOG and self.storage_state.item_details == {}
                and self.storage_state.pet_details == {} and self.read_attempts == dict(open=1,pet_detail=0),'Complete empty preimage required')
        require(self.storage_pet_operation_view() is None and self.storage_pet_operations_view() == [],'No inherited old pet receipt')
        self.arm_context = self._storage_context
        require(self._storage_current(self.arm_context),'Current storage context required')
        self.request_ids.add(rid)
        self.intent,self.armed = deepcopy(intent),True
        self.deposit_retry = self.retry
        self.before_state = deepcopy(self.storage_state.public())
        self.source_public = {k:deepcopy(self.world[k]) for k in storage.base.FIELDS}

    async def transfer_storage_pet(self,obj):
        require(self.armed and not self.attempted and obj == self.intent,'Only one armed deposit invocation allowed')
        self.attempted = True  # Consume before validation, request/write locks or I/O.
        if hasattr(self,'frozen_check'): self.frozen_check()
        return await base.StandaloneBridge.transfer_storage_pet(self,obj)

    async def on_packet(self,body,received):
        operation = self.storage_pet_pending
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and operation is not None and self._storage_current(self.arm_context)
            and operation['context'] is self.arm_context and self._storage_character() == operation['character']
            and operation['barrier'] is not None and operation['receipt']['result']['status'] == 'pending'
            and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible: self.fail_boundary('Pending deposit identity/context lost',operation)
        before = self.skill_rx_seq
        try:
            await base.StandaloneBridge.on_packet(self,body,received)
        except (ValueError,IndexError):
            if watching: self.fail_boundary('Invalid packet before boundary',operation)
            raise
        packet = dict(opcode=body[0],epoch=self.epoch,entry_generation=self.entry_generation,
                      receive_sequence=self.skill_rx_seq,received_ms=received,body_hex=body.hex())
        if body[0] in (0x66,0x67,0x68): self.entry_packets.append(packet)
        if body[0] in (0xf8,0x91): self.observed_packets.append(packet)
        if not eligible: return
        receipt = deepcopy(operation['receipt']['result'])
        if (self.storage_pet_pending is not operation or not self._storage_current(self.arm_context)
                or self._storage_character() != operation['character'] or receipt['status'] != 'pending'
                or receipt['source_observed']):
            self.fail_boundary('Deposit ended or91 arrived before destination-only boundary',operation)
        if hasattr(self,'asset_reference'):
            try: verify_assets(self,self.asset_reference)
            except (AssertionError,ValueError,KeyError,TypeError):
                self.fail_boundary('Non-target full assets changed before cut',operation)
        if not receipt['destination_observed']: return
        expected = deepcopy(self.before_state)
        expected.update(complete=False,item_details={},pet_details={},invalid_reason='pet_update',revision=expected['revision']+1)
        raw = receipt['destination_record_hex']
        if not (len(body) == 124 and body[:4] == b'\xf8\x07\x01\x00' and body[4:].hex() == raw
                and bytes.fromhex(raw)[:2] == b'\x01\x05'
                and receipt['target_slot'] == 0 and receipt['source_slot'] == 5
                and self.f7_writes['deposit'] == self.f7_sends['deposit'] == 1
                and self.skill_rx_seq == before+1 == operation['last_rx'] > operation['barrier']
                and self._pet_storage_assets() == operation['assets'] and self.storage_state.public() == expected
                and {k:deepcopy(self.world[k]) for k in storage.base.FIELDS} == self.source_public):
            self.fail_boundary('No exact production-applied F80701-only result',operation)
        comparison = pet.record_comparison(self.intent['expected_source']['record_hex'],raw,destination=(1,5))
        self.armed = False
        self.cut = dict(epoch=self.epoch,entry_generation=self.entry_generation,operation=receipt,
            body_hex=body.hex(),received_ms=received,receive_sequence=self.skill_rx_seq,
            receive_sequence_before=before,write_barrier=operation['barrier'],
            state=deepcopy(self.state()),storage=self.storage_session_view(),public=deepcopy(self.source_public),
            source_public=deepcopy(self.source_public),source_intent=deepcopy(self.intent),
            source_storage_state=deepcopy(self.before_state),record_comparison=comparison,
            f7_writes=deepcopy(self.f7_writes),f7_sends=deepcopy(self.f7_sends),
            boundary='post_production_apply_before_next_buffered_frame')
        try:
            if self.output: save_json(self.output/'cut.json',self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False
            self.boundary_failure = dict(reason='Cut checkpoint failed',epoch=self.epoch)
            raise
        finally: self.abort_owned()
        raise ConnectionResetError('Controlled cut after F80701 before91')


async def read_store(bridge,timeout):
    epoch,generation = bridge.epoch,bridge.entry_generation
    await wait_for(bridge,lambda:any(e.get('kind') == 5 and e.get('resource') == 84
                   for e in bridge.world.get('entities',{}).values()),timeout)
    require(bridge.epoch == epoch and bridge.entry_generation == generation,'Entry changed awaiting NPC84')
    npc = pet.npc_target(bridge.state(),near=True)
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
    f = verify_store(bridge,npc,deposited=bridge.cut is not None)
    if bridge.cut is not None:
        verify_assets(bridge,bridge.asset_reference,deposited=True)
        verify_history(bridge)
        await read('pet_detail',dict(epoch=epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],
            generation=f['generation'],revision=f['state']['revision'],slot=0,expected=deepcopy(f['state']['catalog']['pets']['0'])))
        verify_store(bridge,npc,deposited=True,detail=True)
    return npc


def verify_final_budget(bridge):
    expected = dict(open=2,deposit=1,pet_detail=1)
    require(bridge.attempted and bridge.cut is not None and bridge.f7_writes == bridge.f7_sends == expected
            and bridge.read_attempts == dict(open=2,pet_detail=1) and not bridge.trace_queue
            and bridge.send_epochs == [bridge.cut['epoch']] and bridge.zone_sends == {'105':2,'247':4},
            'Final budget must be two08/one deposit/one detail/two69 and zero other actions')


def verify_history(bridge):
    expected = dict(bridge.cut['operation'],status='unconfirmed',reason='incomplete_evidence',prior_session=True)
    require(bridge.storage_pet_pending is None and bridge.storage_pet_operation_view() == expected
            and bridge.storage_pet_operations_view() == [],'Old pet receipt backfilled/current history fabricated')
    for name in ('storage','storage_gold','storage_purchase'):
        require(getattr(bridge,name+'_operation_view')() is None and getattr(bridge,name+'_operations_view')() == [],
                'Unexpected other economic operation')


def verify_recovered(bridge,reference,npc):
    old = bridge.cut['epoch']
    require(bridge.epoch == old+1 and bridge.retry == bridge.deposit_retry+1
            and bridge.entry_generation > bridge.cut['entry_generation']
            and bridge.last_connection_close == dict(epoch=old,complete=True,roles=['login','manager','zone'])
            and len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,
            'Exactly one automatic reentry with complete old close required')
    verify_assets(bridge,reference,deposited=True)
    require(pet.npc_target(bridge.state(),near=True) == npc,'Current NPC changed')
    verify_store(bridge,npc,deposited=True,detail=True)
    verify_history(bridge)
    verify_final_budget(bridge)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest','exclusive-root-lease','allow-one-real-deposit','gateway-stopped','preflight-only'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','offline-state-sha256'): p.add_argument('--'+name)
    for name in ('offline-state','output'): p.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch','stopped-gateway-pid'): p.add_argument('--'+name,type=int)
    p.add_argument('--timeout',type=int,default=45)
    return p


def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_deposit and args.gateway_stopped
            and type(args.stopped_gateway_pid) is int and args.stopped_gateway_pid == 99080,
            'Explicit root lease, one-deposit opt-in and stopped gateway99080 required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,'Pinned source digest/commit differs')
    for name,digest in sources.items():
        raw = subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == digest,'Committed source bytes differ')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state,'Bounded timeout/output/offline state required')
    require(sha(args.offline_state) == args.offline_state_sha256 == OFFLINE_SHA,'Pinned latest offline state SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    reference,protected = baseline()
    path = ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    output = path.resolve()
    require(output.parent == ROOT/'var' and output.name.startswith('t535-') and not output.exists(),'Fresh var/t535-* required')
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
    report = dict(tool='T535',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
        actual_game_server=True,synthetic_events=False,real_browser=False,persistence_sql_verified=False,
        ended_offline=False,normal_close_verified=False,source_sha256_start=sources,source_digest=args.source_digest,
        commit_start=head,prior_evidence_sha256=PINS,offline_state_sha256=args.offline_state_sha256,
        offline_input_origin='archived_t531_offline_final_state_not_current_HTTP',
        expected_offline_epoch=139,expected_close_epoch=138,exclusive_root_lease_attested=True,
        gateway_stopped_attested=True,stopped_gateway_pid=99080,protected_full_rows=protected,
        steps=[],root_action_required=True,prior_t527_t531_request_ids=sorted(OLD_IDS),
        limits=['One new pet5 deposit; leave target in store0. No withdrawal, compensation, movement or other economy.',
                'Cut is after production F80701 apply and before next buffered91 dispatch, not before network receipt.',
                'Fresh66/five67/68,08,storage2 detail verify current state; never backfill missing old ACK.',
                'Only target96..99 packet time and explicit destination address may differ; original bytes retained.',
                'No SQLserial/crash/atomicity/browser claim. Root lease/stopped gateway are attestations.'])
    bridge,stage = None,'persistent_epoch_preflight'
    def checkpoint():
        if bridge:
            report.update(cut=bridge.cut,boundary_failure=bridge.boundary_failure,attempted=bridge.attempted,
                deposit_retry=bridge.deposit_retry,selections=bridge.selections,entry_packets=bridge.entry_packets,
                observed_packets=bridge.observed_packets,detail_comparison=bridge.detail_comparison,
                f7_writes=bridge.f7_writes,f7_completed_sends=bridge.f7_sends,zone_sends=bridge.zone_sends,
                read_attempts=bridge.read_attempts,send_epochs=bridge.send_epochs)
        save_json(output/'report.json',report)
    def record(label):
        row = dict(step=label,state=deepcopy(bridge.state()),operation=bridge.storage_pet_operation_view(),
                   operations=bridge.storage_pet_operations_view())
        report['steps'].append(row)
        checkpoint()
    def frozen(): frozen_inputs(args,sources,head)
    checkpoint()
    try:
        frozen()
        report['persistent_preflight'] = persistent_epoch(139)
        bridge = Probe(output,checkpoint,protected)
        bridge.frozen_check = frozen
        require(bridge.epoch == 139 and bridge.starter_reward_epoch_high_water == 139
                and bridge._starter_reward_init_error is None,'Persistent epoch/init differs')
        stage = 'login_and_explicit_slot2'
        await bridge.login(select_character=True)
        await wait_for(bridge,lambda:bridge.character_selection is not None,args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch,selection_id=bridge.character_selection['selection_id'],**IDENTITY))
        await wait_for(bridge,lambda:complete(bridge),args.timeout)
        current = verify_assets(bridge,reference)
        report['historical_entry_comparisons'] = compare_assets(reference,current)
        reference = deepcopy(current)
        bridge.asset_reference = reference
        require(bridge.retry == 0 and bridge.epoch == 140 and len(bridge.selections) == 1
                and bridge.zone_sends == {'105':1},'Single fresh entry required')
        record('complete_entry')
        stage = 'explicit_empty_catalog'
        npc = await read_store(bridge,args.timeout)
        verify_assets(bridge,reference)
        f = verify_store(bridge,npc)
        intent = dict(epoch=bridge.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='deposit',source_slot=5,
            expected_source={k:reference['pets']['1:5'][k] for k in ('record_hex','generation','projection_revision')})
        frozen()
        stage = 'one_pet_deposit_F80701_only_cut'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        record('before_deposit')
        report['deposit_response'] = await asyncio.wait_for(bridge.api_post('/api/storage/pet',intent),5)
        checkpoint()
        await wait_for(bridge,lambda:bridge.cut is not None and complete(bridge) and bridge.epoch > intent['epoch'],args.timeout)
        stage = 'automatic_reentry_fresh08_storage2_detail'
        verify_assets(bridge,reference,deposited=True)
        verify_history(bridge)
        record('recovery68_before_catalog')
        npc = await read_store(bridge,args.timeout)
        verify_recovered(bridge,reference,npc)
        record('current_store0_old_receipt_unconfirmed')
        await asyncio.sleep(3.2)
        verify_recovered(bridge,reference,npc)
        record('late_timers_inert')
        report.update(status='passed',final_target=dict(storage=2,slot=0),final_pocket_slots=list(range(5)))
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
