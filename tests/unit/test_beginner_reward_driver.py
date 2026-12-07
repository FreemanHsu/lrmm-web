"""Offline T429 guards. Synthetic reward records never represent live outcomes."""
import _paths
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import subprocess
import unittest
from unittest.mock import patch
import test_starter_reward_snapshot as fixture
from starter_reward_snapshot import character_baseline, compare_postcondition

spec=importlib.util.spec_from_file_location('t429_driver',_paths.ROOT/'tools/check_beginner_reward.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
PRIOR=json.loads((_paths.ROOT/d.PRIOR).read_text());EPOCH=73
MANIFEST=d.load_starter_configuration()['manifest']


def online():
    world=d.copy(PRIOR['after_public']);world.pop('epoch');world.update(combat={'target':None},entities={})
    return dict(mode='standalone',epoch=EPOCH,retry=0,connected=True,ready=True,phase='online',map='130',world=world,
        transport=dict(zone_connections=1),character_selection=None,packet_counts={},pending=None,
        latest=[dict(slot=0,cell=[128,150],target=[130,150],position_valid=True)])


def npc(s):
    row=dict(key='5:7',id=7,kind=5,resource=383,cell=[134,151],status=0)
    s['world']['entities'][row['key']]=row;s['npc_capabilities']={'383':dict(open=True,choices=[])}
    return d.npc_target(s,True)


def completed():
    b=fixture.snapshot(EPOCH,1);b['identity']=d.copy(d.IDENTITY);b['world']['player'].update(name=d.IDENTITY['name'],gold=12000);b['world']['skill_points']=5
    after=fixture.destination(EPOCH+1,2);after['identity']=d.copy(d.IDENTITY);after['world']['player'].update(name=d.IDENTITY['name'],gold=12000);after['world']['skill_points']=5
    for item in after['world']['inventory']['pocket'].values():
        if item['item']==8326:item['duration']=10800
    baseline=character_baseline(b);result=compare_postcondition(baseline,after,MANIFEST,'destination_entry')
    post={k:d.copy(result[k]) for k in ('stage','state','checks','differences','diagnostics','revive','persistence','digest')}
    post.update(epoch=EPOCH+1,entry_generation=2)
    intent=dict(epoch=EPOCH,request_id='synthetic-grant',profile=d.PROFILE,npc_key='5:7',expected_resource=383,revision=1,baseline_digest=baseline['digest'])
    receipt=dict(request_id=intent['request_id'],profile=d.PROFILE,identity=d.copy(d.IDENTITY),intent=intent,original_epoch=EPOCH,
        delivery={'state':'may_have_sent','reason':None},stored_delivery={'state':'may_have_sent','reason':None},prevents_profile_repeat=True,
        persistence={'state':'unverified'},storage_fault=False,blocks_actions=False,postcondition=dict(destination_entry=post,reentry=None),
        expected_manifest=dict(state='configuration_derived',digest=MANIFEST['digest'],provenance='external_loader_responsibility'))
    s=online();s.update(epoch=EPOCH+1,map='057',starter_reward=dict(storage_fault=False,operations=[receipt]))
    s['world'].update(d.copy(after['world']));s['world']['player']={**d.copy(PRIOR['after_public']['player']),**after['world']['player']}
    s['transport']['zone_connections']=2
    return s,intent,receipt


def report():
    s,intent,receipt=completed()
    return dict(tool='T429',mode='grant',status='observed',actual_game_server=True,synthetic_events=False,errors=[],
        ended_offline=True,source_hashes_stable=True,assets_stable=True,cancel_zero_post=True,reward_intent=intent,
        reward_before=d.public(online(),EPOCH),reward_counts_before={'zone:send:166':1},packet_counts={'zone:send:166':2},
        after_public=d.public(s,EPOCH+1),protected_full_rows=PRIOR['protected_full_rows'],destination_receipt=receipt,
        requests=[dict(path=p) for p in (d.LOGIN,d.SELECT,d.MOVE,d.OPEN,d.REWARD,d.LOGOUT)],
        closes=[dict(epoch=EPOCH,complete=True,roles=['login','manager','zone','zone'])])


class RewardDriverTests(unittest.TestCase):
    def test_budget_once_and_reentry_no_business(self):
        b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT)
        for _ in range(32):b.claim(d.MOVE)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.MOVE)
        b.claim(d.OPEN);b.claim(d.REWARD)
        for path in (d.REWARD,d.OPEN,d.MOVE,'/api/attack','/api/npc/select'):
            with self.assertRaises(d.helper.HarnessFailure):b.claim(path)
        b.claim(d.LOGOUT)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.entry.CANCEL)
        for path in (d.MOVE,d.OPEN,d.REWARD):
            passive=d.Budget('reentry');passive.claim(d.LOGIN);passive.claim(d.SELECT)
            with self.assertRaises(d.helper.HarnessFailure):passive.claim(path)

    def test_network_allowlist_denies_wrong_stage_origin_business(self):
        self.assertTrue(d.permitted('POST',d.ORIGIN+d.REWARD,set(),'submit',True,{}))
        for url,stage in ((d.ORIGIN+'/api/attack','submit'),(d.ORIGIN+d.REWARD+'?retry=1','submit'),('http://evil/'+d.REWARD,'submit'),(d.ORIGIN+d.REWARD,'move')):
            self.assertFalse(d.permitted('POST',url,set(),stage,True,{}))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.LOGIN,set(),'login',False,{'select_character':1}))

    def test_actual_owner_and_bounded_crosszone(self):
        s=online();self.assertEqual(d.owner(s,EPOCH,EPOCH,False),(EPOCH,1))
        s['epoch']+=1;s['transport']['zone_connections']=2
        self.assertEqual(d.owner(s,EPOCH,EPOCH,True),(EPOCH+1,2))
        with self.assertRaises(d.helper.HarnessFailure):d.owner(s,EPOCH,EPOCH,False)
        for name in ('1707120701','arlen1707'):
            s['world']['player']['name']=name
            with self.assertRaises(d.helper.HarnessFailure):d.owner(s,EPOCH,EPOCH,True)

    def test_saved_baseline_nonzero_balances_and_complete_sections(self):
        s=online();d.before_reward(d.public(s,EPOCH),PRIOR['after_public'])
        for change in ('gold','sp','stats','free','hero','barrier','assets','hp','combat'):
            bad=d.copy(s);p=bad['world']['player']
            if change=='gold':p['gold']=0
            elif change=='sp':bad['world']['skill_points']=0
            elif change=='stats':p['stats'][1]+=1
            elif change=='free':p['free_points']=25
            elif change=='hero':p['name']='1707120701'
            elif change=='barrier':bad['world']['quests_snapshot_complete']=False
            elif change=='assets':bad['world']['quests']={'1':2}
            elif change=='hp':p['hp']=p['stats'][10]=0
            elif change=='combat':bad['world']['combat']['target']='4:2'
            with self.assertRaises((d.helper.HarnessFailure,ValueError)):d.before_reward(d.public(bad,EPOCH),PRIOR['after_public'])

    def test_npc_uses_entity_id_and_both_authoritative_endpoints(self):
        s=online();expected=npc(s);self.assertEqual(expected['key'],'5:7')
        for change in ('resource_as_id','far_origin','far_target','pending','invalid','duplicate'):
            bad=d.copy(s)
            if change=='resource_as_id':bad['world']['entities']['5:7']['id']=383
            elif change=='far_origin':bad['latest'][0]['cell']=[68,135]
            elif change=='far_target':bad['latest'][0]['target']=[68,135]
            elif change=='pending':bad['pending']={'motion':1}
            elif change=='invalid':bad['latest'][0]['position_valid']=False
            elif change=='duplicate':bad['world']['entities']['5:8']=dict(bad['world']['entities']['5:7'],id=8,key='5:8')
            with self.assertRaises(d.helper.HarnessFailure):d.npc_target(bad,True)

    def test_current_original_menu_and_candidate_binding(self):
        s=online();n=npc(s);items=d.reward.menu.original_menu()
        dialog=dict(npc=7,resource=383,request_id='open-id',revision=3,items=items,text=items[0]['text'],text_encoding_valid=True,options=items[1:])
        s['npc_session']=dict(dialog=dialog,pending=None,uncertain=False);s['packet_counts']={'zone:send:166':1,'zone:receive:167':1}
        self.assertEqual(d.menu(s,n,'open-id',items),dialog)
        c=dict(epoch=EPOCH,profile=d.PROFILE,npc_key='5:7',expected_resource=383,revision=3,baseline_digest='a'*64)
        s['starter_reward']=dict(available=True,storage_fault=False,operations=[],candidate=c)
        self.assertEqual(d.candidate(s,n,dialog),c)
        for change in ('revision','npc_key','epoch','baseline_digest'):
            bad=d.copy(s);bad['starter_reward']['candidate'][change]='wrong'
            with self.assertRaises(d.helper.HarnessFailure):d.candidate(bad,n,dialog)
        s['starter_reward']['operations']=[{'old':'receipt'}]
        with self.assertRaises(d.helper.HarnessFailure):d.candidate(s,n,dialog)

    def test_public_receipt_preserves_gp_sp_and_actual_random_records(self):
        s,intent,receipt=completed();r,value=d.result_receipt(s,intent,'destination_entry',MANIFEST)
        self.assertEqual(r,receipt);self.assertEqual(len(value['pets']),6)
        for change in ('gp','sp','identity','epoch','intent','qty','duration','checks','visible','delivery'):
            bad=d.copy(s);r=bad['starter_reward']['operations'][0]
            if change=='gp':bad['world']['player']['gold']=0
            elif change=='sp':bad['world']['skill_points']=0
            elif change=='identity':r['identity']['slot']=1
            elif change=='epoch':r['postcondition']['destination_entry']['epoch']-=1
            elif change=='intent':r['intent']['revision']+=1
            elif change=='qty':next(iter(bad['world']['inventory']['pocket'].values()))['count']+=1
            elif change=='duration':next(x for x in bad['world']['inventory']['pocket'].values() if x['item']==8326)['duration']=10799
            elif change=='checks':r['postcondition']['destination_entry']['checks']=[]
            elif change=='visible':r['postcondition']['destination_entry']['state']='incomplete'
            elif change=='delivery':r['stored_delivery']['state']='prepared'
            with self.assertRaises((d.helper.HarnessFailure,ValueError)):d.result_receipt(bad,intent,'destination_entry',MANIFEST)

    def test_reentry_requires_report_hash_success_identity_and_close(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'report.json';r=report()
            for change in (None,'sha','failed','owner','close','business','reentry'):
                bad=d.copy(r)
                if change=='failed':bad['status']='failed'
                elif change=='owner':bad['destination_receipt']['identity']['slot']=1
                elif change=='close':bad['closes'][0]['roles'].pop()
                elif change=='business':bad['requests'].insert(2,dict(path='/api/attack'))
                elif change=='reentry':bad['destination_receipt']['postcondition']['reentry']={}
                raw=json.dumps(bad).encode();p.write_bytes(raw);sha=hashlib.sha256(raw).hexdigest()
                if change=='sha':sha='0'*64
                if change is None:self.assertEqual(d.read_grant(p,sha,MANIFEST)['tool'],'T429')
                else:
                    with self.assertRaises(d.helper.HarnessFailure):d.read_grant(p,sha,MANIFEST)

    def test_reentry_compares_assets_not_transient_record_identity(self):
        s,_,_=completed();before=d.public(s,EPOCH+1);after=d.copy(before);after['epoch']+=2;after['player']['entity_id']+=1
        for pet in after['pets'].values():pet['generation']+=10;pet['origin']={'changed':'entry'}
        d.saved_reward(before,after)
        for change in ('pet_stats','gp','sp','duration','stats'):
            bad=d.copy(after)
            if change=='pet_stats':next(iter(bad['pets'].values()))['stats'][1]+=1
            elif change=='gp':bad['player']['gold']+=1
            elif change=='sp':bad['skill_points']+=1
            elif change=='duration':next(iter(bad['inventory']['pocket'].values()))['duration']+=1
            elif change=='stats':bad['player']['stats'][1]+=1
            with self.assertRaises(d.helper.HarnessFailure):d.saved_reward(before,bad)

    def test_packet_budget_no_attack_pickup_or_allocation(self):
        b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT);b.claim(d.MOVE);b.claim(d.OPEN);b.claim(d.REWARD)
        s=online();s['packet_counts']={'zone:send:100':2,'zone:send:105':2,'zone:send:114':1,'zone:send:166':2};d.audit(s,b)
        for op in (122,123,187,184,136,166,114):
            bad=d.copy(s);bad['packet_counts']['zone:send:'+str(op)]=3
            with self.assertRaises(d.helper.HarnessFailure):d.audit(bad,b)

    def test_crosszone_preflight_uses_connection_not_last_map_epoch(self):
        r=object.__new__(d.Run);r.args=types.SimpleNamespace(expected_offline_epoch=76,expected_close_epoch=74,expected_zone_connections=2,fresh_start=False)
        s=dict(mode='standalone',phase='offline',epoch=76,retry=0,connected=False,ready=False,world=None,pending=None,character_selection=None,
            transport=dict(zone_connections=0,last_close=dict(epoch=74,complete=True,roles=['login','manager','zone','zone'])))
        r.preflight(s);s['transport']['last_close']['epoch']=75
        with self.assertRaises(AssertionError):r.preflight(s)

    def test_guard_passive_mode_and_wrong_role_never_dispatch(self):
        s=online();s['packet_counts']={f'zone:{direction}:{op}':1 for direction,op in
            (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))}
        def guard(mode,path,body,stage,bad=None):
            r=object.__new__(d.Run);r.args=types.SimpleNamespace(mode=mode);r.epoch=r.connection_epoch=EPOCH
            r.actor=None;r.grant_file=None;r.source={};r.head='synthetic';r.prior=PRIOR;r.static=set();r.owned=True;r.stage=stage
            r.budget=d.Budget(mode);r.budget.claim(d.LOGIN);r.budget.claim(d.SELECT)
            r.report=dict(errors=[],requests=[]);r.save=lambda:None;r.bounded=lambda:None;r.state=lambda:bad or s
            route=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+path,post_data_json=body),sent=False,blocked=False)
            route.continue_=lambda:setattr(route,'sent',True);route.abort=lambda:setattr(route,'blocked',True)
            with patch.object(d,'unchanged'):r.guard(route)
            return route,r
        route,_=guard('reentry',d.LOGOUT,{},'logout');self.assertTrue(route.sent)
        for path,stage in ((d.MOVE,'move'),(d.OPEN,'open'),(d.REWARD,'submit'),('/api/attack','combat')):
            route,r=guard('reentry',path,{},stage);self.assertTrue(route.blocked);self.assertFalse(route.sent)
        bad=d.copy(s);bad['world']['player']['name']='1707120701'
        route,_=guard('grant',d.LOGOUT,{},'logout',bad);self.assertTrue(route.blocked)

    def test_cleanup_refuses_changed_owner_without_config_or_post(self):
        r=object.__new__(d.Run);r.epoch=r.connection_epoch=EPOCH;r.budget=d.Budget();s=online();s['world']['player']['name']='arlen1707'
        r.state=lambda:s;r.opener=types.SimpleNamespace(open=lambda *a,**k:self.fail('No request under wrong owner'))
        with self.assertRaises(d.helper.HarnessFailure):r.cleanup()

    def test_canvas_planner_skips_actual_selection_regions_and_dom_overlays(self):
        # Real navigation and production pickAt implementations are the oracle;
        # the tool must choose a normal click that neither selector consumes.
        script = r"""
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
global.window=global;global.WorldNavigation=require('./web/navigation.js');
vm.runInThisContext(fs.readFileSync('./web/gameplay-ui.js','utf8'));
vm.runInThisContext(fs.readFileSync('./web/npc-ui.js','utf8'));
const N=WorldNavigation,origin={x:20,y:20},nav=new N.Navigation(64,64,new Uint8Array(4096));
const camera={x:800,y:-300},canvas={width:1280,height:820,getBoundingClientRect:()=>({left:80,top:30,width:640,height:410})};
let overlay=false;global.document={getElementById:()=>canvas,elementFromPoint:()=>overlay?{}:canvas};
global.worldPreview={live:{ready:true,epoch:5,collision:{status:'active'},pending:new Map(),motion:new Map([[0,{generation:0}]])},
 liveWorld:{map:'130',player:{entity_id:7}},sim:{player:{cell:origin,route:[],action:0}},nav,camera,
 screen(cell){const p=N.gridToWorld(cell.x,cell.y);return {x:p.x-camera.x,y:p.y-camera.y}}};
const world={entities:{},drops:{}};
global.gameplay=Object.assign(Object.create(GameplayUI.prototype),{world,v:worldPreview,generation:0,pos:key=>N.gridToWorld(...world.entities[key].cell),paint(){throw Error('Hit monster');},selectDrop(){throw Error('Hit drop');}});
global.npcUI=Object.assign(Object.create(NpcUI.prototype),{world,v:worldPreview,status(){throw Error('Hit NPC');},paint(){throw Error('Hit NPC');}});
const choose=eval(process.argv[1]),goal={x:26,y:20};
function verify(p){const b=canvas.getBoundingClientRect(),x=(p.click.x-b.left)*canvas.width/b.width+camera.x,y=(p.click.y-b.top)*canvas.height/b.height+camera.y;
 assert.deepEqual(N.worldToGrid(x,y),p.next);assert.equal(npcUI.pickAt(x,y),false);assert.equal(gameplay.pickAt(x,y),false);assert.ok(p.native.length<=7);}
const empty=choose(goal);verify(empty);assert.deepEqual(empty.next,goal);
for(const kind of [4,5]){world.entities={[''+kind+':1']:{kind,key:kind+':1',cell:[26,20]}};const p=choose(goal);verify(p);assert.notDeepEqual(p.next,goal);}
world.entities={};world.drops={1:{id:1,cell:[26,20]}};verify(choose(goal));
world.drops={};overlay=true;assert.throws(()=>choose(goal),/unoccupied/);overlay=false;
worldPreview.live.pending.set(0,{});assert.equal(choose(goal),null);
verify(choose({...goal,inFlight:true}));worldPreview.live.pending.set(1,{});assert.equal(choose({...goal,inFlight:true}),null);
"""
        result=subprocess.run(['node','-e',script,d.CLICK_PLAN],cwd=_paths.ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_reused_plan_keeps_existing_pending_nuance(self):
        self.assertIs(d.PLAN,d.walk.PLAN)


if __name__=='__main__':unittest.main()
