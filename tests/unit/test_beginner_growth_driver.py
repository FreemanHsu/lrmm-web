"""T415 offline boundary tests; no browser, real API, SQL, process or cache."""
import _paths
import importlib.util
import json
import types
import subprocess
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t415_driver',_paths.ROOT/'tools/check_beginner_growth.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
EPOCH=61
PRIOR=json.loads((_paths.ROOT/d.PRIOR).read_text())


def online():
    world=d.copy(PRIOR['entry_public']);world.pop('epoch');world['combat']={'target':None,'events':[]}
    world['entities']={'4:8':dict(key='4:8',kind=4,id=8,resource=1,level=1,hp=10,max_hp=10,status=0,cell=[70,129],received_ms=100)}
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70))}
    counts.update({f'manager:{direction}:{op}':1 for direction in ('send','receive') for op in (0,2,6)})
    counts['manager:receive:7']=1
    return dict(mode='standalone',epoch=EPOCH,retry=0,connected=True,ready=True,phase='online',map='130',world=world,
        transport=dict(zone_connections=1),character_selection=None,packet_counts=counts,pending=None,bridge_ms=200,last_event_id=20,
        latest=[dict(slot=0,generation=0,cell=[134,157],target=[134,157])],growth_operation=None,growth_operations=[])


def waiting():
    state=online();state.update(phase='selecting',ready=False,world=None)
    state['transport']['zone_connections']=0
    state['character_selection']=dict(epoch=EPOCH,selection_id=7,status='waiting',characters=d.copy(PRIOR['listed_full_rows']),
        creation_operation=None,creation_previous=None)
    return state


def intent(state):
    return dict(epoch=EPOCH,request_id='unique-power',attribute='power',expected={k:d.copy(state['world']['player'][k]) for k in ('level','free_points','stats')})


