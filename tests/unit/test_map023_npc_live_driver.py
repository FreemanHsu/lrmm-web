"""T639 small offline boundary checks; no actual preflight/browser/network."""
import _paths
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_map023_npc_live as d


def state():
    r=d.read(d.ROOT/d.REPORT)
    return deepcopy(next(x['state'] for x in r['steps'] if x['step']=='before_normal_close'))


def reference(s):return {k:deepcopy(s['world'][k]) for k in d.FIELDS}


class DriverTests(unittest.TestCase):
    def setUp(self):
        p=patch.object(socket,'socket',side_effect=AssertionError('Unit network forbidden'));p.start();self.addCleanup(p.stop)
    def test_latest_baseline_and_fresh_gateway_are_distinct(self):
        ref=d.historical();self.assertEqual(ref['inventory']['pocket']['3']['item'],5905)
        self.assertEqual(ref['inventory']['pocket']['4']['item'],5904)
        r=d.read(d.ROOT/d.REPORT);s=deepcopy(r['terminal_state'])
        with self.assertRaises(AssertionError):d.offline(s,252)
        s['retry']=0
        with self.assertRaises(AssertionError):d.offline(s,252)
        s['transport']['last_close']=None;d.offline(s,252)
    def test_assets_bind_current_full_state_and_allow_only_map_position_ids(self):
        s=state();ref=reference(s);d.assets(ref,s)
        s['world']['map']='023';s['world']['player'].update(cell=[150,80],entity_id=55)
        s['world']['inventory_previous']=None;d.assets(ref,s,cross_entry=True)
        for target,key,value in ((s['world']['player'],'gold',1),(s['world']['player'],'hp',55),
                                 (s['world']['quests'],'2',1),(s['world']['inventory']['pocket']['1'],'count',98)):
            original=target[key];target[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):d.assets(ref,s)
            target[key]=original
    def test_old_receipt_cannot_turn_into_ack_and_no_new_operations(self):
        for kind in ('confirmed','new_inventory','npc','combat'):
            s=state();ref=reference(s)
            if kind=='confirmed':s['world']['inventory_previous']['operation']['status']='confirmed'
            elif kind=='new_inventory':s['world']['inventory_operation']={'status':'pending'}
            elif kind=='npc':s['npc_session']['pending']={'x':1}
            else:s['world']['combat']['events']=[dict(source='3:'+str(s['world']['player']['entity_id']),target='4:1',damage=0)]
            with self.subTest(kind=kind),self.assertRaises(AssertionError):d.assets(ref,s)
    def test_fresh_current_npc_identity_absence_and_ambiguity(self):
        s=state();s['world']['map']='023';s['world']['entities']={}
        self.assertIsNone(d.npc(s,39))
        e=dict(kind=5,id=0,key='5:0',resource=39,cell=[162,81],entry_generation=7)
        s['world']['entities'][e['key']]=e;self.assertEqual(d.npc(s,39),e)
        for key,val in (('key','5:1'),('entry_generation',0),('id',True)):
            old=e[key];e[key]=val
            with self.subTest(key=key),self.assertRaises(AssertionError):d.npc(s,39)
            e[key]=old
        s['world']['entities']['5:1']=dict(e,id=1,key='5:1')
        with self.assertRaises(AssertionError):d.npc(s,39)
    def test_budget_is_bounded_no_business_no_replay_but_owned_cleanup(self):
        b=d.Budget();b.claim(d.LOGIN,{},{});b.claim(d.SELECT,{},{});
        for _ in range(160):b.claim(d.MOVE,{}, {})
        with self.assertRaises(AssertionError):b.claim(d.MOVE,{}, {})
        b.claim(d.LOGOUT,{}, {})
        for path in (d.MOVE,'/api/npc/open','/api/inventory/transfer',d.LOGIN,d.RESYNC):
            c=d.Budget();c.claim(d.LOGIN,{},{});c.claim(d.SELECT,{},{});c.claim(d.RESYNC,{}, {})
            with self.subTest(path=path),self.assertRaises(AssertionError):c.claim(path,{}, {})
            c.claim(d.LOGOUT,{}, {})
    def test_neighborhood_planner_avoids_blocked_center_and_gates(self):
        s=state();s['world']['map']='023';c=s['world']['map_collision'];c.update(map='023',epoch=s['epoch'])
        flags=bytearray(65536)
        for x in range(161,164):
            for y in range(80,83):flags[x*256+y]=7
        c['flags_b64']=base64.b64encode(flags).decode();c['metadata_b64']=base64.b64encode(bytes(131072)).decode()
        s['latest'][0].update(cell=[145,81],target=[145,81]);s['bridge_ms']=s['latest'][0]['received_ms']
        plan=d.navigation(s,[162,81]);self.assertNotEqual(plan['target'],[162,81])
        self.assertTrue(all(not flags[x*256+y] for x,y in plan['path']))
        with self.assertRaises(AssertionError):d.navigation(s,[162,81],gate=101)
    def test_cleanup_uses_connection_attempt_not_public_map_epoch(self):
        with tempfile.TemporaryDirectory() as directory:
            a=argparse.Namespace(before_epoch=252,source_commit='a'*40,loaded_gateway_commit='a'*40,
                gateway_pid=123,root_lease_sha256='b'*64,offline_state_sha256='c'*64)
            s=state();s.update(epoch=255,retry=0);s['world']['map']='023'
            s['transport'].update(last_close=None,zone_connections=1,handoffs=[])
            s['packet_counts'].update({'zone:receive:176':2,'zone:receive:177':0,'zone:send:100':1,'zone:receive:101':1})
            r=d.Run(a,{},reference(s),Path(directory));r.owned=True;r.epoch=255;r.attempt=253;r.gates=2;r.current_map='023'
            r.budget.counts={d.LOGIN:1};r.state=Mock(return_value=s);r.page=Mock()
            final=deepcopy(d.read(d.ROOT/d.REPORT)['terminal_state']);final.update(epoch=256,retry=0)
            final['transport']['last_close']=dict(epoch=253,complete=True,roles=['login','manager','zone'])
            r.wait=Mock(return_value=final);r.cleanup();self.assertTrue(r.report['ended_offline'])
            self.assertEqual(r.report['close_identity']['attempt'],253)
            final['transport']['last_close']['epoch']=255
            with self.assertRaises(AssertionError):d.offline(final,256,attempt=253,zones=1)
    def test_sprite_probe_records_real_original_draw_contribution_only(self):
        # Tiny fake canvas is strictly an offline unit counterexample, never a live scene.
        script='''const calls=[],ctx={canvas:{width:200,height:200},pixels:new Uint8Array(16),
          getImageData(){return {data:this.pixels.slice()}},drawImage(){calls.push('draw');this.pixels[0]=7}};
          global.window=global;global.worldPreview={live:{epoch:8},data:{map:'023'}};
          const im={src:'npc/39.png',complete:true,naturalWidth:128};
          global.gameplay={ctx,images:{'npc:39':im},drawEntity(e){ctx.drawImage(im,0,0,2,2,10,10,2,2)}};
          const e={kind:5,key:'5:0',resource:39,entry_generation:4};
          ('''+d.SPRITE_PROBE+''')();gameplay.drawEntity(e);
          if(calls.length!==1||t639Probe.rows['8:5:0:4'].changed_pixels!==1)throw Error('original contribution absent');
          worldPreview.live.epoch=9;ctx.pixels[0]=0;gameplay.drawEntity({...e,entry_generation:5});
          if(t639Probe.rows['9:5:0:5'].epoch!==9)throw Error('new identity missing');
          ctx.pixels[0]=7;gameplay.drawEntity({...e,entry_generation:6});
          if(t639Probe.rows['9:5:0:6'].changed_pixels!==0)throw Error('unchanged draw falsely claimed');'''
        subprocess.run(['node','-e',script],check=True,capture_output=True,text=True,timeout=5)
    def test_no_implicit_execution(self):
        with self.assertRaises(AssertionError):d.main([])
        self.assertIs(d.Run.wait_auth,d.t.Run.wait_auth)
        self.assertIs(d.transition,d.route.transition)


if __name__=='__main__':unittest.main()
