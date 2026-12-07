"""T550 targeted offline production-bridge tests; temporary runtime, no sockets."""
import _paths
import asyncio
import base64
from copy import deepcopy
import importlib.util
import io
import contextlib
from pathlib import Path
import socket
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid
import test_standalone
import test_pet_summon_session as fixture
from test_storage_item_session import packet
from pet_snapshot import PetSnapshot

spec=importlib.util.spec_from_file_location('t546_probe',_paths.ROOT/'tests/browser/test_shop90_catalog_current.py')
probe=importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)


def inventory_body(rows):
    return bytes((0x68,len(rows)))+b''.join(bytes((r['slot'],))+packet(r,'pocket')[3:] for r in rows.values())+b'\x00'


class DriverTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        guard=patch.object(socket,'socket',side_effect=AssertionError('Network forbidden')); guard.start(); self.addCleanup(guard.stop)
        with patch.object(test_standalone,'StandaloneBridge',probe.Probe): await fixture.PetSummonSessionTests.asyncSetUp(self)
        b=self.b; self.reference,self.protected=probe.baseline(); b.epoch=probe.ENTRY_EPOCH; b.retry=0
        b._selected_character=deepcopy(probe.IDENTITY); b.client.character.update(**probe.IDENTITY,type=0)
        b.world.update(deepcopy(self.reference)); b.world['entities']={'5:7':dict(key='5:7',id=7,kind=5,resource=90,cell=[90,100])}
        b.latest={0:dict(slot=0,cell=[75,91],target=[75,91],position_valid=True,position_requires_resync=False,budget=4,received_ms=probe.now(),deadline=5000)}
        b.motion_proof=True; b.width=b.height=256; b.flags=bytes(65536); b.pending=None
        b.world['combat']={'target':None}; b.world['pickup_pending']={}
        b.world['map_collision']=dict(status='active',epoch=probe.ENTRY_EPOCH,map='057',width=256,height=256,flags_b64=base64.b64encode(b.flags).decode())
        b.pet_snapshot=PetSnapshot(); b.reset_owner_pet_entry(); b.reset_starter_reward_entry(); b.reset_storage_entry(); b.reset_shop_entry()
        b.gold_context=(b.epoch,b.client,b.world)
        entry=deepcopy(probe.read_json(probe.ROOT/probe.FAILED_REPORT)['entry_packets'][0])
        entry['epoch']=probe.ENTRY_EPOCH
        b.entry_packets=[entry]; b.observed_packets=[]
        for row in self.reference['pets'].values(): await b.on_packet(b'\x67'+bytes.fromhex(row['record_hex']),200)
        await b.on_packet(inventory_body(self.reference['inventory']['pocket']),201)
        b.asset_reference=deepcopy(probe.verify_assets(b,self.reference,initial=True))
        b.client.zone.trace=b.trace; b.install_send_guard(b.client); b.zone_sends.clear(); b.desired=True
        await b.client.send_guarded(b'\x69',lambda:True)
        b.selections=[dict(epoch=probe.ENTRY_EPOCH,automatic=False,selected=deepcopy(probe.IDENTITY))]
        self.obj=dict(epoch=probe.ENTRY_EPOCH,request_id=str(uuid.uuid4()),npc_key='5:7',expected_resource=90)

    async def asyncTearDown(self): await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def opened(self):
        result=await self.b.api_post('/api/shop/open',self.obj); self.assertEqual(result['status'],'pending')
        # Preserve unknown kind, duplicate resource, zero and full unsigned price.
        raw=bytes((0x9c,7,0,137,3))+b''.join(struct.pack('<BII',*r) for r in [(2,3704,5000),(2,3704,0),(255,123,4294967295)])
        await self.b.on_packet(raw,300); return raw

    async def test_actual_production_catalog_raw_order_tax_duplicate_rows_and_close(self):
        raw=await self.opened(); b=self.b; c=probe.verify_catalog(b)
        self.assertEqual(c['tax_ratio'],137); self.assertEqual([r['slot'] for r in c['items']],[0,1,2])
        self.assertEqual(b.observed_packets[-1]['body_hex'],raw.hex()); probe.verify_budget(b)
        await b.api_post('/api/shop/close',dict(epoch=probe.ENTRY_EPOCH,request_id=self.obj['request_id']))
        self.assertIsNone(b.shop_session.catalog); self.assertEqual(b.zone_sends,{'105':1,'155':1})
        probe.verify_assets(b,self.reference)

    async def test_single_catalog_consumed_before_await_and_no_repeat(self):
        b=self.b
        async def drain():
            self.assertTrue(b.open_attempted)
            with self.assertRaises(AssertionError): await b.api_post('/api/shop/open',self.obj)
        self.drain_hook=drain
        await b.api_post('/api/shop/open',self.obj)
        self.assertEqual(b.write_counts['155'],1)

    async def test_target_identity_and_real_distance_not_config_hint(self):
        b=self.b; b.world['entities']['5:7']['cell']=[100,104]
        self.assertFalse(probe.near(b,probe.current_npc(b)))
        with self.assertRaises(AssertionError): await b.api_post('/api/shop/open',self.obj)
        b.world['entities']={}; self.assertIsNone(probe.current_npc(b))
        with self.assertRaises(AssertionError): await b.api_post('/api/shop/open',self.obj)
        self.assertEqual(b.write_counts['155'],0)

    async def test_identity_epoch_pet_raw_gold_drift_fail(self):
        b=self.b
        for change in ('identity','epoch','pet','gold'):
            with self.subTest(change=change):
                old=deepcopy(b.world); old_identity=deepcopy(b.client.character)
                if change=='identity': b.client.character['type']=1
                elif change=='epoch': b.epoch=probe.FINAL_EPOCH
                elif change=='pet': b.world['pets']['1:5']['record_hex']='00'*120
                else: b.world['player']['gold']+=1
                with self.assertRaises(AssertionError): probe.verify_assets(b,self.reference)
                b.world=old; b.client.character=old_identity; b.epoch=probe.ENTRY_EPOCH

    async def test_zero_economics_even_direct_guarded_send(self):
        for op in (0x9d,0x9e,0xf7,0x81,0x98):
            with self.subTest(op=op):
                before=len(self.frames)
                with self.assertRaises(AssertionError): await self.b.client.send_guarded(bytes((op,)),lambda:True)
                self.assertEqual(len(self.frames),before)
        with self.assertRaises(AssertionError): await self.b.api_post('/api/storage/open',{})

    async def test_move_real75_feedback_and_raw_not_local_target(self):
        b=self.b; b.world['entities']['5:7']['cell']=[100,104]
        plan=probe.plan_move(b,probe.current_npc(b),elapsed_ms=0); before=deepcopy(b.latest[0])
        start=len(b.observed_packets)
        response=await b.api_post('/api/move',dict(epoch=probe.ENTRY_EPOCH,targets=[plan['target']]))
        with self.assertRaises(AssertionError): probe.verify_move_feedback(b,response,plan['target'],start)
        self.assertIsNotNone(b.pending); self.assertEqual(b.latest[0],before)
        raw=b'\x75'+bytes([78,93,*plan['target']])+struct.pack('<I',5000)
        await b.on_packet(raw,400)
        self.assertIsNone(b.pending); self.assertEqual(b.latest[0]['cell'],[78,93])
        probe.verify_move_feedback(b,response,plan['target'],start)
        with self.assertRaises(AssertionError): probe.verify_move_feedback(b,dict(response,request_id=-1),plan['target'],start)
        self.assertEqual(b.observed_packets[-1]['body_hex'],raw.hex()); self.assertEqual(b.zone_sends['114'],1)
        b.latest[0].update(cell=[88,98],target=[89,99]); self.assertTrue(probe.near(b,probe.current_npc(b)))

    async def test_plan_uses_current_flags_and_bounded_hint_without_injecting_entity(self):
        b=self.b; b.world['entities']={}; plan=probe.plan_move(b,None,elapsed_ms=0)
        self.assertEqual(plan['path'][0],[75,91]); self.assertNotEqual(plan['target'],[100,104])
        self.assertEqual(b.world['entities'],{}); self.assertLessEqual(len(plan['path']),17)
        b.flags=bytes([1])*65536
        with self.assertRaises(Exception): probe.plan_move(b,None,elapsed_ms=0)

    async def test_failed_actual_trajectory_replans_forward_without_claiming_arrival(self):
        r=probe.read_json(probe.ROOT/probe.FAILED_REPORT)
        collision=r['steps'][0]['state']['world']['map_collision']
        b=self.b; b.width=collision['width']; b.height=collision['height']
        b.flags=base64.b64decode(collision['flags_b64']); b.world['entities']={}
        b.latest[0]=deepcopy(r['walks'][0]['after']); before=deepcopy(b.latest[0])
        self.assertEqual(before['cell'],[75,91]); self.assertEqual(before['target'],[81,92])
        self.assertEqual(r['walks'][1]['plan']['target'],[80,92])
        for elapsed in (0,1000,2500):
            plan=probe.plan_move(b,None,elapsed_ms=elapsed)
            self.assertNotIn(plan['target'],plan['reported_path'])
            self.assertGreater(plan['target'][0],81)
            self.assertLess(max(abs(plan['target'][i]-[100,104][i]) for i in (0,1)),19)
            self.assertEqual(b.latest[0],before)
        self.assertFalse(probe.near(b,dict(cell=[100,104])))
        self.assertNotEqual(probe.plan_move(b,None,elapsed_ms=1000)['planning_cell'],[75,91])

    async def test_fresh_entry_position_can_differ_but_assets_cannot(self):
        b=self.b; b.world['player']['cell']=[84,95]
        b.latest[0].update(cell=[84,95],target=[84,95])
        with self.assertRaises(AssertionError): probe.verify_assets(b,self.reference,initial=True)
        # Synthetic new66 encodes a different recovery position; never edit the archive.
        raw=bytearray.fromhex(b.entry_packets[0]['body_hex']); raw[23:25]=bytes([84,95])
        b.entry_packets[0]['body_hex']=raw.hex()
        probe.verify_assets(b,self.reference,initial=True)
        plan=probe.plan_move(b,dict(cell=[100,104]),elapsed_ms=0)
        self.assertEqual(plan['reported_cell'],[84,95])
        self.assertEqual(plan['path'][0],[84,95])
        b.world['player']['gold']+=1
        with self.assertRaises(AssertionError): probe.verify_assets(b,self.reference,initial=True)

    async def test_estimated_arrival_never_opens_and_refresh_needs_matching75(self):
        b=self.b; npc=b.world['entities']['5:7']; npc['cell']=[100,104]
        b.latest[0].update(cell=[75,91],target=[95,100])
        before=deepcopy(b.latest[0])
        paced=probe.motion_reference(b,npc,pacing=True,elapsed_ms=12000)
        self.assertEqual(paced['planning_cell'],[95,100]); self.assertEqual(paced['remaining_ms'],0)
        self.assertEqual(b.latest[0],before); self.assertFalse(probe.near(b,npc))
        with self.assertRaises(AssertionError): await b.api_post('/api/shop/open',self.obj)
        plan=probe.plan_move(b,npc,elapsed_ms=12000); start=len(b.observed_packets)
        response=await b.api_post('/api/move',dict(epoch=probe.ENTRY_EPOCH,targets=[plan['target']]))
        with self.assertRaises(AssertionError): probe.verify_move_feedback(b,response,plan['target'],start)
        await b.on_packet(b'\x75'+bytes([95,100,*plan['target']])+struct.pack('<I',5100),probe.now())
        probe.verify_move_feedback(b,response,plan['target'],start)
        self.assertTrue(probe.near(b,npc)); self.assertEqual(b.write_counts['155'],0)

    async def test_missing75_timeout_keeps_request_and_phase_reason_without_reentry(self):
        b=self.b; plan=probe.plan_move(b,None,elapsed_ms=0)
        response=await b.api_post('/api/move',dict(epoch=probe.ENTRY_EPOCH,targets=[plan['target']]))
        b.set_phase('reconnecting',reason='Movement confirmation timeout')
        d=b.phase_diagnostics[-1]
        self.assertEqual(d['reason'],'Movement confirmation timeout')
        self.assertEqual(d['pending']['id'],response['request_id'])
        self.assertEqual(d['pending']['targets'],[plan['target']])
        self.assertEqual(d['latest']['cell'],[75,91]); self.assertFalse(b.desired)
        self.assertEqual(b.boundary_failure['phase_reason'],d['reason'])
        self.assertEqual(b.write_counts['155'],0)

    async def test_unknown_or_auth_raw_not_recorded_and_asset_mutation_stops(self):
        b=self.b; before=deepcopy(b.observed_packets)
        await b.on_packet(b'\x65synthetic-auth-canary',400)
        self.assertEqual(b.observed_packets,before)
        with self.assertRaises(AssertionError): await b.on_packet(b'\xbe'+struct.pack('<I',9099),401)
        self.assertFalse(b.desired); self.assertIsNotNone(b.boundary_failure)

    async def test_no_uncontrolled_reentry_or_transition(self):
        for phase in ('reconnecting','transitioning'):
            self.b.desired=True; self.b.set_phase(phase)
            self.assertFalse(self.b.desired); self.assertIsNotNone(self.b.boundary_failure)

    async def test_old_uuid_bounds_and_move_budget_stop_before_write(self):
        b=self.b; old=dict(self.obj,request_id='baad66be-c3e4-4e75-b9e8-7831e691ba6e')
        with self.assertRaises(AssertionError): await b.api_post('/api/shop/open',old)
        with self.assertRaises(AssertionError): await b.api_post('/api/move',dict(epoch=probe.ENTRY_EPOCH,targets=[[111,104]]))
        b.move_attempts=probe.MAX_MOVES
        with self.assertRaises(AssertionError): await b.api_post('/api/move',dict(epoch=probe.ENTRY_EPOCH,targets=[[80,95]]))
        self.assertEqual(b.zone_sends,{'105':1})

    async def test_duplicate_catalog_and_raw_projection_mismatch_fail(self):
        raw=await self.opened(); b=self.b
        b.shop_session.catalog['tax_ratio']=100
        with self.assertRaises(AssertionError): probe.verify_catalog(b)
        b.shop_session.catalog['tax_ratio']=137
        await b.on_packet(raw,301)
        with self.assertRaises(AssertionError): probe.verify_catalog(b)

    async def test_checkpoint_failure_stops_and_incomplete_cleanup_fails(self):
        b=self.b
        def fail(): raise OSError('synthetic disk')
        b.checkpoint=fail
        with self.assertRaises(OSError): await b.on_packet(b'\x75'+bytes((75,91,76,92))+struct.pack('<I',9),400)
        self.assertFalse(b.desired); self.assertIsNotNone(b.boundary_failure)
        async def logout():
            b.phase='offline'; b.client=None; b.world=None; b.ready=False
            b.last_connection_close=dict(epoch=probe.ENTRY_EPOCH,complete=False,roles=['zone'])
        b.logout=logout; report={'status':'passed'}
        await probe.prior.cleanup_owned(b,report,lambda label:None)
        self.assertEqual(report['status'],'failed'); self.assertFalse(report['normal_close_verified'])

    async def test_budget_and_normal_cleanup(self):
        await self.opened(); b=self.b; probe.verify_budget(b)
        b.write_counts['114']=1
        with self.assertRaises(AssertionError): probe.verify_budget(b)
        b.write_counts['114']=0
        async def logout():
            b.epoch=probe.FINAL_EPOCH; b.phase='offline'; b.client=None; b.world=None; b.ready=False
            b.last_connection_close=dict(epoch=probe.ENTRY_EPOCH,complete=True,roles=['login','manager','zone'])
        b.logout=logout; report={'status':'passed'}; records=[]
        await probe.prior.cleanup_owned(b,report,records.append)
        self.assertEqual(report['status'],'passed'); self.assertTrue(report['normal_close_verified'])
        self.assertEqual(records,['before_normal_close','final_offline'])


