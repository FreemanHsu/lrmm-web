"""T514 synthetic offline risk checks; no browser/live economic acceptance claim."""
import _paths
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import tempfile
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t514',_paths.ROOT/'tools/check_storage_gold_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
import test_storage_live_driver as old
from storage import storage_gold_request, storage_event
EP=old.EP


def online():
    s=old.online();w=d.prior();w.pop('epoch',None);s['world']=w
    s['world']['player']['entity_id']=33
    s['world'].update({k:old.online()['world'][k] for k in ('entities','map_collision','combat','pickup_pending')})
    s['storage_capabilities']=d.copy(d.CAPABILITIES)
    s['storage_session']['state']['catalog']=d.catalog(4200000000)
    s['packet_counts']['zone:receive:103']=6
    s.update(storage_operation=None,storage_operations=[],storage_purchase_operation=None,storage_purchase_operations=[],storage_gold_operation=None,storage_gold_operations=[])
    s['latest'][0].update(cell=[75,91],target=[75,91],generation=1,received_ms=100)
    return s


def budget():
    b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT);b.claim(d.OPEN,{'request_id':'open'});return b


def intent(s,step):
    name,direction,amount,p,stored,*_=step;f=s['storage_session']
    return dict(epoch=EP,request_id=name,session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
        direction=direction,amount=amount,expected_gold=p,expected_stored_gold=stored)


def transfer(s,step):
    body=intent(s,step);before=dict(public=d.public(s,EP),flow=d.copy(s['storage_session']),counts=d.copy(s['packet_counts']))
    _,direction,amount,p,stored,after_p,after_s,status,raw=step;success=status=='confirmed'
    s['world']['player']['gold']=after_p;s['storage_session']['state']['catalog']['stored_gold']=after_s
    s['storage_session']['state']['revision']+=int(success)
    op={k:d.copy(body[k]) for k in ('epoch','request_id','session_id','generation','revision','direction','amount')}
    op.update(kind='storage_gold',npc_key=s['storage_session']['npc_key'],npc_resource=84,gold_before=p,stored_gold_before=stored,
        expected_gold_after=after_p if success else None,expected_stored_gold_after=after_s if success else None,
        status=status,raw_result=raw,transfer_possible=success,gold_observed=success,stored_gold_observed=success)
    s['storage_gold_operation']=op;s['storage_gold_operations'].append(d.copy(op))
    for k in ('zone:send:247','zone:receive:248'):s['packet_counts'][k]=s['packet_counts'].get(k,0)+1
    if success:s['packet_counts']['zone:receive:190']=s['packet_counts'].get('zone:receive:190',0)+1
    return body,before,op


