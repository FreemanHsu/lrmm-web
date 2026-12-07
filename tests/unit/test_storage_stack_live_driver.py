"""Offline T499 boundary/quantity checks; synthetic fixtures never claim live results."""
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

spec=importlib.util.spec_from_file_location('t499',_paths.ROOT/'tools/check_storage_stack_live.py')
d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
import test_storage_live_driver as old
EP=old.EP


def online():
    s=old.online(); w=d.prior(); w.pop('epoch',None); s['world']=w
    s['world']['player']['entity_id']=33
    s['world'].update({k:old.online()['world'][k] for k in ('entities','map_collision','combat','pickup_pending')})
    s['storage_capabilities']=d.copy(d.CAPABILITIES)
    s['storage_session']['state']['catalog'].update(item_capacity=60,pet_capacity=60,stored_gold=4200000000)
    s['packet_counts']['zone:receive:103']=6
    s.update(storage_operation=None,storage_operations=[],storage_purchase_operation=None,storage_purchase_operations=[])
    s['latest'][0].update(generation=1,received_ms=100)
    return s


def budget():
    b=d.Budget(); b.claim(d.LOGIN); b.claim(d.SELECT); b.claim(d.OPEN,{'request_id':'open'}); return b


def intent(s,step):
    name,direction,quantity,*_=step; f=s['storage_session']; slot=2 if direction=='deposit' else 0
    rows=s['world']['inventory']['pocket'] if direction=='deposit' else f['state']['item_details']
    return dict(epoch=EP,request_id=name,session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
                direction=direction,quantity=quantity,source_slot=slot,expected_source=d.copy(rows[str(slot)]))


def transfer(s,step):
    body=intent(s,step); before=dict(public=d.public(s,EP),flow=d.copy(s['storage_session']),counts=d.copy(s['packet_counts']))
    _,direction,qty,bag,store,after_bag,after_store=step
    s['world']['inventory']['pocket']['2']=d.ordinary(2,after_bag)
    f=s['storage_session']['state']; f['item_details']={'0':d.ordinary(0,after_store)} if after_store else {}
    f['catalog']['items']={k:{x:r[x] for x in ('slot','item','count')} for k,r in f['item_details'].items()}; f['revision']+=1
    op={k:d.copy(body[k]) for k in ('epoch','request_id','session_id','generation','direction','source_slot','quantity','expected_source')}
    op.update(kind='storage_item',item=8115,status='confirmed',source_observed=True,destination_observed=True,target_slot=0 if direction=='deposit' else 2)
    s['storage_operation']=op; s['storage_operations'].append(d.copy(op))
    for k in ('zone:send:247','zone:receive:248','zone:receive:133'): s['packet_counts'][k]=s['packet_counts'].get(k,0)+1
    return body,before,op


