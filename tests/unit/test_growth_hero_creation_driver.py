"""T410 offline boundary tests. No real browser/API/SQL/process/cache activity."""
import _paths
import importlib.util
import json
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t410_driver',_paths.ROOT/'tools/check_growth_hero_creation.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
ID=dict(epoch=59,selection_id=61)
REQUEST=dict(ID,slot=2,type=0,head=8569,attributes=d.ATTRIBUTES,name=d.NEW['name'],request_id='01234567-89ab-4cde-8fab-0123456789ab')


def waiting(prepared=False,listed=False):
    counts={f'manager:{direction}:{op}':n for direction in ('send','receive') for op,n in ((0,1),(2,2 if listed else 1),(3,int(prepared or listed)),(5,int(listed)))}
    counts['manager:receive:7']=1
    result={k:REQUEST[k] for k in ('epoch','selection_id','request_id','slot','type','head','name')}
    result.update(status='created_unverified',listed=True,sent=True,phase='completed',active=False)
    return dict(mode='standalone',phase='selecting',epoch=59,retry=0,connected=True,ready=False,world=None,latest=[],packet_counts=counts,
        transport=dict(zone_connections=0,manager_login_result=1),character_selection=dict(epoch=59,selection_id=62 if listed else 61,status='waiting',
        characters=[dict(row,stats=[1,2,3],status=0,status_time=0,pets=[]) for row in d.OLD+([d.NEW] if listed else [])],
        creation_operation=None,creation_previous=None,creation_unavailable=False,creation_last_result=result if listed else None,
        creation_templates=dict(status='ready',templates=d.copy(d.creation.prepare.TEMPLATES)) if prepared else None))


class Reply:
    def __init__(self,path,body):self.status=200;self.path=path;self.body=json.dumps(body).encode()
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def geturl(self):return d.ORIGIN+self.path
    def read(self,n):return self.body[:n]


class Opener:
    def __init__(self):self.posts=[]
    def open(self,request,timeout):
        if isinstance(request,str):return Reply('/api/config',dict(token='MEMORY_ONLY'))
        self.posts.append(request);return Reply(request.full_url.removeprefix(d.ORIGIN),{})


