"""T1060 synthetic wire/state proofs and one-way driver failures; no live I/O."""
from copy import deepcopy
import itertools
import base64
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
import npc300_guidance_flow as d
from test_tree_handoff_flow import asset_state, gate_pair
from pet_view import PetView

TEXT = {'no_pass': [(0,'你没有废墟通行证或者友谊的信物'),(12,'友谊的信物？')],
        'pass': [(0,'这个地方是很危险的，要小心。'),(22,'立即出发')],
        'guidance': [(0,'你可以问沃普，他会告诉你的')]}


def dialog(branch, npc=3):
    items = TEXT[branch]
    return struct.pack('<BHB',0xa7,npc,len(items))+b''.join(
        struct.pack('<H',i)+t.encode('gb18030')+b'\0' for i,t in items)


def update(q,s):
    return struct.pack('<BHB',0x42,int(q),s)


def quests_packet(q):
    return struct.pack('<BH',0x43,len(q))+b''.join(struct.pack('<HB',int(k),v) for k,v in q.items())


def receipt_pair(action='check_passage', branch='no_pass', quests=None, order=None):
    expected = dict(quests={} if quests is None else quests, gold=10, inventory={'pocket':{},'equipment':{}})
    body = dict(epoch=4, request_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', npc_key='5:3',
                expected_resource=300, revision=2, action=action, expected=deepcopy(expected))
    targets = ({k:2 for k in ('165','167') if expected['quests'].get(k)==1} if branch=='pass' else
               ({'165':1} if branch=='guidance' and expected['quests'].get('165')!=1 else {}))
    packets = [*(update(k,v) for k,v in targets.items()),dialog(branch)] if order is None else order
    pure = d.GuidanceIntent(body['request_id'],action,expected,npc=3,sequence=10)
    pure.mark_write_started(sequence=11)
    for i,p in enumerate(packets,12):pure.observe(p,sequence=i)
    before = dict(epoch=4, entry_generation=8, bridge_ms=1000, packet_counts={'zone:send:105':1},
        world=dict(quests=deepcopy(expected['quests']),player={'gold':10},inventory=deepcopy(expected['inventory'])))
    op = dict(pure.public(),epoch=4,npc_key='5:3',revision=2,write_started=True)
    after = deepcopy(before);after.update(bridge_ms=1200,packet_counts={'zone:send:105':1,'zone:send:166':1},
                                         npc300_guidance={'operation':op})
    after['world']['quests'] = d.expected_quests(action,expected,branch)
    raw = [dict(epoch=4,received_ms=1100+i,data=p.hex()) for i,p in enumerate(packets)]
    return before,after,body,raw


def pet_projection(raw):
    parsed=PetView.from_packet(b'\x67'+raw).public()
    return dict(parsed['view'],generation=1,origin=parsed['origin'],
                projection_revision=parsed['revision'],provenance=parsed['provenance'],
                stats_current=parsed['stats_current'],record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())


def full_entry(character_profile='slot2-pocket6'):
    profile=d.character_profile_spec(character_profile)
    record = bytearray(106);record[:13] = profile.name.encode().ljust(13,b'\0');record[14:16]=(113).to_bytes(2,'little')
    record[16:18] = bytes([120,226]);record[18:20]=(profile.level or 20).to_bytes(2,'little')
    struct.pack_into('<14H',record,51,*([0]*10+[20,10,30,20]))
    wire = b'\x66'+struct.pack('<IH',10,1)+record+struct.pack('<HH',0,0)+b'\0\0\0'
    parsed = d.map_entry(wire,0)
    pets=[]
    for slot in range(profile.pets):
        raw=bytearray(120);raw[0]=1;raw[1]=slot;raw[2:4]=(208+slot).to_bytes(2,'little');pets.append(b'\x67'+raw)
    packets=[wire,*pets,b'\x68\0\0',quests_packet({'2':2,'165':255})]
    state=dict(epoch=4,bridge_ms=1200,world=dict(map='113',player=deepcopy(parsed['player']),
        inventory={'pocket':{},'equipment':{}},quests={'2':2,'165':255},
        pets={f'1:{i}':pet_projection(p[1:]) for i,p in enumerate(pets)}))
    return [dict(epoch=4,received_ms=1100+i,data=p.hex()) for i,p in enumerate(packets)],state


def ready_entry(character_profile):
    rows,s=full_entry(character_profile)
    s['world']['player'].update(hp=20,max_hp=30)
    s.update(packet_counts={'zone:send:100':1,'zone:send:105':1},latest=[{}],
             npc_session={'pending':None,'uncertain':False})
    s['world'].update(map_collision={'flags_b64':base64.b64encode(bytes(65536)).decode()},
                      combat={'events':[]},skills=[],skill_points=0,
                      initial_sections={'0x44':{}},synthesis_techniques=[])
    return rows,s


def flow_mock(raw='unused', **kwargs):
    x=Mock(spec=d.OwnedSession);x.page=Mock();x.report={'requests':[]};x.save=Mock()
    flow=d.Npc300GuidanceFlow(x.page,x,x.report,raw_path=raw,**({'entry_offset':0}|kwargs))
    return flow,x


