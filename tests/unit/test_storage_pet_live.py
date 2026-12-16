"""T531 offline driver boundaries. Synthetic transitions are not live acceptance."""
import _paths
import contextlib
import io
import json
from pathlib import Path
import socket
import tempfile
import types
import unittest
from unittest.mock import patch
import uuid
import check_storage_pet_live as d
import test_storage_live_driver as old
from storage_pet import decode_storage_pet
EP=old.EP


def uid():return str(uuid.uuid4())


def online():
    s=old.online();w=d.prior();w.pop('epoch',None);s['world']=w
    s['world']['player']['entity_id']=33
    s['world'].update({k:old.online()['world'][k] for k in ('entities','map_collision','combat','pickup_pending')})
    s['storage_capabilities']=d.copy(d.CAPABILITIES);s['storage_session']['state'].update(catalog=d.catalog(),pet_details={})
    s['packet_counts']['zone:receive:103']=6
    s.update({k:[] if k.endswith('operations') else None for k in d.RECEIPT_KEYS})
    s['latest'][0].update(cell=[75,91],target=[75,91],generation=1,received_ms=100)
    return s


def budget():
    b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT);b.claim(d.OPEN,dict(request_id=uid()));return b


def intent(s,direction='deposit'):
    f=s['storage_session'];deposit=direction=='deposit'
    row=s['world']['pets']['1:5'] if deposit else f['state']['pet_details']['0']
    keys=('record_hex','generation','projection_revision') if deposit else ('record_hex','raw_hash')
    return dict(epoch=EP,request_id=uid(),session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
        direction=direction,source_slot=5 if deposit else 0,expected_source={k:row[k] for k in keys})


def transfer(s,direction='deposit'):
    body=intent(s,direction);before=dict(public=d.public(s,EP),flow=d.copy(s['storage_session']),counts=d.copy(s['packet_counts']),target_reference=d.copy(d.prior()['pets']['1:5']))
    raw=body['expected_source']['record_hex'];deposit=direction=='deposit'
    if deposit:s['world']['pets'].pop('1:5');wire=['f8070100'+raw,'9105']
    else:
        row=d.copy(d.prior()['pets']['1:5']);row.update(generation=7);s['world']['pets']['1:5']=row
        wire=['670105'+raw[4:],'f8070000']
    f=s['storage_session']['state'];f.update(complete=False,revision=f['revision']+1,pet_details={},invalid_reason='pet_update' if deposit else 'pet_remove')
    op={k:d.copy(body[k]) for k in ('epoch','request_id','session_id','generation','revision','direction','source_slot')}
    op.update(kind='storage_pet',npc_key=s['storage_session']['npc_key'],npc_resource=84,target_slot=0 if deposit else 5,
        expected_source_record_hex=raw,destination_record_hex=raw if deposit else '0105'+raw[4:],status='confirmed',raw_result=None,source_observed=True,destination_observed=True,reason=None)
    s['storage_pet_operation']=op;s['storage_pet_operations'].append(d.copy(op))
    for key in ('zone:send:247','zone:receive:248','zone:receive:145' if deposit else 'zone:receive:103'):
        s['packet_counts'][key]=s['packet_counts'].get(key,0)+1
    return body,before,op,[dict(epoch=EP,received_ms=1+i,data=b) for i,b in enumerate(wire)]


def refresh_detail(s):
    row=decode_storage_pet('0200'+d.prior()['pets']['1:5']['record_hex'][4:])
    summary={k:row[k] for k in ('slot','resource','name','name_hex','level','sex','variant')}
    summary.update(raw52=row['record91'],raw53=7,raw54=123)
    f=s['storage_session'];f['generation']+=1;f['session_id']=uid()
    f['state'].update(generation=f['generation'],revision=2,complete=True,invalid_reason=None,catalog=d.catalog({'0':summary}),pet_details={'0':row})


def set_raw(row,raw):
    row['record_hex']=raw;row['raw_hash']=d.hashlib.sha256(bytes.fromhex(raw)).hexdigest()
    if 'origin' in row:row['origin'].update(record_hex=raw,raw_hash=row['raw_hash'])


