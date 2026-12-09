"""T615 offline synthetic counterexamples; never executes a game/browser/network."""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_quest2_return_submit_live as d


def state(map_name='023'):
    # Historical full PetView records are fixture material, not a live preimage.
    r=d.read(ROOT/'docs/evidence/t609-quest2-017-live-02/report.json')
    s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s.update(epoch=501,retry=0,last_event_id=100)
    w=s['world'];w['map']=map_name;w['combat']=dict(target=None,events=[])
    w['player'].update(level=11,gold=282481,hp=46,max_hp=46,cell=[220,66])
    w['player']['stats'][10]=w['player']['stats'][12]=46
    w['inventory']['pocket']['13']=dict(slot=13,item=357,count=1,option=0,synergy=0,duration=0)
    w['quests']=d.QUEST_BEFORE.copy();w['map_collision'].update(map=map_name,epoch=501)
    w['map_collision']['flags_b64']=base64.b64encode(bytes(65536)).decode()
    w['map_collision']['metadata_b64']=base64.b64encode(bytes(131072)).decode()
    s['latest'][0].update(cell=[220,66],target=[220,66],position_valid=True,position_requires_resync=False)
    s['latest'][0].pop('request_id',None);s['bridge_ms']=s['latest'][0]['received_ms']
    s['transport'].update(last_close=None,handoffs=[],zone_connections=1,manager_login_result=1)
    s['packet_counts']={'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,
        'manager:send:2':1,'manager:send:6':1,'zone:send:100':1,'zone:send:105':1,
        'zone:receive:101':1,'zone:receive:102':1,'zone:receive:103':6,'zone:receive:104':1,'zone:receive:67':1}
    s['transitions']=[];s['quest_action']=dict(operation=None,candidate=None)
    w['entities']={}
    if map_name=='017':
        w['player']['cell']=[113,87];s['latest'][0].update(cell=[113,87],target=[113,87])
        w['entities']['5:0']=dict(kind=5,id=0,key='5:0',resource=251,cell=[125,87],entry_generation=14)
        w['entity_generation']=14
    return s


def reference(s):return {k:deepcopy(s['world'][k]) for k in d.FIELDS}


