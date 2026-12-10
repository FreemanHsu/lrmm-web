"""T704 pure state/guard boundaries; no browser, HTTP or original resources."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/browser'))
spec = importlib.util.spec_from_file_location('learning_playable_live_driver', ROOT / 'tests/browser/test_learning_playable_live.py')
driver = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver)
from live_owned_session import OwnedSession, npc


class StageTests(unittest.TestCase):
    def setUp(self): self.reference = driver.baseline()

    def learned(self, upgraded=False):
        s = deepcopy(self.reference)
        s['world']['player']['gold'] = 2810212
        s['world']['skills'].append(dict(skill=2, level=int(upgraded), allocated_sp=3 if upgraded else 0))
        if upgraded: s['world']['skill_points'] = 3
        return s

    def test_full_preimage_protects_bag_equipment_six_pet_stats_and_44(self):
        driver.assert_assets(self.reference, self.reference)
        for mutate in (
            lambda s: s['world']['inventory']['pocket']['2'].update(count=7),
            lambda s: s['world']['pets']['1:0']['stats'].__setitem__(11, 4),
            lambda s: s['world']['pets']['1:6']['equipment_items'].__setitem__(0, 5910),
            lambda s: s['world']['player'].update(gold=2815211),
            lambda s: s['world']['initial_sections']['0x44'].update(payload_hex=''),
            lambda s: s['world'].update(skills_snapshot_complete=False),
        ):
            with self.subTest(mutate=mutate):
                state = deepcopy(self.reference); mutate(state)
                with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state)

    def test_learning_and_upgrade_are_exact_and_mp_position_are_current(self):
        for upgraded in (False, True):
            s = self.learned(upgraded)
            s['world']['player']['stats'][11] = 8
            s['world']['player']['cell'] = [91, 110]
            driver.assert_assets(self.reference, s, learned=True, upgraded=upgraded)
            with self.assertRaises(AssertionError): driver.assert_assets(self.reference, s)
            s['world']['skills'][0]['allocated_sp'] = 7
            with self.assertRaises(AssertionError): driver.assert_assets(self.reference, s, learned=True, upgraded=upgraded)
        s = self.learned(True); s['world']['skill_points'] = 2
        with self.assertRaises(AssertionError): driver.assert_assets(self.reference, s, learned=True, upgraded=True)
        for mp in (-1, 16, True):
            s = self.learned(True); s['world']['player']['stats'][11] = mp
            with self.assertRaises(AssertionError): driver.assert_assets(self.reference, s, learned=True, upgraded=True)

    def test_epoch_and_partial_result_stop_followup(self):
        driver.current(self.reference, self.reference['epoch'])
        with self.assertRaises(AssertionError): driver.current(self.reference, self.reference['epoch'] - 1)
        s = self.learned(); s['world']['player']['gold'] = 2815212
        with self.assertRaises(AssertionError): driver.assert_assets(self.reference, s, learned=True)
        s = deepcopy(self.reference); s['ready'] = False
        with self.assertRaises(AssertionError): driver.current(s, s['epoch'])

    def test_actual_accepted_movement_trace_is_send72_not_receive75(self):
        report=json.loads((ROOT/'docs/evidence/t691-mp-actual03/report.json').read_text())
        steps={row['step']:row['state'] for row in report['steps']}
        before=steps['fresh_entry']['packet_counts']
        for index in range(4):
            state=steps['actual_move_'+str(index)]
            driver.send_budget(before,state,moved=index+1)
            self.assertEqual(state['packet_counts'].get('zone:send:117',0),0)

    def test_exact_stage_budget_and_empty_heartbeat_monotonicity(self):
        before = self.reference['packet_counts']; s = deepcopy(self.reference)
        s['packet_counts'].update({'zone:send:114': 3, 'zone:send:166': 6, 'zone:send:72': 1, 'zone:send:152': 1, 'zone:send:None': 4})
        budget = dict(moved=3, menus=5, learned=1, allocated=1, cast=1)
        driver.send_budget(before, s, **budget)
        with self.assertRaises(AssertionError): driver.send_budget(before, s, **dict(budget, learned=0))
        previous = deepcopy(s['packet_counts']); previous['zone:send:None'] = 5
        with self.assertRaises(AssertionError): driver.send_budget(before, s, previous=previous, **budget)
        s['packet_counts']['zone:send:132'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, s, **budget)
        with self.assertRaises(AssertionError): driver.send_budget(before, s, recovered=True)
        driver.send_budget(before, self.reference, recovered=True)

    def test_only_current_owner_real45_ends_new_effect(self):
        end = struct.pack('<BBHBBBB', 0x45, 3, 22, 1, 1, 2, 2)
        start = struct.pack('<BBHBBBB', 0x45, 3, 22, 0, 1, 2, 2)
        self.assertTrue(driver.effect_packet([end], 22, 1))
        self.assertFalse(driver.effect_packet([start], 22, 1))
        self.assertFalse(driver.effect_packet([end], 23, 1))
        with TemporaryDirectory() as directory:
            raw = Path(directory) / 'packets.ndjson'
            raw.write_text('{"epoch":8,"data":"' + end.hex() + '"}\n')
            self.assertFalse(driver.effect_packet(driver.packets(raw, 0, 9), 22, 1))

    def test_shared_navigation_rejects_unknown_or_ambiguous_npc_before_menu(self):
        s = deepcopy(self.reference)
        s['world']['entities'] = {}
        with self.assertRaises(AssertionError): npc(s, 267, near=True)
        row = dict(kind=5, resource=267, key='5:2', id=2, cell=[89, 118])
        s['world']['entities'] = {'5:2': row, '5:3': dict(row, key='5:3', id=3)}
        with self.assertRaises(AssertionError): npc(s, 267, near=True)
        del s['world']['entities']['5:3']
        with self.assertRaises(AssertionError): npc(s, 267, near=True)
        s['latest'][0]['position_requires_resync'] = True
        with self.assertRaises(AssertionError): npc(s, 267, near=True)

    def test_shared_approach_cannot_write_after_epoch_change_or_invalid_bounds(self):
        class Page:
            def route(self, *_): pass
            def on(self, *_): pass
        with TemporaryDirectory() as directory:
            x = OwnedSession(Page(), Path(directory), {}, extra_sources=driver.EXTRA_SOURCES)
            state = deepcopy(self.reference); state['epoch'] += 1
            x.state = lambda: state
            with patch.object(x, 'write') as write:
                with self.assertRaises(AssertionError):
                    x.approach(267, [89, 118], lambda s, _: driver.current(s, self.reference['epoch']))
                write.assert_not_called()
            # Bounds and economic choice201 reject before even touching the UI.
            with self.assertRaises(AssertionError): x.approach(267, [89, 118], lambda *_: None, limit=13)
            with self.assertRaises(AssertionError): x.npc_menu(267, (1, 201), lambda *_: None)

    def test_menu_requires_fresh_matching_a7_before_following_next_choice(self):
        class Locator:
            def select_option(self, _): pass
        class Page:
            def route(self, *_): pass
            def on(self, *_): pass
            def locator(self, _): return Locator()
            def wait_for_function(self, *_, **kwargs): pass
        with TemporaryDirectory() as directory:
            for stale in (False, True):
                x = OwnedSession(Page(), Path(directory), {}, extra_sources=driver.EXTRA_SOURCES)
                s = deepcopy(self.reference)
                s['npc_session'] = dict(dialog=None, pending=None, uncertain=False)
                n = dict(key='5:2', id=2, kind=5, resource=267, cell=[89, 118])
                x.state = lambda: deepcopy(s)
                x.panel = lambda _: None
                x.wait = lambda predicate: deepcopy(s)
                choices = []
                def click(selector, path, expected, **kwargs):
                    choices.append(expected.get('choice', 1))
                    request_id = 'menu-' + str(len(choices))
                    x.report['requests'].append(dict(body=dict(expected, request_id=request_id)))
                    s['npc_session']['dialog'] = dict(npc=2, resource=267, revision=len(choices),
                        request_id='stale' if stale else request_id, options=[dict(id=53)])
                x.click = click
                with patch('live_owned_session.npc', return_value=n):
                    if stale:
                        with self.assertRaises(AssertionError): x.npc_menu(267, (1, 53), lambda *_: None)
                        self.assertEqual(choices, [1])
                    else:
                        x.npc_menu(267, (1, 53), lambda *_: None)
                        self.assertEqual(choices, [1, 53])

    def test_freeze_includes_driver_evidence_and_drift_preserves_logout(self):
        class Page:
            def route(self, *_): pass
            def on(self, *_): pass
        class Request:
            method = 'POST'; url = 'http://127.0.0.1:18800/api/skills/learn'; post_data_json = {'epoch': 1}
        class Route:
            def __init__(self): self.request = Request(); self.sent = self.aborted = False
            def continue_(self): self.sent = True
            def abort(self): self.aborted = True
        with TemporaryDirectory() as directory:
            x = OwnedSession(Page(), Path(directory), {}, extra_sources=driver.EXTRA_SOURCES)
            for path in ('tests/browser/test_learning_playable_live.py', 'tests/unit/test_learning_playable_live_driver.py',
                         'docs/evidence/t699-self-effect-actual01/report.json', 'docs/evidence/t703-learning-config-01.json'):
                self.assertIn(path, x.source)
            with patch('live_owned_session.source_hashes', return_value={'drift': '1'}):
                x.armed = ('/api/skills/learn', {'epoch': 1}, False)
                r = Route(); x.guard(r); self.assertTrue(r.aborted); self.assertFalse(r.sent)
                x.armed = ('/api/logout', {}, False)
                r = Route(); r.request.url = 'http://127.0.0.1:18800/api/logout'; r.request.post_data_json = {}
                x.guard(r); self.assertTrue(r.sent)


class TargetLearningStageTests(unittest.TestCase):
    def setUp(self):
        self.reference=driver.baseline()
    def result(self,skills):
        s=deepcopy(self.reference)
        for skill in skills:
            s['world']['player']['gold']-=driver.TARGET_LEARNING[skill]['gold']
            s['world']['skills'].append(dict(skill=skill,level=0,allocated_sp=0))
        return s
    def test_each_and_both_exact_zero_level_debits_and_order_independence(self):
        for skills in ((),(4,),(8,),(4,8)):
            state=self.result(skills);state['world']['skills'].reverse()
            state['world']['player']['stats'][11]=1
            driver.assert_target_assets(self.reference,state,skills)
    def test_partial_result_cost_sp_level_and_non_target_assets_are_not_accepted(self):
        for mutate in (lambda s:s['world']['player'].update(gold=s['world']['player']['gold']+1),
                       lambda s:s['world'].update(skill_points=s['world']['skill_points']-1),
                       lambda s:s['world']['skills'][-1].update(level=1),
                       lambda s:s['world']['inventory']['pocket']['2'].update(count=7),
                       lambda s:s['world']['pets']['1:0']['stats'].__setitem__(11,4),
                       lambda s:s['world']['initial_sections']['0x44'].update(payload_hex='')):
            state=self.result((4,8));mutate(state)
            with self.assertRaises(AssertionError):driver.assert_target_assets(self.reference,state,(4,8))
    def test_repeated_unknown_bool_or_prelearned_reference_stops(self):
        for skills in ((4,4),(True,),(2,),[4]):
            with self.assertRaises(AssertionError):driver.assert_target_assets(self.reference,self.reference,skills)
        state=self.result((4,))
        with self.assertRaises(AssertionError):driver.assert_target_assets(state,state,(4,))
    def test_each_normal_learning_path_and_no_economic_choice_in_read_path(self):
        self.assertEqual(driver.TARGET_LEARNING[4],dict(path=(1,53,74,85,121),gold=30000))
        self.assertEqual(driver.TARGET_LEARNING[8],dict(path=(1,53,73,89,121),gold=6000))
        self.assertTrue(all(201 not in p['path'] for p in driver.TARGET_LEARNING.values()))



class CounterLearningFlowTests(unittest.TestCase):
    def test_single3_real_assets_cancel_reload_and_only_completed_recovery(self):
        """Pure UI/OwnedSession substitute; actual model/helper/raw proof unmocked."""
        import test_counter_learning_assets as fixture
        from contextlib import ExitStack
        initial,rawrows=fixture.prepare();initial['skill_learning']=dict(candidate=None,operation=None)
        initial['npc_session']['dialog']=None
        with TemporaryDirectory() as directory:
            raw=Path(directory)/'packets.ndjson';raw.write_text('')
            class Locator:
                def check(self):pass
                def click(self):pass  # normal preview and cancellation have zero POST
            class Page:
                def goto(self,*a,**k):pass
                def wait_for_function(self,*a,**k):pass
                def locator(self,*a):return Locator()
                def reload(self,**kwargs):self.reloaded=True
                def evaluate(self,*a):pass
            class Owned:
                def __init__(self):
                    self.page=Page();self.page.reloaded=False;self.report=dict(requests=[],errors=[],steps=[])
                    self.s=dict(phase='offline',world=None,connected=False);self.rows=[];self.extra_sources=();self.source={}
                def flush(self):raw.write_text(''.join(json.dumps(r)+'\n'for r in self.rows))
                def state(self):return deepcopy(self.s)
                def snapshot(self,label,state=None):
                    s=self.state() if state is None else deepcopy(state)
                    self.report['steps'].append(dict(step=label,state=s));return s
                def wait(self,predicate,**kwargs):
                    assert predicate(self.s);return self.state()
                def shot(self,*args):pass
                def save(self):pass
                def approach(self,resource,cell,check):check(self.s,0);return self.state(),0
                def npc_menu(self,resource,path,check):
                    assert path==(1,53,72,84,121)
                    for i,choice in enumerate(path,1):
                        self.report['requests'].append(dict(path='/api/npc/open'if i==1 else '/api/npc/select',body=dict(epoch=self.s['epoch'],choice=choice)))
                        fixture.append(self.s,self.rows,b'\xa7\x02\x00\x01\x00\x00menu\x00')
                        self.s['packet_counts']['zone:send:166']=self.s['packet_counts'].get('zone:send:166',0)+1
                        self.flush();check(self.state(),i)
                    prepared,_=fixture.prepare();self.s['skill_learning']=deepcopy(prepared['skill_learning']);self.s['npc_session']=deepcopy(prepared['npc_session'])
                    return self.state()
                def write(self,path,body,action,**kwargs):
                    self.report['requests'].append(dict(path=path,body=deepcopy(body)))
                    if path=='/api/characters/select':self.s=deepcopy(initial);self.rows=deepcopy(rawrows);self.flush()
                    elif path=='/api/resync':
                        self.s,self.rows=fixture.recovered(self.s,self.rows);self.flush()
                    else:raise AssertionError('Unexpected write '+path)
                def click(self,selector,path,body,**kwargs):
                    if path=='/api/login':
                        self.report['requests'].append(dict(path=path,body=body));self.s=dict(phase='selecting',epoch=784,character_selection=dict(selection_id='select',characters=[dict(slot=2,name='1707120702',type=0)]))
                    elif path=='/api/skills/learn':
                        self.s,request,self.rows=fixture.learned(self.s,self.rows)
                        self.report['requests'].append(dict(path=path,body=request));self.flush()
                    elif path=='/api/npc/close':
                        self.report['requests'].append(dict(path=path,body=body));self.s['npc_session']['dialog']=None
                    else:raise AssertionError('Unexpected click '+path)
                def close(self):self.report['requests'].append(dict(path='/api/logout',body={}));self.report['ended_offline']=True
            owned=Owned()
            with patch.object(driver,'npc',return_value=dict(key='5:2',id=2,resource=267)),patch.object(driver,'source_hashes',return_value={}):
                driver.run_target_learning(owned,raw,(3,))
            self.assertTrue(owned.page.reloaded);self.assertEqual(owned.report['status'],'passed')
            paths=[r['path']for r in owned.report['requests']]
            self.assertEqual(paths.count('/api/skills/learn'),1);self.assertEqual(paths.count('/api/resync'),1)
            self.assertFalse(any('/allocate' in p or '/skill/' in p for p in paths))
            self.assertTrue(owned.report['learning_cancel_zero_POST']);self.assertTrue(owned.report['counter_learning_reload_zero_POST'])
            self.assertEqual(owned.report['counter_learning_receipt']['receipt']['observed']['skill'],dict(skill=3,level=0,allocated_sp=0))

    def test_explicit_single3_only_and_old_mode_budgets_remain(self):
        for targets in ((7,3),(3,7),(7,4),(7,8),(7,7),(3,4),(3.0,),(7.0,),(True,),[3]):
            with self.assertRaises(AssertionError):driver.run_target_learning(None,None,targets)
        self.assertEqual(driver.TARGET_LEARNING[3],dict(path=(1,53,72,84,121),gold=4000))
        # Old1→2 upgrade/cast path and4/8 targets remain independently exercised above.
        import ast
        tree=ast.parse(Path(driver.__file__).read_text())
        run=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run')
        self.assertFalse(any(isinstance(n,ast.Name)and n.id=='CounterLearningAssets'for n in ast.walk(run)))


class SevenLearningFlowTests(unittest.TestCase):
    def run_single7_fixture(self,case=None):
        """Pure UI/OwnedSession substitute; actual model/helper/raw proof unmocked."""
        import test_counter_learning_seven as fixture
        initial,rawrows=fixture.prepare(skill=7);initial['skill_learning']=dict(candidate=None,operation=None)
        initial['npc_session']['dialog']=None
        if case=='prelearned':initial['world']['skills'].append(dict(skill=7,level=0,allocated_sp=0))
        with TemporaryDirectory() as directory:
            raw=Path(directory)/'packets.ndjson';raw.write_text('')
            class Locator:
                def check(self):pass
                def click(self):
                    if case=='cancel_post':owned.report['requests'].append(dict(path='/api/skills/learn',body={}))
            class Page:
                def goto(self,*a,**k):pass
                def wait_for_function(self,*a,**k):pass
                def locator(self,*a):return Locator()
                def reload(self,**kwargs):
                    self.reloaded=True
                    if case=='reload_post':owned.report['requests'].append(dict(path='/api/skills/learn',body={}))
                def evaluate(self,*a):pass
            class Owned:
                def __init__(self):
                    self.page=Page();self.page.reloaded=False;self.report=dict(requests=[],errors=[],steps=[])
                    self.s=dict(phase='offline',world=None,connected=False);self.rows=[];self.extra_sources=();self.source={}
                def flush(self):raw.write_text(''.join(json.dumps(r)+'\n'for r in self.rows))
                def state(self):return deepcopy(self.s)
                def snapshot(self,label,state=None):
                    s=self.state() if state is None else deepcopy(state)
                    self.report['steps'].append(dict(step=label,state=s));return s
                def wait(self,predicate,**kwargs):
                    assert predicate(self.s);return self.state()
                def shot(self,*args):pass
                def save(self):pass
                def approach(self,resource,cell,check):check(self.s,0);return self.state(),0
                def npc_menu(self,resource,path,check):
                    assert path==(1,53,72,88,121)
                    for i,choice in enumerate(path,1):
                        self.report['requests'].append(dict(path='/api/npc/open'if i==1 else '/api/npc/select',body=dict(epoch=self.s['epoch'],choice=choice)))
                        fixture.append(self.s,self.rows,b'\xa7\x02\x00\x01\x00\x00menu\x00')
                        self.s['packet_counts']['zone:send:166']=self.s['packet_counts'].get('zone:send:166',0)+1
                        self.flush();check(self.state(),i)
                    prepared,_=fixture.prepare(skill=7);self.s['skill_learning']=deepcopy(prepared['skill_learning']);self.s['npc_session']=deepcopy(prepared['npc_session'])
                    return self.state()
                def write(self,path,body,action,**kwargs):
                    self.report['requests'].append(dict(path=path,body=deepcopy(body)))
                    if path=='/api/characters/select':self.s=deepcopy(initial);self.rows=deepcopy(rawrows);self.flush()
                    elif path=='/api/resync':
                        self.s,self.rows=fixture.recovered(self.s,self.rows);self.flush()
                    else:raise AssertionError('Unexpected write '+path)
                def click(self,selector,path,body,**kwargs):
                    if path=='/api/login':
                        self.report['requests'].append(dict(path=path,body=body));self.s=dict(phase='selecting',epoch=784,character_selection=dict(selection_id='select',characters=[dict(slot=2,name='1707120702',type=0)]))
                    elif path=='/api/skills/learn':
                        self.before_learning=self.s['bridge_ms']
                        self.s,request,self.rows=fixture.learned(self.s,self.rows,skill=7)
                        self.report['requests'].append(dict(path=path,body=request))
                        if case in ('missing49','missingA7'):
                            op='49' if case=='missing49' else 'a7'
                            self.rows=[r for r in self.rows if not(r['data'].startswith(op) and r['received_ms']>self.before_learning)]
                        if case=='unknown':self.s['skill_learning']['operation']['status']='unconfirmed'
                        self.flush()
                    elif path=='/api/npc/close':
                        self.report['requests'].append(dict(path=path,body=body));self.s['npc_session']['dialog']=None
                    else:raise AssertionError('Unexpected click '+path)
                def close(self):self.report['requests'].append(dict(path='/api/logout',body={}));self.report['ended_offline']=True
            owned=Owned()
            with patch.object(driver,'npc',return_value=dict(key='5:2',id=2,resource=267)),patch.object(driver,'source_hashes',return_value={}):
                if case:
                    with self.assertRaises((AssertionError,ValueError)):driver.run_target_learning(owned,raw,(7,))
                    paths=[r['path']for r in owned.report['requests']]
                    self.assertNotIn('/api/resync',paths)
                    if case=='prelearned':self.assertNotIn('/api/skills/learn',paths)
                    return
                driver.run_target_learning(owned,raw,(7,))
            self.assertTrue(owned.page.reloaded);self.assertEqual(owned.report['status'],'passed')
            paths=[r['path']for r in owned.report['requests']]
            self.assertEqual(paths.count('/api/skills/learn'),1);self.assertEqual(paths.count('/api/resync'),1)
            self.assertFalse(any('/allocate' in p or '/skill/' in p for p in paths))
            self.assertTrue(owned.report['learning_cancel_zero_POST']);self.assertTrue(owned.report['counter_learning_reload_zero_POST'])
            self.assertEqual(owned.report['counter_learning_receipt']['receipt']['observed']['skill'],dict(skill=7,level=0,allocated_sp=0))

    def test_single7_real_complete_chain(self):self.run_single7_fixture()

    def test_single7_prelearned_partial_cancel_reload_no_followup(self):
        for case in ('prelearned','missing49','missingA7','unknown','cancel_post','reload_post'):
            with self.subTest(case=case):self.run_single7_fixture(case)

if __name__ == '__main__': unittest.main()