class GoldDriverTests(unittest.TestCase):
    def test_four_fixed_intents_two_original_refusals_then_dual_balance_roundtrip(self):
        s=online();n=d.npc_target(s,True);initial=d.public(s,EP);b=budget()
        for step in d.STEPS:
            body=intent(s,step);self.assertEqual(d.request(s,d.GOLD,body,n,step),body);b.claim(d.GOLD,body)
            body,before,op=transfer(s,step);self.assertEqual(d.confirmation(s,body,before,n,step),op);b.terminal(step[0],op)
        d.stable(initial,d.public(s,EP));self.assertEqual(s['storage_session']['state']['catalog'],d.catalog(4200000000))
        self.assertEqual(len(b.ids),5);self.assertEqual(b.counts[d.GOLD],4)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.GOLD,dict(request_id='fifth',direction='deposit',amount=1))
        b.claim(d.CLOSE);b.claim(d.LOGOUT)

    def test_no_next_intent_before_verified_terminal_no_retry_or_reused_id(self):
        b=budget();b.claim(d.GOLD,dict(request_id='one',direction='deposit',amount=1))
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.GOLD,dict(request_id='two',direction='withdraw',amount=4200000000))
        b.terminal(d.STEPS[0][0],dict(status='rejected',raw_result=3))
        for body in (dict(request_id='one',direction='withdraw',amount=4200000000),dict(request_id='two',direction='withdraw',amount=100)):
            with self.assertRaises(d.helper.HarnessFailure):b.claim(d.GOLD,body)

    def test_unknown_or_wrong_refusal_poison_all_business_cleanup_only(self):
        for op in (dict(status=x,raw_result=3) for x in ('pending','confirmed','unconfirmed','conflict',None)):
            b=budget();b.claim(d.GOLD,dict(request_id='one',direction='deposit',amount=1))
            with self.assertRaises(d.helper.HarnessFailure):b.terminal(d.STEPS[0][0],op)
            for path in (d.GOLD,d.OPEN,d.CLOSE):
                with self.assertRaises(d.helper.HarnessFailure):b.claim(path,dict(request_id='retry',direction='deposit',amount=1))
            b.claim(d.LOGOUT)
            with self.assertRaises(d.helper.HarnessFailure):b.claim(d.LOGOUT)
        for raw in (2,4,9,None):
            b=budget();b.claim(d.GOLD,dict(request_id='one',direction='deposit',amount=1))
            with self.assertRaises(d.helper.HarnessFailure):b.terminal(d.STEPS[0][0],dict(status='rejected',raw_result=raw))

    def test_body_exact_types_amount_fields_and_before_balances(self):
        s=online();n=d.npc_target(s,True);body=intent(s,d.STEPS[0])
        for field,value in (('amount',True),('amount',1.0),('amount','1'),('amount',0),('amount',4200000001),('amount',-1),
                            ('amount',1.5),('epoch',EP+1),('revision',0),('expected_gold',8999),('expected_stored_gold',0),('extra',1)):
            bad=d.copy(body);bad[field]=value
            with self.assertRaises(d.helper.HarnessFailure):d.request(s,d.GOLD,bad,n,d.STEPS[0])

    def test_npc_current_gold_capabilities_and_no_movement_permitted(self):
        for key,value in (('gold',False),('max_gold',4294967295),('stack_limits',{'8115':998}),('map','111')):
            s=online();s['storage_capabilities']['84'][key]=value
            with self.assertRaises(d.helper.HarnessFailure):d.npc_target(s,True)
        s=online();s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(d.helper.HarnessFailure):d.npc_target(s,True)
        for path in (d.stack.MOVE,d.storage.ITEM,d.storage.DETAIL,d.storage.QUOTE,d.storage.PURCHASE,'/api/fault','/api/skills/learn'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'deposit',True,{}))
        for path in ('/api/state','/api/events','/api/config'):self.assertTrue(d.permitted('GET',d.ORIGIN+path,set(),'refresh',True))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.GOLD,set(),'refresh',True,dict(direction='deposit')))
        self.assertFalse(d.permitted('POST','http://localhost:18800'+d.GOLD,set(),'deposit',True,dict(direction='deposit')))

    def test_receipt_single_domain_old_identity_false_confirm_and_counter_evidence_rejected(self):
        for step in (d.STEPS[0],d.STEPS[2]):
            for field,value in (('gold_observed',not(step[7]=='confirmed')),('stored_gold_observed',not(step[7]=='confirmed')),
                ('amount',True),('amount',1.0),('request_id','old'),('epoch',EP-1),('session_id','old'),('generation',2),('revision',0),('npc_resource',89),
                ('npc_key','5:1'),('amount',2),('prior_session',True),('expected_gold_after',1),('raw_result',9),('status','unconfirmed')):
                s=online();n=d.npc_target(s,True);body,before,op=transfer(s,step);op[field]=value
                with self.assertRaises(d.helper.HarnessFailure):d.confirmation(s,body,before,n,step)
            for key,delta in (('zone:send:247',-1),('zone:send:247',1),('zone:receive:248',-1),('zone:receive:248',1),('zone:receive:190',1)):
                s=online();n=d.npc_target(s,True);body,before,_=transfer(s,step);s['packet_counts'][key]=s['packet_counts'].get(key,0)+delta
                with self.assertRaises(d.helper.HarnessFailure):d.confirmation(s,body,before,n,step)
        s=online();n=d.npc_target(s,True);body,before,op=transfer(s,d.STEPS[2]);s['storage_gold_operations']=[]
        with self.assertRaises(d.helper.HarnessFailure):d.confirmation(s,body,before,n,d.STEPS[2])

    def test_full_public_non_gold_records_and_warehouse_frozen(self):
        mutations=[lambda s:s['world']['inventory']['pocket']['0'].update(duration=10799),
            lambda s:s['world']['inventory']['pocket']['2'].update(count=9),lambda s:s['world']['pets']['1:0'].update(generation=9),
            lambda s:s['world']['pets']['1:0']['origin'].update(raw_hash='changed'),lambda s:s['world']['player'].update(gold=9001),
            lambda s:s['world']['player'].update(cell=[76,91]),lambda s:s['storage_session']['state']['catalog'].update(stored_gold=4200000000),
            lambda s:s['storage_session']['state']['catalog'].update(item_capacity=50),lambda s:s['storage_session']['state'].update(revision=4)]
        for mutate in mutations:
            s=online();n=d.npc_target(s,True);body,before,_=transfer(s,d.STEPS[2]);mutate(s)
            with self.assertRaises((d.helper.HarnessFailure,ValueError)):d.confirmation(s,body,before,n,d.STEPS[2])

    def test_pinned_latest_actual_offline_and_assets_not_old_t499(self):
        p=d.prior();self.assertEqual(p['player']['cell'],[75,91]);self.assertEqual(p['inventory']['pocket']['2']['count'],10)
        r=json.loads((d.ROOT/d.PRIOR).read_text());self.assertEqual(r['terminal_state']['retry'],1)
        self.assertEqual(r['terminal_state']['epoch'],129);self.assertEqual(r['terminal_state']['transport']['last_close']['epoch'],128)
        a=d.public(online(),EP);d.stable(p,a,historical=True);b=d.copy(a);b['player']['stats'][11]=2;d.stable(a,b)
        b['player']['cell']=[76,91]
        with self.assertRaises(d.helper.HarnessFailure):d.stable(a,b)

    def test_inspection_stops_unknown_and_preserves_already_accepted_receipts(self):
        s=online();body,before,op=transfer(s,d.STEPS[0]);run=d.Run.__new__(d.Run)
        run.epoch=EP;run.budget=budget();run.budget.claim(d.GOLD,body);run.actor=None;run.checkpoint=before['public']
        run.active=d.STEPS[0][0];run.step=d.STEPS[0];run.report=dict(intents={run.active:body},receipts={})
        run.save=lambda:None
        d.Run.inspect(run,s)
        for status in ('unconfirmed','conflict','confirmed'):
            bad=d.copy(s);bad['storage_gold_operation']['status']=status
            with self.assertRaises(d.helper.HarnessFailure):d.Run.inspect(run,bad)
        run.report['receipts'][run.active]=d.copy(op);run.active=None
        bad=d.copy(s);bad['storage_gold_operations'][0]['status']='confirmed'
        with self.assertRaises(d.helper.HarnessFailure):d.Run.inspect(run,bad)

    def test_actual_zone_send_budget_no_extra_f7_or_any_move(self):
        s=online();b=budget();s['packet_counts']['zone:send:247']=1;d.audit(s,b,True)
        for key in ('zone:send:114','zone:send:248','zone:send:195'):
            bad=d.copy(s);bad['packet_counts'][key]=1
            with self.assertRaises(d.helper.HarnessFailure):d.audit(bad,b)
        s['packet_counts']['zone:send:247']=2
        with self.assertRaises(d.helper.HarnessFailure):d.audit(s,b)

    def test_exact_codec_byte_boundaries_offline_only(self):
        self.assertEqual(storage_gold_request(15,1,1).hex(),'f70f0a0101000000')
        self.assertEqual(storage_gold_request(15,2,4200000000).hex(),'f70f0a0200ea56fa')
        good=bytes.fromhex('f80b0100ea56fa');self.assertEqual(storage_event(good)['stored_gold'],4200000000)
        for bad in (good[:-1],good+b'\0',bytes.fromhex('f80b0200ea56fa'),b'\xf8\x05',b'\xf8\x05\x03\x00'):
            with self.assertRaises(ValueError):storage_event(bad)
        for value in (True,1.0,'1',0,-1,4200000001):
            with self.assertRaises(ValueError):storage_gold_request(15,1,value)

    def test_offline_modes_fail_before_any_network_and_freeze_sources(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('offline only')):
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(d.main(['--print-source-digest']),0)
            with self.assertRaises(d.helper.HarnessFailure):d.main([])
            with self.assertRaises(d.helper.HarnessFailure):d.main(['--execute'])
            with self.assertRaises(d.helper.HarnessFailure):d.main(['--print-source-digest','--execute'])
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0)
        hashes=d.hashes();self.assertTrue(set(d.OWN)|set(d.PINNED)<=hashes.keys())
        self.assertIn('tools/check_storage_stack_live.py',hashes)
        with patch.object(d,'hashes',return_value={'a':'1'}),patch.object(d.selection,'commit',return_value='head'):
            d.unchanged({'a':'1'},'head')
            with self.assertRaises(d.helper.HarnessFailure):d.unchanged({'a':'2'},'head')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve();(root/'var').mkdir();(root/'var/t514-old').mkdir()
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t514-new'),root/'var/t514-new')
                for name in ('var/t514-old','var/t499-new','t514-out'):
                    with self.assertRaises(d.helper.HarnessFailure):d.fresh_output(name)


if __name__=='__main__':unittest.main()