class QuantityDriverTests(unittest.TestCase):
    def test_all_four_quantities_merge_partial_full_clear_exact_records(self):
        s=online(); npc=d.npc_target(s,True); initial=d.public(s,EP); b=budget()
        for step in d.STEPS:
            body=intent(s,step); self.assertEqual(d.request(s,d.ITEM,body,npc,step),body); b.claim(d.ITEM,body)
            body,before,op=transfer(s,step)
            self.assertEqual(d.confirmation(s,body,before,npc,step),op); b.terminal(step[0],op['status'])
        self.assertEqual(s['world']['inventory'],initial['inventory']); self.assertEqual(s['storage_session']['state']['item_details'],{})
        self.assertEqual(len(b.ids),5); self.assertEqual(b.counts[d.ITEM],4)
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,{'request_id':'fifth','direction':'deposit','quantity':2})

    def test_no_next_action_without_previous_confirmation_or_same_id_reuse(self):
        b=budget(); b.claim(d.ITEM,dict(request_id='one',direction='deposit',quantity=2))
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,dict(request_id='two',direction='deposit',quantity=3))
        b.terminal('deposit2','confirmed')
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,dict(request_id='one',direction='deposit',quantity=3))
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,dict(request_id='two',direction='withdraw',quantity=1))

    def test_unknown_stops_every_business_cleanup_once(self):
        for status in ('conflict','unconfirmed','rejected','pending',None):
            b=budget()
            with self.assertRaises(d.helper.HarnessFailure): b.terminal('deposit2',status)
            for path in (d.ITEM,d.OPEN,d.MOVE,d.CLOSE):
                with self.assertRaises(d.helper.HarnessFailure): b.claim(path,dict(request_id='retry',direction='deposit',quantity=2))
            b.claim(d.LOGOUT)
            with self.assertRaises(d.helper.HarnessFailure): b.claim(d.LOGOUT)

    def test_capability_whitelist_and_actual_near_motion(self):
        for key,value in (('stack_limits',{'8115':998}),('item_ids',[5904]),('map','111'),('open',False)):
            s=online(); s['storage_capabilities']['84'][key]=value
            with self.assertRaises(d.helper.HarnessFailure): d.npc_target(s,True)
        s=online(); s['storage_capabilities']['90']=d.copy(s['storage_capabilities']['84'])
        with self.assertRaises(d.helper.HarnessFailure): d.npc_target(s)
        s=online(); s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(d.helper.HarnessFailure): d.npc_target(s,True)

    def test_economic_route_whitelist_and_refresh_zero_post(self):
        for path in (d.storage.PURCHASE,d.storage.QUOTE,d.storage.DETAIL,'/api/fault','/api/skill/self-evasion','/api/login'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'deposit',True,{}))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.ITEM,set(),'refresh',True,{'direction':'deposit'}))
        for path in ('/api/state','/api/config','/api/events'): self.assertTrue(d.permitted('GET',d.ORIGIN+path,set(),'refresh',True))
        self.assertFalse(d.permitted('POST','http://localhost:18800'+d.ITEM,set(),'deposit',True,{'direction':'deposit'}))

    def test_exact_request_rejects_quantity_type_fields_and_source(self):
        s=online(); n=d.npc_target(s,True); body=intent(s,d.STEPS[0])
        for k,v in (('quantity',True),('quantity',3),('source_slot',3),('revision',0),('epoch',EP+1),('stack_limit',999)):
            bad=d.copy(body); bad[k]=v
            with self.assertRaises(d.helper.HarnessFailure): d.request(s,d.ITEM,bad,n,d.STEPS[0])
        bad=d.copy(body); bad['expected_source']['duration']=1
        with self.assertRaises(d.helper.HarnessFailure): d.request(s,d.ITEM,bad,n,d.STEPS[0])

    def test_all_non_target_assets_remain_exact(self):
        mutations=[lambda s:s['world']['inventory']['pocket']['0'].update(duration=10799),
                   lambda s:s['world']['inventory']['pocket']['3'].update(count=2),
                   lambda s:s['world']['pets']['1:0'].update(generation=9),
                   lambda s:s['world']['pets']['1:0']['origin'].update(raw_hash='x'),
                   lambda s:s['world']['player'].update(gold=8999),
                   lambda s:s['world'].update(quests={'1':{}}),
                   lambda s:s['storage_session']['state']['catalog'].update(stored_gold=1)]
        for mutate in mutations:
            s=online(); n=d.npc_target(s,True); body,before,_=transfer(s,d.STEPS[0]); mutate(s)
            with self.assertRaises((d.helper.HarnessFailure,ValueError)): d.confirmation(s,body,before,n,d.STEPS[0])

    def test_slot_and_count_mismatch_does_not_accept_equal_total(self):
        for mutation in ('bag_slot','store_slot','count','attributes'):
            s=online(); n=d.npc_target(s,True); body,before,_=transfer(s,d.STEPS[0])
            if mutation=='bag_slot':
                row=s['world']['inventory']['pocket'].pop('2'); row['slot']=12; s['world']['inventory']['pocket']['12']=row
            elif mutation=='store_slot':
                f=s['storage_session']['state']; row=f['item_details'].pop('0'); row['slot']=1; f['item_details']['1']=row
            elif mutation=='count': s['world']['inventory']['pocket']['2']['count']=9
            else: s['world']['inventory']['pocket']['2']['option']=1
            with self.assertRaises(d.helper.HarnessFailure): d.confirmation(s,body,before,n,d.STEPS[0])

    def test_dual_domain_and_current_receipt_and_packet_evidence(self):
        for mutation in ('source','destination','prior','f7','85','f8','id','target'):
            s=online(); n=d.npc_target(s,True); body,before,_=transfer(s,d.STEPS[0]); op=s['storage_operation']
            if mutation in ('source','destination'): op[mutation+'_observed']=False
            elif mutation=='prior': op['prior_session']=True
            elif mutation=='id': op['request_id']='old'
            elif mutation=='target': op['target_slot']=1
            else: s['packet_counts']['zone:'+('send:247' if mutation=='f7' else 'receive:133' if mutation=='85' else 'receive:248')]=2 if mutation=='f7' else 0
            with self.assertRaises(d.helper.HarnessFailure): d.confirmation(s,body,before,n,d.STEPS[0])

    def test_stable_mp_movement_only_and_historical_reference(self):
        s=online(); a=d.public(s,EP); b=d.copy(a); b['player']['cell']=[80,90]; b['player']['stats'][11]=2
        d.stable(a,b); d.stable(d.prior(),a,historical=True)
        for change in ('hp','budget','duration'):
            c=d.copy(b)
            if change=='duration': c['inventory']['pocket']['0']['duration']-=1
            else: c['player'][change]+=1
            with self.assertRaises(d.helper.HarnessFailure): d.stable(a,c)

    def test_current75_generation_and_received_timestamp_required(self):
        s=online(); old=d.copy(s['latest'][0]); actor=dict(slot=0,generation=1,target=[81,91]); counts=d.copy(s['packet_counts'])
        s['latest'][0].update(target=actor['target'],received_ms=101); s['packet_counts']['zone:receive:117']=1
        self.assertTrue(d.movement_confirmed(s,actor,old,counts))
        for field,value in (('received_ms',100),('generation',2),('position_valid',False)):
            bad=d.copy(s); bad['latest'][0][field]=value; self.assertFalse(d.movement_confirmed(bad,actor,old,counts))
        self.assertIn('x===p.x&&y===p.y',d.APPROACH)

    def test_fresh_output_and_source_freeze(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve(); (root/'var').mkdir(); (root/'var/t499-used').mkdir(); (root/'var/t499-link').symlink_to(root/'var/t499-used')
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t499-new'),root/'var/t499-new')
                for path in ('var/t499-used','var/t499-link','var/wrong','var/../t499-out'):
                    with self.assertRaises(d.helper.HarnessFailure): d.fresh_output(path)
        with patch.object(d,'hashes',return_value={'a':'one'}),patch.object(d.selection,'commit',return_value='head'):
            d.unchanged({'a':'one'},'head')
            with self.assertRaises(d.helper.HarnessFailure): d.unchanged({'a':'two'},'head')
            with self.assertRaises(d.helper.HarnessFailure): d.unchanged({'a':'one'},'other')

    def test_offline_entry_points_and_full_dependency_hashes(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('offline only')):
            h=d.hashes(); self.assertTrue(set(d.OWN)|set(d.PINNED)<=h.keys())
            for path in ('tools/check_storage_live.py','tools/check_storage_reentry.py','gateway/storage_transfer.py','gateway/storage_item_session.py','gateway/standalone.py','web/storage-ui.js','web/live-connection.js'):
                self.assertIn(path,h)
            for args in ([],['--execute','--execute'],['--print-source-digest','--execute']):
                with self.assertRaises(d.helper.HarnessFailure): d.main(args)
            with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(d.main(['--print-source-digest']),0)

    def test_fresh_offline_and_online_owner_stay_strict(self):
        r=object.__new__(d.Run); r.args=types.SimpleNamespace(expected_offline_epoch=121,fresh_start=True)
        s=dict(mode='standalone',phase='offline',epoch=121,retry=0,connected=False,ready=False,world=None,character_selection=None,pending=None,
               transport=dict(zone_connections=0,last_close=None))
        r.preflight(s); s['retry']=1
        with self.assertRaises(d.helper.HarnessFailure): r.preflight(s)
        bad=online(); bad['retry']=1
        with self.assertRaises(d.helper.HarnessFailure): d.public(bad,EP)

    def test_cancel_gate_blocks_send_and_poison_is_permanent(self):
        s=online(); r=object.__new__(d.Run); r.stage='deposit'; r.owned=True; r.epoch=EP; r.actor=33; r.npc=d.npc_target(s,True)
        r.static=set(); r.source={}; r.head='test'; r.checkpoint=None; r.active=None; r.step=d.STEPS[0]; r.budget=budget()
        r.report=dict(errors=[],requests=[],intents={},preimages={}); r.save=lambda:None; r.state=lambda:s; r.bounded=lambda:None
        q=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+d.ITEM,post_data_json=intent(s,d.STEPS[0])),sent=0,blocked=0)
        q.continue_=lambda:setattr(q,'sent',q.sent+1); q.abort=lambda:setattr(q,'blocked',q.blocked+1)
        with patch.object(d,'unchanged'): r.guard(q)
        self.assertEqual(q.sent,0); self.assertTrue(r.budget.poisoned)
        r.report['invalid_cancel_zero_post']=True
        with patch.object(d,'unchanged'): r.guard(q)
        self.assertEqual(q.sent,0); self.assertEqual(q.blocked,2)

    def test_final_report_requires_four_actions_move_reload_and_normal_end(self):
        s=online(); original=d.copy(s['storage_session']); receipts={}
        for step in d.STEPS: _,_,receipts[step[0]]=transfer(s,step)
        paths=[d.LOGIN,d.SELECT,d.MOVE,d.OPEN]+[d.ITEM]*4+[d.CLOSE,d.LOGOUT]
        r=dict(ended_offline=True,errors=[],source_hashes_stable=True,assets_stable=True,invalid_cancel_zero_post=True,
            refresh_zero_post=True,refresh_same_connection=True,normal_ui_matches=True,persistence_verified=False,movement=[{}],
            requests=[dict(method='POST',path=p) for p in paths]+[dict(method='GET',path=p,stage='refresh') for p in ('/api/config','/api/state','/api/events')],
            post_counts={d.LOGIN:1,d.SELECT:1,d.MOVE:1,d.OPEN:1,d.ITEM:4,d.CLOSE:1,'close':1},
            final_packet_counts={'zone:send:247':5},receipts=receipts,warehouse_before=original,warehouse_after=s['storage_session'],
            assets={p:'digest' for p in d.STATIC},responses=[dict(path='/api/events',status=200,stage='refresh')])
        d.validate_report(r)
        for field,value in (('ended_offline',False),('movement',[]),('refresh_same_connection',False),('receipts',{})):
            bad=d.copy(r); bad[field]=value
            with self.assertRaises(d.helper.HarnessFailure): d.validate_report(bad)

    def test_unknown_execute_normal_cleanup_once_no_fallback_business(self):
        r=object.__new__(d.Run); r.budget=budget(); r.stage='deposit'; r.owned=True; r.epoch=EP
        r.page=r.browser=r.playwright=None; r.opener=None; r.source={}; r.head='test'
        r.report=dict(status='running',errors=[],closes=[],assets={},ended_offline=False); r.save=lambda:None; r.post_record=lambda *a:None; r.state=lambda:online()
        r.normal=lambda:r.budget.terminal('deposit2','unconfirmed')
        def close(*args):
            self.assertTrue(r.budget.poisoned); r.budget.claim(d.LOGOUT)
            return dict(epoch=EP,complete=True,roles=['login','manager','zone'])
        with patch.object(d.entry,'cleanup_owned',side_effect=close) as cleanup,patch.object(d,'unchanged'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(r.execute(),1)
        self.assertEqual(cleanup.call_count,1); self.assertTrue(r.report['ended_offline']); self.assertFalse(r.owned)


if __name__=='__main__': unittest.main()