class OfflineTests(unittest.IsolatedAsyncioTestCase):
    async def test_pins_and_terminal147_only(self):
        world,protected=probe.baseline(); self.assertEqual(len(world['pets']),6); self.assertEqual(len(protected),2)
        s=probe.read_json(probe.ROOT/probe.OFFLINE); probe.verify_offline(s)
        for k,v in [('epoch',142),('retry',0),('ready',True)]:
            t=deepcopy(s); t[k]=v
            with self.assertRaises(AssertionError): probe.verify_offline(t)

    async def test_preflight_import_digest_no_live_side_effects(self):
        sources=probe.hashes(); head=probe.commit()
        args=['--preflight-only','--exclusive-root-lease','--allow-one-real-catalog','--gateway-stopped',
            '--stopped-gateway-pid','99080','--source-commit',head,'--source-digest',probe.source_digest(sources),
            '--offline-state',probe.OFFLINE,'--offline-state-sha256',probe.OFFLINE_SHA,
            '--expected-offline-epoch',str(probe.OFFLINE_EPOCH),'--expected-close-epoch',str(probe.PREVIOUS_CLOSE_EPOCH),'--output','var/t550-offline-test']
        def git_blob(cmd,**kwargs):
            self.assertEqual(cmd[:2],['git','show']); return (probe.ROOT/cmd[2].split(':',1)[1]).read_bytes()
        with patch.object(probe,'Probe',side_effect=AssertionError('No bridge')), patch.object(probe.prior,'persistent_epoch',side_effect=AssertionError('No registry')), patch.object(socket,'socket',side_effect=AssertionError('No network')):
            with contextlib.redirect_stdout(io.StringIO()): await probe.main(['--print-source-digest'])
            with patch.object(probe.subprocess,'check_output',side_effect=git_blob),patch.object(probe,'commit',return_value=head): await probe.main(args)
        self.assertFalse((probe.ROOT/'var/t550-offline-test').exists())
