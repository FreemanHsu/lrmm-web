"""Verify K20 projections against the two original static tables, with no live DB access."""
import os
import sys
import unittest

import _paths
from production_review import Catalog, CONFLICTS
sys.path.insert(0,str(_paths.ROOT/'research/s0/c'))
from snapshot import RawExt, IMAGE
from rows import read


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==str(IMAGE),'Set LRMM_QUEST_IMAGE for the static source')
class ProductionSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fs = RawExt(IMAGE)
        try:
            cls.recipes,m = read(fs,'s_Production')
            items,n = read(fs,'s_item')
        finally:
            fs.f.close()
        if ((m['MYD'],n['MYD'])!=(
            'bf49e40c3cdde008b6d365c7c3416f084339c64a19139db322c9ae34dd2d542c',
            '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348')):
            raise AssertionError('Unexpected source tables')
        cls.items = {int(r['idx']):r for r in items}

    def test_every_reference_and_ambiguous_text(self):
        cat = Catalog()
        self.assertEqual((len(self.recipes),len(self.items)),(167,4608))
        conflicts = set()
        for r in self.recipes:
            book = int(r['doc_idx'])
            rec = cat.books[book]
            for key in ('idx','doc_idx','result_idx','result_count','money','default_pro',
                        'add_pro','opt_slot_cnt',*(f'stuff_{field}{i}' for i in range(1,6)
                        for field in ('idx','count'))):
                self.assertEqual(int(rec[key]),int(r[key]))
            self.assertEqual(r['opt_slot_cnt'],0)
            view = cat.describe(book)
            if view['status']=='incomplete':
                self.assertTrue(any(str(v).startswith('hex:') for v in r.values()) or
                                any(i and i not in self.items for i in
                                    [book,r['result_idx'],*(r[f'stuff_idx{j}'] for j in range(1,6))]))
                continue
            disputed = set()
            for key in ('doc_idx','result_idx',*(f'stuff_idx{i}' for i in range(1,6))):
                item = int(r[key])
                if not item:
                    continue
                original = self.items[item]
                for field in ('maxCnt','require_level','type'):
                    self.assertEqual(int(original[field]),int(cat.items[item][field]))
                if r[key.replace('idx','name')]!=original['name']:
                    disputed.add(item)
                    self.assertIsNone(cat.label(item))
                else:
                    self.assertEqual(cat.label(item),original['name'])
            conflicts.update(disputed)
            self.assertEqual(sorted(disputed),view['disputed'])
        self.assertEqual(conflicts,CONFLICTS)

    def test_stone_templates_are_not_the_task_debits(self):
        rows = {r['idx']:r for r in self.recipes}
        for i in range(8):
            r = rows[149+i]
            previous = 8622+3*(i//2)+i%2
            self.assertEqual((r['doc_idx'],r['result_idx'],r['result_count'],r['money']),
                             (8644+i,previous+1,1,100000*(1+i%2)))
            self.assertEqual((r['stuff_idx1'],r['stuff_count1'],r['stuff_idx2'],r['stuff_count2']),
                             (8642+i%2,1,previous,100))
            self.assertEqual(r['stuff_idx3'],0)
