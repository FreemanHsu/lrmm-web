"""T539 root-only store0 -> first empty pocket5 destination-only recovery.
Production applies67 before owned-zone cut blocks buffered F80700 dispatch.
Offline preflight; one new intent, one reentry, no compensation/SQL/browser.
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
spec = importlib.util.spec_from_file_location('t539_prior',ROOT/'tests/browser/test_storage_pet_deposit_recovery.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
base, storage, pet = prior.base, prior.storage, prior.pet
require, sha, read_json, save_json = prior.require, prior.sha, prior.read_json, prior.save_json
source_digest, commit = prior.source_digest, prior.commit
persistent_epoch, cleanup_owned = prior.persistent_epoch, prior.cleanup_owned
IDENTITY, BoundaryError = prior.IDENTITY, prior.BoundaryError
complete, wait_for = prior.complete, prior.wait_for
from storage_pet import decode_storage_pet, matches_summary
from storage_pet_session import _owner_assets

OWN = ('tests/browser/test_storage_pet_withdraw_recovery.py',
       'tests/unit/test_storage_pet_withdraw_recovery_driver.py',
       'scripts/check_storage_pet_withdraw_recovery.sh','docs/tasks/T539-storage-pet-withdraw-recovery.md')
REPORT = 'docs/evidence/t535-pet-deposit-recovery-01/report.json'
PROOF = 'docs/evidence/t535-root-verification.json'
OFFLINE = 'docs/evidence/t535-offline-final-state.json'
OFFLINE_SHA = 'f57f3421b9fd4a9e59e7c844eb0c13bc500c1017e5b97726bc251dc777634231'
PINS = dict(prior.PINS, **{REPORT:'21d0199830dda0184a4fa75ca51107055efa2bf20b8505a2b546a88c44cc54a9',
    PROOF:'631305d772c874519f0a38c51eae4f5b79dc77cfedf8274483fbf5c4cd4c98c2',OFFLINE:OFFLINE_SHA})
OLD_IDS = prior.OLD_IDS | {'229c2845-c4ff-4129-833d-1eda82d91a66'}
CATALOG = pet.catalog()


def hashes():
    pending,seen,paths = [prior],set(),set()
    while pending:
        module = pending.pop()
        if id(module) in seen: continue
        seen.add(id(module)); name = getattr(module,'__file__',None)
        if not name or not Path(name).resolve().is_relative_to(ROOT): continue
        paths.add(Path(name).resolve())
        pending.extend(v for v in vars(module).values() if isinstance(v,ModuleType))
    paths = {p for p in paths if p.suffix == '.py' and 'tests/unit' not in str(p)}
    paths |= set((ROOT/'gateway').glob('*.py')) | {ROOT/n for n in (*OWN,*PINS)}
    result = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    require(all(result[n] == digest for n,digest in PINS.items()),'Pinned historical evidence changed')
    return result


def verify_offline(state,epoch,close_epoch):
    require(type(epoch) is int and epoch == 142 and type(close_epoch) is int and close_epoch == 141,
            'Only archived offline142/close141 required')
    require(type(state) is dict and {'metrics','packet_counts','storage_pet_operation','storage_pet_operations',
            'starter_reward','characters','transport'} <= state.keys()
            and state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('epoch') == epoch and state.get('connected') is False and state.get('ready') is False
            and state.get('world',object()) is None and type(state.get('retry')) is int and state['retry'] == 1
            and state['transport'].get('zone_connections') == 0
            and state['transport'].get('last_close') == dict(epoch=close_epoch,complete=True,roles=['login','manager','zone']),
            'Pinned complete offline state differs')


def baseline():
    require(all(sha(ROOT/n) == digest for n,digest in PINS.items()),'Pinned historical evidence changed')
    historical,protected = prior.baseline()
    r,v = read_json(ROOT/REPORT),read_json(ROOT/PROOF)
    require(r['tool'] == 'T535' and r['status'] == 'passed' and r['actual_game_server'] is True
            and r['synthetic_events'] is False and r['ended_offline'] is True and r['normal_close_verified'] is True
            and r['source_hashes_stable'] is True and r['final_budget_verified'] is True
            and r['commit_start'] == r['commit_end'] == v['source_commit'] == '5dbab574181f07916b2d84d46945868c1c54f69d'
            and v['status'] == 'verified_single_pet_deposit_recovery'
            and v['files_sha256']['report.json'] == PINS[REPORT]
            and r['intent']['request_id'] == '229c2845-c4ff-4129-833d-1eda82d91a66','Verified T535 recovery required')
    verify_offline(read_json(ROOT/OFFLINE),142,141)
    states = [row['state'] for row in r['steps'] if row['step'] == 'before_normal_close']
    require(len(states) == 1 and states[0]['epoch'] == 141,'Latest complete preimage required')
    state = states[0]; reference = {k:deepcopy(state['world'][k]) for k in storage.base.FIELDS}
    prior.compare_assets(historical,reference,deposited=True)
    f = state['storage_session']; target = deepcopy(f['state']['pet_details']['0']); pet.target(target,2,0)
    require(set(reference['pets']) == {'1:'+str(i) for i in range(5)} and r['protected_full_rows'] == protected
            and f['state']['catalog'] == pet.catalog(f['state']['catalog']['pets'])
            and set(f['state']['catalog']['pets']) == {'0'} and matches_summary(target,f['state']['catalog']['pets']['0']),
            'Five pocket pets and real stored target required')
    require(state['storage_pet_operation'] == dict(r['cut']['operation'],status='unconfirmed',reason='incomplete_evidence',prior_session=True),
            'Historical T535 receipt must stay unconfirmed')
    return reference,protected,target


def compare_assets(reference,value,*,withdrawn=False,source=None):
    require(type(withdrawn) is bool,'Explicit asset stage required'); current = deepcopy(value); comparison = None
    if withdrawn:
        require(source is not None and set(current['pets']) == {'1:'+str(i) for i in range(6)},'Six actual pocket pets required')
        target = current['pets'].pop('1:5'); pet.target(target,1,5)
        comparison = pet.record_comparison(source['record_hex'],target['record_hex'],destination=(1,5))
        owner_before = read_json(ROOT/REPORT)['cut']['source_public']['pets']['1:5']
        pet.pet_continuity(owner_before,target)  # Complete evidenced owner business projection.
    pet.stable(reference,current,historical=True)
    for key,row in reference['pets'].items():
        require(all(current['pets'][key][field] == row[field] for field in ('record_hex','raw_hash')),'Non-target pet full raw changed')
    return comparison


def verify_assets(bridge,reference,*,withdrawn=False):
    require(complete(bridge) and bridge._selected_character == IDENTITY
            and all(bridge.client.character.get(k) == v for k,v in dict(**IDENTITY,type=0).items()),'Complete selected slot2 required')
    value = {k:deepcopy(bridge.world[k]) for k in storage.base.FIELDS}; p = value['player']
    storage.base.stats(p); storage.reward._inventory(value['inventory']); storage.reward._pets(value['pets']); storage.reward._quests(value['quests'])
    require(p['name'] == IDENTITY['name'] and p['type'] == 0 and p['level'] == 6 and p['free_points'] == 24
            and value['map'] == '057' and p['cell'] == [75,91] and p['gold'] == 9100 and p['effects'] == []
            and p['stats'][10] == 22 and 0 <= p['stats'][11] <= p['stats'][13]
            and storage.reward.walk.healthy(dict(player=p)) and not bridge.world.get('pickup_pending')
            and bridge.world['combat']['target'] is None and not value['inventory']['equipment']
            and len(value['inventory']['pocket']) == 12 and bridge.pending is None,'Healthy fixed assets required')
    source = bridge.intent['expected_source'] if withdrawn else bridge.target_reference
    comparison = compare_assets(reference,value,withdrawn=withdrawn,source=source)
    if withdrawn: bridge.recovered_comparison = comparison
    rows = [r for r in bridge.entry_packets if r['epoch'] == bridge.epoch]
    require([r['opcode'] for r in rows] == [0x66,*([0x67]*(6 if withdrawn else 5)),0x68],
            'Fresh66/full entry67/68 required; operation67 is not entry snapshot')
    if bridge.epoch in bridge.asset_snapshots:
        require(bridge.asset_snapshots[bridge.epoch] == value,'Same-entry full raw assets changed')
    else: bridge.asset_snapshots[bridge.epoch] = deepcopy(value)
    return value


def verify_store(bridge,npc,*,withdrawn=False,detail=False):
    f = pet.endpoints(bridge.state(),npc,stored=not withdrawn,detail=detail)
    if not withdrawn:
        summary = f['state']['catalog']['pets']['0']; source = bridge.target_reference
        require(all(summary[k] == source['record91' if k == 'raw52' else k]
                    for k in ('resource','name_hex','level','sex','variant','raw52')),'Stored summary/source differs')
        if detail:
            row = f['state']['pet_details']['0']; require(matches_summary(row,summary),'Detail/summary differs')
            bridge.detail_comparison = pet.record_comparison(source['record_hex'],row['record_hex'],destination=(2,0))
            packets = [p for p in bridge.observed_packets if p['epoch'] == bridge.epoch and p.get('body_hex','').startswith('f8070800')]
            require(len(packets) == 1 and packets[0]['body_hex'] == 'f8070800'+row['record_hex'],'Unique fresh actual storage2 detail required')
    return f


class Probe(prior.Probe):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.f7_writes = dict(open=0,withdraw=0,pet_detail=0); self.f7_sends = dict(self.f7_writes)
        self.request_ids = set(OLD_IDS); self.target_reference = self.withdraw_retry = None
        self.operation_packets = []; self.initial_entry_complete = set(); self.recovered_comparison = None

    def install_send_guard(self,client):
        original = client.send_guarded
        async def guarded(payload,guard):
            def checked():
                if not guard(): return False
                if payload == b'\x69':
                    require(self.zone_sends.get('105',0) < 2,'Only two entry69 sends allowed'); return True
                require(self.client is client and payload[0] == 0xf7,'Forbidden guarded Zone action')
                key = ('open' if len(payload) == 3 and payload[2] == 8 else
                       'withdraw' if len(payload) == 5 and payload[2:] == b'\x06\x02\x00' else
                       'pet_detail' if len(payload) == 5 and payload[2:] == b'\x06\x03\x00' else None)
                require(key is not None and payload[1] == int(self.storage_npc_key[2:]),'Forbidden F7 action/NPC')
                require(self.f7_writes[key] < dict(open=2,withdraw=1,pet_detail=1)[key],'Lifetime F7 budget exhausted')
                if key == 'withdraw':
                    require(self.armed and self.attempted,'Only armed store0 withdrawal allowed'); verify_assets(self,self.asset_reference)
                if key == 'pet_detail':
                    require(self.cut is None and not self.attempted and self.read_attempts['open'] == 1,'Detail only before withdrawal')
                self.f7_writes[key] += 1; self.trace_queue.append((key,self.epoch)); return True
            return await original(payload,checked)
        client.send_guarded = guarded

    def trace(self,direction,role,opcode,size):
        if direction == 'send' and role == 'zone' and opcode == 0xf7:
            require(bool(self.trace_queue),'Unclassified actual F7 send')
            key,epoch = self.trace_queue.pop(0); self.f7_sends[key] += 1
            if key == 'withdraw': self.send_epochs.append(epoch)
        base.Probe.trace(self,direction,role,opcode,size)

    async def storage_action(self,path,obj):
        if hasattr(self,'frozen_check'): self.frozen_check()
        self.checkpoint(); action = path.removeprefix('/api/storage/')
        require(action in self.read_attempts and not self.boundary_failure,'Only bounded open/pet_detail reads allowed')
        rid = obj.get('request_id'); require(type(rid) is str and str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'Fresh read UUID required')
        count = self.read_attempts[action]; require(count < (2 if action == 'open' else 1),'Read attempt budget exhausted')
        if action == 'open':
            require((count == 0 and not self.attempted) or (count == 1 and self.cut is not None
                    and self.epoch == self.cut['epoch']+1),'No repeat read after unknown result')
        else:
            require(self.cut is None and not self.attempted and self.read_attempts['open'] == 1
                    and obj.get('slot') == 0,'Only initial store0 detail allowed')
        self.request_ids.add(rid); self.read_attempts[action] += 1
        return await base.StandaloneBridge.storage_action(self,path,obj)

    def arm(self,intent):
        verify_assets(self,self.asset_reference)
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None,'Single lifetime intent consumed')
        row = self.storage_state.pet_details['0']; pet.target(row,2,0)
        verify_store(self,pet.npc_target(self.state(),near=True),detail=True)
        require(intent == dict(epoch=self.epoch,request_id=intent.get('request_id'),session_id=self.storage_session_id,
                generation=self.storage_generation,revision=self.storage_state.revision,direction='withdraw',source_slot=0,
                expected_source={k:row[k] for k in ('record_hex','raw_hash')}),'Exact current store0 source required')
        rid = intent['request_id']; require(str(uuid.UUID(rid)) == rid and rid not in self.request_ids,'New economic UUID required')
        require(self._selected_character == IDENTITY and self._storage_character() == (2,IDENTITY['name'],0),'Dedicated identity required')
        require(self.read_attempts == dict(open=1,pet_detail=1) and self.storage_pet_operation_view() is None
                and self.storage_pet_operations_view() == [],'Fresh reads and no inherited current receipt required')
        self.arm_context = self._storage_context; require(self._storage_current(self.arm_context),'Current storage context required')
        self.request_ids.add(rid); self.intent,self.armed = deepcopy(intent),True; self.withdraw_retry = self.retry
        self.before_state = deepcopy(self.storage_state.public())
        self.source_public = {k:deepcopy(self.world[k]) for k in storage.base.FIELDS}

    async def transfer_storage_pet(self,obj):
        require(self.armed and not self.attempted and obj == self.intent,'Only one armed withdraw invocation allowed')
        self.attempted = True
        if hasattr(self,'frozen_check'): self.frozen_check()
        return await base.StandaloneBridge.transfer_storage_pet(self,obj)

    async def on_packet(self,body,received):
        operation = self.storage_pet_pending; watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and operation is not None and self._storage_current(self.arm_context)
            and operation['context'] is self.arm_context and self._storage_character() == operation['character']
            and operation['barrier'] is not None and operation['receipt']['result']['status'] == 'pending'
            and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible: self.fail_boundary('Pending withdraw identity/context lost',operation)
        before = self.skill_rx_seq
        try: await base.StandaloneBridge.on_packet(self,body,received)
        except (ValueError,IndexError):
            if watching: self.fail_boundary('Invalid packet before boundary',operation)
            raise
        phase = 'operation' if watching else ('post_entry' if self.epoch in self.initial_entry_complete else 'entry')
        packet = dict(opcode=body[0],epoch=self.epoch,entry_generation=self.entry_generation,phase=phase,
                      receive_sequence=self.skill_rx_seq,received_ms=received,size=len(body))
        # Never retain authentication or unknown raw messages. The bounded
        # economic/entry evidence is sufficient for root's wire review.
        if body[0] in (0x66,0x67,0x68,0xf8,0x91): packet['body_hex'] = body.hex()
        self.observed_packets.append(packet)
        if body[0] in (0x66,0x67,0x68) and phase == 'entry':
            self.entry_packets.append(packet)
            if body[0] == 0x68: self.initial_entry_complete.add(self.epoch)
        if watching: self.operation_packets.append(packet)
        if not eligible: return
        receipt = deepcopy(operation['receipt']['result'])
        if (self.storage_pet_pending is not operation or not self._storage_current(self.arm_context)
                or self._storage_character() != operation['character'] or receipt['status'] != 'pending' or receipt['source_observed']):
            self.fail_boundary('Withdraw ended or F80700 arrived before destination-only boundary',operation)
        if not receipt['destination_observed']:
            try: verify_assets(self,self.asset_reference)
            except (AssertionError,ValueError,KeyError,TypeError): self.fail_boundary('Assets changed before destination',operation)
            return
        raw = receipt['destination_record_hex']; current = {k:deepcopy(self.world[k]) for k in storage.base.FIELDS}
        without_target = deepcopy(current); target = without_target['pets'].pop('1:5',None)
        owner = _owner_assets(self._pet_storage_owner())
        if not (len(body) == 121 and body[:3] == b'\x67\x01\x05' and body[1:].hex() == raw
                and target is not None and target['record_hex'] == raw and receipt['target_slot'] == 5 and receipt['source_slot'] == 0
                and self.f7_writes['withdraw'] == self.f7_sends['withdraw'] == 1
                and self.skill_rx_seq == before+1 == operation['last_rx'] > operation['barrier']
                and self._pet_storage_assets() == operation['assets'] and owner == operation['owner']
                and self.storage_state.public() == self.before_state and without_target == self.source_public):
            self.fail_boundary('No exact production-applied67-only result',operation)
        try:
            comparison = compare_assets(self.source_public,current,withdrawn=True,source=self.intent['expected_source'])
        except (AssertionError,ValueError,KeyError,TypeError):
            self.fail_boundary('Target full record/business mismatch after production67',operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch,entry_generation=self.entry_generation,operation=receipt,
            body_hex=body.hex(),received_ms=received,receive_sequence=self.skill_rx_seq,receive_sequence_before=before,
            write_barrier=operation['barrier'],state=deepcopy(self.state()),storage=self.storage_session_view(),public=current,
            source_public=deepcopy(self.source_public),source_intent=deepcopy(self.intent),source_storage_state=deepcopy(self.before_state),
            owner=deepcopy(owner),record_comparison=comparison,f7_writes=deepcopy(self.f7_writes),f7_sends=deepcopy(self.f7_sends),
            boundary='post_production_apply_before_next_buffered_frame')
        try:
            if self.output: save_json(self.output/'cut.json',self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False; self.boundary_failure = dict(reason='Cut checkpoint failed',epoch=self.epoch); raise
        finally: self.abort_owned()
        raise ConnectionResetError('Controlled cut after67 before F80700')


async def read_store(bridge,timeout):
    epoch,generation = bridge.epoch,bridge.entry_generation
    await wait_for(bridge,lambda:any(e.get('kind') == 5 and e.get('resource') == 84
                   for e in bridge.world.get('entities',{}).values()),timeout)
    require(bridge.epoch == epoch and bridge.entry_generation == generation,'Entry changed awaiting NPC84')
    npc = pet.npc_target(bridge.state(),near=True)
    async def read(action,obj):
        await asyncio.wait_for(bridge.api_post('/api/storage/'+action,obj),5)
        def finished():
            require(bridge.epoch == epoch and bridge.entry_generation == generation and not bridge.storage_uncertain,'Read identity lost; no retry')
            receipt = bridge.storage_requests.get(obj['request_id'],{}).get('result',{})
            require(receipt.get('status') in ('pending','received'),'Read rejected/unknown; no retry')
            return receipt.get('status') == 'received'
        await wait_for(bridge,finished,timeout)
    await read('open',dict(epoch=epoch,request_id=str(uuid.uuid4()),npc_key=npc['key'],expected_resource=84))
    f = verify_store(bridge,npc,withdrawn=bridge.cut is not None)
    if bridge.cut is None:
        await read('pet_detail',dict(epoch=epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],slot=0,expected=deepcopy(f['state']['catalog']['pets']['0'])))
        verify_store(bridge,npc,detail=True)
    else: verify_history(bridge)
    return npc


verify_history = prior.verify_history


def verify_final_budget(bridge):
    expected = dict(open=2,withdraw=1,pet_detail=1)
    require(bridge.attempted and bridge.cut is not None and bridge.f7_writes == bridge.f7_sends == expected
            and bridge.read_attempts == dict(open=2,pet_detail=1) and not bridge.trace_queue
            and bridge.send_epochs == [bridge.cut['epoch']] and bridge.zone_sends == {'105':2,'247':4},'Exact F7/69 budget required')


def verify_recovered(bridge,reference,npc):
    old = bridge.cut['epoch']
    require(bridge.epoch == old+1 and bridge.retry == bridge.withdraw_retry+1
            and bridge.entry_generation > bridge.cut['entry_generation']
            and bridge.last_connection_close == dict(epoch=old,complete=True,roles=['login','manager','zone'])
            and len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,'Exactly one automatic complete reentry required')
    verify_assets(bridge,reference,withdrawn=True)
    require(pet.npc_target(bridge.state(),near=True) == npc,'Current NPC changed')
    verify_store(bridge,npc,withdrawn=True); verify_history(bridge); verify_final_budget(bridge)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest','exclusive-root-lease','allow-one-real-withdraw','gateway-stopped','preflight-only'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','offline-state-sha256'): p.add_argument('--'+name)
    for name in ('offline-state','output'): p.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch','stopped-gateway-pid'): p.add_argument('--'+name,type=int)
    p.add_argument('--timeout',type=int,default=45); return p


def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_withdraw and args.gateway_stopped
            and type(args.stopped_gateway_pid) is int and args.stopped_gateway_pid == 99080,
            'Explicit root lease, one-withdraw opt-in and stopped gateway99080 required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,'Pinned source digest/commit differs')
    for name,digest in sources.items():
        raw = subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == digest,'Committed source bytes differ')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state,'Bounded timeout/output/offline state required')
    require(sha(args.offline_state) == args.offline_state_sha256 == OFFLINE_SHA,'Pinned latest offline state SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    reference,protected,target = baseline(); path = ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused'); output = path.resolve()
    require(output.parent == ROOT/'var' and output.name.startswith('t539-') and not output.exists(),'Fresh var/t539-* required')
    return reference,protected,target,output


def frozen_inputs(args,sources,head):
    require(hashes() == sources and commit() == head and sha(args.offline_state) == args.offline_state_sha256,'Frozen inputs changed')


async def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv); flags = [v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags) == len(set(flags)),'Duplicate option refused'); args = parser().parse_args(argv); sources,head = hashes(),commit()
    if args.print_source_digest:
        require(argv == ['--print-source-digest'],'Digest cannot execute')
        print(base.json.dumps(dict(source_digest=source_digest(sources),commit=head))); return
    reference,protected,target,output = preflight(args,sources,head)
    if args.preflight_only: return
    output.mkdir(parents=True,exist_ok=False)
    report = dict(tool='T539',status='running',started_utc=datetime.now(timezone.utc).isoformat(),
        actual_game_server=True,synthetic_events=False,real_browser=False,persistence_sql_verified=False,
        ended_offline=False,normal_close_verified=False,source_sha256_start=sources,source_digest=args.source_digest,
        commit_start=head,prior_evidence_sha256=PINS,offline_state_sha256=args.offline_state_sha256,
        offline_input_origin='archived_t535_offline_final_state_not_current_HTTP',expected_offline_epoch=142,expected_close_epoch=141,
        exclusive_root_lease_attested=True,gateway_stopped_attested=True,stopped_gateway_pid=99080,
        protected_full_rows=protected,historical_stored_target=target,steps=[],root_action_required=True,prior_request_ids=sorted(OLD_IDS),
        limits=['Root executes only after T538 post-deposit SQL acceptance; no future SQL evidence pinned.',
            'One new store0 withdrawal to first empty pocket5; no compensation or other action.',
            'Cut after production67 before next buffered F80700 dispatch, not before network bytes arrive.',
            'Fresh66/six67/68 and explicit empty08 never backfill old ACK. No UI/SQL/crash atomicity claim.'])
    bridge,stage = None,'persistent_epoch_preflight'
    def checkpoint():
        if bridge:
            report.update(cut=bridge.cut,boundary_failure=bridge.boundary_failure,attempted=bridge.attempted,
                withdraw_retry=bridge.withdraw_retry,selections=bridge.selections,entry_packets=bridge.entry_packets,
                observed_packets=bridge.observed_packets,operation_packets=bridge.operation_packets,detail_comparison=bridge.detail_comparison,
                f7_writes=bridge.f7_writes,f7_completed_sends=bridge.f7_sends,zone_sends=bridge.zone_sends,
                read_attempts=bridge.read_attempts,send_epochs=bridge.send_epochs,recovered_comparison=bridge.recovered_comparison)
        save_json(output/'report.json',report)
    def record(label):
        report['steps'].append(dict(step=label,state=deepcopy(bridge.state()),operation=bridge.storage_pet_operation_view(),
                                   operations=bridge.storage_pet_operations_view())); checkpoint()
    def frozen(): frozen_inputs(args,sources,head)
    checkpoint()
    try:
        frozen(); report['persistent_preflight'] = persistent_epoch(142)
        bridge = Probe(output,checkpoint,protected); bridge.frozen_check = frozen; bridge.target_reference = deepcopy(target)
        require(bridge.epoch == 142 and bridge.starter_reward_epoch_high_water == 142
                and bridge._starter_reward_init_error is None,'Persistent epoch/init differs')
        stage = 'login_and_explicit_slot2'
        await bridge.login(select_character=True); await wait_for(bridge,lambda:bridge.character_selection is not None,args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch,selection_id=bridge.character_selection['selection_id'],**IDENTITY))
        await wait_for(bridge,lambda:complete(bridge),args.timeout)
        current = verify_assets(bridge,reference); compare_assets(reference,current); reference = deepcopy(current); bridge.asset_reference = reference
        require(bridge.retry == 0 and bridge.epoch == 143 and len(bridge.selections) == 1
                and bridge.zone_sends == {'105':1},'Single fresh entry143/retry0 required'); record('complete_entry_five_pets')
        stage = 'explicit_catalog_and_unique_current_store0_detail'
        npc = await read_store(bridge,args.timeout); verify_assets(bridge,reference); f = verify_store(bridge,npc,detail=True)
        row = f['state']['pet_details']['0']
        intent = dict(epoch=bridge.epoch,request_id=str(uuid.uuid4()),session_id=f['session_id'],generation=f['generation'],
            revision=f['state']['revision'],direction='withdraw',source_slot=0,expected_source={k:row[k] for k in ('record_hex','raw_hash')})
        frozen(); stage = 'one_withdraw_67_only_cut'; bridge.arm(intent); report['intent'] = deepcopy(intent); record('before_withdraw')
        report['withdraw_response'] = await asyncio.wait_for(bridge.api_post('/api/storage/pet',intent),5); checkpoint()
        await wait_for(bridge,lambda:bridge.cut is not None and complete(bridge) and bridge.epoch > intent['epoch'],args.timeout)
        stage = 'automatic_reentry_six_pets_fresh_empty08'
        verify_assets(bridge,reference,withdrawn=True); verify_history(bridge); record('recovery68_before_catalog')
        npc = await read_store(bridge,args.timeout); verify_recovered(bridge,reference,npc); record('pocket5_old_receipt_unconfirmed')
        await asyncio.sleep(3.2); verify_recovered(bridge,reference,npc); record('late_timers_inert')
        report.update(status='passed',final_target=dict(storage=1,slot=5),final_pocket_slots=list(range(6)))
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__); raise
    finally:
        if bridge:
            await cleanup_owned(bridge,report,record); report['terminal_state'] = deepcopy(bridge.state())
            try:
                verify_final_budget(bridge)
                require(bridge.epoch == 145 and bridge.retry == 1 and bridge.last_connection_close ==
                        dict(epoch=144,complete=True,roles=['login','manager','zone']),'Final offline145/close144/retry1 required')
                report['final_budget_verified'] = True
            except BaseException as error: report.update(status='failed',final_budget_verified=False,final_budget_error_type=type(error).__name__)
        try:
            frozen(); report.update(source_hashes_stable=True,source_sha256_end=hashes(),commit_end=commit())
        except BaseException as error: report.update(status='failed',source_hashes_stable=False,source_check_error_type=type(error).__name__)
        if not report['ended_offline']: report['status'] = 'failed'
        report['root_action_required'] = report['status'] != 'passed'; report['finished_utc'] = datetime.now(timezone.utc).isoformat(); checkpoint()
    require(report['status'] == 'passed','Recovery/final cleanup failed')


if __name__ == '__main__':
    try:
        with contextlib.redirect_stderr(io.StringIO()): asyncio.run(main())
    except (Exception,KeyboardInterrupt): sys.exit(1)
