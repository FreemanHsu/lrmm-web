"""T699 finite stage boundaries, using historical evidence and local fakes only."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/browser'))
spec = importlib.util.spec_from_file_location('self_effect_live_driver', ROOT / 'tests/browser/test_self_effect_family_live.py')
driver = importlib.util.module_from_spec(spec); spec.loader.exec_module(driver)
from live_owned_session import OwnedSession, source_hashes


class StageTests(unittest.TestCase):
    def setUp(self): self.reference = driver.baseline()

    def test_fresh_source_and_complete_non_target_assets_are_required(self):
        driver.assert_assets(self.reference, deepcopy(self.reference))
        for mutate in (
            lambda s: s['world']['inventory']['pocket']['12'].update(count=2),
            lambda s: s['world']['pets']['1:0']['stats'].__setitem__(11, 4),
            lambda s: s['world']['player'].update(gold=2815211),
            lambda s: s['world']['initial_sections']['0x44'].update(payload_hex=''),
            lambda s: s['world'].update(skills_snapshot_complete=False),
        ):
            state = deepcopy(self.reference); mutate(state)
            with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state)

    def test_only_reviewed_sp_upgrade_and_optional_source_delete_are_allowed(self):
        state = deepcopy(self.reference)
        state['world'].update(skills=[dict(skill=1, level=2, allocated_sp=8)], skill_points=6)
        state['world']['player']['stats'][11] = 3
        driver.assert_assets(self.reference, state, upgraded=True)
        with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state)
        del state['world']['inventory']['pocket']['12']
        driver.assert_assets(self.reference, state, upgraded=True, consumed=True)
        state['world']['skill_points'] = 5
        with self.assertRaises(AssertionError): driver.assert_assets(self.reference, state, upgraded=True, consumed=True)

    def test_unexpected_epoch_stops_even_with_complete_recovered_assets(self):
        state = deepcopy(self.reference); driver.current(state, state['epoch'])
        with self.assertRaises(AssertionError): driver.current(state, state['epoch']-1)
        state['ready'] = False
        with self.assertRaises(AssertionError): driver.current(state, state['epoch'])

    def test_exact_stage_counts_and_new_epoch_zero_business_budget(self):
        before = self.reference['packet_counts']; state = deepcopy(self.reference)
        for opcode in (72,152,132): state['packet_counts']['zone:send:'+str(opcode)] = 1
        driver.send_budget(before, state, allocated=1, cast=1, used=1)
        with self.assertRaises(AssertionError): driver.send_budget(before, state, allocated=1, cast=1)
        with self.assertRaises(AssertionError): driver.send_budget(before, state, recovered=True)
        driver.send_budget(before, self.reference, recovered=True)
        state = deepcopy(self.reference); state['packet_counts']['zone:send:117'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, state)

    def test_empty_heartbeat_can_advance_without_allowing_business_writes(self):
        before = deepcopy(self.reference['packet_counts'])
        before['zone:send:None'] = 2
        state = deepcopy(self.reference); state['packet_counts']['zone:send:None'] = 3
        driver.send_budget(before, state)
        state['packet_counts']['zone:send:117'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, state)
        del state['packet_counts']['zone:send:117']
        state['packet_counts']['zone:send:None'] = 1
        with self.assertRaises(AssertionError): driver.send_budget(before, state)
        driver.send_budget(before, state, recovered=True)

    def test_only_current_epoch_owner_real45_ends_effect(self):
        end = struct.pack('<BBHBBBB',0x45,3,22,1,1,1,1)
        start = struct.pack('<BBHBBBB',0x45,3,22,0,1,1,1)
        self.assertTrue(driver.effect_packet([end],22,1))
        self.assertFalse(driver.effect_packet([start],22,1))
        self.assertFalse(driver.effect_packet([end],23,1))
        with TemporaryDirectory() as directory:
            raw = Path(directory)/'packets.ndjson'
            raw.write_text('{"epoch":8,"data":"'+end.hex()+'"}\n')
            self.assertFalse(driver.effect_packet(driver.packets(raw,0,9),22,1))

    def test_extra_source_changes_block_dispatch_but_keep_owned_logout(self):
        class Page:
            def route(self,*_): pass
            def on(self,*_): pass
        class Request:
            method='POST'; url='http://127.0.0.1:18800/api/skill/self-effect'
            post_data_json={'epoch':1,'expected':{'skill':1,'level':2,'mp':15}}
        class Route:
            request=Request(); sent=False; aborted=False
            def continue_(self): self.sent=True
            def abort(self): self.aborted=True
        with TemporaryDirectory() as directory:
            x=OwnedSession(Page(),Path(directory),{},extra_sources=driver.EXTRA_SOURCES)
            self.assertIn('tests/browser/test_self_effect_family_live.py',x.source)
            self.assertIn('tests/unit/test_self_effect_family_live_driver.py',x.source)
            x.armed=('/api/skill/self-effect',deepcopy(Request.post_data_json),False)
            changed=dict(x.source);changed['tests/browser/test_self_effect_family_live.py']='drift'
            with patch('live_owned_session.source_hashes',return_value=changed) as hashes:
                route=Route();x.guard(route);self.assertTrue(route.aborted);self.assertFalse(route.sent)
                hashes.assert_called_once_with(x.extra_sources)
                x.armed=('/api/logout',{},False);route=Route();route.request=Request()
                route.request.url='http://127.0.0.1:18800/api/logout';route.request.post_data_json={}
                x.guard(route);self.assertTrue(route.sent)
            self.assertEqual(source_hashes(driver.EXTRA_SOURCES),x.source)


if __name__ == '__main__': unittest.main()