class PetDriverTests(unittest.TestCase):
    def test_town_capabilities_are_versioned_but_target_stays_057(self):
        s=online();original=d.npc_target(s, True)
        s['storage_capabilities']=d.copy(d.FRONTIER_CAPABILITIES)
        self.assertEqual(d.npc_target(s, True), original)
        for change in (lambda caps:caps.pop('88'),
                       lambda caps:caps['86'].update(map='057'),
                       lambda caps:caps['88']['pet_ids'].append(29),
                       lambda caps:caps.update({'87':caps['84']})):
            s['storage_capabilities']=d.copy(d.FRONTIER_CAPABILITIES)
            change(s['storage_capabilities'])
            with self.assertRaises(d.helper.HarnessFailure):d.npc_target(s, True)

    def test_8h_owl_capability_must_be_uniform_and_exact(self):
        from standalone import StandaloneBridge
        s=online()
        original=d.npc_target(s, True)
        b=object.__new__(StandaloneBridge)
        s['storage_capabilities']=b.storage_capabilities_view()
        self.assertEqual(d.npc_target(s, True),original)
        for resource in (197,208,278,327,341):
            self.assertEqual(b._storage_pet_policy(resource),dict(duration_type=0,duration=0,restrict_type=2))
        for value in (True,197.0,'197',488,489,196):
            self.assertIsNone(b._storage_pet_policy(value))
        for bad in ([],[197.0,208,278,327,341],[208,278,327,341],[197,208,278,327,341,488]):
            s['storage_capabilities']['84']['pet_ids']=bad
            with self.assertRaises(d.helper.HarnessFailure):d.npc_target(s,True)

    def test_phase8_requires_all_four_keepers_and_exact_item_policy(self):
        s=online();original=d.npc_target(s,True)
        current={k:dict(v,item_ids=[5904,5917,8115]) for k,v in d.FRONTIER_CAPABILITIES.items()}
        s['storage_capabilities']=d.copy(current)
        self.assertEqual(d.npc_target(s,True),original)
        self.assertEqual(s['storage_capabilities'],current)
        for change in (lambda c:c['86'].update(item_ids=[5904,8115]),
                       lambda c:c['84']['item_ids'].append(357),
                       lambda c:c['89'].update(item_ids=[5904,8115,5917]),
                       lambda c:c['88'].update(item_ids=[5904,5917.0,8115]),
                       lambda c:c['84']['stack_limits'].update({'5917':999}),
                       lambda c:c['86']['pet_ids'].append(29),
                       lambda c:c['89'].update(max_gold=4294967295),
                       lambda c:c['88'].update(map='057'),
                       lambda c:c.pop('86')):
            s['storage_capabilities']=d.copy(current)
            change(s['storage_capabilities'])
            with self.assertRaises(d.helper.HarnessFailure):d.npc_target(s,True)
        s['storage_capabilities']=d.copy(current)
        s['latest'][0]['position_valid']=False
        with self.assertRaises(d.helper.HarnessFailure):d.npc_target(s,True)

    def test_bounded_full_roundtrip_exact_raw_and_all_asset_protection(self):
        s=online();n=d.npc_target(s,True);initial=d.public(s,EP);b=budget()
        for direction in ('deposit','withdraw'):
            body=intent(s,direction);self.assertEqual(d.request(s,d.PET,body,n),body)
            b.claim(d.PET,body);body,before,op,wire=transfer(s,direction)
            self.assertEqual(d.confirmation(s,body,before,n,wire),op);b.terminal(direction,op)
            b.claim(d.OPEN,dict(request_id=uid()))
            if direction=='deposit':refresh_detail(s);b.claim(d.DETAIL,dict(request_id=uid(),slot=0))
        d.stable(initial,d.public(s,EP),pet=True)
        self.assertEqual(initial['pets']['1:5']['record_hex'],s['world']['pets']['1:5']['record_hex'])
        b.claim(d.CLOSE);b.claim(d.LOGOUT)
        self.assertEqual(b.counts,{d.LOGIN:1,d.SELECT:1,d.OPEN:3,d.PET:2,d.DETAIL:1,d.CLOSE:1,'close':1})
        self.assertEqual(len(b.ids),6)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.LOGOUT)

    def test_unknown_rejection_missing_domain_stops_all_but_owned_cleanup(self):
        for status in ('pending','unconfirmed','conflict','rejected',None):
            b=budget();b.claim(d.PET,dict(request_id=uid(),direction='deposit',source_slot=5))
            with self.assertRaises(d.helper.HarnessFailure):b.terminal('deposit',dict(status=status,source_observed=True,destination_observed=True))
            for path in (d.OPEN,d.PET,d.DETAIL,d.CLOSE):
                with self.assertRaises(d.helper.HarnessFailure):b.claim(path,dict(request_id=uid()))
            b.claim(d.LOGOUT)
        for field in ('source_observed','destination_observed'):
            b=budget();b.claim(d.PET,dict(request_id=uid(),direction='deposit',source_slot=5))
            op=dict(status='confirmed',source_observed=True,destination_observed=True);op[field]=False
            with self.assertRaises(d.helper.HarnessFailure):b.terminal('deposit',op)

    def test_no_second_intent_without_new_directory_and_detail_no_reused_uuid(self):
        b=budget();rid=uid();b.claim(d.PET,dict(request_id=rid,direction='deposit',source_slot=5))
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.OPEN,dict(request_id=uid()))
        b.terminal('deposit',dict(status='confirmed',source_observed=True,destination_observed=True))
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.PET,dict(request_id=uid(),direction='withdraw',source_slot=0))
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.OPEN,dict(request_id=rid))
        b.claim(d.OPEN,dict(request_id=uid()))
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.PET,dict(request_id=uid(),direction='withdraw',source_slot=0))
        for rid in ('legacy-id',str(uuid.uuid1()),*d.USED_IDS):
            with self.assertRaises((d.helper.HarnessFailure,ValueError)):b.claim(d.DETAIL,dict(request_id=rid,slot=0))

    def test_exact_body_nonquantity_current_preimage_and_detail_summary(self):
        s=online();n=d.npc_target(s,True);body=intent(s)
        for field,value in (('quantity',1),('amount',1),('target_slot',0),('serial',1),('source_slot',True),('source_slot',0),('epoch',EP-1),('revision',0),('extra',1)):
            bad=d.copy(body);bad[field]=value
            with self.assertRaises(d.helper.HarnessFailure):d.request(s,d.PET,bad,n)
        for field,value in (('generation',0),('projection_revision',1),('record_hex','00'*120)):
            bad=d.copy(body);bad['expected_source'][field]=value
            with self.assertRaises(d.helper.HarnessFailure):d.request(s,d.PET,bad,n)
        transfer(s);refresh_detail(s);f=s['storage_session'];f['state']['pet_details']={}
        detail=dict(epoch=EP,request_id=uid(),session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],slot=0,expected=d.copy(f['state']['catalog']['pets']['0']))
        self.assertEqual(d.request(s,d.DETAIL,detail,n),detail)
        detail['expected']['raw53']=0
        with self.assertRaises(d.helper.HarnessFailure):d.request(s,d.DETAIL,detail,n)

    def test_only_raw96_to99_may_change_wrong_address_order_missing_extra_stop(self):
        s=online();body,before,op,wire=transfer(s)
        for offset in range(120):
            bad=d.copy(wire);raw=bytearray.fromhex(bad[0]['data']);raw[4+offset]^=1;bad[0]['data']=raw.hex()
            if 96<=offset<100:
                proof=d.wire_confirmation(bad,body,before)
                self.assertEqual(proof['packets'],bad);self.assertEqual(proof['comparison']['differing_offsets'],[offset])
            else:
                with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(bad,body,before)
        for bad in (wire[:1],wire[1:],list(reversed(wire)),wire+wire, [dict(wire[0],data='f8070100'+'0200'+body['expected_source']['record_hex'][4:]),wire[1]]):
            with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(bad,body,before)
        refresh_detail(s);body,before,op,wire=transfer(s,'withdraw');d.wire_confirmation(wire,body,before)
        bad=d.copy(wire);bad[0]['data']='67'+body['expected_source']['record_hex']
        with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(bad,body,before)

    def test_withdraw_all_bytes_boundary_and_actual_packet_receipt_owner_exact(self):
        for offset in range(120):
            s=online();n=d.npc_target(s,True);transfer(s);refresh_detail(s)
            body,before,op,wire=transfer(s,'withdraw')
            raw=bytearray.fromhex(wire[0]['data'][2:]);raw[offset]^=1;actual=raw.hex()
            wire[0]['data']='67'+actual
            if 96<=offset<100:
                row=s['world']['pets']['1:5'];set_raw(row,actual)
                op['destination_record_hex']=actual;s['storage_pet_operations'][-1]=d.copy(op)
                self.assertEqual(d.confirmation(s,body,before,n,wire),op)
                self.assertEqual(d.pet_continuity(before['target_reference'],row)['packet_time_offsets'],[offset])
                # No old/raw-normalized receipt or owner may replace the actual new packet.
                op['destination_record_hex']=body['expected_source']['record_hex']
                with self.assertRaises(d.helper.HarnessFailure):d.confirmation(s,body,before,n,wire)
            else:
                with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(wire,body,before)

    def test_source_and_cache_stay_exact_even_when_only_packet_time_changes(self):
        s=online();n=d.npc_target(s,True)
        for direction in ('deposit','withdraw'):
            body=intent(s,direction);bad=d.copy(body)
            raw=bytearray.fromhex(body['expected_source']['record_hex']);raw[96]^=1
            bad['expected_source']['record_hex']=raw.hex()
            with self.assertRaises(d.helper.HarnessFailure):d.request(s,d.PET,bad,n)
            if direction=='deposit':transfer(s);refresh_detail(s)
        body=intent(s,'withdraw');bad=d.copy(body);bad['expected_source']['raw_hash']='0'*64
        with self.assertRaises(d.helper.HarnessFailure):d.request(s,d.PET,bad,n)

    def test_target_business_fields_never_discarded_with_changed_raw_version(self):
        initial=d.prior()['pets']['1:5'];changed=d.copy(initial)
        raw=bytearray.fromhex(initial['record_hex']);raw[96:100]=bytes.fromhex('28374655');set_raw(changed,raw.hex())
        changed['generation']+=1;changed['projection_revision']+=1
        result=d.pet_continuity(initial,changed)
        self.assertEqual(result['differing_offsets'],[96,97,98,99]);self.assertFalse(result['full120_equal'])
        for field in initial.keys()-{'generation','projection_revision','provenance','origin','record_hex','raw_hash'}:
            bad=d.copy(changed);bad[field]=None
            with self.assertRaises((d.helper.HarnessFailure,TypeError)):d.pet_continuity(initial,bad)
        for field in ('raw_hash','origin'):
            bad=d.copy(changed);bad[field]=initial[field]
            with self.assertRaises(d.helper.HarnessFailure):d.pet_continuity(initial,bad)
        for value in ('00'*120,initial['record_hex'].upper(),None,bytes.fromhex(initial['record_hex'])):
            with self.assertRaises(d.helper.HarnessFailure):d.record_comparison(initial['record_hex'],value,destination=(1,5))
        with self.assertRaises(d.helper.HarnessFailure):d.record_comparison(initial['record_hex'],initial['record_hex'],destination=(True,5))

    def test_historical_four_bytes_allowed_but_live_non_target_and_business_are_exact(self):
        initial=d.prior();changed=d.copy(initial)
        for row in changed['pets'].values():
            raw=bytearray.fromhex(row['record_hex']);raw[96]^=40;set_raw(row,raw.hex());row['generation']+=10
        proofs=d.stable(initial,changed,historical=True)
        self.assertEqual(set(proofs),set(initial['pets']))
        with self.assertRaises(d.helper.HarnessFailure):d.stable(initial,changed,pet=True)
        for offset in (2,91,92,93,94,95,100,119):
            bad=d.copy(changed);row=bad['pets']['1:0'];raw=bytearray.fromhex(row['record_hex']);raw[offset]^=1;set_raw(row,raw.hex())
            with self.assertRaises(d.helper.HarnessFailure):d.stable(initial,bad,historical=True)
        bad=d.copy(changed);bad['pets']['1:0']['stats'][0]+=1
        with self.assertRaises(d.helper.HarnessFailure):d.stable(initial,bad,historical=True)

    def test_pinned_actual_failure_is_never_upgraded_by_destination_only_replay(self):
        failed=json.loads((d.ROOT/d.FAILED).read_text());body=failed['intents']['withdraw']
        packets=[r for r in failed['public_raw_packets'] if r['data'].startswith('670105')]
        self.assertEqual(len(packets),2)
        actual=packets[-1]['data'][2:]
        proof=d.record_comparison(body['expected_source']['record_hex'],actual,destination=(1,5))
        self.assertEqual(proof['packet_time_offsets'],[96]);self.assertEqual(failed['status'],'failed')
        with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation([packets[-1]],body,{})
        recovery=json.loads((d.ROOT/d.PRIOR).read_text())
        self.assertEqual(d.prior()['pets'],recovery['before_normal_close']['world']['pets'])
        self.assertEqual(recovery['terminal_state']['transport']['last_close']['epoch'],136)

    def test_detail_comparison_keeps_address_and_every_non_time_payload_byte(self):
        original=d.prior()['pets']['1:5']['record_hex'];detail='0200'+original[4:]
        for offset in range(120):
            raw=bytearray.fromhex(detail);raw[offset]^=1
            if 96<=offset<100:
                proof=d.record_comparison(original,raw.hex(),destination=(2,0))
                self.assertEqual(proof['differing_offsets'],[0,1,offset])
            else:
                with self.assertRaises(d.helper.HarnessFailure):d.record_comparison(original,raw.hex(),destination=(2,0))

    def test_receipt_fields_counter_and_full_non_target_mutations_rejected(self):
        for field,value in (('status','unconfirmed'),('source_observed',False),('destination_observed',False),('target_slot',5),('prior_session',True),('epoch',EP-1),('raw_result',3),('revision',0)):
            s=online();n=d.npc_target(s,True);body,before,op,wire=transfer(s);op[field]=value
            with self.assertRaises((d.helper.HarnessFailure,ValueError)):d.confirmation(s,body,before,n,wire)
        mutations=[lambda s:s['world']['pets']['1:0'].update(generation=9),lambda s:s['world']['pets']['1:0']['origin'].update(raw_hash='changed'),
            lambda s:s['world']['inventory']['pocket']['2'].update(count=9),lambda s:s['world']['player'].update(gold=9000),
            lambda s:s['world']['player'].update(cell=[76,91]),lambda s:s['world']['skills'][0].update(level=2),
            lambda s:s['storage_session']['state']['catalog'].update(stored_gold=4200000000),lambda s:s['packet_counts'].update({'zone:receive:248':2})]
        for mutate in mutations:
            s=online();n=d.npc_target(s,True);body,before,op,wire=transfer(s);mutate(s)
            with self.assertRaises((d.helper.HarnessFailure,ValueError)):d.confirmation(s,body,before,n,wire)

    def test_latest_game_reference_separate_fresh_process_and_historical_raw_not_ignored(self):
        p=d.prior();s=online();d.stable(p,d.public(s,EP),historical=True)
        self.assertEqual(p['player']['gold'],9100);self.assertEqual(json.loads((d.ROOT/d.PRIOR).read_text())['terminal_state']['epoch'],137)
        run=d.Run.__new__(d.Run);run.args=types.SimpleNamespace(expected_offline_epoch=137,fresh_start=True);run.report={};run.save=lambda:None
        fresh=dict(mode='standalone',phase='offline',epoch=137,retry=0,connected=False,ready=False,world=None,character_selection=None,pending=None,transport=dict(zone_connections=0,last_close=None))
        run.preflight(fresh)
        for key,value in (('retry',1),('epoch',129),('epoch',131),('epoch',134),('retry',False)):
            bad=d.copy(fresh);bad[key]=value
            with self.assertRaises(d.helper.HarnessFailure):run.preflight(bad)
        bad=d.copy(fresh);bad['transport']['last_close']=dict(epoch=136,complete=True,roles=['login','manager','zone'])
        with self.assertRaises(d.helper.HarnessFailure):run.preflight(bad)
        changed=d.copy(p);changed['pets']['1:5']['record_hex']='00'*120
        with self.assertRaises(d.helper.HarnessFailure):d.stable(p,changed,historical=True)

    def test_inspect_keeps_failure_evidence_then_rejects_unknown(self):
        s=online();body,before,op,wire=transfer(s);run=d.Run.__new__(d.Run)
        run.epoch=EP;run.actor=None;run.budget=budget();run.budget.claim(d.PET,body);run.active='deposit';run.checkpoint=before['public']
        run.report=dict(intents={'deposit':body},receipts={});run.save=lambda:None
        d.Run.inspect(run,s)
        for status in ('unconfirmed','conflict','rejected'):
            bad=d.copy(s);bad['storage_pet_operation']['status']=status
            with self.assertRaises(d.helper.HarnessFailure):run.inspect(bad)
            self.assertEqual(run.report['last_full_state'],bad)

    def test_no_network_allowlist_movement_economy_and_send_budget(self):
        for path in (d.storage.MOVE,d.gold.GOLD,d.storage.ITEM,d.storage.QUOTE,d.storage.PURCHASE,'/api/pets/revive','/api/fault'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'deposit',True,{}))
        for url in ('http://localhost:18800/api/state','https://127.0.0.1:18800/api/state',d.ORIGIN+'/api/state?x=1',d.ORIGIN+'/api/state#x'):
            self.assertFalse(d.permitted('GET',url,set(),'refresh',True))
        for p in ('/api/config','/api/state','/api/events'):self.assertTrue(d.permitted('GET',d.ORIGIN+p,set(),'refresh',True))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.PET,set(),'refresh',True,dict(direction='deposit')))
        s=online();b=budget();s['packet_counts']['zone:send:247']=1;d.audit(s,b,True)
        for key in ('zone:send:114','zone:send:195','zone:send:247'):
            bad=d.copy(s);bad['packet_counts'][key]=7
            with self.assertRaises(d.helper.HarnessFailure):d.audit(bad,b)

    def test_offline_entrypoints_sources_and_safe_paths(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('offline only')):
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(d.main(['--print-source-digest']),0)
            for args in ([],['--execute'],['--print-source-digest','--execute'],['--execute','--execute']):
                with self.assertRaises(d.helper.HarnessFailure):d.main(args)
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0)
        hashes=d.hashes();self.assertTrue(set(d.OWN)|set(d.PINNED)<=hashes.keys())
        for n in ('gateway/storage_pet.py','gateway/storage_pet_session.py','gateway/storage_state.py','web/storage-ui.js'):self.assertIn(n,hashes)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();(root/'var').mkdir();(root/'var/t531-old').mkdir();(root/'var/t531-link').symlink_to(root/'var/t531-old')
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t531-new'),root/'var/t531-new')
                for name in ('var/t527-new','var/t531-old','var/t531-link','var/t514-new','t531-out','var/../t531-out'):
                    with self.assertRaises(d.helper.HarnessFailure):d.fresh_output(name)

    def test_capture_offset_epoch_and_noauth_filter_preserve_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'capture';prefix=b'old ignored bytes\n'
            records=[dict(epoch=EP-1,received_ms=1,data='9105'),dict(epoch=EP,received_ms=2,data='6600'),dict(epoch=EP,received_ms=3,data='9105')]
            p.write_bytes(prefix+b''.join((json.dumps(r)+'\n').encode() for r in records))
            self.assertEqual(d.raw_delta(p,len(prefix),EP),[records[-1]])
            with self.assertRaises(d.helper.HarnessFailure):d.raw_delta(p,p.stat().st_size+1,EP)
            p.write_bytes(prefix+b'{')
            with self.assertRaises(d.helper.HarnessFailure):d.raw_delta(p,len(prefix),EP)
            link=p.parent/'link';link.symlink_to(p)
            with self.assertRaises(d.helper.HarnessFailure):d.raw_delta(link,0,EP)


if __name__=='__main__':unittest.main()
