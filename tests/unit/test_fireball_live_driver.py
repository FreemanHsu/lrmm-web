"""Pure selection/proof audit of the opt-in driver; no browser or server."""
import _paths
from copy import deepcopy
import importlib.util
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch
BROWSER=Path(__file__).resolve().parents[1]/'browser'
sys.path.insert(0,str(BROWSER))
import test_fireball_live as driver

class FireballLiveDriverTests(unittest.TestCase):
    def test_exit_arrival_waits_for_authoritative_new_entry_without_resending(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        start={'epoch':1,'world':{'map':'111','player':{'hp':100}}}
        arrived={'epoch':2,'world':{'map':'112','player':{'hp':100}}}
        page=Mock();page.evaluate.return_value=None
        x=SimpleNamespace(page=page,state=lambda:start,snapshot=Mock(),write=Mock())
        def wait(predicate,timeout):
            self.assertEqual(timeout,40)
            self.assertFalse(predicate(start))
            self.assertFalse(predicate(dict(arrived,epoch=1)))
            self.assertTrue(predicate(arrived))
            return arrived
        x.wait=wait
        with patch.object(driver,'complete',return_value=True):
            self.assertEqual(driver.walk(x,[209,120],transition='112'),arrived)
        x.write.assert_not_called();x.snapshot.assert_called_once_with('entered_112',arrived)
        def timed_out(*args,**kwargs):raise AssertionError('Timed out; no resend')
        x.wait=timed_out
        with patch.object(driver,'complete',return_value=True),self.assertRaisesRegex(AssertionError,'Timed out'):
            driver.walk(x,[209,120],transition='112')
        x.write.assert_not_called()

    def test_visibility_survey_is_finite_and_uses_only_current_visible_entities(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        empty={'epoch':1,'world':{'map':'112','entities':{}}}
        visible=deepcopy(empty);visible['world']['entities']={'4:2':{'kind':4,'status':0,'hp':100}}
        x=SimpleNamespace(page=Mock(),snapshot=Mock(),state=lambda:empty,wait=Mock(side_effect=AssertionError('no visible entity')))
        x.page.evaluate.return_value=[32,174]
        with patch.object(driver,'complete',return_value=True),patch.object(driver,'walk',return_value=empty) as walk:
            with self.assertRaisesRegex(AssertionError,'bounded survey'):driver.ensure_monster_visibility(x,empty)
            self.assertEqual(walk.call_count,2)
            walk.reset_mock()
            self.assertIs(driver.ensure_monster_visibility(x,visible),visible)
            walk.assert_not_called()
            with self.assertRaisesRegex(AssertionError,'context changed'):driver.ensure_monster_visibility(x,dict(empty,world={'map':'111','entities':{}}))
            walk.assert_not_called()

    def test_visibility_survey113_keeps_starting_map_and_stops_on_handoff(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        empty={'epoch':1,'world':{'map':'113','entities':{}}}
        changed={'epoch':2,'world':{'map':'112','entities':{}}}
        x=SimpleNamespace(page=Mock(),snapshot=Mock(),state=lambda:empty,wait=Mock(side_effect=AssertionError('no visible entity')))
        x.page.evaluate.return_value=[32,174]
        with patch.object(driver,'complete',return_value=True),patch.object(driver,'walk',return_value=empty) as walk:
            with self.assertRaisesRegex(AssertionError,'bounded survey'):driver.ensure_monster_visibility(x,empty)
            self.assertEqual(walk.call_count,2)
            walk.reset_mock();x.wait.return_value=changed;x.wait.side_effect=None
            with self.assertRaisesRegex(AssertionError,'context changed'):driver.ensure_monster_visibility(x,empty)
            self.assertEqual(walk.call_count,1)

    def state(self):
        return {'fireball_capability':dict(skill=8,level=5,target='monster',mp_cost=65,max_distance=8,cooldown_ms=3500),'latest':[dict(slot=0,cell=[10,10],target=[10,10],position_valid=True)],'world':{'player':{'stats':[0]*11+[130]},'skills':[dict(skill=8,level=5)],'entities':{'4:23':dict(key='4:23',kind=4,id=23,resource=1,entry_generation=7,status=0,hp=100,cell=[11,10])}}}
    def test_selects_only_current_stationary_in_range_monster(self):
        s=self.state();self.assertEqual(driver.choose(s)['key'],'4:23')
        for edit in (lambda s:s['world']['entities']['4:23'].update(deadline=1),lambda s:s['world']['entities']['4:23'].update(target=[12,10]),lambda s:s['latest'][0].update(position_requires_resync=True),lambda s:s['world']['player']['stats'].__setitem__(11,64),lambda s:s['world']['entities']['4:23'].update(status=1),lambda s:s['world']['entities']['4:23'].update(cell=[20,20])):
            q=deepcopy(s);edit(q)
            with self.assertRaises(AssertionError):driver.choose(q)
    def test_success_damage_and_adjacent_regeneration_are_actual_raw_only(self):
        packet=lambda result,damage:struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,result,8,damage)
        rows=[dict(epoch=2,data=bytes([0xbd,3,11])+struct.pack('<H',v)) for v in (132,67)]
        for row in rows:row['data']=row['data'].hex()
        rows +=[dict(epoch=2,data=packet(1,123).hex(),redactions=[])]
        result=driver.proofs(rows,2,{'key':'4:23'},130)
        self.assertEqual(result['alarms'][0]['damage'],123);self.assertEqual(result['adjacent_mp_debits'][0]['before'],132)
        rows[-1]['redactions']=[dict(offset=6,length=2)]
        with self.assertRaises(AssertionError):driver.proofs(rows,2,{'key':'4:23'},130)
        rows[-1]['data']=packet(14,0xbeef).hex();result=driver.proofs(rows,2,{'key':'4:23'},130)
        self.assertNotIn('damage',result['alarms'][0]);self.assertEqual(result['alarms'][0]['raw_result'],14)
        self.assertEqual(driver.proofs(rows,3,{'key':'4:23'},130)['alarms'],[])
    def test_asset_diff_never_discards_duration_or_unknown_changes(self):
        a={'inventory':{'pocket':{'1':{'item':9001,'duration':50,'count':1}}},'stats':[1,2]}
        b=deepcopy(a);b['inventory']['pocket']['1']['duration']=49;b['inventory']['pocket']['1']['count']=2;b['stats'][1]=3
        result=driver.differences(a,b)
        self.assertEqual([x['path'] for x in result],['/inventory/pocket/1/count','/inventory/pocket/1/duration','/stats'])
        self.assertEqual(a['inventory']['pocket']['1']['duration'],50)
    def test_shared_approach_retains_distance_path_and_every_party_native_gate(self):
        import json
        import subprocess
        from unittest.mock import Mock
        x=Mock();x.report={};x.page.evaluate.return_value=None
        s=self.state()
        with self.assertRaisesRegex(AssertionError,'No bounded approach'):
            driver.approach_visible_monster(x,s)
        script,entities=x.page.evaluate.call_args.args
        # Execute the actual planner expression against a tiny navigation fixture.
        harness=r'''const planner=eval('('+process.argv[1]+')');
        const results=[];
        for(const mode of ['ok','distance24','distance25','path18','ownerGate','petGate','local18','reported50','generation']){
          const bytes=Buffer.alloc(131072);bytes.writeUInt16LE(152,2*(5*256+5));
          const actors=Array.from({length:4},(_,slot)=>({serverSlot:slot,generation:1,cell:{x:10,y:10,local:true}}));
          let nativeCalls=0;
          global.worldPreview={sim:{player:actors[0],pets:actors.slice(1)},liveWorld:{map_collision:{metadata_b64:bytes.toString('base64')}},
            live:{motion:new Map(actors.map(a=>[a.serverSlot,{generation:mode==='generation'&&a.serverSlot===3?2:1,cell:[10,10]}]))},
            nav:{find:()=>({status:'ok',path:Array( mode==='path18'?18:17).fill({x:10,y:10})}),
              findNative:(from,to,pet)=>{const slot=Math.floor(nativeCalls++/2)%4;
                const gate=mode==='ownerGate'&&slot===0||mode==='petGate'&&slot===3;
                const length=mode==='local18'&&from.local?18:mode==='reported50'&&!from.local?50:2;
                return {status:'ok',path:Array(length).fill(gate?{x:5,y:5}:{x:10,y:10})}}},
            planMove:()=>({status:'ok',actors:actors.map(a=>({slot:a.serverSlot,generation:1,target:[12,10]}))})};
          const distance=mode==='distance24'?24:mode==='distance25'?25:9;
          results.push([mode,planner([{key:'4:23',cell:[10+distance,10]}])!==null]);
        }process.stdout.write(JSON.stringify(results));'''
        result=subprocess.run(['node','-e',harness,script],capture_output=True,text=True,check=True)
        self.assertEqual(dict(json.loads(result.stdout)),dict(ok=True,distance24=True,distance25=False,
            path18=False,ownerGate=False,petGate=False,local18=False,reported50=False,generation=False))
        walker=Mock(return_value=s);x.page.evaluate.return_value=dict(cell=[12,10],key='4:23',length=17)
        self.assertIs(driver.approach_visible_monster(x,s,walker=walker),s)
        walker.assert_called_once_with(x,[12,10],limit=4)

if __name__=='__main__':unittest.main()
