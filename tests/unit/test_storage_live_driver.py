"""Offline risk checks for the T471 root driver; never a live result."""
import _paths
import base64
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

spec=importlib.util.spec_from_file_location('t471_driver',_paths.ROOT/'tools/check_storage_live.py')
d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
EP=101


def record(slot=3,item=5904):
    return dict(slot=slot,item=item,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)


def online(unowned=False):
    w=json.loads((_paths.ROOT/d.evasion.ROSTER).read_text())['after_public']; w=d.copy(w); w.pop('epoch')
    w['player'].update(entity_id=33,cell=[82,92],effects=[],gold=9000)
    w['player']['stats'][11]=2
    w.update(skills=[dict(skill=1,level=1,allocated_sp=4)],skill_points=1,combat={'target':None},pickup_pending={})
    n=dict(key='5:17',id=17,kind=5,resource=84,cell=[72,82],status=0)
    w['entities']={n['key']:n}
    w['map_collision']=dict(status='active',epoch=EP,map='057',width=256,height=256,flags_b64=base64.b64encode(bytes(65536)).decode())
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))}
    counts.update({f'manager:send:{op}':1 for op in (0,2,6)})
    c=dict(unowned=int(unowned),item_capacity=0 if unowned else 20,pet_capacity=0 if unowned else 20,items={},pets={},stored_gold=0)
    flow=dict(session_id='opened',generation=1,npc_key=n['key'],resource=84,closed=False,uncertain=False,pending=None,quote=None,
        state=dict(epoch=EP,generation=1,npc_key=n['key'],resource=84,revision=1,complete=True,catalog=c,item_details={},invalid_reason=None))
    return dict(mode='standalone',epoch=EP,retry=0,connected=True,ready=True,phase='online',map='057',world=w,
        transport={'zone_connections':1},character_selection=None,packet_counts=counts,pending=None,last_event_id=10,
        latest=[dict(slot=0,cell=[84,94],target=[82,92],position_valid=True)],storage_session=flow,
        storage_capabilities={'84':dict(open=True,map='057',item_ids=[5904])})


def budget():
    b=d.Budget(); b.claim(d.LOGIN); b.claim(d.SELECT); b.claim(d.OPEN,dict(request_id='open')); return b