class Npc300FlowTests(unittest.TestCase):
    def test_full66_67_68_43_and_exact_nonvital_fields(self):
        rows,s=full_entry();proof=d.entry_proof(rows,s)
        self.assertEqual(proof['pets67'],6);self.assertEqual(proof['quests43'],s['world']['quests'])
        for key in ('gold','experience','free_points','nickname','appearance','guild','effects','cell','entity_id'):
            with self.subTest(key=key):
                bad=deepcopy(s);bad['world']['player'][key]='different'
                with self.assertRaises(AssertionError):d.entry_proof(rows,bad)

    def test_missing_duplicate_truncated_entry_packets_rejected(self):
        rows,s=full_entry()
        for opcode in ('66','67','68','43'):
            with self.subTest(opcode=opcode):
                row=next(r for r in rows if r['data'].startswith(opcode))
                for bad in ([r for r in rows if r is not row], rows+[row],
                            [dict(r,data=r['data'][:-2]) if r is row else r for r in rows]):
                    with self.assertRaises((AssertionError,ValueError,IndexError)):d.entry_proof(bad,s)
        bad=deepcopy(rows);bad[0]['epoch']=3
        with self.assertRaises(AssertionError):d.entry_proof(bad,s)

    def test_original66_only_bounded_passive_vitals_may_increase(self):
        rows,s=full_entry();s['world']['player']['stats'][10:12]=[25,15];d.entry_proof(rows,s)
        for index,value in ((10,19),(10,31),(11,9),(11,21),(0,1)):
            bad=deepcopy(s);bad['world']['player']['stats'][index]=value
            with self.assertRaises(AssertionError):d.entry_proof(rows,bad)

    def test_choice2_all_independent_states_and_every_evidence_order(self):
        for a,b in itertools.product((None,0,1,2,255),repeat=2):
            q={'7':255}|{k:v for k,v in [('165',a),('167',b)] if v is not None}
            for branch in ('pass','no_pass'):
                packets=[*(update(k,2) for k in ('165','167') if q.get(k)==1 and branch=='pass'),dialog(branch)]
                for order in itertools.permutations(packets):
                    before,after,body,raw=receipt_pair(branch=branch,quests=q,order=order)
                    self.assertEqual(d.receipt_proof(before,after,body,raw)['branch'],branch)

    def test_choice32_missing_active_restart_raw_states(self):
        for value in (None,*range(256)):
            q={} if value is None else {'165':value}
            packets=[] if value==1 else [update(165,1)]
            for order in itertools.permutations([*packets,dialog('guidance')]):
                a,b,c,r=receipt_pair('ask_guidance','guidance',q,order)
                op=d.receipt_proof(a,b,c,r)
                self.assertEqual(op['result'],'already_active' if value==1 else 'started' if value is None else 'restarted')

    def test_late_conflict_other_task_fake_branch_or_missing_evidence_fails(self):
        for case in ('missing42','missingA7','wrongnpc','late42','otherquest','43','old','future','doubleA7','extraSend','prior','fake','gold','item','extraQuest'):
            with self.subTest(case=case):
                a,b,c,r=receipt_pair(branch='pass',quests={'165':1,'167':1})
                if case=='missing42':r=r[1:]
                if case=='missingA7':r=r[:-1]
                if case=='wrongnpc':r[-1]['data']=dialog('pass',4).hex()
                if case=='late42':r.append(dict(epoch=4,received_ms=1199,data=update(165,1).hex()))
                if case=='otherquest':r.append(dict(epoch=4,received_ms=1199,data=update(170,2).hex()))
                if case=='43':r.append(dict(epoch=4,received_ms=1199,data=quests_packet(b['world']['quests']).hex()))
                if case=='old':r[0]['epoch']=3
                if case=='future':r[0]['received_ms']=1201
                if case=='doubleA7':r.append(r[-1])
                if case=='extraSend':b['packet_counts']['zone:send:166']=2
                if case=='prior':b['npc300_guidance']['operation']['prior_session']=True
                if case=='fake':b['npc300_guidance']['operation']['result']='started'
                if case=='gold':b['world']['player']['gold']=9
                if case=='item':b['world']['inventory']['pocket']['0']={}
                if case=='extraQuest':b['world']['quests']['200']=1
                with self.assertRaises((AssertionError,ValueError)):d.receipt_proof(a,b,c,r)

    def test_no_pass_and_already_active_never_accept_target42(self):
        for action,branch,q in [('check_passage','no_pass',{'165':1}),('ask_guidance','guidance',{'165':1})]:
            a,b,c,r=receipt_pair(action,branch,q)
            r.append(dict(epoch=4,received_ms=1199,data=update(165,2 if action=='check_passage' else 1).hex()))
            with self.assertRaises(AssertionError):d.receipt_proof(a,b,c,r)

    def test_history_exact_and_never_converted_to_current_ack(self):
        _,s,_,_=receipt_pair();op=deepcopy(s['npc300_guidance']['operation'])
        s['npc300_guidance']['operation']['prior_session']=True;d.historical_receipt(op,s)
        for key,value in [('status','confirmed'),('epoch',5),('persistence_verified',True)]:
            bad=deepcopy(s);bad['npc300_guidance']['operation'][key]=value
            with self.assertRaises(AssertionError):d.historical_receipt(op,bad)

    def test_all_route_gate_complete_chain_counts_arrival(self):
        for source in d.ROUTE:
            a,b=gate_pair(6);target=d.GATES[source][2];arrival=d.GATES[source][3]
            a['world']['map']=source;b['world']['map']=target;b['world']['player']['cell']=[arrival[0],arrival[2]]
            b['transitions'][0].update(from_map=source,to_map=target)
            self.assertEqual(d.transition_proof(a,b,arrival)['target'],target)
            for case in ('pet','43','b0','epoch','port','cell','entry'):
                bad=deepcopy(b)
                if case=='pet':bad['packet_counts']['zone:receive:103']=5
                if case=='43':bad['packet_counts']['zone:receive:67']=0
                if case=='b0':bad['packet_counts']['zone:receive:176']=0
                if case=='epoch':bad['epoch']+=1
                if case=='port':bad['transport']['zone_port']=20168
                if case=='cell':bad['world']['player']['cell']=[0,0]
                if case=='entry':bad['entry_generation']=a['entry_generation']
                with self.assertRaises(AssertionError):d.transition_proof(a,bad,arrival)

    def test_reuses_existing_navigation_and_raw_capture(self):
        self.assertIs(d.Npc300GuidanceFlow.walk,d.Flow.walk)
        self.assertIs(d.Npc300GuidanceFlow.raw_rows,d.HandoffFlow.raw_rows)
        self.assertEqual((d.MAX_MOVES,d.MAX_SECONDS),(140,1800))

    def test_constructor_requires_identical_owned_context(self):
        f,x=flow_mock();self.assertIs(f.x,x)
        with self.assertRaises(AssertionError):d.Npc300GuidanceFlow(Mock(),x,x.report,raw_path='unused',entry_offset=0)
        with self.assertRaises(AssertionError):d.Npc300GuidanceFlow(x.page,x,{},raw_path='unused',entry_offset=0)
        for kwargs in ({'entry_offset':-1},{'entry_offset':True},{'allow_pre_write_resync':1}):
            with self.assertRaises(AssertionError):flow_mock(**kwargs)

    def test_second_run_rejected_without_read_or_write(self):
        f,x=flow_mock();f.ran=True
        with self.assertRaisesRegex(AssertionError,'rerun'):f.run()
        x.state.assert_not_called();x.write.assert_not_called();x.close.assert_not_called()

    def test_missing_visible_npc_stops_without_historical_hint(self):
        f,x=flow_mock();f.idle=lambda:{'world':{'entities':{}}}
        with self.assertRaises(AssertionError):f.approach(300,32)
        x.page.evaluate.assert_not_called();x.write.assert_not_called()

    def test_pre_resync_authorization_map_stationary_and_attempt_guards(self):
        for case in ('default','map','stationary','attempted','menu'):
            f,x=flow_mock(allow_pre_write_resync=case!='default')
            s={'world':{'map':'113'},'latest':[dict(cell=[1,1],target=[2,1])], 'npc_session':{'dialog':None}}
            if case=='map':s['world']['map']='017'
            if case=='stationary':s['latest'][0]['target']=[1,1]
            if case=='attempted':f.used['check_passage']=True
            if case=='menu':s['npc_session']['dialog']={}
            f.check=lambda s:s;x.snapshot.return_value=s;x.npc300_boundary=Mock(return_value=True)
            with self.assertRaises(AssertionError):f.recover('pre_resync')
            x.write.assert_not_called()

    def test_protected_assets_only_proven_quests_normalized(self):
        f,x=flow_mock();a=asset_state();f.initial=f.previous=deepcopy(a);f.quest_expected={'2':2,'165':1}
        s=deepcopy(a);s['world']['quests']['165']=1
        # Isolate preflight shape from the actual complete asset comparator.
        def ready(s):
            s['npc_session']={'pending':None,'uncertain':False};s['packet_counts']={};s['latest']=[{}]
            s['world']['map_collision']={'flags_b64':__import__('base64').b64encode(bytes(65536)).decode()}
            s['world']['combat']={'events':[]};s['world']['pets']={}
            from pet_view import PetView
            import hashlib
            for i in range(6):
                raw=bytearray.fromhex(next(iter(a['world']['pets'].values()))['record_hex']);raw[1]=i
                parsed=PetView.from_packet(b'\x67'+raw).public()
                s['world']['pets'][f'1:{i}']=dict(parsed['view'],generation=1,origin=parsed['origin'],
                    projection_revision=parsed['revision'],provenance=parsed['provenance'],stats_current=parsed['stats_current'],
                    record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
            return s
        for q in (f.initial,f.previous,s):ready(q)
        with patch.object(d,'current'):
            f.check(s)
            bad=deepcopy(s);bad['world']['quests']['999']=1
            with self.assertRaisesRegex(AssertionError,'Unobserved'):f.check(bad)
            bad=deepcopy(s);bad['world']['player']['gold']=11
            with self.assertRaisesRegex(AssertionError,'Unclassified'):f.check(bad)
        self.assertNotIn('165',f.initial['world']['quests'])
        self.assertEqual(f.initial['world']['player']['gold'],10)

    def test_single_uncertain_confirm_attempt_persisted_no_retry_or_cleanup(self):
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'raw';raw.write_text('')
            f,x=flow_mock(raw);x.page.evaluate.return_value=True
            s={'world':{'map':'113'},'packet_counts':{}};x.snapshot.return_value=s
            f.check=lambda s:s;f.candidate=lambda s,a:{'action':a};f.preview=lambda c:None
            def fail(*args,**kwargs):
                self.assertTrue(f.used['check_passage']);self.assertTrue(x.report['npc300_attempts'][0]['attempted'])
                raise RuntimeError('confirmation uncertain')
            x.click.side_effect=fail
            with self.assertRaisesRegex(RuntimeError,'uncertain'):f.transact('check_passage')
            with self.assertRaisesRegex(AssertionError,'only once'):f.transact('check_passage')
            x.click.assert_called_once();x.close.assert_not_called();x.write.assert_not_called()

    def test_run_pass_stops_service_writes_and_returns111(self):
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'raw';raw.write_text('');f,x=flow_mock(raw)
            s={'world':{'map':'113'},'latest':[dict(cell=[1,1],target=[1,1])],'npc_session':{'dialog':None}}
            f.initialize=Mock(return_value=s);f.observe_300=Mock(return_value=s);f.approach=Mock(return_value=s);f.read_menu=Mock()
            f.transact=Mock(side_effect=lambda action:f.receipts.append({'branch':'pass'}))
            f.refresh=Mock();f.recover=Mock();f.cross_gate=Mock(return_value={'world':{'map':'111'}})
            self.assertEqual(f.run()['world']['map'],'111')
            f.read_menu.assert_called_once_with(300,1);f.transact.assert_called_once_with('check_passage')
            f.recover.assert_called_once_with('post_resync');x.close.assert_not_called()

    def test_context_and_total_budgets_stop_before_business(self):
        f,x=flow_mock();f.context=(4,'113')
        with patch.object(d,'current'):
            with self.assertRaisesRegex(AssertionError,'Unplanned'):
                f.check({'epoch':5,'world':{'map':'113'}})
        f.started-=1801
        with self.assertRaisesRegex(AssertionError,'budget'):f.check({})
        f.started=__import__('time').monotonic();f.moves=141
        with self.assertRaisesRegex(AssertionError,'budget'):f.check({})
        x.write.assert_not_called();x.click.assert_not_called()

    def test_run_without_pre_recovery_authorization_stops_before_read(self):
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'raw';raw.write_text('');f,x=flow_mock(raw)
            s={'world':{'map':'113'},'latest':[dict(cell=[1,1],target=[2,1])],'npc_session':{'dialog':None}}
            f.initialize=Mock(return_value=s);f.observe_300=Mock(return_value=s);f.approach=Mock(return_value=s);f.read_menu=Mock();f.recover=Mock()
            with self.assertRaisesRegex(AssertionError,'explicitly authorized'):f.run()
            f.read_menu.assert_not_called();f.recover.assert_not_called();x.close.assert_not_called()
            self.assertEqual(x.report['npc300_status'],'root_review_required')

    def test_observation_proof_is_exact_typed_bounded_and_frozen(self):
        proof=dict(map='113',resource=300,cell=[60,40],source_sha256='a'*64)
        f,x=flow_mock(npc300_observation=proof);proof['cell'][0]=200
        self.assertEqual(f.npc300_observation['cell'],[60,40])
        for bad in ({},[],True,dict(proof,resource=True),dict(proof,resource=283),dict(proof,map='111'),
                    dict(proof,cell=[-1,40]),dict(proof,cell=[256,40]),dict(proof,cell=[True,40]),
                    dict(proof,cell=(60,40)),dict(proof,cell=[60]),dict(proof,source_sha256='x'*64),
                    dict(proof,source_sha256='a'*63),dict(proof,extra='unexpected')):
            with self.subTest(proof=bad), self.assertRaises(AssertionError):flow_mock(npc300_observation=bad)
        x.write.assert_not_called();x.page.evaluate.assert_not_called()

    def observation_fixture(self, *, proof=True, actual=True, cell=None):
        config=dict(map='113',resource=300,cell=[60,40],source_sha256='a'*64)
        f,x=flow_mock(npc300_observation=config if proof else None)
        before=dict(epoch=4,packet_counts={},npc_session={'dialog':None},world=dict(map='113',entities={},
                    map_collision={'flags_b64':base64.b64encode(bytes(65536)).decode(),
                                   'metadata_b64':base64.b64encode(bytes(131072)).decode()}))
        after=deepcopy(before)
        if actual:after['world']['entities']['5:3']=dict(key='5:3',kind=5,id=3,resource=300,cell=cell or [60,40],status=0)
        f.idle=Mock(side_effect=[before,after]);x.page.evaluate.return_value={'synthetic_plan':True}
        def walk(**kwargs):f.moves+=3;return after
        f.walk=Mock(side_effect=walk)
        return f,x,before,after

    def test_without_proof_missing_npc_still_stops_without_any_navigation(self):
        f,x,_,_=self.observation_fixture(proof=False)
        with self.assertRaisesRegex(AssertionError,'no root-bound'):f.observe_300()
        f.walk.assert_not_called();x.page.evaluate.assert_not_called();x.click.assert_not_called()

    def test_already_visible_skips_observation_even_without_proof(self):
        f,x,b,a=self.observation_fixture(proof=False);f.idle=Mock(return_value=a)
        self.assertIs(f.observe_300(),a);f.walk.assert_not_called();x.page.evaluate.assert_not_called()
        self.assertFalse(f.observation_attempted)
        self.assertEqual(x.report['npc300_observations'][0]['status'],'skipped_already_visible')

    def test_current_config_observation_only_uses_shared_plan_and_actual_entity(self):
        f,x,b,a=self.observation_fixture();original=deepcopy(b)
        self.assertIs(f.observe_300(),a);f.walk.assert_called_once_with(goal=[60,47],limit=32)
        self.assertEqual(b,original);self.assertEqual(b['world']['entities'],{})
        self.assertEqual(x.report['npc300_observations'][0]['actual'],a['world']['entities']['5:3'])
        self.assertEqual(x.report['npc300_observations'][0]['status'],'actual_npc_observed')
        args=x.page.evaluate.call_args.args
        self.assertIn(d.PLAN,args[0]);self.assertIsNone(args[1]['gate'])
        x.click.assert_not_called();x.write.assert_not_called()

    def test_missing_mismatched_or_ambiguous_endpoint_retained_and_not_retried(self):
        for case in ('missing','mismatch','ambiguous','epoch','a6'):
            f,x,b,a=self.observation_fixture(actual=case!='missing',cell=[61,40] if case=='mismatch' else None)
            if case=='ambiguous':a['world']['entities']['5:4']=dict(a['world']['entities']['5:3'],id=4,key='5:4')
            if case=='epoch':a['epoch']=5
            if case=='a6':a['packet_counts']['zone:send:166']=1
            with self.subTest(case=case),self.assertRaises(AssertionError):f.observe_300()
            record=x.report['npc300_observations'][0]
            self.assertEqual(record['after'],a);self.assertEqual(record['status'],'root_review_required')
            f.idle=Mock(return_value=b)
            with self.assertRaisesRegex(AssertionError,'retried'):f.observe_300()
            f.walk.assert_called_once();x.click.assert_not_called()

    def test_observation_never_uses_gate_or_blocked_goal_or_unreachable_native_route(self):
        for case in ('gate','blocked','unreachable'):
            f,x,b,a=self.observation_fixture()
            if case=='gate':b['world']['map_collision']['metadata_b64']=base64.b64encode(struct.pack('<65536H',*([151]*65536))).decode()
            if case=='blocked':b['world']['map_collision']['flags_b64']=base64.b64encode(bytes([7])*65536).decode()
            if case=='unreachable':x.page.evaluate.return_value=None
            with self.subTest(case=case),self.assertRaisesRegex(AssertionError,'non-gate'):f.observe_300()
            f.walk.assert_not_called();x.write.assert_not_called()
            if case!='unreachable':x.page.evaluate.assert_not_called()
            else:self.assertEqual(x.page.evaluate.call_count,8)

    def test_observation_current_map_menu_and_remaining_budget_guards(self):
        for case in ('map','menu','attempt','budget'):
            f,x,b,a=self.observation_fixture()
            if case=='map':b['world']['map']='111'
            if case=='menu':b['npc_session']['dialog']={}
            if case=='attempt':f.used['check_passage']=True
            if case=='budget':f.moves=140
            with self.subTest(case=case),self.assertRaises(AssertionError):f.observe_300()
            f.walk.assert_not_called();x.page.evaluate.assert_not_called()
        f,x,b,a=self.observation_fixture();f.moves=138
        def walk(**kwargs):f.moves+=2;return a
        f.walk.side_effect=walk;f.observe_300()
        f.walk.assert_called_once_with(goal=[60,47],limit=2)

    def test_observation_and_final_approach_share_original32_move_allowance(self):
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'raw';raw.write_text('');f,x=flow_mock(raw)
            s={'world':{'map':'113'},'latest':[dict(cell=[1,1],target=[1,1])],'npc_session':{'dialog':None}}
            f.initialize=Mock(return_value=s)
            def observed():f.moves+=30;return s
            f.observe_300=Mock(side_effect=observed);f.approach=Mock(return_value=s);f.read_menu=Mock()
            f.transact=Mock(side_effect=lambda action:f.receipts.append({'branch':'pass'}))
            f.refresh=Mock();f.recover=Mock();f.cross_gate=Mock(return_value={'world':{'map':'111'}})
            f.run();f.approach.assert_called_once_with(300,2)

    def recovery_fixture(self, directory, *, close_attempt=1, stale=False, incomplete=False,
                         character_profile='slot2-pocket6'):
        # Synthetic public4 follows gates on GameClient attempt1. Actual existing
        # auth_progress verifies this root-owned attempt, not a fabricated ACK.
        from test_quest2_return_submit_live import auth_progress
        raw=Path(directory)/'raw';raw.write_text('');f,x=flow_mock(raw,character_profile=character_profile)
        f.check=lambda s:s;f.raw_proof=Mock();f.module_ready=Mock()
        before=dict(epoch=4,retry=0,entry_generation=8,last_event_id=20,
            mode='standalone',connected=True,ready=True,phase='online',
            latest=[dict(cell=[10,10],target=[10,10])],npc_session={'dialog':None},
            world=dict(map='113',player=dict(cell=[10,10],name=f.profile.name,type=0,entity_id=9),
                map_collision=dict(flags_b64=base64.b64encode(bytes(65536)).decode(),
                                   metadata_b64=base64.b64encode(bytes(131072)).decode())),
            transport=dict(zone_connections=3),packet_counts={})
        after=deepcopy(before);after.update(epoch=5,retry=1,entry_generation=9,last_event_id=30,
            packet_counts={'zone:send:100':1,'zone:send:105':1})
        after['transport']=dict(zone_connections=1,handoffs=[],manager_login_result=1,
            last_close=dict(epoch=close_attempt,complete=not incomplete,roles=['login','manager','zone','zone','zone']))
        original={'request_id':'synthetic-completed'};f.receipts=[original]
        after['npc300_guidance']={'operation':dict(original,prior_session=True)}
        observed=deepcopy(after)
        if stale:observed['entry_generation']-=1
        # origin_close is frozen from the root's independent attempt context.
        origin_close=dict(epoch=1,complete=True,roles=['login','manager','zone','zone','zone'])
        events=[dict(epoch=5,id=21,type='login_status',stage='manager_auth',shape='valid',result=1)]
        stages=[]
        def boundary(stage,b,a):
            stages.append(stage)
            if stage.endswith('_before'):
                self.assertEqual(b,before);self.assertEqual(a,before);return True
            proof=auth_progress(observed,events,{},start_epoch=5,start_retry=1,
                                origin_close=origin_close,expected_map='113',expected_character=f.profile.name)
            d.require(proof['accepted'] and observed==a,'Root accepted latest_state differs')
            return True
        x.npc300_boundary=Mock(side_effect=boundary)
        x.snapshot.return_value=before;x.wait.return_value=after
        x.page.evaluate.return_value={'status':'ok','path':[{'x':10,'y':10}]}
        x.write.side_effect=lambda *a,**k:x.report['requests'].append({'path':'/api/resync'})
        return f,x,before,after,stages

    def test_cross_gate_recovery_uses_trusted_attempt_not_public_epoch(self):
        with tempfile.TemporaryDirectory() as directory:
            f,x,b,a,stages=self.recovery_fixture(directory)
            self.assertIs(f.recover('post_resync'),a)
            self.assertNotEqual(b['epoch'],a['transport']['last_close']['epoch'])
            self.assertEqual(stages,['post_resync_before','post_resync'])
            f.raw_proof.assert_called_once();self.assertEqual(f.context,(5,'113'))
            self.assertEqual([r['path'] for r in x.report['requests']],['/api/resync'])

    def test_authorized_pre_write_recovery_also_preserves_attempt_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            f,x,b,a,stages=self.recovery_fixture(directory)
            f.allow_pre_write_resync=True;b['latest'][0]['target']=[11,10]
            entity=dict(key='5:3',kind=5,id=3,resource=300,cell=[12,10])
            with patch.object(d,'npc',return_value=entity):
                self.assertIs(f.recover('pre_resync'),a)
            self.assertEqual(stages,['pre_resync_before','pre_resync'])
            self.assertEqual(f.tracked,entity);self.assertTrue(f.used['pre_resync'])
            self.assertFalse(f.used['post_resync'])

    def test_wrong_attempt_incomplete_close_or_old_root_state_cannot_adopt(self):
        for changes in ({'close_attempt':4},{'incomplete':True},{'stale':True}):
            with self.subTest(changes=changes),tempfile.TemporaryDirectory() as directory:
                f,x,b,a,stages=self.recovery_fixture(directory,**changes)
                with self.assertRaises(AssertionError):f.recover('post_resync')
                self.assertIsNone(f.context);f.raw_proof.assert_not_called()
                self.assertEqual(stages,['post_resync_before','post_resync'])
                self.assertEqual([r['path'] for r in x.report['requests']],['/api/resync'])
                with self.assertRaisesRegex(AssertionError,'budget'):f.recover('post_resync')
                x.write.assert_called_once();x.close.assert_not_called()

    def test_recovery_without_trusted_root_boundary_stops_before_dispatch(self):
        f,x=flow_mock()
        with self.assertRaisesRegex(AssertionError,'trusted attempt'):f.recover('post_resync')
        x.snapshot.assert_not_called();x.write.assert_not_called()

    def test_flow_still_requires_complete_close_even_if_hook_approves(self):
        with tempfile.TemporaryDirectory() as directory:
            f,x,b,a,stages=self.recovery_fixture(directory)
            x.npc300_boundary=Mock(return_value=True)
            a['transport']['last_close']['roles'].pop()
            with self.assertRaisesRegex(AssertionError,'connection roles'):f.recover('post_resync')
            f.raw_proof.assert_not_called();self.assertIsNone(f.context)

    def test_run_no_pass_only_real_branch_permits12_and32(self):
        with tempfile.TemporaryDirectory() as out:
            raw=Path(out)/'raw';raw.write_text('');f,x=flow_mock(raw,allow_pre_write_resync=True)
            s={'world':{'map':'113'},'latest':[dict(cell=[1,1],target=[2,1])],'npc_session':{'dialog':None}}
            f.initialize=Mock(return_value=s);f.observe_300=Mock(return_value=s);f.approach=Mock(return_value=s);f.read_menu=Mock()
            f.transact=Mock(side_effect=lambda action:f.receipts.append({'branch':'no_pass' if action=='check_passage' else 'guidance'}))
            f.refresh=Mock();f.recover=Mock();f.cross_gate=Mock(return_value={'world':{'map':'111'}})
            f.run();self.assertEqual(f.read_menu.call_args_list,[((300,1),),((300,12),)])
            self.assertEqual([c.args[0] for c in f.transact.call_args_list],['check_passage','ask_guidance'])
            self.assertEqual([c.args[0] for c in f.recover.call_args_list],['pre_resync','post_resync'])


class Npc300ProfileTests(unittest.TestCase):
    def test_only_two_immutable_profiles_and_inherited_mode_identity(self):
        for name in d.CHARACTER_PROFILES:
            f,x=flow_mock(character_profile=name)
            self.assertEqual(f.mode['character'],(f.profile.slot,f.profile.name))
            self.assertTrue(f.mode['no_active_pets'])
            self.assertEqual(x.report['npc300_character_profile'],name)
            with self.assertRaises(AttributeError):f.profile.pets=9
        with self.assertRaises(TypeError):d.CHARACTER_PROFILES['custom']=d.CHARACTER_PROFILES['slot0-pocket8']
        for name in (None,0,True,{},'slot0','slot0-pocket6','slot2-pocket8'):
            with self.assertRaises(AssertionError):flow_mock(character_profile=name)

    def test_both_fresh_profiles_lock_raw_roster_and_audit_without_io(self):
        for name in d.CHARACTER_PROFILES:
            with self.subTest(profile=name),tempfile.TemporaryDirectory() as directory:
                rows,s=ready_entry(name);raw=Path(directory)/'raw'
                # The old epoch is deliberately outside this root-owned offset.
                prefix=json.dumps(dict(rows[0],epoch=3))+'\n'
                raw.write_text(prefix+''.join(json.dumps(r)+'\n' for r in rows))
                f,x=flow_mock(raw,character_profile=name,entry_offset=len(prefix.encode()))
                x.report['requests']=[dict(path='/api/characters/select',body=dict(
                    epoch=s['epoch'],slot=f.profile.slot,name=f.profile.name))]
                x.snapshot.return_value=s
                with patch.object(d,'current'):self.assertIs(f.initialize(),s)
                audit=x.report['npc300_roster_baseline']
                self.assertEqual(len(audit['records']),f.profile.pets)
                self.assertEqual(audit['records'],f.roster_baseline)
                self.assertEqual(audit['sha256'],hashlib.sha256(json.dumps(
                    audit['records'],sort_keys=True,separators=(',',':')).encode()).hexdigest())
                audit['records'].clear()
                self.assertEqual(len(f.roster_baseline),f.profile.pets)
                with self.assertRaisesRegex(AssertionError,'repeated'):f.initialize()
                x.write.assert_not_called();x.click.assert_not_called();x.close.assert_not_called()

    def test_slot0_same_entry_selection_and_preparation_writes_rejected(self):
        for case in ('slot','bool_slot','name','old_epoch','missing_epoch','no_selection','recall','53'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as directory:
                rows,s=ready_entry('slot0-pocket8');raw=Path(directory)/'raw'
                raw.write_text(''.join(json.dumps(r)+'\n' for r in rows))
                f,x=flow_mock(raw,character_profile='slot0-pocket8')
                body=dict(epoch=s['epoch'],slot=0,name='arlen1707')
                if case=='slot':body['slot']=2
                if case=='bool_slot':body['slot']=False
                if case=='name':body['name']='1707120702'
                if case=='old_epoch':body['epoch']-=1
                if case=='missing_epoch':body.pop('epoch')
                if case in ('recall','53'):s['packet_counts']['zone:send:'+('140' if case=='recall' else '83')]=1
                x.report['requests']=[] if case=='no_selection' else [dict(path='/api/characters/select',body=body)]
                x.snapshot.return_value=s
                with patch.object(d,'current'),self.assertRaises(AssertionError):f.initialize()
                self.assertIsNone(f.roster_baseline);x.write.assert_not_called()

    def test_slot0_owner_level_count_and_full_raw_rejections(self):
        for case in ('name','type','level199','level201','seven','nine','active','duplicate_key',
                     'missing67','duplicate67','extra67','truncated67','wrongraw','hash','old66'):
            with self.subTest(case=case):
                rows,s=full_entry('slot0-pocket8');pets=s['world']['pets'];owner=s['world']['player']
                if case=='name':owner['name']='1707120702'
                if case=='type':owner['type']=1
                if case=='level199':owner['level']=199
                if case=='level201':owner['level']=201
                if case=='seven':pets.pop('1:7');rows=[r for r in rows if r['data']!=full_entry('slot0-pocket8')[0][8]['data']]
                if case=='nine':pets['1:8']=deepcopy(pets['1:7']);rows.insert(9,deepcopy(rows[8]))
                if case=='active':pets['1:0']['storage']=0
                if case=='duplicate_key':pets['1:1']=deepcopy(pets['1:0'])
                if case=='missing67':rows.pop(1)
                if case in ('duplicate67','extra67'):rows.insert(2,deepcopy(rows[1]))
                if case=='truncated67':rows[1]['data']=rows[1]['data'][:-2]
                if case=='wrongraw':rows[1]['data']=rows[1]['data'][:-2]+'01'
                if case=='hash':pets['1:0']['raw_hash']='0'*64
                if case=='old66':rows[0]['epoch']-=1
                with self.assertRaises((AssertionError,ValueError)):d.entry_proof(rows,s,'slot0-pocket8')
        # A self-consistent wrong original66 must also fail the frozen profile.
        for offset,value in ((18,199),(18,201),(13,1)):
            rows,s=full_entry('slot0-pocket8');wire=bytearray.fromhex(rows[0]['data'])
            # owner record starts at offset7; type at13 and level at18.
            wire[7+offset]=value
            rows[0]['data']=wire.hex();s['world']['player']=d.map_entry(bytes(wire),0)['player']
            with self.assertRaises(AssertionError):d.entry_proof(rows,s,'slot0-pocket8')

    def test_locked_roster_rejects_self_consistent_changed_raw_across_entry(self):
        rows,s=full_entry('slot0-pocket8')
        baseline=d.entry_proof(rows,s,'slot0-pocket8')['roster_baseline']
        raw=bytearray.fromhex(s['world']['pets']['1:0']['record_hex']);raw[119]=1
        s['world']['pets']['1:0']=pet_projection(raw);rows[1]['data']=(b'\x67'+raw).hex()
        d.entry_proof(rows,s,'slot0-pocket8')
        with self.assertRaisesRegex(AssertionError,'locked'):
            d.entry_proof(rows,s,'slot0-pocket8',baseline)

    def test_locked_roster_only_explicit_new_entry_accepts_local_wire_fields(self):
        rows,s=full_entry('slot0-pocket8');baseline=d.entry_proof(rows,s,'slot0-pocket8')['roster_baseline']
        old_epoch=s['epoch'];s['epoch']+=1
        for row in rows:row['epoch']=s['epoch']
        raw=bytearray.fromhex(s['world']['pets']['1:0']['record_hex']);raw[96:100]=bytes.fromhex('781ef9bf')
        s['world']['pets']['1:0']=pet_projection(raw);rows[1]['data']=(b'\x67'+raw).hex()
        for baseline_epoch in (None,s['epoch']):
            with self.assertRaisesRegex(AssertionError,'locked'):
                d.entry_proof(rows,s,'slot0-pocket8',baseline,roster_baseline_epoch=baseline_epoch)
        result=d.entry_proof(rows,s,'slot0-pocket8',baseline,roster_baseline_epoch=old_epoch)
        self.assertEqual(result['roster_baseline']['1:0'],raw.hex())
        for offset in (0,1,31,92,95,104,119):
            changed=bytearray(raw);changed[offset]^=1
            roster=dict(result['roster_baseline']);roster['1:0']=changed.hex()
            try:accepted=d.locked_roster_matches(roster,baseline,s['epoch'],old_epoch)
            except ValueError:accepted=False
            self.assertFalse(accepted)
        with self.assertRaises(AssertionError):d.locked_roster_matches(result['roster_baseline'],baseline,s['epoch'],s['epoch']+1)

    def test_slot0_gate_count_and_locked_roster_not_after_derived(self):
        rows,s=full_entry('slot0-pocket8');baseline=d.entry_proof(rows,s,'slot0-pocket8')['roster_baseline']
        for source in d.ROUTE:
            a,b=gate_pair(8);arrival=d.GATES[source][3]
            a['world'].update(map=source,player=deepcopy(s['world']['player']),pets=deepcopy(s['world']['pets']))
            b['world'].update(map=d.GATES[source][2],player=deepcopy(s['world']['player']),pets=deepcopy(s['world']['pets']))
            b['world']['player']['cell']=[arrival[0],arrival[2]]
            b['transitions'][0].update(from_map=source,to_map=d.GATES[source][2])
            self.assertEqual(d.transition_proof(a,b,arrival,'slot0-pocket8',baseline)['pets67'],8)
            for count in (6,7,9):
                bad=deepcopy(b);bad['packet_counts']['zone:receive:103']=count
                with self.assertRaises(AssertionError):d.transition_proof(a,bad,arrival,'slot0-pocket8',baseline)
            bad=deepcopy(b);bad['world']['pets'].pop('1:7')
            with self.assertRaises(AssertionError):d.transition_proof(a,bad,arrival,'slot0-pocket8',baseline)

    def test_slot0_raw_proof_uses_profile_and_locked_roster(self):
        rows,s=full_entry('slot0-pocket8')
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)/'raw';raw.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            f,x=flow_mock(raw,character_profile='slot0-pocket8')
            f.roster_baseline=d.entry_proof(rows,s,'slot0-pocket8')['roster_baseline']
            f.raw_proof(0,s,entry=True)
            self.assertEqual(x.report['npc300_entries'][-1]['pets67'],8)
            f.roster_baseline['1:0']='00'*120
            with self.assertRaisesRegex(AssertionError,'locked'):f.raw_proof(0,s,entry=True)

    def test_strong_profile_preserves_harm_unknown_assets_and_pocket_timer_stops(self):
        rows,s=ready_entry('slot0-pocket8');f,x=flow_mock(character_profile='slot0-pocket8')
        f.initial=f.previous=deepcopy(s);f.quest_expected=deepcopy(s['world']['quests'])
        f.roster_baseline=d.entry_proof(rows,s,'slot0-pocket8')['roster_baseline']
        with patch.object(d,'current'):
            f.check(s)
            for case in ('hp','mp','combat','gold','experience','pocket_timer','active','level','pending'):
                with self.subTest(case=case):
                    bad=deepcopy(s);owner=bad['world']['player']
                    if case=='hp':owner['stats'][10]-=1;owner['hp']-=1
                    if case=='mp':owner['stats'][11]-=1
                    if case=='combat':bad['world']['combat']['events']=[{'damage':1}]
                    if case=='gold':owner['gold']+=1
                    if case=='experience':owner['experience']='999999'
                    if case=='pocket_timer':
                        raw=bytearray.fromhex(bad['world']['pets']['1:0']['record_hex']);raw[104]=1
                        bad['world']['pets']['1:0']=pet_projection(raw)
                    if case=='active':bad['world']['pets']['1:0']['storage']=0
                    if case=='level':owner['level']=201
                    if case=='pending':bad['npc_session']['pending']={"choice":2}
                    with self.assertRaises(AssertionError):f.check(bad)
        # Actual shared current guard, with only unrelated full-entry/motion setup stubbed.
        import test_map113_live as navigation
        for player in (dict(s['world']['player'],hp=0),dict(s['world']['player'],status=1)):
            bad=deepcopy(s);bad.update(connected=True,pending=None);bad['world']['player']=player
            with patch.object(navigation,'complete',return_value=True),self.assertRaisesRegex(AssertionError,'death'):
                f.check(bad)

    def test_slot0_cross_gate_attempt_recovery_and_wrong_attempt_stop(self):
        for close_attempt in (1,4):
            with tempfile.TemporaryDirectory() as directory:
                f,x,b,a,stages=Npc300FlowTests().recovery_fixture(
                    directory,character_profile='slot0-pocket8',close_attempt=close_attempt)
                if close_attempt==1:self.assertIs(f.recover('post_resync'),a)
                else:
                    with self.assertRaises(AssertionError):f.recover('post_resync')
                    f.raw_proof.assert_not_called()
                x.write.assert_called_once();x.close.assert_not_called()

    def test_slot0_current_branch_alone_controls_service_sequence(self):
        for branch in ('pass','no_pass'):
            with self.subTest(branch=branch),tempfile.TemporaryDirectory() as directory:
                raw=Path(directory)/'raw';raw.write_text('')
                f,x=flow_mock(raw,character_profile='slot0-pocket8')
                # Historical940 intentionally says nothing about the live mocked branch.
                s={'world':{'map':'113','inventory':{'pocket':{'0':{'item':940}}}},
                   'latest':[dict(cell=[1,1],target=[1,1])],'npc_session':{'dialog':None}}
                f.initialize=Mock(return_value=s);f.observe_300=Mock();f.approach=Mock(return_value=s)
                f.read_menu=Mock();f.transact=Mock(side_effect=lambda action:f.receipts.append(
                    {'branch':branch if action=='check_passage' else 'guidance'}))
                f.refresh=Mock();f.recover=Mock();f.cross_gate=Mock(return_value={'world':{'map':'111'}})
                self.assertEqual(f.run()['world']['map'],'111')
                self.assertEqual([c.args for c in f.read_menu.call_args_list],
                                 [(300,1)] if branch=='pass' else [(300,1),(300,12)])
                self.assertEqual([c.args[0] for c in f.transact.call_args_list],
                                 ['check_passage'] if branch=='pass' else ['check_passage','ask_guidance'])
                self.assertFalse(x.report['persistence_verified']);x.close.assert_not_called()


if __name__=='__main__':unittest.main()
