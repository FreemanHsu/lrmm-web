"""Offline T483 guards and normal-UI movement math; never real acceptance."""
import _paths
import base64
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t483_driver',_paths.ROOT/'tools/check_storage_expansion_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
EP=201


def online(stored=True):
    # Historical complete records are fixture data only. Live code never uses
    # T407 as the authoritative before image or assumes its assets persisted.
    old=json.loads(d.base.read_regular(d.ROOT/'docs/evidence/t407-growth-entry-02/report.json'))
    w=d.copy(old['latest_public']);w.pop('epoch',None)
    w['player'].update(entity_id=33,cell=[144,137]);w.update(combat={'target':None},pickup_pending={})
    n=dict(key='5:17',id=17,kind=5,resource=89,cell=[134,137],status=0)
    w['entities']={n['key']:n}
    w['map_collision']=dict(status='active',epoch=EP,map='111',width=256,height=256,flags_b64=base64.b64encode(bytes(65536)).decode())
    c=dict(unowned=0,item_capacity=40,pet_capacity=40,stored_gold=4200000000,pets={},items={})
    details={}
    if stored:
        c['items']={'0':dict(slot=0,item=5904,count=1)}
        details={'0':dict(slot=0,item=5904,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)}
    f=dict(session_id='open-1',generation=1,npc_key=n['key'],resource=89,closed=False,uncertain=False,pending=None,
        quote=dict(request_id='quote-1',current_state=3,price=d.PRICE),
        state=dict(epoch=EP,generation=1,npc_key=n['key'],resource=89,revision=2,complete=True,catalog=c,item_details=details))
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))}
    counts.update({f'manager:send:{op}':1 for op in (0,2,6)});counts['zone:receive:103']=8
    return dict(mode='standalone',epoch=EP,retry=0,connected=True,ready=True,phase='online',map='111',world=w,
        transport={'zone_connections':1},character_selection=None,packet_counts=counts,pending=None,
        latest=[dict(slot=0,generation=0,cell=[144,137],target=[144,137],position_valid=True,received_ms=10)],storage_session=f,
        storage_capabilities={'89':dict(open=True,map='111',item_ids=[5904])},
        storage_operation=None,storage_operations=[],storage_purchase_operation=None,storage_purchase_operations=[])


def budget():
    b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT);return b


def intent(s):
    f=s['storage_session']
    return dict(epoch=EP,request_id='purchase-1',session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
        expected_quote=d.copy(f['quote']),expected_gold=s['world']['player']['gold'])


def confirmed():
    from storage import storage_event
    from storage_purchase import StoragePurchase
    s=online();i=intent(s);before=dict(public=d.public(s,EP),flow=d.copy(s['storage_session']))
    counts=d.copy(s['packet_counts']);gp=s['world']['player']['gold']
    pure=StoragePurchase(i['request_id'],dict(current_state=3,price=d.PRICE),gp,dict(unowned=0,pet_capacity=40,item_capacity=40),0)
    pure.observe_reply(storage_event(bytes([0xf8,3,1,40,40])),1);pure.observe_gold(gp-d.PRICE,2)
    op=dict(pure.public(),**{k:i[k] for k in ('epoch','session_id','generation','revision')},npc_key='5:17',npc_resource=89)
    s['world']['player']['gold']-=d.PRICE;s['storage_purchase_operation']=op;s['storage_purchase_operations']=[op]
    s['storage_session']['quote']=None;s['storage_session']['state']['complete']=False
    for key in ('zone:send:247','zone:receive:248','zone:receive:190'):s['packet_counts'][key]=counts.get(key,0)+1
    return s,i,before,counts


def runner(s):
    r=object.__new__(d.Run);r.epoch=EP;r.actor=33;r.budget=budget();r.active=None;r.checkpoint=None;r.old_receipts=None;r.roster=None
    r.report=dict(errors=[],requests=[],assets={},closes=[],ui=[],intents={},receipts={},steps=[],npc_observations=[],movement=[])
    r.save=lambda:None;r.state=lambda:s;r.npc=d.npc_target(s,True);return r


