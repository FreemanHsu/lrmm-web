"""T527 offline driver boundaries. Synthetic transitions are not live acceptance."""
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
    body=intent(s,direction);before=dict(public=d.public(s,EP),flow=d.copy(s['storage_session']),counts=d.copy(s['packet_counts']))
    raw=body['expected_source']['record_hex'];deposit=direction=='deposit'
    if deposit:s['world']['pets'].pop('1:5');wire=['f8070100'+raw,'9105']
    else:
        row=d.copy(d.prior()['pets']['1:5']);row.update(generation=7);s['world']['pets']['1:5']=row
        wire=['670105'+raw[4:],'f8070000']
    f=s['storage_session']['state'];f.update(complete=False,revision=f['revision']+1,pet_details={},invalid_reason='pet_update' if deposit else 'pet_remove')
    op={k:d.copy(body[k]) for k in ('epoch','request_id','session_id','generation','revision','direction','source_slot')}
    op.update(kind='storage_pet',npc_key=s['storage_session']['npc_key'],npc_resource=84,target_slot=0 if deposit else 5,
        expected_source_record_hex=raw,status='confirmed',raw_result=None,source_observed=True,destination_observed=True,reason=None)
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


class PetDriverTests(unittest.TestCase):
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
        for rid in ('legacy-id',str(uuid.uuid1())):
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

    def test_raw92_to99_changes_wrong_address_order_missing_and_extra_all_stop(self):
        s=online();body,before,op,wire=transfer(s)
        for offset in range(92,100):
            bad=d.copy(wire);raw=bytearray.fromhex(bad[0]['data']);raw[4+offset]^=1;bad[0]['data']=raw.hex()
            with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(bad,body,before)
        for bad in (wire[:1],wire[1:],list(reversed(wire)),wire+wire, [dict(wire[0],data='f8070100'+'0200'+body['expected_source']['record_hex'][4:]),wire[1]]):
            with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(bad,body,before)
        refresh_detail(s);body,before,op,wire=transfer(s,'withdraw');d.wire_confirmation(wire,body,before)
        bad=d.copy(wire);bad[0]['data']='67'+body['expected_source']['record_hex']
        with self.assertRaises(d.helper.HarnessFailure):d.wire_confirmation(bad,body,before)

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
        self.assertEqual(p['player']['gold'],9100);self.assertEqual(json.loads((d.ROOT/d.PRIOR).read_text())['terminal_state']['epoch'],134)
        run=d.Run.__new__(d.Run);run.args=types.SimpleNamespace(expected_offline_epoch=134,fresh_start=True);run.report={};run.save=lambda:None
        fresh=dict(mode='standalone',phase='offline',epoch=134,retry=0,connected=False,ready=False,world=None,character_selection=None,pending=None,transport=dict(zone_connections=0,last_close=None))
        run.preflight(fresh)
        for key,value in (('retry',1),('epoch',129),('epoch',131)):
            bad=d.copy(fresh);bad[key]=value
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
            root=Path(tmp).resolve();(root/'var').mkdir();(root/'var/t527-old').mkdir();(root/'var/t527-link').symlink_to(root/'var/t527-old')
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t527-new'),root/'var/t527-new')
                for name in ('var/t527-old','var/t527-link','var/t514-new','t527-out','var/../t527-out'):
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
