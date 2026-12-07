"""Synthetic mechanisms only; no server/API or original executable execution."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import research_region_collision_reaction as r


class CollisionReactionTests(unittest.TestCase):
    def test_archive_integrity_and_explicit_scope(self):
        out=r.evidence()
        self.assertFalse(any(out['originals_checked'].values()))
        self.assertEqual(out['new_windows'],36)
        self.assertEqual(out['reused_windows'],20)
        self.assertEqual(out['ee_constructs_but_does_not_enqueue'],'5400')

    def test_import_does_not_read_files(self):
        spec=importlib.util.spec_from_file_location('t320_import_probe',ROOT/'tools/research_region_collision_reaction.py')
        module=importlib.util.module_from_spec(spec)
        with patch.object(Path,'read_bytes',side_effect=AssertionError('import read')),patch.object(Path,'read_text',side_effect=AssertionError('import read')):
            spec.loader.exec_module(module)

    def test_npc_nine_cells_and_edges(self):
        cells=r.npc_cells(133,89)
        self.assertEqual(len(cells),9)
        self.assertIn((132,88),cells)
        self.assertNotIn((133,87),cells)
        self.assertEqual(len(r.npc_cells(0,0)),4)
        self.assertEqual(len(r.npc_cells(255,255)),4)
        self.assertEqual(len(r.npc_cells(254,254)),9)
        self.assertEqual(max(x for x,y in r.npc_cells(255,255)),255)

    def test_placement_writes_primary_only(self):
        grid=r.npc_place({},133,89)
        self.assertEqual(grid[(133,89)],(0,1,0,0,1,0,0,1,0))
        self.assertEqual(r.EMPTY,(0,)*9)

    def test_overlap_and_repeated_invocation_are_not_boolean(self):
        first=r.npc_place({},10,10)
        both=r.npc_place(first,11,10)
        self.assertEqual(both[(10,10)][1],2)
        self.assertEqual(both[(9,10)][1],1)
        again=r.npc_place(first,10,10)
        self.assertEqual(again[(10,10)][1],2)
        self.assertEqual(first[(10,10)][1],1)

    def test_region_disable_can_consume_npc_count(self):
        # One unmatched disable is not source-aware. An independent NPC OR mask
        # would incorrectly keep channel0 blocked here.
        npc=r.npc_place({},10,10)[(10,10)]
        reduced=r.primary(npc,1,False)
        self.assertEqual(r.blocked(reduced,0),0)
        self.assertEqual(r.blocked(reduced,1),1)

    def test_balanced_overlap_preserves_previous_count(self):
        npc=r.npc_place({},10,10)[(10,10)]
        region=r.primary(npc,7,True)
        self.assertEqual(r.primary(region,7,False),npc)
        self.assertEqual(r.primary(r.primary(region,7,False),7,False),r.EMPTY)

    def test_primary_byte_wrap_and_zero_subtract(self):
        c=(0,255,0,0,255,0,0,255,0)
        self.assertEqual(r.primary(c,7,True),r.EMPTY)
        self.assertEqual(r.primary(r.EMPTY,255,False),r.EMPTY)
        self.assertEqual(r.primary(r.EMPTY,248,True),r.EMPTY)

    def test_selected_secondary_gate(self):
        self.assertEqual(r.occupancy(r.EMPTY,0,True),r.EMPTY)
        c=r.set_collision(r.EMPTY,1,1)
        self.assertEqual(r.occupancy(c,1,True),(0,0,0,1,0,1,0,0,0))
        self.assertEqual(r.occupancy(c,0,True),c)
        self.assertEqual(r.occupancy(c,2,True),c)

    def test_gate_change_does_not_recount_or_clear(self):
        c=r.occupancy(r.set_collision(r.EMPTY,0,255),0,True)
        disabled=r.set_collision(c,0,0)
        self.assertEqual(r.blocked(disabled),1)
        self.assertEqual(r.occupancy(disabled,0,False),disabled)
        self.assertEqual(r.occupancy(r.set_collision(disabled,0,1),0,False)[2],0)

    def test_secondary_wrap_and_floor(self):
        self.assertEqual(r.occupancy((1,0,255,0,0,0,0,0,0),0,True)[2],0)
        self.assertEqual(r.occupancy((1,0,0,0,0,0,0,0,0),0,False)[2],0)

    def test_query_returns_or_not_sum_or_switch(self):
        self.assertEqual(r.blocked((0,2,4,0,0,0,0,0,0)),6)
        self.assertEqual(r.blocked((1,0,0,0,0,0,0,0,0)),0)
        self.assertEqual(r.blocked((0,2,2,0,0,0,0,0,0)),2)

    def test_move_out_in_preserves_primary(self):
        old=(1,2,1,0,0,0,0,0,0)
        new=(1,3,0,0,0,0,0,0,0)
        self.assertEqual(r.occupancy(old,0,False),(1,2,0,0,0,0,0,0,0))
        self.assertEqual(r.occupancy(new,0,True),(1,3,1,0,0,0,0,0,0))

    def test_ee_all_mode_branches_never_enqueue(self):
        blocked=(0,1,0,0,0,0,0,0,0)
        for mode in range(256):
            out=r.ee_reaction(mode,blocked)
            self.assertEqual(out['constructed_body_hex'],'5400' if mode in (0,1) else None)
            self.assertFalse(out['enqueued'])
        self.assertIsNone(r.ee_reaction(0,r.EMPTY)['constructed_body_hex'])
        self.assertEqual(r.ee_reaction(1,(0,0,1,0,0,0,0,0,0))['constructed_body_hex'],'5400')

    def test_warp_target_and_side_selection(self):
        layers={57:(251,254),176:(1,2)}
        self.assertEqual(r.warp_selection(0,57,176,9,9,None,layers),dict(result='move_zone_call',target=57,side=0,layer=251,explicit_coordinates=False))
        self.assertEqual(r.warp_selection(1,57,176,9,8,None,layers)['layer'],2)
        self.assertEqual(r.warp_selection(1,57,176,9,8,0,layers)['layer'],1)

    def test_warp_unknown_mode_raw_zero_and_missing_config(self):
        self.assertEqual(r.warp_selection(2,57,176,0,0,None,{})['target'],0)
        self.assertEqual(r.warp_selection(0,256,176,1,1,None,{})['result'],'silent_return')
        self.assertEqual(r.warp_selection(0,57,176,1,2,2,{57:(1,2)})['body_hex'],'070700')
        self.assertEqual(r.warp_selection(0,57,176,1,1,None,{})['body_hex'],'070700')

    def test_arrival_word_is_truncated_at_callsite(self):
        self.assertEqual(r.warp_selection(0,57,176,1,1,None,{57:(0x1234,2)})['layer'],0x34)

    def test_validation_no_mutation(self):
        for bad in (-1,256,True,1.2,'1'):
            with self.assertRaises(ValueError):r.npc_cells(bad,0)
        for bad in (-1,3,True):
            with self.assertRaises(ValueError):r.occupancy(r.EMPTY,bad,True)
        with self.assertRaises(ValueError):r.primary((0,)*8,1,True)
        with self.assertRaises(ValueError):r.primary(r.EMPTY,1,1)
        grid={(1,1):r.EMPTY}
        original=dict(grid)
        with self.assertRaises(ValueError):r.npc_place(grid,256,0)
        self.assertEqual(grid,original)


if __name__=='__main__':unittest.main()