class StorageExpansionTests(unittest.TestCase):
    def test_current_roster_freezes_both_unselected_roles_without_old_slot2_assumptions(self):
        s=online();s.update(world=None,ready=False,phase='selecting')
        s['transport']['zone_connections']=0
        rows=[dict(slot=0,name='arlen1707',type=0,level=200),dict(slot=1,name='1707120701',level=1,equipment=[9]),dict(slot=2,name='1707120702',level=6,equipment=[123])]
        s['character_selection']=dict(epoch=EP,status='waiting',selection_id=5,characters=d.copy(rows))
        self.assertEqual(d.lobby(s,EP,rows)['slot'],0)
        s['character_selection']['characters'][2]['equipment']=[456]
        with self.assertRaises(d.helper.HarnessFailure):d.lobby(s,EP,rows)
        s['character_selection']['characters'][0]['name']='other'
        with self.assertRaises(d.helper.HarnessFailure):d.lobby(s,EP)

    def test_fresh_full_baseline_has_eight_pets_and_no_historical_gold_assumption(self):
        s=online();s['world']['player']['gold']=700000;d.public(s,EP,33)
        for kind in ('name','map','pet','complete','actor'):
            bad=d.copy(s)
            if kind=='name':bad['world']['player']['name']='1707120702'
            elif kind=='map':bad['map']=bad['world']['map']='057'
            elif kind=='pet':bad['world']['pets'].pop('1:4')
            elif kind=='complete':bad['world']['skills_snapshot_complete']=False
            else:bad['world']['player']['entity_id']=99
            with self.assertRaises(d.helper.HarnessFailure):d.public(bad,EP,33)

    def test_asset_projection_allows_only_natural_active_vitals(self):
        a=d.public(online(),EP);b=d.copy(a)
        b['player']['cell']=[135,137];b['player']['stats'][11]-=1
        b['pets']['0:0']['hp']+=1;b['pets']['0:0']['stats'][10]+=1;b['pets']['0:0']['stats'][11]+=1;b['pets']['0:0']['projection_revision']+=1
        d.stable(a,b)
        for kind in ('gold','bag','equipment','skill','pet_origin','pet_owner','pet_timer','pet_stat','pocket_hp','effects'):
            bad=d.copy(b)
            if kind=='gold':bad['player']['gold']-=1
            elif kind=='bag':bad['inventory']['pocket']['18']['count']-=1
            elif kind=='equipment':bad['inventory']['equipment']['6']['option']+=1
            elif kind=='skill':bad['skill_points']+=1
            elif kind=='pet_origin':bad['pets']['0:0']['origin']['record_hex']='00'*120
            elif kind=='pet_owner':bad['pets']['0:0']['generation']+=1
            elif kind=='pet_timer':bad['pets']['0:0']['equipment_durations'][0]+=1
            elif kind=='pet_stat':bad['pets']['0:0']['stats'][1]+=1
            elif kind=='pocket_hp':bad['pets']['1:0']['stats'][10]+=1;bad['pets']['1:0']['hp']+=1
            else:bad['player']['effects']=[{'kind':1,'slot':1}]
            with self.assertRaises(d.helper.HarnessFailure):d.stable(a,bad)

    def test_budget_one_purchase_two_directories_details_once_each(self):
        b=budget()
        for _ in range(16):b.claim(d.MOVE)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.MOVE)
        b.claim(d.OPEN,{'request_id':'o1'});b.claim(d.DETAIL,{'request_id':'d1','slot':0})
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.DETAIL,{'request_id':'duplicate','slot':0})
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.OPEN,{'request_id':'premature'})
        b.claim(d.QUOTE,{'request_id':'q'});b.claim(d.PURCHASE,{'request_id':'p'});b.terminal('purchase','confirmed')
        b.claim(d.OPEN,{'request_id':'o2'});b.claim(d.DETAIL,{'request_id':'d2','slot':0});b.claim(d.CLOSE)
        for path in (d.PURCHASE,d.OPEN,d.QUOTE,d.CLOSE,d.MOVE,d.LOGIN,d.SELECT,d.storage.ITEM,d.entry.CANCEL):
            with self.assertRaises(d.helper.HarnessFailure):b.claim(path,{'request_id':'extra'})
        b.claim(d.LOGOUT)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.LOGOUT)

    def test_unknown_and_rejection_only_allow_bounded_logout(self):
        for status in ('rejected','unconfirmed','conflict'):
            b=budget()
            with self.assertRaises(d.helper.HarnessFailure):b.terminal('purchase',status)
            for path in d.POSTS[:-1]:
                with self.assertRaises(d.helper.HarnessFailure):b.claim(path,{'request_id':'retry'})
            b.claim(d.LOGOUT)

    def test_allowlist_forbids_other_economy_faults_and_all_posts_during_reload(self):
        for path in d.POSTS:self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'refresh',True,{}))
        for path in (d.storage.ITEM,'/api/storage/gold','/api/storage/pet','/api/item/use','/api/shop/sell','/api/fault',d.entry.CANCEL):
            for stage in ('purchase','deposit','withdraw','move','logout'):
                self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),stage,True,{}))
        for path in d.helper.READ_API:self.assertTrue(d.permitted('GET',d.ORIGIN+path,set(),'refresh',True))
        for url in (d.ORIGIN+'/api/state?x=1','http://localhost:18800/api/state','https://127.0.0.1:18800/api/state'):
            self.assertFalse(d.permitted('GET',url,set(),'refresh',True))

    def test_catalog_empty_or_original5904_only_details_and_no_false_new_capacity(self):
        for stored in (False,True):
            s=online(stored);f=d.flow(s,d.npc_target(s),details=True);d.catalog(f,40,details=True)
            new=d.copy(f);new['state']['catalog'].update(item_capacity=50,pet_capacity=50)
            d.catalog(new,50,details=True);d.same_contents(f,new)
        for field,value in (('item_capacity',50),('stored_gold',0),('pets',{'0':{}}),('items',{'1':dict(slot=1,item=5904,count=1)})):
            f=d.copy(online()['storage_session']);f['state']['catalog'][field]=value
            with self.assertRaises(d.helper.HarnessFailure):d.catalog(f,40,details=True)
        f=online()['storage_session'];f['state']['item_details']['0']['option']=1
        with self.assertRaises(d.helper.HarnessFailure):d.catalog(f,40,details=True)

    def test_expansion_requires_open_map_policy_not_unrelated_transfer_profile(self):
        state=online()
        state['storage_capabilities']['89']=dict(open=True,map='111',item_ids=[5904,8115],stack_limits={'8115':999})
        self.assertEqual(d.npc_target(state,True)['resource'],89)
        for cap in (None,{},dict(open=False,map='111'),dict(open=1,map='111'),dict(open=True,map='057')):
            bad=d.copy(state);bad['storage_capabilities']['89']=cap
            with self.assertRaises(d.helper.HarnessFailure):d.npc_target(bad,True)

    def test_exact_current_quote_purchase_body_and_sufficient_current_gold(self):
        s=online();n=d.npc_target(s,True);i=intent(s);d.request(s,d.PURCHASE,i,n)
        for kind in ('old_price','old_state','low_gold','wrong_body','missing_details','wrong_revision'):
            bad=d.copy(s);body=d.copy(i)
            if kind=='old_price':bad['storage_session']['quote']['price']=1000;body['expected_quote']['price']=1000
            elif kind=='old_state':bad['storage_session']['quote']['current_state']=0;body['expected_quote']['current_state']=0
            elif kind=='low_gold':bad['world']['player']['gold']=9000;body['expected_gold']=9000
            elif kind=='wrong_body':body['direction']='withdraw'
            elif kind=='missing_details':bad['storage_session']['state']['item_details']={}
            else:body['revision']+=1
            with self.assertRaises(d.helper.HarnessFailure):d.request(bad,d.PURCHASE,body,n)

    def test_confirmation_uses_old40_dual_evidence_and_exact_debit(self):
        s,i,before,counts=confirmed();n=d.npc_target(s,True)
        d.confirmation(s,i,before,counts,n)
        for kind in ('gp','receipt','new50','extra_f7','no_be','prior','wrong_revision','fabricated50','inventory'):
            bad=d.copy(s)
            if kind=='gp':bad['world']['player']['gold']+=1
            elif kind=='receipt':bad['storage_purchase_operation']['gold_observed']=False
            elif kind=='new50':bad['storage_purchase_operation']['catalog_before']['item_capacity']=50
            elif kind=='extra_f7':bad['packet_counts']['zone:send:247']+=1
            elif kind=='no_be':bad['packet_counts']['zone:receive:190']=0
            elif kind=='prior':bad['storage_purchase_operation']['prior_session']=True
            elif kind=='wrong_revision':bad['storage_purchase_operation']['revision']+=1
            elif kind=='fabricated50':bad['storage_session']['state']['catalog']['item_capacity']=50
            else:bad['world']['inventory']['pocket']['18']['count']-=1
            with self.assertRaises(d.helper.HarnessFailure):d.confirmation(bad,i,before,counts,n)

    def test_npc_dynamic_index_near_path_and_audit_reject_unrelated_sends(self):
        s=online();self.assertEqual(d.npc_target(s,True)['id'],17);d.audit(s,budget(),True)
        for kind in ('duplicate','far','wrong_cell','petcount','extra_entry','economic'):
            bad=d.copy(s)
            if kind=='duplicate':bad['world']['entities']['5:18']=dict(bad['world']['entities']['5:17'],id=18,key='5:18')
            elif kind=='far':bad['latest'][0].update(cell=[176,116],target=[176,116])
            elif kind=='wrong_cell':bad['world']['entities']['5:17']['cell']=[72,82]
            elif kind=='petcount':bad['packet_counts']['zone:receive:103']=6
            elif kind=='extra_entry':bad['packet_counts']['zone:receive:104']=2
            else:bad['packet_counts']['zone:send:190']=1
            with self.assertRaises(d.helper.HarnessFailure):
                d.npc_target(bad,True);d.audit(bad,budget(),True)

    def test_guard_blocks_transfer_and_future_business_after_poison(self):
        s=online();r=runner(s);r.stage='deposit';r.owned=True;r.static=set();r.bounded=lambda:None;r.source={};r.head='test'
        q=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+d.storage.ITEM,post_data_json={}),sent=0,blocked=0)
        q.continue_=lambda:setattr(q,'sent',q.sent+1);q.abort=lambda:setattr(q,'blocked',q.blocked+1)
        r.guard(q);self.assertTrue(r.budget.poisoned)
        r.stage='open';q.request.url=d.ORIGIN+d.OPEN;q.request.post_data_json=dict(epoch=EP,request_id='o',npc_key=r.npc['key'],expected_resource=89)
        with patch.object(d,'unchanged'):r.guard(q)
        self.assertEqual((q.sent,q.blocked),(0,2))

    def test_inspection_rejects_new_item_receipt_and_wrong_gp_after_confirmation(self):
        s=online();r=runner(s);r.checkpoint=d.public(s,EP);r.old_receipts={k:d.copy(s[k]) for k in d.RECEIPT_KEYS};r.inspect(s)
        s['storage_operation']={'status':'confirmed'}
        with self.assertRaises(d.helper.HarnessFailure):r.inspect(s)
        s['storage_operation']=None;s['world']['player']['gold']-=1
        with self.assertRaises(d.helper.HarnessFailure):r.inspect(s)

    def test_offline_retry_is_preserved_but_replaced_normal_entry_is_refused(self):
        s=online();r=runner(s)
        r.args=types.SimpleNamespace(expected_offline_epoch=200,expected_close_epoch=199,expected_zone_connections=1,fresh_start=False)
        offline=dict(mode='standalone',phase='offline',epoch=200,retry=1,connected=False,ready=False,world=None,character_selection=None,pending=None,
            transport=dict(zone_connections=0,last_close=dict(epoch=199,complete=True,roles=['login','manager','zone'])))
        r.preflight(offline);self.assertEqual(r.report['offline_preflight']['retry'],1)
        offline['retry']=-1
        with self.assertRaises(d.helper.HarnessFailure):r.preflight(offline)
        s['retry']=1
        with self.assertRaises(d.helper.HarnessFailure):r.inspect(s)

    def test_cleanup_rejects_replaced_epoch_without_auth_read_or_logout(self):
        s=online();r=runner(s);s['epoch']=EP+1;calls=[]
        r.opener=types.SimpleNamespace(open=lambda *a,**k:calls.append(a))
        with self.assertRaises(d.helper.HarnessFailure):r.cleanup()
        self.assertEqual(calls,[]);self.assertNotIn('close',r.budget.used)

    def test_failure_cleanup_stays_failed_and_never_retries_purchase(self):
        s=online();r=runner(s);r.owned=True;r.stage='purchase';r.browser=r.playwright=r.page=None;r.source={};r.head='test'
        r.report.update(status='running',ended_offline=False);r.normal=lambda:(_ for _ in ()).throw(d.helper.HarnessFailure('unknown'))
        def cleanup():
            self.assertTrue(r.budget.poisoned);self.assertEqual(r.remaining,8);r.budget.claim(d.LOGOUT)
            return dict(epoch=EP,complete=True,roles=['login','manager','zone'])
        r.cleanup=cleanup
        with patch.object(d,'unchanged'),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(r.execute(),1)
        self.assertTrue(r.report['ended_offline']);self.assertEqual(r.report['status'],'failed');self.assertEqual(r.budget.counts['close'],1)

    def test_help_digest_import_are_offline_and_output_cannot_overwrite(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('offline only')):
            self.assertTrue(set(d.OWN)<=d.hashes().keys())
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(d.main(['--print-source-digest']),0)
            for args in ([],['--execute','--execute'],['--print-source-digest','--execute']):
                with self.assertRaises(d.helper.HarnessFailure):d.main(args)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();(root/'var').mkdir();(root/'var/t483-old').mkdir()
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t483-new'),root/'var/t483-new')
                for value in ('var/t483-old','var/../t483-escape','var/t471-wrong'):
                    with self.assertRaises(d.helper.HarnessFailure):d.fresh_output(value)
                (root/'var/t483-link').symlink_to(root/'var/t483-old',target_is_directory=True)
                with self.assertRaises(d.helper.HarnessFailure):d.fresh_output('var/t483-link')

    def test_readonly_plan_reproduces_normal_three_pet_targets_and_generations(self):
        # Execute only a pure JS geometry fixture, never Chrome/network. Pet0
        # targets the preceding cell, pet1/2 follow its older route positions.
        code=r'''
const fs=require('fs'),plan=eval('('+JSON.parse(fs.readFileSync(0,'utf8'))+')');
const path=[{x:10,y:10},{x:11,y:10},{x:12,y:10},{x:13,y:10}];
const p={cell:{x:10,y:10},history:[{x:8,y:10},{x:9,y:10},{x:10,y:10}],route:[],action:null};
global.document={getElementById:()=>({width:1000,height:1000,getBoundingClientRect:()=>({left:0,top:0,width:1000,height:1000})})};
global.worldPreview={liveWorld:{map:'111',player:{entity_id:33}},live:{ready:true,epoch:201,collision:{status:'active'},pending:new Set(),ownerRevision:1,slots:[0,1,2,3],motion:new Map([0,1,2,3].map(n=>[n,{generation:n}])),ownerPets:Object.fromEntries([0,1,2].map(n=>['0:'+n,{generation:n+1,variant:0}]))},sim:{player:p,pets:[1,2,3].map(n=>({serverSlot:n})),find:()=>({status:'ok',path})},nav:{find:()=>({status:'ok',path}),findNative:()=>({status:'ok',path})},screen:()=>({x:100,y:100})};
const out=plan({x:13,y:10});
worldPreview.live.pending=new Set([0,1,2,3]);const inFlight=plan({x:13,y:10,inFlight:true});
worldPreview.live.pending.clear();worldPreview.live.ownerPets['0:1'].variant=1;const ghost=plan({x:13,y:10});
console.log(JSON.stringify({out,inFlight,ghost}));'''
        run=subprocess.run(['node','-e',code],input=json.dumps(d.PLAN),text=True,capture_output=True,check=True)
        result=json.loads(run.stdout)
        expected=[dict(slot=i,generation=i,target=[13-i,10]) for i in range(4)]
        self.assertEqual(result['out']['actors'],expected);self.assertEqual(result['inFlight']['actors'],expected)
        self.assertEqual([a['slot'] for a in result['ghost']['actors']],[0,1,3])

    def test_panel_show_is_idempotent_after_reload(self):
        r=runner(online());clicks=[];hidden=[False]
        r.page=types.SimpleNamespace(locator=lambda name:types.SimpleNamespace(is_hidden=lambda:hidden[0],click=lambda:clicks.append(name)))
        r.show_storage();self.assertEqual(clicks,[]);hidden[0]=True;r.show_storage();self.assertEqual(len(clicks),1)

    def test_npc_can_spawn_after_ready_without_a_second_login_or_move(self):
        final=online();missing=d.copy(final);missing['world']['entities']={};r=runner(final)
        states=iter([missing,final]);r.state=lambda:next(states);r.bounded=lambda:None;r.plan=None
        class Page:
            def locator(self,*a):return types.SimpleNamespace(scroll_into_view_if_needed=lambda:None)
            def evaluate(self,script,*args):return {'arrived':True} if script==d.CLICK_PLAN else {'x':144,'y':137}
            def wait_for_timeout(self,ms):pass
        r.page=Page();r.npc=None;r.walk();self.assertEqual(r.npc['key'],'5:17');self.assertNotIn(d.MOVE,r.budget.used)
        self.assertEqual([len(x['candidates']) for x in r.report['npc_observations']],[0,1])


    def test_normal_ui_must_show_real50_current_gp_full_assets_and_receipt(self):
        s,i,before,counts=confirmed();r=runner(s);r.stage='refresh'
        s['storage_session']['state']['complete']=True;s['storage_session']['state']['catalog'].update(item_capacity=50,pet_capacity=50)
        view=dict(epoch=EP,ready=True,same_world=True,world=d.copy(s['world']),flow=d.copy(s['storage_session']),operation=d.copy(s['storage_purchase_operation']),
            busy=False,content_hidden=False,confirm_disabled=True,item_rows=1,role_name='arlen1707',role_level='200',
            gold=f"金币 {s['world']['player']['gold']:,} GP",summary='物品容量 50，已用 1；宠物容量 50。',receipt_text='开通／扩容扣款已确认，请重新打开仓库读取新容量。')
        r.page=types.SimpleNamespace(wait_for_function=lambda *a,**k:None,evaluate=lambda *a:d.copy(view))
        r.check_ui(s)
        for kind in ('old40','gp','bag','pet','receipt','busy'):
            bad=d.copy(view)
            if kind=='old40':bad['summary']='物品容量 40，已用 1；宠物容量 40。'
            elif kind=='gp':bad['gold']='金币 9,000 GP'
            elif kind=='bag':bad['world']['inventory']['pocket']['18']['count']-=1
            elif kind=='pet':bad['world']['pets']['0:0']['equipment_items'][0]=3709
            elif kind=='receipt':bad['operation']['status']='unconfirmed'
            else:bad['busy']=True
            r.page.evaluate=lambda *a:d.copy(bad)
            with self.assertRaises(d.helper.HarnessFailure):r.check_ui(s)

    def test_final_acceptance_requires_exact_economic_sequence_and_normal_reload_evidence(self):
        f=d.copy(online()['storage_session']);new=d.copy(f);new['state']['catalog'].update(item_capacity=50,pet_capacity=50)
        paths=[d.LOGIN,d.SELECT,d.OPEN,d.DETAIL,d.QUOTE,d.PURCHASE,d.OPEN,d.DETAIL,d.CLOSE,d.LOGOUT]
        counts={p:paths.count(p) for p in paths};counts['close']=counts.pop(d.LOGOUT)
        report=dict(ended_offline=True,errors=[],source_hashes_stable=True,assets_stable=True,refresh_zero_post=True,refresh_same_connection=True,
            normal_ui_matches=True,purchase_cancel_zero_post=True,persistence_verified=False,movement=[],warehouse_before=f,warehouse_after=new,
            requests=[dict(method='POST',path=p) for p in paths]+[dict(method='GET',path=p,stage='refresh') for p in ('/api/config','/api/state','/api/events')],
            post_counts=counts,final_packet_counts={'zone:send:247':6},assets={p:'sha' for p in d.STATIC},responses=[dict(path='/api/events',status=200,stage='refresh')])
        d.validate_report(report)
        for key,value in (('refresh_same_connection',False),('purchase_cancel_zero_post',False),('responses',[]),('persistence_verified',True)):
            bad=d.copy(report);bad[key]=value
            with self.assertRaises(d.helper.HarnessFailure):d.validate_report(bad)
        bad=d.copy(report);bad['requests'].insert(4,dict(method='POST',path=d.storage.ITEM))
        with self.assertRaises(d.helper.HarnessFailure):d.validate_report(bad)

    def test_confirmed_receipt_cannot_be_replaced_or_joined_by_second_purchase(self):
        s,i,before,counts=confirmed();r=runner(s);r.budget.claim(d.OPEN,{'request_id':'o'});r.budget.claim(d.QUOTE,{'request_id':'q'});r.budget.claim(d.PURCHASE,{'request_id':'p'})
        r.report['receipts']['purchase']=d.copy(s['storage_purchase_operation']);r.inspect(s)
        s['storage_purchase_operations'].append(dict(s['storage_purchase_operation'],request_id='other'))
        with self.assertRaises(d.helper.HarnessFailure):r.inspect(s)


    def test_real_player75_pet76_shape_and_independent_confirmation_guards(self):
        actual=json.loads((d.ROOT/'docs/evidence/t483-storage-expansion-01/report.json').read_text())
        actors=actual['movement'][0]['plan']['actors']
        old={m['slot']:m for m in actual['steps'][0]['latest']}
        counts=actual['steps'][0]['packet_counts']
        state=dict(pending=None,latest=d.copy(actual['last_motion']),packet_counts=d.copy(actual['final_packet_counts']))
        self.assertEqual(state['packet_counts']['zone:receive:117'],1)
        self.assertEqual(state['packet_counts']['zone:receive:118'],3)
        self.assertTrue(all('position_valid' not in m for m in state['latest'] if m['slot']))
        self.assertTrue(d.movement_confirmed(state,actors,old,counts))
        for slot,key,value in ((0,'position_valid',False),(0,'position_requires_resync',True),(1,'generation',99),(2,'target',[0,0]),(3,'received_ms',old[3]['received_ms'])):
            bad=d.copy(state);next(m for m in bad['latest'] if m['slot']==slot)[key]=value
            self.assertFalse(d.movement_confirmed(bad,actors,old,counts))
        for opcode in (117,118):
            bad=d.copy(state);bad['packet_counts'][f'zone:receive:{opcode}']=0
            self.assertFalse(d.movement_confirmed(bad,actors,old,counts))
        bad=d.copy(state);bad['pending']={'id':71}
        self.assertFalse(d.movement_confirmed(bad,actors,old,counts))


if __name__=='__main__':unittest.main()