class DriverTests(unittest.TestCase):
    def run_guard(self,state,path,body,stage,run=None):
        if run is None:
            run=object.__new__(d.Run);run.stage=stage;run.owned=True;run.epoch=EPOCH;run.actor=22;run.static=set()
            run.source={};run.head='h';run.prior=PRIOR;run.budget=d.Budget();run.plan=None
            run.enemy=d.copy(online()['world']['entities']['4:8']);run.combat_end=float('inf');run.body=None
            run.report=dict(errors=[],requests=[]);run.bounded=lambda:None;run.save=lambda:None
            run.page=types.SimpleNamespace(locator=lambda _:types.SimpleNamespace(is_checked=lambda:False))
            run.event_read=lambda:[dict(type='player_growth',epoch=EPOCH,actor_kind=3,free_points=5)]
        run.state=lambda:state;run.stage=stage
        route=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+path,post_data_json=body),sent=0,blocked=0)
        route.continue_=lambda:setattr(route,'sent',route.sent+1)
        route.abort=lambda:setattr(route,'blocked',route.blocked+1)
        with patch.object(d,'unchanged'):run.guard(route)
        return run,route

    def test_fresh_complete_three_rows_only_selects_existing_slot_two(self):
        state=waiting();body=d.lobby(state,EPOCH,PRIOR['listed_full_rows'])
        self.assertEqual(body,dict(epoch=EPOCH,selection_id=7,slot=2,name='1707120702'))
        self.assertEqual(self.run_guard(state,d.SELECT,body,'select')[1].sent,1)
        for slot in (0,1):
            self.assertEqual(self.run_guard(state,d.SELECT,dict(body,slot=slot),'select')[1].sent,0)
        for change in ('old_assets','new_missing','missing02','old_epoch'):
            bad=d.copy(state)
            if change=='old_assets':bad['character_selection']['characters'][0]['pets']=[]
            if change=='new_missing':bad['character_selection']['characters'].pop()
            if change=='missing02':bad['packet_counts']['manager:receive:2']=0
            if change=='old_epoch':bad['epoch']-=1
            self.assertEqual(self.run_guard(bad,d.SELECT,body,'select')[1].sent,0)

    def test_wrong_owner_map_actor_retry_death_no4a_never_attack(self):
        body=dict(epoch=EPOCH,target='4:8',actor=3)
        self.assertEqual(self.run_guard(online(),d.ATTACK,body,'combat')[1].sent,1)
        for change in ('hero','map','actor','epoch','retry','dead','half','no4a','no_skills','no_quests'):
            state=online();p=state['world']['player']
            if change=='hero':p['name']='arlen1707'
            if change=='map':state['world']['map']='111'
            if change=='actor':p['entity_id']=23
            if change=='epoch':state['epoch']-=1
            if change=='retry':state['retry']=1
            if change in ('dead','half'):p['hp']=p['stats'][10]=0 if change=='dead' else 8
            if change=='no4a':state['packet_counts']['zone:receive:74']=0
            if change=='no_skills':state['world']['skills_snapshot_complete']=False
            if change=='no_quests':state['world']['quests_snapshot_complete']=False
            run,route=self.run_guard(state,d.ATTACK,body,'combat')
            self.assertEqual((route.sent,route.blocked),(0,1),change);self.assertNotIn(d.ATTACK,run.budget.used)

    def test_unknown_dangerous_changed_or_dead_target_never_attack(self):
        body=dict(epoch=EPOCH,target='4:8',actor=3)
        for field,value in (('kind',3),('resource',419),('level',4),('level',None),('hp',0),('status',1),('received_ms',99),('id',9)):
            state=online();state['world']['entities']['4:8'][field]=value
            self.assertEqual(self.run_guard(state,d.ATTACK,body,'combat')[1].sent,0,(field,value))
        state=online();state['world']['entities']={}
        self.assertEqual(self.run_guard(state,d.ATTACK,body,'combat')[1].sent,0)
        run,route=self.run_guard(online(),d.ATTACK,body,'combat')
        self.assertEqual(self.run_guard(online(),d.ATTACK,body,'combat',run)[1].sent,0)
        for actor in (0,1,2,True):self.assertEqual(self.run_guard(online(),d.ATTACK,dict(body,actor=actor),'combat')[1].sent,0)

    def test_positive_actual_expected_unique_allocation_only(self):
        state=online();state['world']['player']['free_points']=5;state['world']['player']['level']=2;body=intent(state)
        run,route=self.run_guard(state,d.ALLOCATE,body,'allocate');self.assertEqual(route.sent,1)
        self.assertEqual(self.run_guard(state,d.ALLOCATE,body,'allocate',run)[1].sent,0)
        for change in ('zero','combat','moving','old_receipt','wrong_expected','wrong_epoch','no_b8'):
            bad=d.copy(state);request=d.copy(body)
            if change=='zero':bad['world']['player']['free_points']=0
            if change=='combat':bad['world']['combat']['target']='4:8'
            if change=='moving':bad['pending']={'id':1}
            if change=='old_receipt':bad['growth_operation']=dict(prior_session=True,status='confirmed')
            if change=='wrong_expected':request['expected']['free_points']=6
            if change=='wrong_epoch':request['epoch']-=1
            fresh,_=self.run_guard(online(),d.STOP,dict(epoch=EPOCH),'stop')
            if change=='no_b8':fresh.event_read=lambda:[]
            self.assertEqual(self.run_guard(bad,d.ALLOCATE,request,'allocate',fresh)[1].sent,0,change)

    def test_receipt_requires_bc_p_minus_one_unique_bb_and_same_epoch(self):
        state=online();p=state['world']['player'];p['free_points']=5;p['level']=2;body=intent(state)
        p['free_points']=4;p['stats'][1]=7
        op=dict(body,kind='allocate_stat',status='confirmed',observed={k:d.copy(p[k]) for k in ('stats','free_points','budget')})
        state.update(growth_operation=op,growth_operations=[op]);state['packet_counts'].update({'zone:send:187':1,'zone:receive:188':1})
        self.assertEqual(d.confirmation(state,EPOCH,body,{}),op)
        for change in ('no_bc','double_bb','no_decrement','old_epoch','old_receipt','duplicate','world_diff'):
            bad=d.copy(state)
            if change=='no_bc':bad['packet_counts']['zone:receive:188']=0
            if change=='double_bb':bad['packet_counts']['zone:send:187']=2
            if change=='no_decrement':bad['world']['player']['free_points']=5
            if change=='old_epoch':bad['epoch']-=1
            if change=='old_receipt':bad['growth_operation']['prior_session']=True
            if change=='duplicate':bad['growth_operations'].append(d.copy(op))
            if change=='world_diff':bad['world']['player']['stats'][1]=8
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.confirmation(bad,EPOCH,body,{})

    def test_routes_and_wire_budgets_exclude_creation_skills_assets_and_cross_context(self):
        for path in ('/api/characters/create','/api/characters/templates','/api/skill/allocate','/api/pickup','/api/resync','/api/teleporter','/api/fault'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'combat',True,{}))
        self.assertFalse(d.permitted('GET',d.ORIGIN+'/api/state?x=1',set(),'combat',True))
        self.assertFalse(d.permitted('GET','http://elsewhere/api/state',set(),'combat',True))
        budget=d.Budget()
        for _ in range(d.MAX_MOVES):budget.claim(d.MOVE)
        with self.assertRaises(d.helper.HarnessFailure):budget.claim(d.MOVE)
        budget.claim(d.LOGOUT)
        for path in d.POSTS:
            with self.assertRaises(d.helper.HarnessFailure):budget.claim(path)
        for opcode in (5,72,74,129,136,187):
            state=online();state['packet_counts'][f'zone:send:{opcode}']=1
            with self.assertRaises(d.helper.HarnessFailure):d.audit(state,d.Budget(),ready=True)

    def test_plan_allows_only_own_inflight_http_guard_after_live_move_reserved_slot(self):
        js = """
const assert=require('node:assert/strict');
const p={cell:{x:1,y:1},route:[],action:null};
global.document={getElementById:()=>({width:500,height:500,getBoundingClientRect:()=>({left:0,top:0,width:500,height:500})})};
global.worldPreview={sim:{player:p},liveWorld:{map:'130',player:{entity_id:22}},
 live:{ready:true,epoch:3,collision:{status:'active'},pending:new Set([0]),motion:new Map([[0,{generation:0}]])},
 nav:{find:(a,b)=>({status:'ok',path:[a,{x:b.x,y:b.y}]}),findNative:(a,b)=>({status:'ok',path:[a,b]})},screen:()=>({x:10,y:10})};
const plan=PLAN;
assert.equal(plan({x:2,y:1}),null);
assert.equal(plan({x:2,y:1,inFlight:true}).actors[0].slot,0);
worldPreview.live.pending=new Set([1]);assert.equal(plan({x:2,y:1,inFlight:true}),null);
worldPreview.live.pending=new Set([0,1]);assert.equal(plan({x:2,y:1,inFlight:true}),null);
worldPreview.live.pending=new Set();p.route=[{}];assert.equal(plan({x:2,y:1,inFlight:true}),null);
""".replace('PLAN', '('+d.PLAN+')')
        subprocess.run(['node', '-e', js], check=True, capture_output=True, text=True)

    def test_normal_canvas_intent_matches_current_navigation_not_fabricated_coordinates(self):
        state=online();plan=dict(epoch=EPOCH,map='130',actor=22,origin={'x':134,'y':157},next={'x':130,'y':154},
            actors=[dict(slot=0,generation=0,target=[130,154])],native=[{},{}])
        run,_=self.run_guard(state,d.STOP,dict(epoch=EPOCH),'stop');run.plan=plan
        run.page.evaluate=lambda *_:plan
        body=dict(epoch=EPOCH,actors=plan['actors'])
        self.assertEqual(self.run_guard(state,d.MOVE,body,'move',run)[1].sent,1)
        for change in ('target','generation','old_epoch','new_origin','long_route'):
            fresh,_=self.run_guard(state,d.STOP,dict(epoch=EPOCH),'stop');fresh.plan=d.copy(plan);current=d.copy(plan);request=d.copy(body)
            if change=='target':request['actors'][0]['target']=[70,129]
            if change=='generation':request['actors'][0]['generation']=1
            if change=='old_epoch':request['epoch']-=1
            if change=='new_origin':current['origin']['x']-=1
            if change=='long_route':current['native']=[{}]*8
            fresh.page.evaluate=lambda *_,current=current:current
            self.assertEqual(self.run_guard(state,d.MOVE,request,'move',fresh)[1].sent,0,change)

    def test_cleanup_refuses_replacement_before_any_post(self):
        current=online();replacement=d.copy(current);replacement['epoch']+=1
        class Reply:
            status=200
            def __enter__(self):return self
            def __exit__(self,*_):pass
            def geturl(self):return d.ORIGIN+'/api/config'
            def read(self,_):return b'{"token":"IN_MEMORY_ONLY"}'
        calls=[]
        def open_request(request,timeout):calls.append(request);return Reply()
        reads=iter([current,replacement])
        with self.assertRaises(d.helper.HarnessFailure):d.entry.cleanup_owned(types.SimpleNamespace(open=open_request),lambda:next(reads),EPOCH,d.Budget(),lambda _:None)
        self.assertEqual(calls,[d.ORIGIN+'/api/config'])


if __name__=='__main__':unittest.main()
