"""T436 offline guards and cleanup. Fixtures never represent real execution."""
import _paths
import ast
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import time
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t436_driver',_paths.ROOT/'tools/check_first_skill_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
PRIOR=json.loads((_paths.ROOT/d.PRIOR).read_text());EP=75


def online():
    w=d.copy(PRIOR['after_public']);w.pop('epoch')
    w['player'].update(entity_id=33,cell=[92,112]);w.update(combat={'target':None},entities={})
    w['map_collision']=dict(status='active',epoch=EP,map='057',width=256,height=256,flags_b64=base64.b64encode(bytes(65536)).decode())
    w['entities']['5:9']=dict(key='5:9',id=9,kind=5,resource=267,cell=[89,118],status=0)
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))}
    counts.update({f'manager:{direction}:{op}':1 for direction in ('send','receive') for op in (0,2,6)});counts['manager:receive:7']=1
    return dict(mode='standalone',epoch=EP,retry=0,connected=True,ready=True,phase='online',map='057',world=w,
        transport=dict(zone_connections=1),character_selection=None,packet_counts=counts,pending=None,
        latest=[dict(slot=0,cell=[92,112],target=[92,112],position_valid=True,position_requires_resync=False)],
        npc_capabilities={'267':dict(open=True,choices=[53,72,82,121,202])},npc_session=dict(pending=None,uncertain=False,dialog=None),
        skill_learning=dict(candidate=None,operation=None),skill_allocation_operation=None,skill_allocation_operations=[])


def waiting():
    s=online();s.update(phase='selecting',ready=False,world=None);s['transport']['zone_connections']=0
    third=dict(slot=2,name='1707120702',type=0,level=6,stats=[8569,0,0],status=0,status_time=17,pets=[])
    s['character_selection']=dict(epoch=EP,selection_id=8,status='waiting',characters=d.copy(PRIOR['protected_full_rows'])+[third],creation_operation=None,creation_previous=None)
    return s


def dialog(s,rid='menu-5',revision=5,choice=201):
    v=dict(npc=9,resource=267,request_id=rid,revision=revision,text='合法原菜单',text_encoding_valid=True,
        items=[dict(id=0,text='合法原菜单'),dict(id=choice,text='原选项')],options=[dict(id=choice,text='原选项')])
    s['npc_session']['dialog']=v
    return v


def intent(s):
    dlg=dialog(s)
    c=dict(epoch=EP,npc_key='5:9',expected_resource=267,revision=dlg['revision'],skill=1,
        expected=dict(gold=12000,skill_points=5,skills=[]),cost=dict(gold=3000,skill_points=0))
    s['skill_learning']['candidate']=c
    return dict({k:d.copy(v) for k,v in c.items() if k!='cost'},request_id='new-learning')


def learned():
    s=online();before=d.public(s,EP);body=intent(s)
    s['packet_counts'].update({'zone:send:166':5,'zone:receive:167':5});counts=d.copy(s['packet_counts'])
    s['world']['player']['gold']=9000;s['world']['skills']=[d.copy(d.LEARNED)]
    op=dict(kind='learn_skill',request_id=body['request_id'],skill=1,expected=d.copy(body['expected']),status='confirmed',
        observed=dict(gold=9000,skill_points=5,skill=d.copy(d.LEARNED)),epoch=EP,npc_key='5:9',revision=5)
    s['skill_learning']=dict(candidate=None,operation=op);dialog(s,body['request_id'],6,1)
    for n in (70,190,73,167):s['packet_counts'][f'zone:receive:{n}']=counts.get(f'zone:receive:{n}',0)+1
    s['packet_counts']['zone:send:166']=6
    return s,before,body,counts,op


