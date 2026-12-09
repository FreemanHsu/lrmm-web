"""T998 offline archived625 replay + synthetic mutations; never live permission."""
import _paths
import ast
from copy import deepcopy
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_fireball_live as d
import owner_weaken_assets as assets


def archived():
    report=json.loads(gzip.decompress((_paths.ROOT/'docs/evidence/t990-observe01/report.json.gz').read_bytes()))
    return deepcopy(next(r['state'] for r in report['steps'] if r['step']=='fresh_entry'))


def fixture():
    s=archived()
    # New capability is explicitly SYNTHETIC: actual625 predates skill5 support.
    s['owner_snatcher_capability']=deepcopy(d.SNATCHER_PROFILE)
    owner=next(m for m in s['latest'] if m['slot']==0)
    s['world']['entities']={'4:23':dict(key='4:23',kind=4,id=23,resource=1,entry_generation=99,motion_revision=0,
        cell=[owner['cell'][0]+1,owner['cell'][1]],status=0,hp=17,max_hp=17)}
    return s


def result(s,*,damage=16,hp=None):
    before=deepcopy(s);after=deepcopy(s);after['bridge_ms']+=1000
    p=s['world']['player'];mp=p['stats'][11];hp=p['hp'] if hp is None else hp
    body=dict(epoch=s['epoch'],expected=dict(skill=5,level=7,mp=mp,target_motion_revision=s['world']['entities']['4:23']['motion_revision']),
              target={k:s['world']['entities']['4:23'][k] for k in ('key','resource','entry_generation')})
    after['world']['player']['stats'][11]-=80
    after['world']['player']['stats'][10]=after['world']['player']['hp']=hp
    after['world']['skill_operation']=dict(kind='owner_snatcher',epoch=s['epoch'],request_id='r1',skill=5,level=7,
        target=deepcopy(body['target']),expected=dict(mp=mp,cost=80,hp=p['hp'],max_hp=p['max_hp']),
        status='confirmed',mp_observed=True,success_observed=True,hp_observed=True,raw_result=1,damage=damage,hp_after=hp)
    packets=[struct.pack('<BBBH',0xbd,3,10,hp),struct.pack('<BBBH',0xbd,3,11,mp-80),
             struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,1,5,damage)]
    rows=[dict(epoch=s['epoch'],direction='receive',role='zone',data=b.hex()) for b in packets]
    return before,after,body,rows


def session(s):
    return SimpleNamespace(report=dict(requests=[],errors=[]),save=Mock(),page=Mock(),state=Mock(return_value=s),
                           snapshot=Mock(side_effect=lambda label,state=None:s if state is None else state),write=Mock())


