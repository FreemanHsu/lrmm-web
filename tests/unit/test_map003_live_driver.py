"""T560 pure fixtures/production navigation only; no gateway/browser/config/network."""
import argparse
import ast
import base64
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t560',ROOT/'tests/browser/test_map003_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)


def state():
    r=d.read(ROOT/d.REPORT)
    s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))
    s['epoch']=159;s['retry']=0;s['world']['map_collision']['epoch']=159
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1,'zone:receive:102':1,'zone:receive:103':6,'zone:receive:104':1}
    return s


def cross(before,*,handoff=False):
    s=deepcopy(before);s['epoch']+=1;s['world']['map']='003';s['map']='003'
    s['world']['player']['cell']=[24,182];s['world']['player']['entity_id']=42
    s['latest'][0].update(cell=[24,182],target=[24,182]);s['latest'][0].pop('request_id',None)
    s['world']['map_collision'].update(epoch=s['epoch'],map='003',entry_generation=99)
    for k,v in {'zone:send:105':1,'zone:receive:102':1,'zone:receive:103':6,'zone:receive:104':1,
                'zone:receive:177' if handoff else 'zone:receive:176':1}.items():s['packet_counts'][k]=s['packet_counts'].get(k,0)+v
    if handoff:
        s['transport']['zone_connections']+=1;s['transport']['handoffs'].append({'fixture':True});s['packet_counts']['zone:send:100']+=1
    s['transitions']=[dict(epoch=s['epoch'],from_map='057',to_map='003',previous_epoch=before['epoch'],cell=[24,182])]
    return s


def run(out):
    a=argparse.Namespace(before_epoch=158,source_commit='a'*40,loaded_gateway_commit='a'*40,
        gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256=d.PINS[d.OFFLINE])
    return d.Run(a,{},d.historical(),Path(out))


def moved(s,target=(98,90)):
    v=deepcopy(s);v['latest'][0].update(target=list(target),received_ms=s['latest'][0]['received_ms']+100,
        request_id=7,position_valid=True);v['packet_counts'].update({'zone:send:114':1,'zone:receive:117':1})
    return v