def allocated():
    s,before,body,counts,op=learned();pre=d.public(s,EP);ac=d.copy(s['packet_counts'])
    ab=dict(epoch=EP,request_id='new-allocation',skill=1,points=3,expected=dict(level=0,allocated_sp=0,skill_points=5))
    aop=dict(ab,kind='allocate_skill_sp',status='confirmed',observed=dict(skill_points=2,result=dict(status=0,success=[d.copy(d.ALLOCATED)],failure=[])))
    s['world']['skills']=[d.copy(d.ALLOCATED)];s['world']['skill_points']=2
    s.update(skill_allocation_operation=aop,skill_allocation_operations=[aop]);s['packet_counts']['zone:send:72']=1
    for n in (71,70):s['packet_counts'][f'zone:receive:{n}']=ac.get(f'zone:receive:{n}',0)+1
    return s,pre,ab,ac,aop


def report():
    s,before,body,counts,op=learned();a,pre,ab,ac,aop=allocated()
    requests=[dict(path=p,body={}) for p in (d.LOGIN,d.SELECT,d.OPEN,*([d.CHOOSE]*4),d.LEARN,d.ALLOCATE,d.LOGOUT)]
    for row,choice in zip(requests[3:7],d.CHOICES):row['body']=dict(choice=choice)
    requests[7]['body']=body;requests[8]['body']=ab
    return dict(tool='T436',mode='run',status='observed',actual_game_server=True,synthetic_events=False,errors=[],ended_offline=True,
        source_hashes_stable=True,assets_stable=True,learn_cancel_zero_post=True,allocation_cancel_zero_post=True,
        protected_full_rows=d.copy(PRIOR['protected_full_rows']),prior_report_sha256=d.PRIOR_SHA,
        entry_public=before,learned_public=pre,after_public=d.public(a,EP),closes=[dict(epoch=EP,complete=True,roles=['login','manager','zone'])],
        requests=requests,learning_intent=body,allocation_intent=ab,npc=d.npc_target(s),learning_dialog=dict(revision=5),
        learning_counts_before=counts,learning_packet_counts=s['packet_counts'],packet_counts=a['packet_counts'],
        learning_evidence=s,learning_receipt=op,allocation_receipt=aop,allocation_counts_before=ac)


def budget():
    b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT);b.claim(d.OPEN)
    for c in d.CHOICES:b.claim(d.CHOOSE,c)
    return b


def run_fixture(s=None):
    s=online() if s is None else s
    r=object.__new__(d.Run);r.args=types.SimpleNamespace(mode='run',run_report_sha256=None);r.stage='learn';r.owned=True;r.epoch=EP
    r.actor=33;r.static=set();r.source={};r.head='head';r.prior=PRIOR;r.run_file=None;r.budget=budget()
    r.baseline=d.public(online(),EP);r.settled=None;r.inflight=None;r.entry_counts=d.copy(online()['packet_counts'])
    r.npc=d.npc_target(s);r.dialog=d.copy(s['npc_session']['dialog']);r.last_id='menu-5'
    r.frozen_candidate=d.copy(s['skill_learning']['candidate'])
    r.report=dict(errors=[],requests=[],closes=[],assets={},learn_cancel_zero_post=True,allocation_cancel_zero_post=True,status='running')
    r.save=lambda:None;r.bounded=lambda:None;r.state=lambda:s
    return r


def guard(r,s,path,body,stage):
    r.state=lambda:s;r.stage=stage
    route=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+path,post_data_json=body),sent=0,blocked=0)
    route.continue_=lambda:setattr(route,'sent',route.sent+1);route.abort=lambda:setattr(route,'blocked',route.blocked+1)
    with patch.object(d,'unchanged'):r.guard(route)
    return route