class SnatcherLiveModeTests(unittest.TestCase):
    def test_actual625_is_only_historical_and_never_capability_authorization(self):
        s=archived();self.assertEqual(s['epoch'],625)
        with self.assertRaisesRegex(AssertionError,'profile7'):d.snatcher_scope(s,castable=True)
        s=fixture();d.snatcher_scope(s,castable=True)
        record=assets.check(s,s,s,prepared=True,skill=9)
        self.assertTrue(record['safe']);self.assertFalse(record['requires_root_review'])
        self.assertEqual(len(s['world']['pets']),8)
        self.assertEqual(d.snatcher_choose(s)['id'],23)

    def test_fresh_full_fixed_skill_balance_and_mp_gates(self):
        edits=[lambda s:s.update(connected=False),lambda s:s['world'].update(map='057'),
               lambda s:s['world']['player'].update(name='other'),lambda s:s['world']['player'].update(gold=1),
               lambda s:s['world'].update(skill_points=79),lambda s:s['world']['inventory']['pocket']['1'].update(count=93),
               lambda s:s['world']['inventory']['pocket']['1'].update(option=1),
               lambda s:s['world']['player']['stats'].__setitem__(11,79),
               lambda s:s['owner_snatcher_capability'].update(mp_cost=40),
               lambda s:s['owner_snatcher_capability'].update(level=7.0),
               lambda s:s['world']['skills'].append(dict(skill=5,level=7,allocated_sp=75))]
        for key in ('pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete','synthesis_techniques_complete'):
            edits.append(lambda s,key=key:s['world'].__setitem__(key,False))
        for skill in (5,9,10,29):
            edits.append(lambda s,skill=skill:next(r for r in s['world']['skills'] if r['skill']==skill).update(allocated_sp=0))
        for edit in edits:
            s=fixture();edit(s)
            with self.assertRaises(AssertionError):d.snatcher_scope(s,castable=True)
        for edit in (lambda s:s['world']['pets'].pop('0:2'),
                     lambda s:s['world']['pets']['0:2'].update(stats_current=False)):
            s=fixture();edit(s)
            with self.assertRaises(AssertionError):d.SnatcherFlow(session(s),s).check(s,'fresh')

    def test_only_stationary_current_monster_and_owner_no_motion_borrow(self):
        for edit in (lambda s:s['latest'][0].update(target=[1,1]),
                     lambda s:s['latest'][0].update(position_requires_resync=True),
                     lambda s:s['world']['entities']['4:23'].update(target=[256,1]),
                     lambda s:s['world']['entities']['4:23'].update(target=[255,255]),
                     lambda s:s['world']['entities']['4:23'].update(status=1),
                     lambda s:s['world']['entities']['4:23'].update(hp=1),
                     lambda s:s['world']['entities']['4:23'].update(entry_generation=0),
                     lambda s:s['world']['entities']['4:23'].update(cell=[255,255])):
            s=fixture();edit(s)
            with self.assertRaises(d.SnatcherStop):d.snatcher_choose(s)

    def test_entry_visibility_wait_is_read_only_bounded_and_checks_assets(self):
        empty=fixture();empty['world']['entities']={};ready=fixture()
        x=SimpleNamespace(page=Mock(),state=Mock(side_effect=[empty,ready]));flow=Mock()
        self.assertIs(d.snatcher_wait_visible(x,flow,empty),ready)
        self.assertEqual(x.page.wait_for_timeout.call_args_list,[((500,),),((500,),)])
        self.assertEqual(flow.check.call_count,2);self.assertEqual(flow.budget.call_count,2)
        x=SimpleNamespace(page=Mock(),state=Mock(return_value=empty));flow=Mock()
        with self.assertRaisesRegex(d.SnatcherStop,'20s read-only'):d.snatcher_wait_visible(x,flow,empty)
        self.assertEqual(x.state.call_count,40);self.assertEqual(flow.check.call_count,40)
        self.assertEqual(flow.budget.call_count,40)
        x=SimpleNamespace(page=Mock(),state=Mock(return_value=ready));flow=Mock()
        flow.check.side_effect=d.SnatcherStop('protected difference')
        with self.assertRaisesRegex(d.SnatcherStop,'protected difference'):d.snatcher_wait_visible(x,flow,empty)
        self.assertEqual(x.state.call_count,1)

    def test_waits_for_near_current_target_without_motion_or_old_identity(self):
        moving=fixture();moving['world']['entities']['4:23']['target']=[256,1]
        ready=fixture();ready['world']['entities']['4:23']['entry_generation']=100
        x=SimpleNamespace(page=Mock(),state=Mock(return_value=ready));flow=Mock()
        self.assertIs(d.snatcher_wait_stationary_target(x,flow,moving),ready)
        self.assertEqual(flow.check.call_count,1);self.assertEqual(flow.budget.call_count,1)
        x=SimpleNamespace(page=Mock(),state=Mock(return_value=moving));flow=Mock()
        self.assertIs(d.snatcher_wait_stationary_target(x,flow,moving),moving)
        self.assertEqual(x.state.call_count,40)
        far=fixture();far['world']['entities']['4:23']['cell']=[255,255]
        x=SimpleNamespace(page=Mock(),state=Mock());flow=Mock()
        self.assertIs(d.snatcher_wait_stationary_target(x,flow,far),far)
        x.state.assert_not_called()

    def test_three_independent_proofs_full_hp_damage0_and_any_arrival_order(self):
        import itertools
        for damage in (0,16,65535):
            a,b,body,rows=result(fixture(),damage=damage)
            for order in itertools.permutations(rows):
                proof=d.snatcher_receipt(b,a,body,'r1',order)
                self.assertTrue(proof['hp_observation']['cap_same_value'])
                self.assertFalse(proof['hp_observation']['causal_heal_amount_verified'])
                record=assets.check(a,a,b,prepared=True,skill=9,cast=True)
                self.assertEqual(d.snatcher_review_assets(record,proof),['owner:owner_cast_mp_requires_root_review'])
        for removed in range(3):
            a,b,body,rows=result(fixture())
            with self.assertRaises(AssertionError):d.snatcher_receipt(b,a,body,'r1',rows[:removed]+rows[removed+1:])

    def test_bc_updates_mp_but_never_supplies_hp_proof(self):
        a,b,body,rows=result(fixture());packet=bytearray(33);packet[:2]=b'\xbc\x03'
        packet[24:26]=(body['expected']['mp']-80).to_bytes(2,'little')
        bc=dict(rows[1],data=packet.hex())
        d.snatcher_receipt(b,a,body,'r1',[rows[0],bc,rows[2]])
        with self.assertRaises(AssertionError):d.snatcher_receipt(b,a,body,'r1',[bc,rows[2]])
        packet=bytearray.fromhex(rows[1]['data']);packet[3:5]=(body['expected']['mp']-79).to_bytes(2,'little')
        with self.assertRaises(AssertionError):d.snatcher_receipt(b,a,body,'r1',[rows[0],dict(rows[1],data=packet.hex()),rows[2]])

    def test_duplicate_wrong_epoch_target_redacted_or_receipt_rejected(self):
        a,b,body,rows=result(fixture())
        for altered in (rows+[rows[2]],[dict(r,epoch=624) for r in rows],
                        rows[:2]+[dict(rows[2],redactions=[dict(offset=6,length=2)])]):
            with self.assertRaises(AssertionError):d.snatcher_receipt(b,a,body,'r1',altered)
        for change in (dict(epoch=624),dict(request_id='old'),dict(level=6),dict(hp_after=1),dict(damage=15),dict(prior_session=True)):
            wrong=deepcopy(b);wrong['world']['skill_operation'].update(change)
            with self.assertRaises(AssertionError):d.snatcher_receipt(wrong,a,body,'r1',rows)
        send=dict(epoch=a['epoch'],direction='send',data='9803050417000000000000')
        d.snatcher_receipt(b,a,body,'r1',[send]+rows)
        with self.assertRaises(AssertionError):d.snatcher_receipt(b,a,body,'r1',[send,send]+rows)

    def test_every_non_success_tail_remains_opaque(self):
        a,b,body,rows=result(fixture())
        for code in range(256):
            if code==1:continue
            packet=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,code,5,65535)
            row=dict(rows[2],data=packet.hex(),redactions=[dict(offset=6,length=2)])
            proof=d.snatcher_proofs([row],a['epoch'],body['target'],body['expected']['mp'])
            self.assertEqual(proof['alarms99'][0]['raw_result'],code)
            self.assertNotIn('damage',proof['alarms99'][0])
        unrelated=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|24,1,5,65535)
        self.assertFalse(d.snatcher_proofs([dict(rows[2],data=unrelated.hex(),redactions=[{}])],a['epoch'],body['target'],915)['alarms99'])

    def test_assets_natural_growth_recorded_cross_entry_vitals_never_approved(self):
        a=fixture();b=deepcopy(a);b['bridge_ms']+=1000;b['world']['pets']['0:1']['stats'][11]+=1
        record=assets.check(a,a,b,prepared=True,skill=9);self.assertEqual(d.snatcher_review_assets(record),[])
        self.assertEqual(record['vitals'][0]['category'],'increase_observed')
        b['epoch']+=1;b['world']['map_collision']['epoch']=b['epoch']
        record=assets.check(a,a,b,prepared=True,skill=9)
        with self.assertRaises(d.SnatcherStop):d.snatcher_review_assets(record)
        for edit in (lambda s:s['world']['player'].update(gold=0),lambda s:s['world']['pets']['0:1'].update(experience='1')):
            b=deepcopy(a);edit(b)
            with self.assertRaises(AssertionError):d.snatcher_review_assets(assets.check(a,a,b,prepared=True,skill=9))
        a,b,body,rows=result(a)
        with self.assertRaises(AssertionError):d.snatcher_review_assets(assets.check(a,a,b,prepared=True,skill=9,cast=True))

    def test_approach_bound_and_every_segment_checks_and_send_budget(self):
        s=fixture();x=session(s);flow=d.SnatcherFlow(x,s)
        flow.check=Mock(return_value=s);flow.budget=Mock()
        def fake_walk(checked,goal,**kw):
            self.assertEqual(kw,dict(limit=4))
            for _ in range(4):
                checked.write('/api/move',dict(epoch=s['epoch']),lambda:None)
                checked.snapshot('segment',s)
            with self.assertRaises(AssertionError):checked.write('/api/move',dict(epoch=s['epoch']),lambda:None)
            return s
        with patch.object(d,'walk',side_effect=fake_walk):d.snatcher_walk(x,flow,[41,181])
        self.assertEqual(x.write.call_count,4);self.assertEqual(flow.check.call_count,9)
        self.assertEqual(flow.moves,4)
        with patch('time.monotonic',return_value=flow.started+1801),self.assertRaises(AssertionError):flow.limits()
        with self.assertRaises(AssertionError):d.snatcher_walk(x,flow,[1,1],limit=5)

    def test_no_target_stops_without_survey_and_success_needs_no_approach(self):
        s=fixture();x=session(s);flow=d.SnatcherFlow(x,s)
        with patch.object(d,'approach_visible_monster') as approach:
            self.assertIs(d.snatcher_prepare(x,flow,s),s);approach.assert_not_called()
            s['world']['entities']={}
            with self.assertRaises(d.SnatcherStop):d.snatcher_prepare(x,flow,s)
            approach.assert_not_called();x.write.assert_not_called()

    def test_recovery_assets_are_checked_before_reusing_new_target(self):
        s=fixture();s['latest'][0]['target']=[41,181];x=session(s);flow=d.SnatcherFlow(x,s)
        after=fixture();after['epoch']+=1;after['world']['map_collision']['epoch']=after['epoch']
        after['bridge_ms']+=1000;after['world']['pets']['0:1']['stats'][11]-=1
        x.wait=Mock(return_value=after)
        def write(*args,**kw):x.report['requests'].append(dict(path='/api/resync'))
        x.write.side_effect=write
        with self.assertRaises(d.SnatcherStop):d.snatcher_prepare(x,flow,s)
        self.assertEqual(x.write.call_count,1);self.assertTrue(flow.recovered)
        self.assertEqual(flow.epoch,s['epoch'])

    def test_full_mp_chain_allows_only_observed_natural_growth_around80(self):
        a,b,body,rows=result(fixture());mp=body['expected']['mp']
        update=lambda value:dict(rows[1],data=struct.pack('<BBBH',0xbd,3,11,value).hex())
        chain=[rows[0],update(mp+1),update(mp-79),update(mp-78),rows[2]]
        b['world']['player']['stats'][11]=mp-78
        proof=d.snatcher_receipt(b,a,body,'r1',chain)
        self.assertTrue(d.snatcher_review_assets(assets.check(a,a,b,prepared=True,skill=9,cast=True),proof))
        bad=chain[:3]+[update(mp-80)]+chain[3:]
        with self.assertRaises(AssertionError):d.snatcher_receipt(b,a,body,'r1',bad)

    def test_capture_excludes_authentication_and_preserves_redaction(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            raw=Path(folder)/'capture.ndjson'
            rows=[dict(epoch=1,role='login',data='0b0102'),dict(epoch=1,role='zone',direction='send',data='640102'),
                  dict(epoch=1,role='zone',data='9900700105000000',redactions=[dict(offset=6,length=2)])]
            raw.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            self.assertEqual(d.snatcher_rows(raw,0),[rows[-1]])
            with self.assertRaises(AssertionError):d.snatcher_rows(raw,raw.stat().st_size+1)

    def test_unconfirmed_zero_keeps_cd_and_opaque_no_retry_evidence(self):
        a,b,body,rows=result(fixture())
        b['world']['skill_operation'].update(status='unconfirmed',raw_result=0,mp_observed=False,
            hp_observed=False,success_observed=False)
        b['world']['skill_operation'].pop('damage');b['world']['skill_operation'].pop('hp_after')
        b['world']['player']['stats'][11]=body['expected']['mp']
        row=dict(rows[-1],data=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,0,5,65535).hex())
        proof=d.snatcher_receipt(b,a,body,'r1',[row])
        self.assertTrue(proof['random_failure_observed']);self.assertTrue(proof['zero_mp_debit_observed'])
        self.assertEqual(proof['nominal_cooldown_ms'],4000)
        self.assertFalse(proof['exact_cooldown_duration_verified']);self.assertFalse(proof['cooldown_retry_attempted'])
        self.assertNotIn('damage',proof['alarms99'][0])

    def test_wrong_business_wire_counts_and_repeated_attempt_stop(self):
        s=fixture();x=session(s);flow=d.SnatcherFlow(x,s);flow.budget(s)
        for code in (0x72,0x73,0x98,0x84):
            bad=deepcopy(s);bad['packet_counts']['zone:send:'+str(code)]=1
            with self.assertRaises(AssertionError):flow.budget(bad)
        x.report['requests']=[dict(path='/api/skill/owner-snatcher')]
        s['packet_counts']['zone:send:152']=1;flow.budget(s)
        x.report['requests']*=2;s['packet_counts']['zone:send:152']=2
        with self.assertRaises(AssertionError):flow.budget(s)

    def test_old_driver_functions_ast_unchanged_and_help_offline(self):
        source=Path(d.__file__).read_text();current=ast.parse(source)
        old=ast.parse(subprocess.check_output(['git','show','9757246f:tests/browser/test_fireball_live.py'],cwd=d.ROOT,text=True))
        funcs={n.name:n for n in current.body if isinstance(n,ast.FunctionDef)}
        for node in old.body:
            if isinstance(node,ast.FunctionDef) and node.name!='main':
                self.assertEqual(ast.dump(node),ast.dump(funcs[node.name]),node.name)
        output=subprocess.check_output([sys.executable,'-B',str(Path(d.__file__)),'--help'],cwd=d.ROOT,text=True)
        self.assertIn('--snatcher-cast',output)
        flow=ast.get_source_segment(source,funcs['run_snatcher'])
        self.assertEqual(flow.count("x.click('#owner-snatcher-confirm'"),1)
        self.assertLess(flow.index('offset=raw.stat().st_size'),flow.index("x.click('#owner-snatcher-confirm'"))
        self.assertNotIn('/api/skill/owner-weaken',flow)
        self.assertIn('t728-fireball-actual',source);self.assertIn('t995-snatcher-actual',source)


if __name__=='__main__':unittest.main()