class DriverTests(unittest.TestCase):
    def test_archive_and_fresh_offline_distinguished(self):
        s=d.read(ROOT/d.OFFLINE);d.offline(s,158,attempt=157,zones=1)
        with self.assertRaises(AssertionError):d.offline(s,158)
        s['transport']['last_close']=None;d.offline(s,158)
        self.assertEqual(d.historical()['player']['gold'],4100)

    def test_full_assets_only_map_coordinates_and_entity_id_may_change(self):
        s=cross(state());d.assets(d.historical(),s)
        changes=[lambda w:w['player'].update(hp=21),lambda w:w['player']['stats'].__setitem__(11,14),
            lambda w:w['player'].update(gold=4101),lambda w:w['inventory']['pocket']['0'].update(duration=10799),
            lambda w:w['inventory']['pocket']['12'].update(count=2),lambda w:w['pets']['1:0'].update(record_hex='00'*120),
            lambda w:w['pets']['1:5']['origin'].update(raw_hash='0'*64),lambda w:w.update(quests={'1':1}),
            lambda w:w.update(skills_snapshot_complete=False)]
        for change in changes:
            bad=deepcopy(s);change(bad['world'])
            with self.subTest(change=change),self.assertRaises(AssertionError):d.assets(d.historical(),bad)

    def test_dynamic_same_zone_and_cross_zone_entry_barriers(self):
        s=state()
        for handoff in (False,True):
            after=cross(s,handoff=handoff);d.transition(s,after);d.audit(after,entries=2,moves=0)
            for mutate in (lambda v:v['world']['player'].update(cell=[127,127]),
                lambda v:v['packet_counts'].update({'zone:receive:102':1}),
                lambda v:v['packet_counts'].update({'zone:receive:103':6}),
                lambda v:v['packet_counts'].update({'zone:receive:176':0,'zone:receive:177':0}),
                lambda v:v.update(epoch=161),lambda v:v['transitions'][0].update(from_map='111')):
                bad=deepcopy(after);mutate(bad)
                with self.assertRaises(AssertionError):d.transition(s,bad)

    def test_actual75_not_simulation_or_old_receipt(self):
        s=state();v=moved(s);r=dict(request_id=7,epoch=159);d.movement(s,v,[98,90],r)
        for mutate in (lambda v:v['latest'][0].update(request_id=6),lambda v:v.update(epoch=160),
            lambda v:v['packet_counts'].update({'zone:receive:117':0}),
            lambda v:v['latest'][0].update(position_requires_resync=True),
            lambda v:v['latest'][0].update(target=[99,90]),lambda v:v['latest'][0].update(generation=9)):
            bad=deepcopy(v);mutate(bad)
            with self.assertRaises(AssertionError):d.movement(s,bad,[98,90],r)

    def test_exact_action_audit_rejects_combat_economy_or_extra_entry(self):
        s=state();d.audit(s,entries=1,moves=0)
        for k in ('zone:send:114','zone:send:155','zone:send:157','zone:send:166','zone:send:247','zone:receive:102','zone:receive:117'):
            bad=deepcopy(s);bad['packet_counts'][k]=bad['packet_counts'].get(k,0)+1
            with self.assertRaises(AssertionError):d.audit(bad,entries=1,moves=0)

    def test_budget_one_recovery_no_login_or_selection_retry_and_40_moves(self):
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{'epoch':159},{'epoch':159})
        for i in range(40):
            b.claim(d.MOVE,{'n':i},{'n':i})
            if i==10:b.claim(d.RESYNC,{'epoch':160},{'epoch':160})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{}, {})
        b.claim(d.LOGOUT,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.LOGOUT,{}, {})
        for badpath in (d.LOGIN,d.SELECT,d.RESYNC,'/api/fault','/api/attack','/api/npc/open'):
            b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{'epoch':159},{'epoch':159});b.claim(d.MOVE,{},{});b.claim(d.RESYNC,{}, {})
            with self.assertRaises((AssertionError,KeyError)):b.claim(badpath,{}, {})
            b.claim(d.LOGOUT,{}, {})

    def test_move_guard_exact_actor_generation_epoch_and_target(self):
        s=state();plan={'target':[98,90]};expected=d.expected_post(d.MOVE,s,159,plan)
        self.assertEqual(expected,dict(epoch=159,actors=[dict(slot=0,generation=0,target=[98,90])]))
        with self.assertRaises(AssertionError):d.expected_post(d.MOVE,s,160,plan)
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{'epoch':159},{'epoch':159})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,dict(epoch=159,targets=[[98,90]]),expected)
        with self.assertRaises(AssertionError):b.claim(d.MOVE,expected,expected)
        b.claim(d.LOGOUT,{}, {})

    def test_attempt_close_semantics_keep_duplicate_zone_roles_and_retry(self):
        s=d.read(ROOT/d.OFFLINE);s['epoch']=163;s['retry']=1
        for zones in (1,2):
            s['transport']['last_close']=dict(epoch=161,complete=True,roles=['login','manager']+['zone']*zones)
            d.offline(s,163,attempt=161,zones=zones,retry=1)
            with self.assertRaises(AssertionError):d.offline(s,163,attempt=162,zones=zones,retry=1)
            with self.assertRaises(AssertionError):d.offline(s,163,attempt=161,zones=zones,retry=0)
        s['transport']['last_close']['roles'].pop()
        with self.assertRaises(AssertionError):d.offline(s,163,attempt=161,zones=2,retry=1)

    def test_guard_blocks_unarmed_actions_but_cleanup_survives_poison_and_save_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.budget.claim(d.LOGIN,{},{});r.owned=True
            for method,path in [('POST','/api/attack'),('POST',d.MOVE),('POST',d.RESYNC),('GET','/api/debug')]:
                route=Mock();route.request=Mock(url=d.ORIGIN+path,method=method)
                r.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called()
            r.armed=d.LOGOUT;r.frozen=Mock(side_effect=AssertionError());r.save=Mock(side_effect=OSError())
            route=Mock();route.request=Mock(url=d.ORIGIN+d.LOGOUT,method='POST',post_data_json={})
            r.guard(route);route.continue_.assert_called_once();r.frozen.assert_not_called()
            self.assertEqual(r.budget.counts[d.LOGOUT],1)

    def test_cleanup_uses_observed_attempt_not_last_public_and_does_not_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.owned=True;r.epoch=162;r.attempt=161;r.retry=1;r.budget.claim(d.LOGIN,{},{});r.budget.poisoned=True
            s=cross(state());s['epoch']=162;s['retry']=1;s['world']['map']='057'
            terminal=d.read(ROOT/d.OFFLINE);terminal.update(epoch=163,retry=1)
            terminal['transport']['last_close']=dict(epoch=161,complete=True,roles=['login','manager','zone'])
            r.state=Mock(return_value=s);r.wait=Mock(return_value=terminal);r.page=Mock()
            r.cleanup();r.page.evaluate.assert_called_once_with('() => worldPreview.live.disconnect()')
            self.assertFalse(r.owned);self.assertTrue(r.report['ended_offline']);self.assertEqual(r.report['close_identity']['attempt'],161)
            r.owned=True;r.budget.counts[d.LOGOUT]=1;r.page.reset_mock();r.cleanup();r.page.evaluate.assert_not_called()

    def test_cleanup_refuses_another_owner_or_extra_retry(self):
        for mutate in (lambda s:s.update(retry=2),lambda s:s.update(epoch=170),lambda s:s['world']['player'].update(name='other')):
            with tempfile.TemporaryDirectory() as tmp:
                r=run(tmp);r.owned=True;r.budget.claim(d.LOGIN,{},{});s=state();mutate(s);r.state=lambda:s;r.page=Mock()
                with self.assertRaises(AssertionError):r.cleanup()
                r.page.evaluate.assert_not_called();self.assertTrue(r.owned)

    def test_production_native_planner_uses_archived_actual_collision_xmajor(self):
        s=state();p=d.navigation(s,[180,84],gate=101)
        self.assertEqual(p['planning_cell'],[86,90]);self.assertGreater(len(p['path']),1)
        attrs=struct.unpack('<65536H',base64.b64decode(s['world']['map_collision']['metadata_b64']))
        self.assertEqual(attrs[180*256+84],101)
        for x,y in p['path']:self.assertTrue(80<=x<=181 and 65<=y<=115 and attrs[x*256+y] in (0,101))
        # Synthetic free corridor with an asymmetric off-limits gate at x=25,y=182.
        c=s['world']['map_collision'];c.update(map='003',flags_b64=base64.b64encode(bytes(65536)).decode())
        a=[0]*65536;a[25*256+182]=104;c['metadata_b64']=base64.b64encode(struct.pack('<65536H',*a)).decode()
        s['world']['map']='003';s['latest'][0].update(cell=[24,182],target=[24,182]);s['world']['entities']={}
        p=d.navigation(s,[27,182]);self.assertNotIn([25,182],p['path'])
        s['world']['entities']={'4:1':dict(kind=4,status=0,cell=[27,182])}
        with self.assertRaises(Exception):d.navigation(s,[27,182])

    def test_local_adjacent_choice_uses_actual_entry_and_recovery_wait_checks_hp(self):
        s=cross(state());c=s['world']['map_collision']
        c.update(flags_b64=base64.b64encode(bytes(65536)).decode(),metadata_b64=base64.b64encode(bytes(131072)).decode())
        s['world']['entities']={}
        self.assertEqual(d.local_goal(s),[25,182])
        s['world']['entities']={'4:0':dict(kind=4,status=0,cell=[24,182])}
        with self.assertRaises(AssertionError):d.local_goal(s)
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);bad=state();bad['world']['player']['hp']=21;r.state=lambda:bad;r.page=Mock()
            with self.assertRaises(AssertionError):r.wait(lambda v:True)
            r.page.wait_for_timeout.assert_not_called()

    def test_recovery_cleanup_binds_previous_attempt_close_before_new_logout(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.owned=True;r.epoch=160;r.attempt=159;r.recover_pending=True;r.budget.claim(d.LOGIN,{}, {})
            before=cross(state(),handoff=True);r.report['steps'].append(dict(step='before_resync',state=before))
            s=deepcopy(before);s.update(epoch=161,retry=1);s['transport'].update(zone_connections=1,handoffs=[],
                last_close=dict(epoch=159,complete=True,roles=['login','manager','zone','zone']))
            final=d.read(ROOT/d.OFFLINE);final.update(epoch=162,retry=1)
            final['transport']['last_close']=dict(epoch=161,complete=True,roles=['login','manager','zone'])
            r.state=lambda:s;r.wait=Mock(return_value=final);r.page=Mock();r.cleanup()
            self.assertEqual(r.report['close_identity'],dict(attempt=161,public=161,zones=1,retry=1))
            self.assertFalse(r.owned)
            r.owned=True;r.page.reset_mock();s['transport']['last_close']['epoch']=160
            with self.assertRaises(AssertionError):r.cleanup()
            r.page.evaluate.assert_not_called()

    def test_real_failure_collision_prefix_dead_end_has_safe_adjacent_native_target(self):
        self.assertEqual(d.first_failure()[0],[122,86])
        r=d.read(ROOT/d.RESUME_REPORT)
        s=next(x['state'] for x in r['steps'] if x['step']=='before_owned_cleanup')
        c=s['world']['map_collision'];m=s['latest'][0]
        first=next(x['state'] for x in r['steps'] if x['step']=='entry_057_159')['world']['map_collision']
        original,current=map(base64.b64decode,(first['flags_b64'],c['flags_b64']))
        self.assertEqual((first['revision'],c['revision']),(0,23))
        self.assertEqual(sum(a!=b for a,b in zip(original,current)),115)
        for x in (127,128,129):
            for y in (86,87):self.assertEqual((original[x*256+y],current[x*256+y]),(0,7))
        prefix_only=d.NAV[:d.NAV.index('if(!result){\n // A stale75')]+d.NAV[d.NAV.index("if(!result)throw Error('No new bounded native segment');"):]
        data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=s['bridge_ms']-m['received_ms'],
            pacing=False,goal=[180,84],map='057',gate=101,monsters=[])
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            subprocess.check_output(['node','-e',prefix_only],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5)
        self.assertEqual(d.safe_error(caught.exception)['message'],'No new bounded native segment')
        paced=d.navigation(s,[180,84],gate=101,pacing=True)
        self.assertEqual((paced['planning_cell'],paced['remaining_ms']),([134,87],0))
        plan=d.navigation(s,[180,84],gate=101)
        self.assertEqual((plan['candidate_source'],plan['target']),('adjacent_fallback',[135,87]))
        self.assertEqual(plan['path'],[[134,87],[135,87]])
        self.assertEqual(plan['request_path_from_reported'][0],[122,86])
        self.assertEqual(plan['request_path_from_reported'][-1],[135,87])
        self.assertNotIn(plan['target'],plan['reported_path'])
        self.assertEqual(d.safe_error(subprocess.CalledProcessError(1,['private'],stderr='secret token')),
            {'type':'CalledProcessError'})

    def test_first_failure_resume_entry_accepts_only_fresh66_on_known_actual75_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=run(tmp);r.initial_cells=d.first_failure();r.inspect=lambda s:s
            r.collect=r.snapshot=r.shot=Mock()
            for cell in ([122,86],[127,88],[134,87]):
                s=state();s['world']['player']['cell']=cell;s['latest'][0].update(cell=cell,target=cell)
                r.view=lambda s:dict(sim=s['world']['player']['cell'],motion=[s['latest'][0]],received=[])
                r.entry(s,initial=True)
            for cell in ([127,127],[135,87],[86,90]):
                s=state();s['world']['player']['cell']=cell;s['latest'][0].update(cell=cell,target=cell)
                with self.assertRaises(AssertionError):r.entry(s,initial=True)

    def test_resume_preflight_requires_explicit_mode_exact_offline160_and_pinned_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'lease.json';current=d.head()
            lease=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
                loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=160,
                offline_state_sha256=d.RESUME_PINS[d.RESUME_OFFLINE],account_ref='configured test account (not emitted)',
                purpose='T560 resume first failure pure fixture',expected_end='bounded fixture')
            path.write_text(json.dumps(lease))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(d.hashes()),
                resume_first_failure=True,before_epoch=160,gateway_pid=123,exclusive_root_lease=True,
                offline_state=str(ROOT/d.RESUME_OFFLINE),offline_state_sha256=d.RESUME_PINS[d.RESUME_OFFLINE],
                root_lease=str(path),root_lease_sha256=d.sha(path))
            with patch('socket.socket',side_effect=AssertionError('No network')):d.preflight(a)
            resumed=d.Run(a,{},d.historical(),Path(tmp))
            self.assertEqual(resumed.attempt,161);self.assertEqual(resumed.initial_cells,d.first_failure())
            a.resume_first_failure=False
            with self.assertRaises(AssertionError):d.preflight(a)
            a.resume_first_failure=True;a.before_epoch=162
            with self.assertRaises(AssertionError):d.preflight(a)

    def test_refresh_counts_ignore_passive_neighbours_not_75_or_actions(self):
        s=state();v=deepcopy(s);v['packet_counts']['zone:receive:106']=25;v['packet_counts']['zone:send:None']=8
        self.assertEqual(d.business_counts(s),d.business_counts(v))
        v['packet_counts']['zone:receive:117']=1;self.assertNotEqual(d.business_counts(s),d.business_counts(v))

    def test_offline_preflight_and_no_old_economic_driver_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'lease.json';current=d.head()
            lease=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
                loaded_gateway_commit=current,gateway_pid=123,before_offline_epoch=158,offline_state_sha256=d.PINS[d.OFFLINE],
                account_ref='configured test account (not emitted)',purpose='T560 pure fixture',expected_end='bounded fixture')
            path.write_text(json.dumps(lease))
            a=argparse.Namespace(source_commit=current,loaded_gateway_commit=current,source_digest=d.digest(d.hashes()),
                before_epoch=158,gateway_pid=123,exclusive_root_lease=True,offline_state=str(ROOT/d.OFFLINE),
                offline_state_sha256=d.PINS[d.OFFLINE],root_lease=str(path),root_lease_sha256=d.sha(path))
            with patch('socket.socket',side_effect=AssertionError('No network')):d.preflight(a)
            a.before_epoch=159
            with self.assertRaises(AssertionError):d.preflight(a)
        tree=ast.parse(Path(d.__file__).read_text());imports=[x for x in ast.walk(tree) if isinstance(x,(ast.Import,ast.ImportFrom))]
        self.assertFalse(any('test_' in ast.unparse(x) or 'config' in ast.unparse(x) for x in imports))


if __name__=='__main__':unittest.main()