def terminal(s,attempt=None):
    t=d.read(ROOT/'docs/evidence/t609-offline-final-state.json');t.update(epoch=s['epoch']+1,retry=s['retry'])
    t['transport']['last_close']=dict(epoch=attempt or s['epoch'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections'])
    return t


def gate(s,b1):
    a=deepcopy(s);a['epoch']+=1;target=d.GATES[s['world']['map']][2];a['world']['map']=target
    a['world']['map_collision'].update(map=target,epoch=a['epoch'],entry_generation=s['world']['map_collision']['entry_generation']+1)
    a['world']['player']['cell']=[30,80];a['latest'][0].update(cell=[30,80],target=[30,80])
    for k,n in {'zone:receive:176':1,'zone:receive:177':b1,'zone:receive:102':1,'zone:receive:104':1,
        'zone:receive:67':1,'zone:receive:103':6,'zone:send:105':1,'zone:send:100':b1,'zone:receive:101':b1}.items():
        a['packet_counts'][k]=a['packet_counts'].get(k,0)+n
    t=a['transport']
    if b1:
        old=t['zone_port'];t['zone_port']=20167 if old==20168 else 20168;t['zone_connections']+=1
        t['handoffs'].append(dict(from_port=old,to_port=t['zone_port'],received_ms=100+a['epoch'],authenticated_ms=101+a['epoch']))
    a['transitions'].append(dict(epoch=a['epoch'],from_map=s['world']['map'],to_map=target,new_zone_connection=bool(b1)))
    return a


def entry_events(s):
    p=s['world']['player'];return [dict(row,epoch=s['epoch']) for row in (
        dict(type='entry',map=s['world']['map'],cell=p['cell'],entity_id=p['entity_id']),
        dict(type='protocol',role='zone',direction='receive',opcode=102),
        dict(type='inventory',inventory=deepcopy(s['world']['inventory'])),
        dict(type='quests_state',quests=deepcopy(s['world']['quests']),complete=True))]


def bundle():
    s=state();t=terminal(s);sha='a'*64;commit='b'*40
    r=dict(tool='T613',status='passed',actual_game_server=True,real_browser=True,synthetic_events=False,
        source_commit=commit,source_sha256={},source_digest=d.digest({}),source_hashes_stable=True,
        protected_assets_verified=True,collection_confirmed=True,ended_offline=True,normal_close_verified=True,
        root_action_required=False,errors=[],terminal_state=t,close_identity=dict(public=501,attempt=501,zones=1,retry=0),
        steps=[dict(step='before_normal_close',state=s)],pickups=[dict(receipt=dict(status='confirmed'))])
    p=dict(report_sha256=sha,terminal_sha256=sha,source_commit=commit,full_other_assets_verified=True,collection_confirmed=True)
    return r,t,p,dict(report_sha=sha,terminal_sha=sha,source_commit=commit)


def run(out):
    a=argparse.Namespace(before_epoch=500,source_commit='a'*40,loaded_gateway_commit='a'*40,gateway_pid=123,
        root_lease_sha256='b'*64,offline_state_sha256='c'*64,leaf_source_commit='d'*40,
        leaf_report_sha256='e'*64,leaf_terminal_sha256='f'*64,leaf_proof_sha256='0'*64,saved_cells=[[220,66]])
    return d.Run(a,{},reference(state()),Path(out))


def preflight_inputs(out):
    # Entire success shape is SYNTHETIC unit data, never a root/live attestation.
    report,historical,proof,_=bundle();report['tool']='T618'
    historical['retry']=1;report['close_identity']['retry']=1;report['steps'][0]['state']['retry']=1
    fresh=deepcopy(historical);fresh['retry']=0;fresh['transport']['last_close']=None;fresh['packet_counts']={}
    a=argparse.Namespace(before_epoch=historical['epoch'],gateway_pid=123,exclusive_root_lease=True,
        source_commit='a'*40,loaded_gateway_commit='a'*40,source_digest=d.digest({}),leaf_source_commit=report['source_commit'])
    def save(name,value):
        path=Path(out)/(name+'.json');path.write_text(json.dumps(value))
        setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
    save('leaf_terminal',historical);save('leaf_report',report)
    proof.update(report_sha256=a.leaf_report_sha256,terminal_sha256=a.leaf_terminal_sha256)
    save('leaf_proof',proof);save('offline_state',fresh)
    save('root_lease',dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=a.source_commit,loaded_gateway_commit=a.source_commit,gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',purpose='T615 SYNTHETIC offline unit only',expected_end='test only'))
    return a,fresh,historical


def login_route():
    route=Mock();route.request.url=d.ORIGIN+d.LOGIN;route.request.method='POST'
    route.request.post_data_json=dict(select_character=True)
    return route


def login_page(r,route):
    r.page=Mock();r.observe=Mock()
    r.page.locator.return_value.click.side_effect=lambda:r.guard(route)
    response=Mock();response.value.status=200
    r.page.expect_response.return_value.__enter__=Mock(return_value=response)
    r.page.expect_response.return_value.__exit__=Mock(return_value=False)


def submitted():
    s=state('017');ref=reference(s);request_id='00000000-0000-4000-8000-000000000001'
    expected=dict(epoch=501,request_id=request_id,npc_key='5:0',expected_resource=251,revision=2,action='submit',
        expected=dict(quests=d.QUEST_BEFORE.copy(),gold=ref['player']['gold'],inventory=ref['inventory']))
    text=d._SUBMIT_TEXT
    op=dict(expected,quest=2,npc=0,status='confirmed',write_started=True,
        observed=dict(quest=dict(quest=2,state=2),dialog=dict(npc=0,text=text,text_encoding_valid=True,options=[],
        items=[dict(id=0,text=text,text_encoding_valid=True)]),consumed=[d.leaf_plan(ref)]))
    after=deepcopy(s);after['world']['inventory']=d.inventory_after(ref);after['world']['quests']=d.QUEST_AFTER.copy()
    after['quest_action']['operation']=op;after['last_event_id']=107
    p=d.leaf_plan(ref)
    rows=[dict(type='inventory_delta',slot=p['slot'],before=p['before'],item=p['after']),
        dict(type='quests_state',quests=d.QUEST_AFTER.copy(),complete=True),dict(type='quest_action',state=dict(operation=op))]
    # Match production: typed42/85 above, diagnostic metadata only for A7.
    rows += [dict(type='protocol',role='zone',direction='receive',opcode=167)]
    for k in (66,133,167):after['packet_counts']['zone:receive:'+str(k)]=s['packet_counts'].get('zone:receive:'+str(k),0)+1
    events=[dict(e,id=101+i,epoch=501) for i,e in enumerate(rows)]
    return s,after,expected,op,events


class ReturnSubmitTests(unittest.TestCase):
    def test_preflight_separates_historical_retry_close_from_fresh_gateway(self):
        with tempfile.TemporaryDirectory() as out:
            a,fresh,historical=preflight_inputs(out)
            with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                source,ref=d.preflight(a)
            self.assertEqual((historical['retry'],fresh['retry']),(1,0))
            self.assertIsNotNone(historical['transport']['last_close']);self.assertIsNone(fresh['transport']['last_close'])
            self.assertNotEqual(a.offline_state,a.leaf_terminal);self.assertNotEqual(a.offline_state_sha256,a.leaf_terminal_sha256)
            self.assertEqual(d.read(Path(a.leaf_terminal)),historical)
            self.assertEqual(a.saved_cells,[[220,66]]);self.assertEqual(ref['inventory']['pocket']['13']['item'],357)
            r=d.Run(a,source,ref,Path(out));r.fresh_gateway(fresh)
            self.assertEqual(r.report['input_bindings']['offline_state']['sha256'],a.offline_state_sha256)
            self.assertEqual((r.epoch,r.attempt,r.retry),(a.before_epoch+1,a.before_epoch+1,0))
            with self.assertRaises(AssertionError):r.fresh_gateway(historical)

    def test_preflight_rejects_history_retry_close_epoch_sha_and_lease_mismatch(self):
        for problem in ('history','retry','close','fresh_epoch','before_epoch','lease_history_sha','fresh_sha'):
            with self.subTest(problem=problem),tempfile.TemporaryDirectory() as out:
                a,fresh,historical=preflight_inputs(out)
                if problem=='history':fresh=historical
                if problem=='retry':fresh['retry']=1
                if problem=='close':fresh['transport']['last_close']=historical['transport']['last_close']
                if problem=='fresh_epoch':fresh['epoch']+=1
                if problem=='before_epoch':a.before_epoch+=1;fresh['epoch']+=1
                path=Path(a.offline_state);path.write_text(json.dumps(fresh));a.offline_state_sha256=d.sha(path)
                lease=d.read(Path(a.root_lease));lease['before_offline_epoch']=a.before_epoch
                lease['offline_state_sha256']=a.leaf_terminal_sha256 if problem=='lease_history_sha' else a.offline_state_sha256
                Path(a.root_lease).write_text(json.dumps(lease));a.root_lease_sha256=d.sha(Path(a.root_lease))
                if problem=='fresh_sha':a.offline_state_sha256='0'*64
                with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit),self.assertRaises(AssertionError):
                    d.preflight(a)

    def test_normal_actual_login_guard_accepts_fresh_with_only_volatile_changes(self):
        class StopAfterLogin(Exception):pass
        with tempfile.TemporaryDirectory() as out:
            a,fresh,_=preflight_inputs(out)
            with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                source,ref=d.preflight(a);r=d.Run(a,source,ref,Path(out));route=login_route();login_page(r,route)
                observed=deepcopy(fresh);observed['bridge_ms']+=10;observed['last_event_id']+=1
                r.state=Mock(return_value=observed);r.wait_auth=Mock(side_effect=StopAfterLogin)
                with self.assertRaises(StopAfterLogin):r.normal()
            route.continue_.assert_called_once();route.abort.assert_not_called()
            self.assertEqual(r.budget.counts,{d.LOGIN:1});self.assertTrue(r.owned)
            self.assertEqual(r.report['errors'],[]);self.assertEqual(r.report['requests'][0]['public_epoch'],a.before_epoch)
            self.assertEqual(r.report['steps'][0],dict(step='fresh_gateway',state=observed))
            self.assertEqual(d.read(Path(a.offline_state)),fresh)

    def test_normal_and_actual_guard_reject_history_and_nonvolatile_drift(self):
        for stage in ('normal','guard'):
            for problem in ('history','close','packet_counts'):
                with self.subTest(stage=stage,problem=problem),tempfile.TemporaryDirectory() as out:
                    a,fresh,historical=preflight_inputs(out)
                    with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                        source,ref=d.preflight(a);r=d.Run(a,source,ref,Path(out));route=login_route();login_page(r,route)
                        changed=deepcopy(fresh)
                        if problem=='history':changed=historical
                        if problem=='close':changed['transport']['last_close']=historical['transport']['last_close']
                        if problem=='packet_counts':changed['packet_counts']['zone:send:100']=1
                        r.state=Mock(return_value=changed);r.wait_auth=Mock()
                        if stage=='normal':
                            with self.assertRaises(AssertionError):r.normal()
                            r.observe.assert_not_called();r.page.locator.assert_not_called()
                        else:
                            # normal observes the valid file first; dispatch sees the changed state.
                            r.state.side_effect=[fresh,changed]
                            with self.assertRaises(AssertionError):r.normal()
                            route.abort.assert_called_once();self.assertTrue(r.budget.poisoned)
                        route.continue_.assert_not_called();r.wait_auth.assert_not_called()
                        self.assertFalse(r.owned);self.assertEqual(r.budget.counts,{})
                        self.assertEqual(r.report['requests'],[])

    def test_actual_login_guard_freezes_independent_offline_file_sha(self):
        with tempfile.TemporaryDirectory() as out:
            a,fresh,_=preflight_inputs(out)
            with patch.object(d,'hashes',return_value={}),patch.object(d,'head',return_value=a.source_commit):
                source,ref=d.preflight(a);r=d.Run(a,source,ref,Path(out));r.frozen()
                changed=deepcopy(fresh);changed['bridge_ms']+=1
                Path(a.offline_state).write_text(json.dumps(changed))
                # Volatile observations may change; the attested input bytes may not.
                r.state=Mock(return_value=fresh);r.before=fresh;r.armed=d.LOGIN;route=login_route();r.guard(route)
            route.abort.assert_called_once();route.continue_.assert_not_called()
            self.assertFalse(r.owned);self.assertEqual(r.budget.counts,{})
            self.assertTrue(r.budget.poisoned);self.assertEqual(r.report['errors'][0]['error']['message'],'Frozen root input changed')

    def test_actual_input_binding_dynamic_full_state_and_fail_closed(self):
        r,t,p,kw=bundle();ref,cells=d.leaf_reference(r,t,p,**kw)
        self.assertEqual((ref['player']['level'],ref['player']['hp'],ref['player']['gold']),(11,46,282481))
        self.assertEqual(cells,[[220,66]])
        for key in ('full_other_assets_verified','collection_confirmed','report_sha256','terminal_sha256','source_commit'):
            bad=deepcopy(p);bad[key]=False
            with self.assertRaises(AssertionError):d.leaf_reference(r,t,bad,**kw)
        for mutate in (lambda r:r.update(status='partial'),lambda r:r.update(collection_confirmed=False),
            lambda r:r['steps'][0]['state']['world']['inventory']['pocket'].pop('13'),
            lambda r:r['steps'][0]['state']['world']['quests'].update({'2':2}),
            lambda r:r['steps'].append(deepcopy(r['steps'][0])),lambda r:r['terminal_state'].update(epoch=999)):
            bad=deepcopy(r);mutate(bad)
            with self.assertRaises(AssertionError):d.leaf_reference(bad,t,p,**kw)
    def test_actual_npc_and_map_generations_are_independent(self):
        report=d.read(ROOT/'docs/evidence/t609-quest2-017-live-02/report.json')
        s=next(row['state'] for row in report['steps'] if row['step']=='near_current251')
        n=d.npc(s,near=True)
        self.assertEqual(n['entry_generation'],14)
        self.assertEqual(s['world']['map_collision']['entry_generation'],4)
        for bad_generation in (0,True,None,s['world']['entity_generation']+1):
            bad=deepcopy(s);bad['world']['entities'][n['key']]['entry_generation']=bad_generation
            with self.assertRaises(AssertionError):d.npc(bad,near=True)

    def test_pet_collection_tool_binding(self):
        r,t,p,kw=bundle()
        for tool in ('T618','T625','T627'):
            r['tool']=tool;d.leaf_reference(r,t,p,**kw)
        r['tool']='unknown'
        with self.assertRaises(AssertionError):d.leaf_reference(r,t,p,**kw)

    def test_reverse_gate_b0_b1_all_four_combinations_and_actual_auth(self):
        for one in (0,1):
            for two in (0,1):
                s=state();ref=reference(s);d.audit(s,moves=0,gates=0)
                for count,b1 in enumerate((one,two),1):
                    new=gate(s,b1);result=d.transition(s,new);d.audit(new,moves=0,gates=count);d.assets(ref,new,cross_entry=True)
                    self.assertEqual(result['b1'],b1);s=new
                self.assertEqual(s['world']['map'],'017');self.assertEqual(s['transport']['zone_connections'],1+one+two)
        s=state();new=gate(s,1);new['transport']['handoffs'][-1]['authenticated_ms']=0
        with self.assertRaises(AssertionError):d.transition(s,new)
        new=gate(s,0);new['packet_counts']['zone:send:100']+=1
        with self.assertRaises(AssertionError):d.transition(s,new)
    def test_reverse_metadata_101_102_holes_and_double_native_paths(self):
        for name,(attr,bounds,_) in d.GATES.items():
            s=state(name);c=s['world']['map_collision'];goal=[bounds[0],bounds[2]];start=[goal[0]+3,goal[1]+4]
            s['latest'][0].update(cell=start,target=start);meta=bytearray(131072);index=2*(goal[0]*256+goal[1])
            meta[index:index+2]=attr.to_bytes(2,'little');c['metadata_b64']=base64.b64encode(meta).decode()
            plan=d.navigation(s,goal,gate=attr);self.assertEqual(plan['target'],goal)
            self.assertLessEqual(len(plan['path']),17);self.assertLessEqual(len(plan['request_path_from_reported']),49)
            meta[index:index+2]=(102 if attr==101 else 101).to_bytes(2,'little');c['metadata_b64']=base64.b64encode(meta).decode()
            with self.assertRaises(subprocess.CalledProcessError):d.navigation(s,goal,gate=attr)
            with self.assertRaises(AssertionError):d.navigation(s,goal,gate=100)
    def test_npc_generation_near_and_current_id_not_navigation_goal(self):
        s=state('017');d.npc(s,near=True)
        for mutate in (lambda s:s['world']['entities']['5:0'].update(entry_generation=999),
            lambda s:s['world']['entities']['5:0'].update(id=2),lambda s:s['world']['entities'].clear(),
            lambda s:s['latest'][0].update(cell=[1,1],target=[1,1]),lambda s:s['world']['entities']['5:0'].update(resource=252)):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.npc(bad,near=True)
    def test_exact_first_numeric_stack_consumption_and_no_money_reward(self):
        s=state();ref=reference(s);ref['inventory']['pocket']['2'].update(item=357,count=4,option=7,synergy=9,duration=321)
        p=d.leaf_plan(ref);self.assertEqual(p['slot'],2);self.assertEqual(p['after'],dict(p['before'],count=3))
        inv=d.inventory_after(ref);self.assertEqual(inv['pocket']['13'],ref['inventory']['pocket']['13'])
        s['world']['inventory']=inv;s['world']['quests']=d.QUEST_AFTER.copy();d.assets(ref,s,stage='complete')
        s['world']['player']['gold']+=3000
        with self.assertRaises(AssertionError):d.assets(ref,s,stage='complete')
    def test_unknown_assets_hostile_zero_damage_and_growth_stop(self):
        s=state();ref=reference(s);d.assets(ref,s)
        for mutate in (lambda s:s['world']['player'].update(hp=45),lambda s:s['world']['player'].update(level=12),
            lambda s:s['world']['player']['stats'].__setitem__(1,99),lambda s:s['world']['inventory']['pocket']['0'].update(duration=0),
            lambda s:s['world']['combat']['events'].append(dict(source='4:7',target='3:'+str(s['world']['player']['entity_id']),damage=0)),
            lambda s:s['world']['pets']['1:0'].update(hp=1)):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.assets(ref,bad)
    def test_only_documented_unexposed_growth_cross_entry(self):
        s=state();ref=reference(s);ref['player'].update(experience=19,base_experience=10,next_experience=55,status=0)
        fields=d.assets(ref,s,cross_entry=True);self.assertEqual(set(fields),{'experience','base_experience','next_experience','status'})
        with self.assertRaises(AssertionError):d.assets(ref,s)
        ref['player']['free_points']+=1
        with self.assertRaises(AssertionError):d.assets(ref,s,cross_entry=True)
    def test_current_receipt_all_three_proofs_and_bounded_event_window(self):
        before,after,expected,op,events=submitted();self.assertEqual(d.receipt(after,expected),op)
        d.action_events(before,after,op,events+[dict(type='quests_state',id=999,epoch=501)])
        for mutate in (lambda s:s['quest_action']['operation'].update(status='rejected'),
            lambda s:s['quest_action']['operation'].update(prior_session=True),
            lambda s:s['quest_action']['operation']['observed'].update(quest=None),
            lambda s:s['quest_action']['operation']['observed'].update(consumed=[]),
            lambda s:s['quest_action']['operation']['observed']['dialog'].update(text='GP3000'),
            lambda s:s['world']['player'].update(gold=285481)):
            bad=deepcopy(after);mutate(bad)
            with self.assertRaises(AssertionError):d.receipt(bad,expected)
        for i in range(len(events)):
            with self.assertRaises(AssertionError):d.action_events(before,after,op,events[:i]+events[i+1:])
    def test_prior_history_cannot_supply_ack(self):
        before,after,expected,op,events=submitted();new=deepcopy(after);new['epoch']+=1
        new['quest_action']['operation']=dict(op,prior_session=True);d.prior_receipt(op,new)
        with self.assertRaises(AssertionError):d.receipt(new,expected)
        new['quest_action']['operation']['status']='unconfirmed'
        with self.assertRaises(AssertionError):d.prior_receipt(op,new)
    def test_one_submit_160_moves_forbidden_reopen_and_no_retry(self):
        b=d.Budget();claim=lambda p,body={}:b.claim(p,body,body)
        claim(d.LOGIN);claim(d.SELECT)
        for _ in range(160):claim(d.MOVE)
        claim(d.OPEN,dict(request_id='open'));claim(d.ACTION,dict(action='submit',request_id='submit'))
        with self.assertRaises(AssertionError):claim(d.OPEN,dict(request_id='second'))
        with self.assertRaises(AssertionError):claim(d.ACTION,dict(action='submit',request_id='retry'))
        claim(d.LOGOUT)
        for p in ('/api/pickup','/api/attack','/api/pets/summon',d.q.CHOICE):
            with self.assertRaises(AssertionError):d.expected_post(p,state(),501,{})
        b=d.Budget();claim(d.LOGIN);claim(d.SELECT)
        for _ in range(160):claim(d.MOVE)
        with self.assertRaises(AssertionError):claim(d.MOVE)
    def test_select_level_from_actual_baseline_and_completed_open_forbidden(self):
        s=state();s['phase']='selecting';s['character_selection']=dict(epoch=501,selection_id=10,characters=[dict(slot=2,name='1707120702',type=0,level=11)])
        self.assertEqual(d.expected_post(d.SELECT,s,501,{},level=11)['slot'],2)
        with self.assertRaises(AssertionError):d.expected_post(d.SELECT,s,501,{},level=10)
        s=state('017');s['world']['quests']=d.QUEST_AFTER.copy()
        with self.assertRaises(AssertionError):d.expected_post(d.OPEN,s,501,dict(request_id='00000000-0000-4000-8000-000000000001'))
    def test_entry_requires_actual66_68_43_and_initial_saved_segment(self):
        s=state()
        for missing in range(4):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.page=Mock();r.collect=Mock();r.view=Mock();r.shot=Mock();r.report['events']=entry_events(s);r.report['events'].pop(missing)
                with self.assertRaises(AssertionError):r.entry(s,initial=True)
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.collect=Mock();r.view=Mock();r.shot=Mock();r.report['events']=entry_events(s)
            r.entry(s,initial=True);self.assertFalse(r.entry_pending)
    def test_recovery_closes_attempt_not_public_and_never_reopens(self):
        for hops in ((0,0),(1,0),(0,1),(1,1)):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);s=gate(gate(state(),hops[0]),hops[1]);r.current_map='017';r.epoch=503;r.gates=2;r.entry_pending=False
                ref=reference(s);s['world']['inventory']=d.inventory_after(ref);s['world']['quests']=d.QUEST_AFTER.copy()
                r.reference=ref;r.consumption='complete';r.report['submit_receipt']=dict(request_id='current',status='confirmed')
                s['quest_action']['operation']=r.report['submit_receipt'];r.inspect=Mock(side_effect=lambda x:x)
                r.state=Mock(return_value=s);r.page=Mock();r.collect=Mock();r.entry=Mock();r.shot=Mock();r.panel=Mock()
                new=deepcopy(s);new.update(epoch=504,retry=1);new['world']['map_collision'].update(epoch=504,entry_generation=s['world']['map_collision']['entry_generation']+1)
                close=dict(epoch=501,complete=True,roles=['login','manager']+['zone']*(1+sum(hops)))
                new['transport'].update(last_close=close,handoffs=[],zone_connections=1);new['quest_action']['operation']=dict(r.report['submit_receipt'],prior_session=True)
                def resync(*args):r.armed=None;r.report['requests'].append(dict(path=d.RESYNC));return dict(resyncing=True,epoch=503)
                r.page.evaluate.side_effect=resync;r.wait_auth=Mock(return_value=(new,dict(extra_used=False)))
                r.recover();self.assertEqual(r.wait_auth.call_args.kwargs['origin_close'],close)
                self.assertEqual((r.attempt,r.epoch,r.retry),(504,504,1));r.page.evaluate.assert_called_once()
    def test_auth_single_extra_manager_and_required_complete_closes(self):
        s=state('017');s.update(epoch=505,retry=2);s['transport']['last_close']=dict(epoch=504,complete=True,roles=['login','manager'])
        origin=dict(epoch=501,complete=True,roles=['login','manager','zone','zone','zone'])
        events=[dict(type='login_status',epoch=504,id=1,stage='manager_auth',shape='valid',result=0),
            dict(type='phase',epoch=504,id=2,phase='reconnecting',reason='LoginRejected',retry=2),
            dict(type='login_status',epoch=505,id=3,stage='manager_auth',shape='valid',result=1)]
        closes={'501':origin,'504':s['transport']['last_close']}
        kw=dict(start_epoch=504,start_retry=1,origin_close=origin,goal='online',expected_map='017')
        self.assertTrue(d.auth_progress(s,events,deepcopy(closes),**kw)['extra_used'])
        other=deepcopy(s);other['world']['player']['name']='arlen1707'
        with self.assertRaises(AssertionError):d.auth_progress(other,events,deepcopy(closes),**kw)
        self.assertTrue(d.auth_progress(other,events,deepcopy(closes),expected_character='arlen1707',**kw)['accepted'])
        with self.assertRaises(AssertionError):d.auth_progress(s,events,deepcopy(closes),expected_character='arlen1707',**kw)
        for change in ('missing_origin','second_retry','wrong_map','business','missing_rejected_close'):
            ss=deepcopy(s);ee=deepcopy(events);cc=deepcopy(closes);kk=dict(kw)
            if change=='missing_origin':cc.pop('501')
            if change=='second_retry':kk['extra_available']=False
            if change=='wrong_map':ss['world']['map']='023'
            if change=='business':ee.append(dict(type='protocol',epoch=504,id=4,role='zone',direction='send',opcode=100))
            if change=='missing_rejected_close':cc.pop('504');ss['transport']['last_close']=None
            with self.assertRaises(AssertionError):d.auth_progress(ss,ee,cc,**kk)
        old=gate(gate(state(),1),1);old.update(phase='reconnecting',retry=1)
        self.assertFalse(d.auth_progress(old,[],{},**kw)['accepted'])
    def test_cleanup_current_attempt_chain_and_foreign_state_hold(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=gate(gate(state(),1),1);r.current_map='017';r.epoch=503;r.gates=2;r.owned=True
            r.budget.counts={d.LOGIN:1,d.SELECT:1};r.state=Mock(return_value=s);r.page=Mock()
            t=terminal(s,attempt=501);r.wait=Mock(return_value=t);r.cleanup()
            self.assertFalse(r.owned);self.assertEqual(r.report['close_identity']['attempt'],501)
            self.assertEqual(t['transport']['last_close']['roles'],['login','manager','zone','zone','zone'])
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state();s['world']['player']['name']='foreign';r.owned=True;r.state=Mock(return_value=s);r.page=Mock()
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()
    def test_true75_required_even_when_simulation_at_target(self):
        s=state();after=deepcopy(s);after['latest'][0].update(target=[221,66],request_id=1,received_ms=s['latest'][0]['received_ms']+1)
        result=dict(epoch=501,request_id=1)
        with self.assertRaises(AssertionError):d.movement(s,after,[221,66],result)
        after['packet_counts']['zone:receive:117']=1;d.movement(s,after,[221,66],result)
    def test_source_hashes_do_not_call_old_pins_or_old_cache_preimages(self):
        with patch.object(d.q,'hashes',side_effect=AssertionError('old pins')),patch.object(d.route_helpers,'hashes',side_effect=AssertionError('old pins')):
            source=d.hashes();self.assertIn('tests/browser/test_quest2_return_submit_live.py',source)
        self.assertNotIn('docs/evidence/t609-offline-final-state.json',source)

    def test_cancel_zero_post_and_hardrefresh_no_submit_replay(self):
        s=state('017');s['npc_session']=dict(pending=None,uncertain=False,dialog=dict(resource=251,npc=0,revision=1,text_encoding_valid=True,options=[dict(id=32)]))
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.page=Mock();r.inspect=Mock(side_effect=lambda v:v);r.state=Mock(return_value=s);r.panel=Mock();r.shot=Mock()
            r.preview(32,cancel=True);self.assertTrue(r.report['cancel_zero_POST']);self.assertEqual(r.report['requests'],[])
            r.page.locator.return_value.click.side_effect=lambda:r.report['requests'].append(dict(path=d.ACTION))
            with self.assertRaises(AssertionError):r.preview(32,cancel=True)
        for inject_post in (False,True):
            with tempfile.TemporaryDirectory() as out:
                r=run(out);r.page=Mock();r.inspect=Mock(side_effect=lambda v:v);r.state=Mock(return_value=s)
                r.collect=Mock();r.observe=Mock();r.view=Mock();r.panel=Mock();r.shot=Mock()
                if inject_post:
                    r.page.reload.side_effect=lambda **kw:r.report['requests'].append(dict(path=d.ACTION))
                    with self.assertRaises(AssertionError):r.refresh()
                else:
                    r.refresh();self.assertTrue(r.report['same_session_refresh_zero_POST']);self.assertEqual(r.report['requests'],[])
    def test_pending_consumption_never_allows_extra_quantity_or_nonleaf_changes(self):
        s=state();ref=reference(s);s['world']['inventory']=d.inventory_after(ref)
        d.assets(ref,s,stage='pending');s['world']['quests']=d.QUEST_AFTER.copy();d.assets(ref,s,stage='pending')
        s['world']['inventory']['pocket']['1']['count']-=1
        with self.assertRaises(AssertionError):d.assets(ref,s,stage='pending')
    def test_npc_goal_still_works_after80_route_moves_and_no_entity_is_invented(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);r.budget.counts={d.MOVE:85};r.page=Mock();s=state('017');s['world']['entities']={}
            r.inspect=Mock(side_effect=lambda v:v);r.state=Mock(return_value=s)
            def move(goal):
                self.assertEqual(goal,[125,87]);r.budget.counts[d.MOVE]+=1
                s['world']['entities']=state('017')['world']['entities']
            r.walk=Mock(side_effect=move);r.approach_npc();r.walk.assert_called_once()
    def test_t373_pet_entry_only96to99_full_record_and_same_entry_strict(self):
        s=state();ref=reference(s);row=s['world']['pets']['1:0'];raw=bytearray.fromhex(row['record_hex']);raw[96]^=1
        parsed=d.q.PetView.from_packet(b'\x67'+raw).public()
        s['world']['pets']['1:0']=dict(parsed['view'],generation=row['generation']+1,origin=parsed['origin'],
            projection_revision=parsed['revision'],provenance=parsed['provenance'],stats_current=parsed['stats_current'],
            record_hex=raw.hex(),raw_hash=parsed['origin']['raw_hash'])
        d.assets(ref,s,cross_entry=True)
        with self.assertRaises(AssertionError):d.assets(ref,s)
        s['world']['pets']['1:0']['hp']-=1
        with self.assertRaises(AssertionError):d.assets(ref,s,cross_entry=True)

    def test_dispatch_still_requires_complete_preimage_when_terminal_wait_allows_partial(self):
        with tempfile.TemporaryDirectory() as out:
            r=run(out);s=state('017');r.reference=reference(s);r.current_map='017';r.consumption='pending'
            r.before=deepcopy(s);r.armed=d.ACTION;r.frozen=Mock();r.inspect=Mock(side_effect=lambda v:v)
            s['world']['inventory']=d.inventory_after(r.reference);r.state=Mock(return_value=s)
            route=Mock();route.request.url=d.ORIGIN+d.ACTION;route.request.method='POST';route.request.post_data_json={}
            r.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called()
            self.assertEqual(r.report['requests'],[]);self.assertTrue(r.budget.poisoned)


class ActualReturnResumeTests(unittest.TestCase):
    def inputs(self):
        folder=ROOT/'docs/evidence'
        lr=folder/'t627-pet-cycle-actual01/report.json';lt=folder/'t627-offline-final-state-01.json';lp=folder/'t627-root-verification-01.json'
        r,t,p=(d.read(v) for v in (lr,lt,lp))
        reference,_=d.leaf_reference(r,t,p,report_sha=d.sha(lr),terminal_sha=d.sha(lt),source_commit=r['source_commit'])
        paths=[folder/v for v in ('t615-return-submit-actual01/report.json','t615-offline-final-state-01.json','t615-root-verification-01.json')]
        a=argparse.Namespace(leaf_report_sha256=d.sha(lr),resume_source_commit=d.read(paths[0])['source_commit'])
        for name,path in zip(d.RESUME_INPUTS,paths):setattr(a,name,str(path));setattr(a,name+'_sha256',d.sha(path))
        return reference,a

    def test_actual_submission_has_typed42_85_and_only_a7_diagnostic_metadata(self):
        r=d.read(ROOT/'docs/evidence/t615-return-submit-actual02/report.json')
        before=next(x['state'] for x in r['steps'] if x['step']=='before_submit')
        after=next(x['state'] for x in r['steps'] if x['step']=='before_owned_cleanup')
        body=next(x['body'] for x in r['requests'] if x['path']==d.ACTION);op=d.receipt(after,body)
        d.action_events(before,after,op,r['events'])
        current=[e for e in r['events'] if before['last_event_id']<e['id']<=after['last_event_id']]
        self.assertFalse(any(e['type']=='protocol' and e.get('direction')=='receive' and e.get('opcode') in (66,133) for e in current))
        for opcode in (66,133,167):
            broken=deepcopy(after);broken['packet_counts']['zone:receive:'+str(opcode)]+=1
            with self.assertRaises(AssertionError):d.action_events(before,broken,op,r['events'])
        for kind in ('inventory_delta','quests_state'):
            with self.assertRaises(AssertionError):d.action_events(before,after,op,[e for e in r['events'] if e['type']!=kind])

    def test_actual_blocked_npc_goal_uses_existing_bounded_approach(self):
        r=d.read(ROOT/'docs/evidence/t615-return-submit-actual01/report.json');s=r['steps'][-1]['state']
        flags=base64.b64decode(d.collision(s)['flags_b64']);self.assertEqual(flags[125*256+87]&7,7)
        with patch.object(d,'NAV',d.NAV.replace('if(v.approach){','if(false){')):
            with self.assertRaises(subprocess.CalledProcessError):d.navigation(s,[125,87])
        plan=d.navigation(s,[125,87]);self.assertEqual(plan['planning_cell'],[143,81]);self.assertNotEqual(plan['target'],[125,87])
        self.assertLessEqual(len(plan['path']),17)
        self.assertTrue(all(not(flags[x*256+y]&7) for x,y in plan['path']))

    def test_actual_failed_return_preserves_leaf_and_resumes_only_saved017(self):
        ref,a=self.inputs();before=d.sha(Path(a.resume_report));new,cells,t=d.route_resume(ref,a)
        self.assertEqual(new['inventory'],ref['inventory']);self.assertEqual(new['player']['gold'],1719915)
        self.assertEqual(t['epoch'],240);self.assertIn([143,81],cells)
        self.assertEqual(d.sha(Path(a.resume_report)),before)
        self.assertEqual(d.input_names(a),(*d.FROZEN_INPUTS,*d.RESUME_INPUTS))
        self.assertEqual(d.input_names(argparse.Namespace()),d.FROZEN_INPUTS)

    def test_resume_rejects_changed_assets_unknown_result_or_prior_npc_write(self):
        ref,a=self.inputs();original={getattr(a,k):d.read(Path(getattr(a,k))) for k in d.RESUME_INPUTS}
        for kind in ('asset','unknown','npc','proof','leaf_binding','terminal'):
            values=deepcopy(original);r=values[a.resume_report];proof=values[a.resume_proof]
            if kind=='asset':
                state=next(x['state'] for x in r['steps'] if x['step']=='before_owned_cleanup')
                state['world']['inventory']['pocket']['12']['count']=2;proof['baseline_state_sha256']=d.digest(state)
            elif kind=='unknown':r['unresolved_result']=True
            elif kind=='npc':r['requests'].insert(-1,dict(path=d.OPEN))
            elif kind=='proof':proof['normal_close']=False
            elif kind=='leaf_binding':proof['original_leaf_report_sha256']='0'*64
            else:values[a.resume_terminal]['retry']=1
            with self.subTest(kind=kind),patch.object(d,'read',side_effect=lambda path:values[str(path)]):
                with self.assertRaises(AssertionError):d.route_resume(ref,a)


if __name__=='__main__':unittest.main()