class FirstSkillDriverTests(unittest.TestCase):
    def test_budget_exact_path_and_no_retry_after_unknown(self):
        b=budget();b.claim(d.LEARN)
        for p in (d.LEARN,d.ALLOCATE,d.OPEN,d.SELECT,d.LOGIN,'/api/starter-reward/claim','/api/move','/api/attack'):
            with self.assertRaises(d.helper.HarnessFailure,msg=p):b.claim(p)
        b.learn_confirmed=True;b.claim(d.ALLOCATE)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.ALLOCATE)
        b.claim(d.LOGOUT)
        with self.assertRaises(d.helper.HarnessFailure):b.claim(d.entry.CANCEL)
        for c in (72,201,202,True):
            b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT);b.claim(d.OPEN)
            with self.assertRaises(d.helper.HarnessFailure):b.claim(d.CHOOSE,c)
        for p in (d.OPEN,d.CHOOSE,d.LEARN,d.ALLOCATE):
            b=d.Budget('reentry');b.claim(d.LOGIN);b.claim(d.SELECT)
            with self.assertRaises(d.helper.HarnessFailure):b.claim(p,53)

    def test_network_allowlist(self):
        self.assertTrue(d.permitted('POST',d.ORIGIN+d.LEARN,set(),'learn',True,{}))
        for url,stage,body in ((d.ORIGIN+'/api/move','learn',{}),(d.ORIGIN+d.LEARN+'?retry=1','learn',{}),
            ('http://elsewhere/api/skills/learn','learn',{}),(d.ORIGIN+d.LEARN,'allocate',{}),(d.ORIGIN+d.LEARN,'learn',[])):
            self.assertFalse(d.permitted('POST',url,set(),stage,True,body))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.LOGIN,set(),'login',False,{'select_character':1}))
        self.assertFalse(d.permitted('GET',d.ORIGIN+'/api/private',{'/api/private'},'learn',True))

    def test_exact_current_hero_old_rows_and_epoch(self):
        s=waiting();self.assertEqual(d.growth.lobby(s,EP,PRIOR['protected_full_rows'])['slot'],2)
        for bad in ('old_pet','old_stats','wrong_hero','old_epoch'):
            v=d.copy(s)
            if bad=='old_pet':v['character_selection']['characters'][0]['pets'].pop()
            if bad=='old_stats':v['character_selection']['characters'][1]['stats'][0]=0
            if bad=='wrong_hero':v['character_selection']['characters'][2]['name']='1707120701'
            if bad=='old_epoch':v['epoch']-=1
            with self.assertRaises(d.helper.HarnessFailure):d.growth.lobby(v,EP,PRIOR['protected_full_rows'])
        for bad in ('name','type','level','free_points','epoch','ready','barrier','combat'):
            v=online()
            if bad=='name':v['world']['player']['name']='arlen1707'
            elif bad=='type':v['world']['player']['type']=False
            elif bad in ('level','free_points'):v['world']['player'][bad]+=1
            elif bad=='epoch':v['epoch']-=1
            elif bad=='ready':v['ready']=False
            elif bad=='barrier':v['world']['skills_snapshot_complete']=False
            else:v['world']['combat']['target']='4:1'
            with self.assertRaises(d.helper.HarnessFailure,msg=bad):d.public(v,EP)

    def test_saved_assets_compare_real_pet_fields_and_growth(self):
        v=d.public(online(),EP);d.endpoint(v,PRIOR['after_public'],'before',saved=True)
        for bad in ('gold','stats','inventory','pets','skills','sp','title','map'):
            x=d.copy(v)
            if bad=='gold':x['player']['gold']=9000
            elif bad=='stats':x['player']['stats'][1]+=1
            elif bad=='inventory':x['inventory']['pocket']['2']['count']-=1
            elif bad=='pets':next(iter(x['pets'].values()))['variant']=0
            elif bad=='skills':x['skills']=[d.LEARNED]
            elif bad=='sp':x['skill_points']=2
            elif bad=='title':x['player']['nickname']=0
            else:x['map']='130'
            with self.assertRaises(d.helper.HarnessFailure,msg=bad):d.endpoint(x,PRIOR['after_public'],'before',saved=True)
        x=d.copy(v);x['epoch']=PRIOR['after_public']['epoch']
        with self.assertRaises(d.helper.HarnessFailure):d.endpoint(x,PRIOR['after_public'],'before',saved=True)

    def test_npc_is_actual_dynamic_id_and_stationary_both_endpoints(self):
        s=online();self.assertEqual(d.npc_target(s)['id'],9)
        for change in ('absent','resource','id','key','far','target','resync','invalid','collision','blocked','pending'):
            x=d.copy(s)
            if change=='absent':x['world']['entities']={}
            elif change=='resource':x['world']['entities']['5:9']['resource']=383
            elif change=='id':x['world']['entities']['5:9']['id']=267
            elif change=='key':x['world']['entities']['5:9']['key']='5:1'
            elif change=='far':x['world']['entities']['5:9']['cell']=[150,150]
            elif change=='target':x['latest'][0]['target']=[93,112]
            elif change=='resync':x['latest'][0]['position_requires_resync']=True
            elif change=='invalid':x['latest'][0]['position_valid']=False
            elif change=='collision':x['world']['map_collision']['epoch']-=1
            elif change=='blocked':
                flags=bytearray(65536);flags[92*256+112]=1;x['world']['map_collision']['flags_b64']=base64.b64encode(flags).decode()
            else:x['pending']={}
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.npc_target(x)

    def test_menu_current_id_revision_and_candidate_cost(self):
        s=online();intent(s);n=d.npc_target(s)
        dlg=d.menu(s,n,'menu-5',after_revision=4,next_choice=201);d.candidate(s,n,dlg)
        for change in ('request','revision','duplicate','choice','encoding','cost','expected'):
            x=d.copy(s)
            if change=='request':x['npc_session']['dialog']['request_id']='old'
            elif change=='revision':x['npc_session']['dialog']['revision']=4
            elif change=='duplicate':x['npc_session']['dialog']['options']*=2
            elif change=='choice':x['npc_session']['dialog']['options'][0]['id']=202
            elif change=='encoding':x['npc_session']['dialog']['text_encoding_valid']=False
            elif change=='cost':x['skill_learning']['candidate']['cost']['gold']=1
            else:x['skill_learning']['candidate']['expected']['skills']=[d.LEARNED]
            with self.assertRaises(d.helper.HarnessFailure,msg=change):
                dl=d.menu(x,n,'menu-5',after_revision=4,next_choice=201);d.candidate(x,n,dl)

    def test_learning_requires_real_three_receipts_and_matching_a7(self):
        s,b,i,c,op=learned();n=d.npc_target(s);self.assertEqual(d.learning_confirmation(s,i,b,c,n)[0],op)
        for change in ('gold','sp','skill','growth','inventory','pending','old_id','old_epoch','prior','a7','46','be','49','double'):
            x=d.copy(s)
            if change=='gold':x['world']['player']['gold']=12000
            elif change=='sp':x['world']['skill_points']=2
            elif change=='skill':x['world']['skills']=[]
            elif change=='growth':x['world']['player']['stats'][1]+=1
            elif change=='inventory':x['world']['inventory']['pocket']['2']['count']-=1
            elif change=='pending':x['skill_learning']['operation']['status']='pending'
            elif change=='old_id':x['skill_learning']['operation']['request_id']='old'
            elif change=='old_epoch':x['skill_learning']['operation']['epoch']-=1
            elif change=='prior':x['skill_learning']['operation']['prior_session']=True
            elif change=='a7':x['npc_session']['dialog']['request_id']='old'
            elif change=='double':x['packet_counts']['zone:send:166']+=1
            else:x['packet_counts']['zone:receive:'+{'46':'70','be':'190','49':'73'}[change]]-=1
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.learning_confirmation(x,i,b,c,n)
        x=d.copy(s);x['npc_session']['dialog']['text']='成功';x['skill_learning']['operation']['status']='unconfirmed'
        with self.assertRaises(d.helper.HarnessFailure):d.learning_confirmation(x,i,b,c,n)

    def test_allocation_exact_level_sp_and_unique_receipts(self):
        s,b,i,c,op=allocated();self.assertEqual(d.allocation_confirmation(s,i,b,c),op)
        for change in ('gp','sp','level','allocated','other_assets','receipt','history','47','46','48'):
            x=d.copy(s)
            if change=='gp':x['world']['player']['gold']=12000
            elif change=='sp':x['world']['skill_points']=5
            elif change=='level':x['world']['skills'][0]['level']=0
            elif change=='allocated':x['world']['skills'][0]['allocated_sp']=4
            elif change=='other_assets':x['world']['quests']={'1':{}}
            elif change=='receipt':x['skill_allocation_operation']['status']='unconfirmed'
            elif change=='history':x['skill_allocation_operations']=[]
            else:x['packet_counts'][{'47':'zone:receive:71','46':'zone:receive:70','48':'zone:send:72'}[change]]-=1
            with self.assertRaises((d.helper.HarnessFailure,ValueError),msg=change):d.allocation_confirmation(x,i,b,c)

    def test_guard_single_learning_exact_body_cancel_and_unknown_block(self):
        for change in (None,'cancel','cost','epoch','revision','skills','extra'):
            s=online();i=intent(s);r=run_fixture(s)
            if change=='cancel':r.report['learn_cancel_zero_post']=False
            elif change=='cost':i['cost']={'gold':1}
            elif change=='epoch':i['epoch']-=1
            elif change=='revision':i['revision']-=1
            elif change=='skills':i['expected']['skills']=[d.LEARNED]
            elif change=='extra':i['extra']=1
            q=guard(r,s,d.LEARN,i,'learn');self.assertEqual(q.sent,int(change is None),change)
            if change is None:
                self.assertEqual(r.report['learning_intent'],i)
                self.assertEqual(guard(r,s,d.LEARN,i,'learn').sent,0)
                a=dict(epoch=EP,request_id='alloc',skill=1,points=3,expected=dict(level=0,allocated_sp=0,skill_points=5))
                self.assertEqual(guard(r,s,d.ALLOCATE,a,'allocate').sent,0)

    def test_allocation_guard_only_after_confirmed_learning_and_cancel(self):
        for change in (None,'unknown','cancel','points','stale','extra'):
            s,b,i,c,op=learned();r=run_fixture(s);r.settled=d.public(s,EP)
            r.budget.claim(d.LEARN);r.budget.learn_confirmed=True;r.report['learning_intent']=i
            body=dict(epoch=EP,request_id='alloc',skill=1,points=3,expected=dict(level=0,allocated_sp=0,skill_points=5))
            if change=='unknown':r.budget.learn_confirmed=False
            elif change=='cancel':r.report['allocation_cancel_zero_post']=False
            elif change=='points':body['points']=1
            elif change=='stale':body['expected']['skill_points']=4
            elif change=='extra':body['cost']=1
            self.assertEqual(guard(r,s,d.ALLOCATE,body,'allocate').sent,int(change is None),change)
            if change is None:
                self.assertEqual(r.report['allocation_intent'],body)
                self.assertEqual(guard(r,s,d.ALLOCATE,body,'allocate').sent,0)

    def test_cancel_ignores_passive_receives_but_not_business_send(self):
        s=online();before=d.business_counts(s)
        s['packet_counts']['zone:receive:106']=5;s['packet_counts']['zone:send:None']=10
        self.assertEqual(d.business_counts(s),before)
        s['packet_counts']['zone:send:166']=1
        self.assertNotEqual(d.business_counts(s),before)

    def test_unknown_partial_state_is_saved_before_validation(self):
        s=online();intent(s);r=run_fixture(s);s['world']['player']['gold']=8999
        with self.assertRaises(d.helper.HarnessFailure):r.inspect(s)
        self.assertEqual(r.report['latest_partial_public']['player']['gold'],8999)

    def test_inflight_only_known_partial_transition_and_no_growth(self):
        s,b,i,c,op=learned();v=d.public(s,EP);d.continuous(b,v,'learn')
        a,pre,ai,ac,aop=allocated();d.continuous(pre,d.public(a,EP),'allocate')
        for change in ('stats','cell','pets'):
            x=d.copy(v)
            if change=='stats':x['player']['stats'][1]+=1
            elif change=='cell':x['player']['cell'][0]+=1
            else:next(iter(x['pets'].values()))['hp']-=1
            with self.assertRaises(d.helper.HarnessFailure):d.continuous(b,x,'learn')
        s=online();intent(s);r=run_fixture(s);s['packet_counts']['zone:receive:184']=1
        with self.assertRaises(d.helper.HarnessFailure):r.inspect(s)

    def test_packet_budget_allows_only_original_menu_and48(self):
        s,_,_,_,_=allocated();b=budget();b.claim(d.LEARN);b.learn_confirmed=True;b.claim(d.ALLOCATE);d.audit(s,b,ready=True)
        for op in ('114','187','166','72','3'):
            x=d.copy(s);key='zone:send:'+op;x['packet_counts'][key]=x['packet_counts'].get(key,0)+1
            with self.assertRaises(d.helper.HarnessFailure):d.audit(x,b,ready=True)
        x=d.copy(s);x['packet_counts']['zone:receive:74']=0
        with self.assertRaises(d.helper.HarnessFailure):d.audit(x,b,ready=True)

    def test_prior_only_full_success_run_and_pinned_sha(self):
        r=report();self.assertEqual(d.prior_run(r,PRIOR),r['after_public'])
        for change in ('tool','mode','status','synthetic','cancel','close','prior','receipt','budget','oldhero'):
            x=d.copy(r)
            if change=='tool':x['tool']='T429'
            elif change=='mode':x['mode']='reentry'
            elif change=='status':x['status']='failed'
            elif change=='synthetic':x['synthetic_events']=True
            elif change=='cancel':x['learn_cancel_zero_post']=False
            elif change=='close':x['closes']=[]
            elif change=='prior':x['prior_report_sha256']='0'*64
            elif change=='receipt':x['allocation_receipt']['status']='unconfirmed'
            elif change=='budget':x['requests'].insert(7,d.copy(x['requests'][7]))
            else:x['protected_full_rows'][0]['name']='wrong'
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.prior_run(x,PRIOR)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve()/'run.json';raw=json.dumps(r).encode();p.write_bytes(raw);sha=hashlib.sha256(raw).hexdigest()
            d.read_run(p,sha,PRIOR)
            with self.assertRaises(d.helper.HarnessFailure):d.read_run(p,'0'*64,PRIOR)
            p.write_bytes(raw+b' ')
            with self.assertRaises(d.helper.HarnessFailure):d.read_run(p,sha,PRIOR)

    def test_failure_cleanup_uses_independent_budget_and_no_second_business(self):
        s=online();intent(s);r=run_fixture(s);r.browser=r.playwright=None;r.opener=object();r.end=0;r.remaining=0
        r.normal=lambda:(_ for _ in ()).throw(d.helper.HarnessFailure('unknown'))
        def cleanup(opener,read,epoch,budget,record):
            self.assertEqual(r.remaining,8);self.assertGreater(r.end,time.monotonic()+30)
            self.assertEqual(epoch,EP);budget.claim(d.LOGOUT);record(d.LOGOUT)
            return dict(epoch=EP,complete=True,roles=['login','manager','zone'])
        with patch.object(d.entry,'cleanup_owned',side_effect=cleanup),patch.object(d,'unchanged'),patch('builtins.print'):
            self.assertEqual(r.execute(),1)
        self.assertTrue(r.report['ended_offline']);self.assertEqual([q['path'] for q in r.report['requests']],[d.LOGOUT])
        self.assertNotIn(d.LEARN,r.budget.used);self.assertNotIn(d.ALLOCATE,r.budget.used)

    def test_cleanup_changed_epoch_never_posts(self):
        s=online();s['epoch']+=1
        with self.assertRaises(d.helper.HarnessFailure):d.entry.cleanup_owned(None,lambda:s,EP,d.Budget(),lambda p:self.fail('POST'))

    def test_inline_browser_expressions_are_syntactically_valid(self):
        tree=ast.parse((_paths.ROOT/d.OWN[0]).read_text());expressions=[]
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in ('evaluate','wait_for_function') and n.args and isinstance(n.args[0],ast.Constant):
                expressions.append(n.args[0].value)
        code='for(const s of '+json.dumps(expressions)+'){new Function("return ("+s+")")} console.log('+str(len(expressions))+')'
        result=subprocess.run(['node','-e',code],capture_output=True,text=True,check=True)
        self.assertGreater(int(result.stdout),10)


if __name__=='__main__':unittest.main()
