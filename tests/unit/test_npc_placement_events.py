"""Synthetic T324 vectors; never open the original client or connect to a server."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[2] / 'tools'
sys.path.insert(0,str(TOOLS))
from research_npc_placement_events import SyntheticTrace, classify, evidence
from research_region_collision_reaction import EMPTY, primary


def packet(op=0x6a, key=7, resource=281, cell=(30,40), direction=0, status=0):
    n = {0x6a:16,0x6b:16,0x6c:21,0x78:12,0x6d:3,0x6e:11}[op]
    b = bytearray(n)
    b[0] = op
    packed = 5 << 13 | ((key << 3 | direction) if op in (0x6a,0x6b,0x6d) else key)
    b[1:3] = packed.to_bytes(2,'little')
    if op in (0x6a,0x6b,0x6c):
        b[3:5] = (resource << 5).to_bytes(2,'little')
        b[5] = status
        b[6:8] = bytes(cell)
    elif op == 0x6e:
        b[3] = status
        b[4:6] = bytes(cell)
    elif op == 0x78:
        b[4:6] = bytes(cell)
    return bytes(b)


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.context = ('epoch7','client1','zone2','world3','entry4','resource5')
        self.trace = SyntheticTrace(self.context)

    def receive(self, rx, **kw):
        return self.trace.receive(self.context,rx,packet(**kw))

    def count(self, cell=(30,40)):
        return self.trace.cells.get(cell,EMPTY)[1]

    def test_archive_and_machine_edges(self):
        result = evidence()
        self.assertFalse(result['originals_checked'])
        self.assertEqual(result['normal_kind5_placement_calls'],{'6A':1,'6B':0,'6C':0,'78':0,'6D':0,'6E':0})
        self.assertGreater(result['direct_edges_checked'],250)

    def test_originals_require_pair(self):
        with self.assertRaises(ValueError):evidence(client='unused')

    def test_initial_6a(self):
        self.receive(1)
        self.assertEqual(len(self.trace.cells),9)
        self.assertTrue(all(v == (0,1,0)*3 for v in self.trace.cells.values()))
        self.assertEqual(self.trace.visible[7],(281,(30,40)))

    def test_duplicate_payload_distinct_receipts_accumulates(self):
        self.receive(1);self.receive(2)
        self.assertEqual(self.count(),2)
        self.assertEqual(len(self.trace.visible),1)

    def test_same_key_different_resource(self):
        self.receive(1);self.receive(2,resource=383)
        self.assertEqual(self.count(),2)
        self.assertEqual(self.trace.visible[7][0],383)

    def test_same_key_relocation_keeps_old_footprint(self):
        self.receive(1);self.receive(2,cell=(60,70))
        self.assertEqual(self.count(),1)
        self.assertEqual(self.count((60,70)),1)
        self.assertEqual(self.trace.visible[7][1],(60,70))

    def test_distinct_keys_overlap(self):
        self.receive(1);self.receive(2,key=8,cell=(31,40))
        self.assertEqual(self.count(),2)
        self.assertEqual(self.count((29,40)),1)
        self.assertEqual(len(self.trace.visible),2)

    def test_6b_new_has_no_placement(self):
        self.receive(1,op=0x6b)
        self.assertEqual(self.count(),0)
        self.assertIn(7,self.trace.visible)

    def test_6b_replacement_moves_visible_only(self):
        self.receive(1);self.receive(2,op=0x6b,resource=383,cell=(60,70))
        self.assertEqual(self.count(),1)
        self.assertEqual(self.count((60,70)),0)
        self.assertEqual(self.trace.visible[7],(383,(60,70)))

    def test_6b_then_6a(self):
        self.receive(1,op=0x6b);self.receive(2)
        self.assertEqual(self.count(),1)

    def test_6c_78_ignore_existing_and_missing(self):
        self.receive(1)
        baseline = self.trace.snapshot()
        for rx,op,key in [(2,0x6c,7),(3,0x78,7),(4,0x6c,8),(5,0x78,8)]:
            self.receive(rx,op=op,key=key,cell=(60,70))
        after = self.trace.snapshot()
        for field in ('visible','cells','placements'):
            self.assertEqual(baseline[field],after[field])

    def test_6e_ignores_npc_status_and_coordinates(self):
        self.receive(1)
        baseline = self.trace.snapshot()
        for rx,status,key in [(2,0,7),(3,1,7),(4,2,7),(5,255,7),(6,1,8)]:
            self.receive(rx,op=0x6e,status=status,key=key,cell=(60,70))
        after = self.trace.snapshot()
        for field in ('visible','cells','placements'):
            self.assertEqual(baseline[field],after[field])

    def test_remove_and_reenter_6a(self):
        self.receive(1);self.receive(2,op=0x6d)
        self.assertNotIn(7,self.trace.visible)
        self.assertEqual(self.count(),1)
        self.receive(3)
        self.assertEqual(self.count(),2)

    def test_remove_and_reenter_6b(self):
        self.receive(1);self.receive(2,op=0x6d);self.receive(3,op=0x6b)
        self.assertEqual(self.count(),1)

    def test_missing_remove_does_not_change_counts(self):
        self.receive(1,op=0x6d)
        self.assertEqual(self.trace.cells,{})

    def test_direction_not_part_of_key_and_status_does_not_gate_6a(self):
        self.receive(1,direction=0,status=0);self.receive(2,direction=7,status=1)
        self.assertEqual(len(self.trace.visible),1)
        self.assertEqual(self.count(),2)

    def test_once_per_receive_and_stale_context(self):
        self.receive(10)
        before = self.trace.snapshot()
        self.assertFalse(self.receive(10,resource=383))
        self.assertFalse(self.receive(9))
        self.assertFalse(self.trace.receive(('old',),11,packet()))
        self.assertEqual(self.trace.snapshot(),before)
        self.assertTrue(self.receive(11))
        self.assertEqual(self.count(),2)

    def test_snapshot_has_no_apply_and_cannot_mutate_trace(self):
        self.receive(1)
        s = self.trace.snapshot()
        s['cells'].clear();s['visible'].clear()
        self.assertEqual(self.count(),1)
        self.assertEqual(len(self.trace.visible),1)
        self.assertFalse(s['history_complete'])

    def test_explicit_new_grid_not_6b_or_remove_reset(self):
        self.receive(1)
        fresh = SyntheticTrace(('new-grid',))
        self.assertEqual(fresh.cells,{})
        self.assertFalse(fresh.receive(self.context,2,packet()))
        self.assertEqual(self.count(),1)

    def test_ee_disable_can_consume_npc_and_next_6a_readds(self):
        self.receive(1)
        self.trace.cells[(30,40)] = primary(self.trace.cells[(30,40)],7,False)
        self.assertEqual(self.count(),0)
        self.receive(2)
        self.assertEqual(self.count(),1)

    def test_uint8_wrap_and_original_fixed_boundary(self):
        for rx in range(256):self.receive(rx,cell=(255,255))
        self.assertEqual(len(self.trace.cells),4)
        self.assertEqual(self.count((255,255)),0)
        self.assertEqual(len(self.trace.placements),256)

    def test_parser_rejects_out_of_scope_without_mutation(self):
        before = self.trace.snapshot()
        bad = [b'',packet()[:-1],packet()+b'\0',bytes([0xee])+packet()[1:],bytes([0x6a,0,0])+packet()[3:]]
        for body in bad:
            with self.assertRaises(ValueError):self.trace.receive(self.context,1,body)
            self.assertEqual(self.trace.snapshot(),before)
        for rx in [True,-1,1.5]:
            with self.assertRaises(ValueError):self.trace.receive(self.context,rx,packet())

    def test_import_does_not_read_files(self):
        spec = importlib.util.spec_from_file_location('t324_no_io',TOOLS/'research_npc_placement_events.py')
        module = importlib.util.module_from_spec(spec)
        with patch.object(Path,'read_bytes',side_effect=AssertionError('unexpected I/O')):
            spec.loader.exec_module(module)


if __name__ == '__main__':unittest.main()
