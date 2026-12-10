"""T1435 pure Owned/UI substitute; real allocation/cast/asset proof, never live."""
from copy import deepcopy
import importlib.util,json,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_self_effect_family_live as driver
import test_single7_assets as fixture

class SingleSevenFlowTests(unittest.TestCase):
    def run_flow(self,case=None):
        initial,rawrows=fixture.historical()
        if case=='preallocated':next(r for r in initial['world']['skills']if r['skill']==7).update(level=1,allocated_sp=5)
        with TemporaryDirectory() as directory:
            raw=Path(directory)/'packets.ndjson';raw.write_text('')
            class Locator:
                def __init__(self,name):self.name=name
                def is_hidden(self):return not owned.page.skills
                def is_visible(self):return owned.page.skills
                def focus(self):pass
                def select_option(self,value):pass
                def fill(self,value):pass
                def click(self):
                    if case=='cancel_post' and self.name=='#skill-allocation-cancel':owned.report['requests'].append(dict(path='/api/skills/allocate',body={}))
            class Keyboard:
                def press(self,key):assert key=='i';owned.page.skills=True
            class Page:
                def __init__(self):self.skills=False;self.keyboard=Keyboard();self.reloaded=False
                def goto(self,*args,**kwargs):pass
                def locator(self,name):return Locator(name)
                def wait_for_function(self,*args,**kwargs):pass
                def evaluate(self,expression,*args):
                    if expression=='window.selfEvasionUI.preview?.mp':return owned.s['world']['player']['stats'][11]
                def reload(self,**kwargs):
                    self.reloaded=True
                    if case=='reload_post':owned.report['requests'].append(dict(path='/api/skill/self-effect',body={}))
            class Owned:
                def __init__(self):
                    self.page=Page();self.report=dict(requests=[],steps=[],errors=[]);self.extra_sources=();self.source={};self.s=None;self.rows=[];self.ended=False
                def flush(self):raw.write_text(''.join(json.dumps(r)+'\n'for r in self.rows))
                def select_owned_character(self,slot,name):
                    assert (slot,name)==(2,'1707120702')
                    self.report['requests'] += [dict(path='/api/login',body=dict(select_character=True)),dict(path='/api/characters/select',body=dict(slot=slot,name=name))]
                    self.s=deepcopy(initial);self.rows=deepcopy(rawrows);self.flush()
                def state(self):return deepcopy(self.s)
                def snapshot(self,label,state=None):
                    s=self.state()if state is None else deepcopy(state);self.report['steps'].append(dict(step=label,state=s));return s
                def wait(self,predicate,**kwargs):
                    if predicate(self.s):return self.state()
                    if self.report.get('single7_cast_receipt') and not self.ended and case!='no_end':
                        self.s,self.rows=fixture.ended(self.s,self.rows);self.ended=True;self.flush()
                        if predicate(self.s):return self.state()
                    raise AssertionError('Synthetic wait has no further evidence')
                def click(self,selector,path,body,**kwargs):
                    before=self.s['bridge_ms']
                    if path=='/api/skills/allocate':self.s,request,self.rows=fixture.allocated(self.s,self.rows)
                    elif path=='/api/skill/self-effect':self.s,request,self.rows=fixture.casted(self.s,self.rows)
                    else:raise AssertionError('Unknown test dispatch')
                    assert {k:v for k,v in request.items()if k!='request_id'}==body
                    self.report['requests'].append(dict(path=path,body=deepcopy(request)))
                    missing={'missing47':'47','missing99':'99'}.get(case)
                    if missing:self.rows=[r for r in self.rows if not(r['received_ms']>before and r['data'].startswith(missing))]
                    if case=='unconfirmed' and path=='/api/skills/allocate':self.s['skill_allocation_operation']['status']='unconfirmed'
                    if case=='unexplained_mp' and path=='/api/skill/self-effect':self.s['world']['player']['stats'][11]+=1
                    self.flush()
                def write(self,path,body,action,**kwargs):
                    assert path=='/api/resync';self.report['requests'].append(dict(path=path,body=deepcopy(body)))
                    self.s,self.rows=fixture.recovered(self.s,self.rows);self.flush()
                def shot(self,*args):pass
                def save(self):pass
                def close(self):self.report['requests'].append(dict(path='/api/logout',body={}));self.report.update(ended_offline=True,normal_close_verified=True)
            owned=Owned()
            with patch.object(driver,'source_hashes',return_value={}):
                if case:
                    with self.assertRaises((AssertionError,ValueError)):driver.run_single7(owned,raw)
                    paths=[r['path']for r in owned.report['requests']]
                    self.assertNotIn('/api/resync',paths)
                    if case in ('preallocated','cancel_post','missing47','unconfirmed'):self.assertNotIn('/api/skill/self-effect',paths)
                    if case=='preallocated':self.assertNotIn('/api/skills/allocate',paths)
                    if case=='missing47':self.assertIn('single7_allocation_result',[r['step']for r in owned.report['steps']])
                    if case=='missing99':self.assertIn('single7_cast_result',[r['step']for r in owned.report['steps']])
                    return
                driver.run_single7(owned,raw)
            self.assertEqual(owned.report['status'],'passed');self.assertTrue(owned.page.reloaded)
            self.assertEqual(tuple(r['path']for r in owned.report['requests']),driver.SINGLE7_POSTS)
            for key in ('single7_allocation_cancel_zero_POST','single7_cast_cancel_zero_POST','single7_reload_zero_POST','single7_server_effect_end_verified','single7_recovery_verified'):self.assertIs(owned.report[key],True)
            self.assertTrue(owned.report['single7_raw_proofs']['end45'])
            self.assertEqual(owned.s['world']['skill_points'],initial['world']['skill_points']-5)
            self.assertEqual([r for r in owned.s['world']['skills']if r['skill']==7],[dict(skill=7,level=1,allocated_sp=5)])
    def test_actual_models_complete_synthetic_chain(self):self.run_flow()
    def test_missing_or_unknown_evidence_stops_followup(self):
        for case in ('preallocated','missing47','unconfirmed','missing99','no_end','unexplained_mp','cancel_post','reload_post'):
            with self.subTest(case=case):self.run_flow(case)
    def test_exact_http_budget_and_raw_lines(self):
        for n in range(7):driver.single7_http_budget([dict(path=p)for p in driver.SINGLE7_POSTS[:n]])
        for paths in (driver.SINGLE7_POSTS+('/api/logout',),('/api/login','/api/move'),driver.SINGLE7_POSTS[:3]+('/api/resync',)):
            with self.assertRaises(AssertionError):driver.single7_http_budget([dict(path=p)for p in paths])
        with self.assertRaises(AssertionError):driver.single7_http_budget([],final=True)
        with TemporaryDirectory() as d:
            p=Path(d)/'raw';p.write_text('{"epoch":1}')
            with self.assertRaises(AssertionError):driver.single7_rows(p,0)
            with self.assertRaises(AssertionError):driver.single7_rows(p,True)
if __name__=='__main__':unittest.main(verbosity=2)