class CreationDriverTests(unittest.TestCase):
    def test_exact_two_old_rows_then_exact_three_preserves_full_old_rows(self):
        before=waiting();old=d.copy(before['character_selection']['characters'])
        self.assertEqual(d.lobby(before,59),ID)
        after=waiting(listed=True)
        self.assertEqual(d.lobby(after,59,old,request=REQUEST),dict(epoch=59,selection_id=62))
        d.audit(after,set(d.POSTS[:3]),listed=True)
        for change in ('status_time','stats','pets'):
            bad=d.copy(after)
            bad['character_selection']['characters'][1][change]={'status_time':1,'stats':[2,2,3],'pets':[dict(slot=0,resource=208)]}[change]
            with self.assertRaises(d.helper.HarnessFailure):d.lobby(bad,59,old,request=REQUEST)

    def guard(self,state,body=None,stage='create',identity=None):
        run=object.__new__(d.Run);run.stage=stage;run.owned=True;run.identity=identity or ID;run.epoch=59
        run.original=waiting()['character_selection']['characters'];run.request=None;run.prior_journal=None
        run.budget=d.Budget();run.budget.used=set(d.POSTS[:2]);run.static=set();run.source={};run.head='head'
        run.report=dict(errors=[],requests=[]);run.bounded=lambda:None;run.save=lambda:None;run.state=lambda:state
        run.post_record=lambda path:run.report['requests'].append(path)
        route=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+d.POSTS[2],post_data_json=body or d.copy(REQUEST)),sent=0,blocked=0)
        route.continue_=lambda:setattr(route,'sent',route.sent+1)
        route.abort=lambda:setattr(route,'blocked',route.blocked+1)
        with patch.object(d,'unchanged'),patch.object(d,'journal',return_value=None):run.guard(route)
        return run,route

    def test_normal_guard_sends_exact_creation_once(self):
        run,route=self.guard(waiting(prepared=True))
        self.assertEqual((route.sent,route.blocked),(1,0));self.assertEqual(run.request,REQUEST)
        with patch.object(d,'unchanged'),patch.object(d,'journal',return_value=None):run.guard(route)
        self.assertEqual(route.sent,1);self.assertEqual(route.blocked,1)

    def test_occupied_changed_duplicate_unknown_and_wrong_context_send_zero(self):
        cases=[]
        occupied=waiting(prepared=True);occupied['character_selection']['characters'].append(dict(d.NEW,stats=[0]*3,status=0,status_time=0,pets=[]));cases.append(occupied)
        changed=waiting(prepared=True);changed['character_selection']['characters'][0]['status_time']=1;cases.append(changed)
        duplicate=waiting(prepared=True);duplicate['character_selection']['characters'][1]['slot']=0;cases.append(duplicate)
        unknown=waiting(prepared=True);unknown['character_selection']['creation_previous']=dict(status='unconfirmed');cases.append(unknown)
        previous=waiting(prepared=True);previous['character_selection']['creation_last_result']=dict(status='unconfirmed');cases.append(previous)
        stale=waiting(prepared=True);stale['character_selection']['selection_id']+=1;cases.append(stale)
        retry=waiting(prepared=True);retry['retry']=1;cases.append(retry)
        missing02=waiting(prepared=True);missing02['packet_counts']['manager:receive:2']=0;cases.append(missing02)
        for state in cases:
            run,route=self.guard(state)
            self.assertEqual(route.sent,0);self.assertEqual(route.blocked,1);self.assertNotIn(d.POSTS[2],run.budget.used)
        for field,value in (('slot',1),('head',0),('epoch',58),('request_id','repeat'),('type',True),('name','arlen1707')):
            body=d.copy(REQUEST);body[field]=value
            self.assertEqual(self.guard(waiting(prepared=True),body)[1].sent,0)

    def test_exact_post_budget_and_unknown_cannot_select(self):
        budget=d.Budget()
        for path in d.POSTS[:3]:budget.claim(path)
        with self.assertRaises(d.helper.HarnessFailure):budget.claim(d.POSTS[3])
        budget.listed=True;budget.claim(d.POSTS[3]);budget.claim('/api/logout')
        for path in (*d.POSTS,d.CANCEL,'/api/player/allocate'):
            with self.assertRaises(d.helper.HarnessFailure):budget.claim(path)
        for path in ('/api/move','/api/npc/reward','/api/player/allocate','/api/characters/delete'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'create',True,{},ID))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.POSTS[2],set(),'select',True,REQUEST,ID))
        self.assertFalse(d.permitted('POST','http://example.com'+d.POSTS[2],set(),'create',True,REQUEST,ID))
        self.assertTrue(d.permitted('POST',d.ORIGIN+d.POSTS[3],set(),'select',True,dict(ID,slot=2,name=d.NEW['name']),ID))

    def test_unknown_cleanup_cancels_only_owned_lobby_once_and_refuses_replacement(self):
        state=waiting();state['character_selection']['creation_previous']=dict(status='unconfirmed')
        closed=dict(mode='standalone',phase='offline',epoch=60,retry=0,connected=False,ready=False,world=None,character_selection=None,
            transport=dict(zone_connections=0,last_close=dict(epoch=59,complete=True,roles=['login','manager'])))
        budget=d.Budget();opener=Opener();reads=iter([state,state,closed]);records=[]
        d.cleanup_owned(opener,lambda:next(reads),59,budget,records.append)
        self.assertEqual(records,[d.CANCEL]);self.assertEqual(len(opener.posts),1)
        self.assertEqual(json.loads(opener.posts[0].data),ID)
        with self.assertRaises(d.helper.HarnessFailure):d.cleanup_owned(opener,lambda:state,59,budget,records.append)
        replacement=d.copy(state);replacement['epoch']=60;reads=iter([state,replacement]);opener=Opener()
        with self.assertRaises(d.helper.HarnessFailure):d.cleanup_owned(opener,lambda:next(reads),59,d.Budget(),records.append)
        self.assertEqual(opener.posts,[])

    def test_initial_values_are_observed_without_assumed_coordinates_or_points(self):
        state=waiting(listed=True);state.update(phase='online',ready=True,character_selection=None)
        state['transport']['zone_connections']=1
        state['world']=dict(map='130',player=dict(name=d.NEW['name'],type=0,level=1,cell=[33,44],stats=[0]*14,free_points=7),
            inventory=dict(pocket={},equipment={}),pets={},skills=[],skill_points=3,quests=[],pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True,
            entities={'1:9':dict(kind=1,id=9,resource=1,cell=[34,44],name='DO_NOT_REPORT',private='DO_NOT_REPORT')})
        actual=d.public_assets(state,59)
        self.assertEqual(actual['player']['cell'],[33,44]);self.assertEqual(actual['player']['free_points'],7)
        self.assertNotIn('hp',actual['player'])
        self.assertEqual(d.visible_entities(state),[dict(kind=1,id=9,resource=1,cell=[34,44])])
        state['world']['skills_snapshot_complete']=False
        with self.assertRaises(d.helper.HarnessFailure):d.public_assets(state,59)


if __name__=='__main__':unittest.main()