def intent(s,kind='deposit',slot=3):
    f=s['storage_session']; common=dict(epoch=EP,request_id=kind,session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'])
    if kind == 'purchase': return dict(common,expected_quote=f['quote'],expected_gold=9000)
    src=s['world']['inventory']['pocket'] if kind == 'deposit' else f['state']['item_details']
    return dict(common,direction=kind,source_slot=slot,quantity=1,expected_source=d.copy(src[str(slot)]))


def before(s):
    return dict(public=d.public(s,EP),flow=d.copy(s['storage_session']))


def transfer(s,kind='deposit',source=3,target=19):
    body=intent(s,kind,source); old=before(s); counts=d.copy(s['packet_counts'])
    f=s['storage_session']; pocket=s['world']['inventory']['pocket']; store=f['state']['item_details']
    src,dest=(pocket,store) if kind == 'deposit' else (store,pocket)
    r=src.pop(str(source)); r['slot']=target; dest[str(target)]=r
    f['state']['catalog']['items']={k:{f:r[f] for f in ('slot','item','count')} for k,r in store.items()}
    f['state']['revision']+=1
    op={k:d.copy(body[k]) for k in ('epoch','request_id','session_id','generation','direction','source_slot','quantity','expected_source')}
    op.update(kind='storage_item',item=5904,status='confirmed',source_observed=True,destination_observed=True,target_slot=target)
    s['storage_operation']=op
    for k in ('zone:send:247','zone:receive:248','zone:receive:133'): s['packet_counts'][k]=s['packet_counts'].get(k,0)+1
    return body,old,counts,op


class StorageDriverTests(unittest.TestCase):
    def test_owned_roundtrip_budget_and_unique_directions(self):
        b=budget(); b.claim(d.ITEM,dict(request_id='dep',direction='deposit'))
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,dict(request_id='wd',direction='withdraw'))
        b.terminal('deposit','confirmed'); b.claim(d.ITEM,dict(request_id='wd',direction='withdraw')); b.terminal('withdraw','confirmed')
        for direction in ('deposit','withdraw'):
            with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,dict(request_id='new',direction=direction))
        b.claim(d.LOGOUT)
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.LOGOUT)

    def test_unknown_or_rejected_stops_all_business_but_closes_once(self):
        for status in ('rejected','unconfirmed','conflict','pending',None):
            b=budget()
            with self.assertRaises(d.helper.HarnessFailure): b.terminal('purchase',status)
            for path,body in ((d.OPEN,{'request_id':'retry'}),(d.PURCHASE,{'request_id':'purchase'}),(d.ITEM,{'direction':'deposit','request_id':'dep'})):
                with self.assertRaises(d.helper.HarnessFailure): b.claim(path,body)
            b.claim(d.LOGOUT); self.assertEqual(b.counts['close'],1)

    def test_bounded_movement_details_and_purchase(self):
        b=d.Budget(); b.claim(d.LOGIN); b.claim(d.SELECT)
        for _ in range(d.MAX_MOVES): b.claim(d.MOVE)
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.MOVE)
        b.claim(d.OPEN,{'request_id':'open'})
        for slot in range(d.MAX_DETAILS): b.claim(d.DETAIL,dict(slot=slot,request_id='detail'+str(slot)))
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.DETAIL,dict(slot=0,request_id='again'))
        b.claim(d.QUOTE,{'request_id':'quote'}); b.claim(d.PURCHASE,{'request_id':'purchase'})
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.PURCHASE,{'request_id':'new-purchase'})
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.ITEM,dict(direction='deposit',request_id='dep'))

    def test_request_guard_origin_stage_and_forbidden_actions(self):
        for url in ('https://127.0.0.1:18800/api/storage/item','http://localhost:18800/api/storage/item',d.ORIGIN+'/api/storage/item?x=1',d.ORIGIN+'/api/storage/item#x'):
            self.assertFalse(d.permitted('POST',url,set(),'deposit',True,{'direction':'deposit'}))
        for path in ('/api/attack','/api/skill/self-evasion','/api/fault','/api/config','/api/pickup'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'deposit',True,{}))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.ITEM,set(),'refresh',True,{'direction':'deposit'}))
        self.assertTrue(d.permitted('POST',d.ORIGIN+d.ITEM,set(),'deposit',True,{'direction':'deposit'}))
        self.assertTrue(d.permitted('GET',d.ORIGIN+'/api/state',set(),'refresh',True))

    def test_dynamic_npc_and_actual_path_proof(self):
        s=online(); self.assertEqual(d.npc_target(s,True)['id'],17)
        s['latest'][0]['cell']=[91,100]
        with self.assertRaises(d.helper.HarnessFailure): d.npc_target(s,True)
        s=online(); s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(d.helper.HarnessFailure): d.npc_target(s,True)
        self.assertIn("v.liveWorld.map!=='057'",d.PLAN); self.assertNotIn("v.liveWorld.map!=='130'",d.CLICK_PLAN)

    def test_only_source3_ordinary_one_and_no_same_id_destination(self):
        s=online(); n=d.npc_target(s,True); body=intent(s)
        self.assertEqual(d.request(s,d.ITEM,body,n),body)
        for field,value in (('source_slot',4),('quantity',2),('epoch',EP+1),('revision',0)):
            bad=d.copy(body); bad[field]=value
            with self.assertRaises(d.helper.HarnessFailure): d.request(s,d.ITEM,bad,n)
        s['storage_session']['state']['catalog']['items']['19']={k:record(19)[k] for k in ('slot','item','count')}
        with self.assertRaises(d.helper.HarnessFailure): d.request(s,d.ITEM,body,n)
        s['storage_session']['state']['item_details']['19']=record(19)
        with self.assertRaises(d.helper.HarnessFailure): d.request(s,d.ITEM,body,n)

    def test_purchase_only_unowned_exact_1000_with_full_quote(self):
        s=online(True); s['storage_session']['quote']=dict(current_state=0,price=1000,request_id='quote')
        n=d.npc_target(s,True); body=intent(s,'purchase'); d.request(s,d.PURCHASE,body,n)
        for mutate in ('owned','price','stage','balance'):
            bad=d.copy(s)
            if mutate == 'owned': bad['storage_session']['state']['catalog']['unowned']=0
            elif mutate == 'balance': bad['world']['player']['gold']=8000
            else: bad['storage_session']['quote']['price' if mutate == 'price' else 'current_state']=20000 if mutate == 'price' else 1
            with self.assertRaises(d.helper.HarnessFailure): d.request(bad,d.PURCHASE,intent(bad,'purchase'),n)

    def test_confirmation_accepts_real_new_slots_and_checks_all_assets(self):
        s=online(); n=d.npc_target(s,True)
        body,old,counts,op=transfer(s,target=19)
        self.assertEqual(d.confirmation(s,body,old,counts,n),op)
        wd=intent(s,'withdraw',19); d.request(s,d.ITEM,wd,n,19)
        with self.assertRaises(d.helper.HarnessFailure): d.request(s,d.ITEM,wd,n,0)
        body,old,counts,op=transfer(s,'withdraw',19,35)
        self.assertEqual(d.confirmation(s,body,old,counts,n)['target_slot'],35)
        s['world']['inventory']['pocket']['1']['count']-=1
        with self.assertRaises(d.helper.HarnessFailure): d.confirmation(s,body,old,counts,n)

    def test_missing_second_domain_prior_session_and_extra_f7_fail(self):
        for mutate in ('partial','prior','extra','gold','warehouse'):
            s=online(); n=d.npc_target(s,True); body,old,counts,_=transfer(s)
            if mutate == 'partial': s['storage_operation']['destination_observed']=False
            elif mutate == 'prior': s['storage_operation']['prior_session']=True
            elif mutate == 'extra': s['packet_counts']['zone:send:247']+=1
            elif mutate == 'gold': s['world']['player']['gold']-=1
            else: s['storage_session']['state']['catalog']['stored_gold']=1
            with self.assertRaises(d.helper.HarnessFailure): d.confirmation(s,body,old,counts,n)

    def test_audit_uses_actual_72_move_and_f7_caps(self):
        s=online(); b=d.Budget(); b.claim(d.LOGIN); b.claim(d.SELECT); b.claim(d.MOVE)
        s['packet_counts']['zone:send:114']=1; d.audit(s,b,True)
        for key in ('zone:send:115','zone:send:247','zone:send:152'):
            bad=d.copy(s); bad['packet_counts'][key]=1
            with self.assertRaises(d.helper.HarnessFailure): d.audit(bad,b)

    def test_read_only_hash_and_cli_cannot_open_network(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('offline only')):
            result=d.hashes(); self.assertTrue(set(d.OWN)<=result.keys())
            with self.assertRaises(d.helper.HarnessFailure): d.main([])
            with self.assertRaises(d.helper.HarnessFailure): d.main(['--execute','--execute'])
            with self.assertRaises(d.helper.HarnessFailure): d.main(['--print-source-digest','--execute'])

    def test_output_never_overwrites_or_escapes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); (root/'var').mkdir(); (root/'var/t471-existing').mkdir()
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t471-fresh'),root/'var/t471-fresh')
                for name in ('var/t471-existing','var/../t471-escape','var/wrong'):
                    with self.assertRaises(d.helper.HarnessFailure): d.fresh_output(name)
                (root/'var/t471-link').symlink_to(root/'var/t471-existing',target_is_directory=True)
                with self.assertRaises(d.helper.HarnessFailure): d.fresh_output('var/t471-link')

    def test_route_rejects_bad_intent_before_any_send_and_poison_prevents_retry(self):
        s=online(); r=object.__new__(d.Run)
        r.stage='deposit'; r.owned=True; r.epoch=EP; r.actor=33; r.npc=d.npc_target(s,True); r.returned_slot=None
        r.baseline=None; r.checkpoint=None; r.source={}; r.head='test'; r.static=set(); r.budget=budget(); r.active=None
        r.report=dict(errors=[],requests=[],intents={},preimages={},deposit_cancel_zero_post=True)
        r.save=lambda:None; r.bounded=lambda:None; r.state=lambda:s
        payload=intent(s); payload['quantity']=2
        q=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+d.ITEM,post_data_json=payload),sent=0,blocked=0)
        q.continue_=lambda:setattr(q,'sent',q.sent+1); q.abort=lambda:setattr(q,'blocked',q.blocked+1)
        with patch.object(d,'unchanged'): r.guard(q)
        self.assertEqual(q.sent,0); self.assertEqual(q.blocked,1); self.assertTrue(r.budget.poisoned)
        q.request.post_data_json=intent(s)
        with patch.object(d,'unchanged'): r.guard(q)
        self.assertEqual(q.sent,0); self.assertEqual(q.blocked,2)

    def test_purchase_confirmation_requires_both_actual_receipts_and_exact_debit(self):
        s=online(True); n=d.npc_target(s,True)
        s['storage_session']['quote']=dict(current_state=0,price=1000,request_id='quote')
        body=intent(s,'purchase'); old=before(s); counts=d.copy(s['packet_counts'])
        op={k:body[k] for k in ('request_id','epoch','session_id','generation')}
        op.update(kind='storage_purchase',status='confirmed',quote=dict(current_state=0,price=1000),
            catalog_before=dict(unowned=1,pet_capacity=0,item_capacity=0),gold_before=9000,expected_gold_after=8000,
            reply_observed=True,gold_observed=True,gold_received=True,raw_result=1,capacity_refresh_required=True)
        s['storage_purchase_operation']=op; s['world']['player']['gold']=8000
        for k in ('zone:send:247','zone:receive:248','zone:receive:190'): s['packet_counts'][k]=1
        self.assertEqual(d.confirmation(s,body,old,counts,n),op)
        for mutate in ('gold_observed','reply_observed','balance'):
            bad=d.copy(s)
            if mutate == 'balance': bad['world']['player']['gold']=7999
            else: bad['storage_purchase_operation'][mutate]=False
            with self.assertRaises(d.helper.HarnessFailure): d.confirmation(bad,body,old,counts,n)

    def test_confirmed_checkpoint_does_not_allow_late_target_or_gold_mutation(self):
        s=online(); r=object.__new__(d.Run)
        r.epoch=EP; r.actor=33; r.budget=budget(); r.active=None; r.report={}; r.save=lambda:None
        r.checkpoint=d.public(s,EP); d.Run.inspect(r,s)
        for mutate in ('item','gold'):
            bad=d.copy(s)
            if mutate == 'item': bad['world']['inventory']['pocket'].pop('3')
            else: bad['world']['player']['gold']=8000
            with self.assertRaises(d.helper.HarnessFailure): d.Run.inspect(r,bad)

    def test_execute_unknown_closes_owned_connection_once_and_stays_failed(self):
        r=object.__new__(d.Run); r.budget=budget(); r.stage='deposit'; r.owned=True; r.epoch=EP
        r.page=r.browser=r.playwright=None; r.opener=None; r.source={}; r.head='test'
        r.report=dict(status='running',errors=[],closes=[],assets={},ended_offline=False)
        r.save=lambda:None; r.post_record=lambda *args:None; r.state=lambda:online()
        r.normal=lambda:r.budget.terminal('deposit','unconfirmed')
        def close(*args):
            self.assertTrue(r.budget.poisoned); r.budget.claim(d.LOGOUT)
            return dict(epoch=EP,complete=True,roles=['login','manager','zone'])
        with patch.object(d.entry,'cleanup_owned',side_effect=close) as cleanup, patch.object(d,'unchanged'), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(r.execute(),1)
        self.assertEqual(cleanup.call_count,1); self.assertEqual(r.budget.counts['close'],1)
        self.assertEqual(r.report['status'],'failed'); self.assertTrue(r.report['ended_offline']); self.assertFalse(r.owned)


if __name__ == '__main__': unittest.main()
