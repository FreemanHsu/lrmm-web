"""Offline K20 comparisons are informational even with all listed inputs present."""
from copy import deepcopy
import unittest
import _paths
from production_review import Catalog, summary


def pack(*pairs):
    return {str(i):dict(slot=i,item=item,count=n) for i,(item,n) in enumerate(pairs)}


class ProductionReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def test_catalog_and_all_references_one_short(self):
        self.assertEqual(summary(self.catalog),dict(rows=167,references=126,unresolved=41,
                         distinct_outputs=123,disputed_names=20,material_rows={2:22,3:39,4:27,5:38},repeated_materials=[124]))
        for book in self.catalog.books:
            details = self.catalog.describe(book)
            if details['status']!='reference':
                self.assertEqual(set(details),{'row','status'})
                continue
            p = pack((book,1),*((r['item'],r['quantity']) for r in details['materials']))
            before = deepcopy(p)
            def compare():
                return self.catalog.compare(p,[(0,book)],level=200,gold=details['listed_gold'])
            view = compare()
            self.assertEqual(p,before)
            self.assertEqual(view['status'],'reference')
            self.assertEqual(view['gold_shortfall'],0)
            self.assertFalse(any(r['shortfall'] for r in view['totals']))
            self.assertNotIn('success_rate',view)
            self.assertNotIn('submit',view)
            for pos in list(p)[1:]:
                p = deepcopy(before)
                if p[pos]['count']==1:
                    del p[pos]
                else:
                    p[pos]['count'] -= 1
                self.assertEqual(sum(r['shortfall'] for r in compare()['totals']),1)

    def test_ambiguous_labels_never_become_item_aliases(self):
        bad = self.catalog.describe(5003)
        self.assertEqual(bad['disputed'],[5003,5404,5603])
        self.assertIsNone(bad['name'])
        self.assertIsNone(bad['result_name'])
        self.assertIsNone(bad['materials'][0]['name'])
        self.assertEqual(self.catalog.describe(8644)['disputed'],[8644])
        self.assertEqual(self.catalog.describe(8650)['status'],'incomplete')

    def test_repeated_material_and_two_piles(self):
        p = pack((5191,1),(5409,5))
        def check(n):
            view = self.catalog.compare(p,[(0,5191)],level=159,gold=3999)
            self.assertEqual((view['book_level'],view['result_level']),(160,173))
            self.assertTrue(view['below_book_level'])
            self.assertEqual(view['gold_shortfall'],1)
            self.assertEqual([r['position'] for r in view['materials'] if r['item']==5409],[3,4])
            line, = [r for r in view['totals'] if r['item']==5409]
            self.assertEqual((line['listed'],line['shortfall']),(10,n))
        check(5)
        p['3'] = dict(slot=3,item=5409,count=4)
        check(1)
        p['3']['count'] += 1
        check(0)

    def test_book_identity_batch_size_and_cancel(self):
        quantities = [self.catalog.describe(i)['quantity'] for i in (8250,8251,8257)]
        self.assertEqual(quantities,[50,10,20])
        p = pack((8250,1),(8251,1),(8250,1))
        before = deepcopy(p)
        def status(selected):
            return self.catalog.compare(p,selected,level=1,gold=0)['status']
        self.assertEqual(status([(0,8250),(0,8250)]),'multiple_books_unverified')
        self.assertEqual(status([(0,8250),(2,8250)]),'multiple_books_unverified')
        self.assertEqual(status([(0,8251)]),'source_changed')
        self.assertEqual(status([(False,8250)]),'invalid_selection')
        self.assertEqual(status([]),'cleared')
        self.assertEqual(p,before)
        self.assertEqual(self.catalog.describe(5300)['status'],'incomplete')
        self.assertEqual(self.catalog.describe(5303)['status'],'incomplete')
        self.assertEqual(self.catalog.describe(8636)['status'],'unlisted')

    def test_no_speculative_slot_credit_and_bad_rows(self):
        p = pack(*([(5000,1)]*80))
        def view():
            return self.catalog.compare(p,[(0,5000)],level=70,gold=780)
        self.assertEqual(view()['free_slots'],0)
        self.assertEqual(view()['held_books'],80)
        for patch in (dict(count=True),dict(count=2),dict(slot=78),dict(item=0)):
            p['79'] = dict(slot=79,item=5000,count=1)
            p['79'].update(patch)
            self.assertEqual(view()['status'],'incomplete_snapshot')
