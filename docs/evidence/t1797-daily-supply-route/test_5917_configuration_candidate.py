"""Offline only: pure rows plus missing-attestation refusal, no transport run."""
import contextlib
import io
import unittest
from unittest.mock import patch
import check_5917_configuration_candidate as c


class Fixed5917(unittest.TestCase):
    def row(self):return [1797,5917,1,2750,0,0,0,2,0,0,1]

    def test_exact_and_changed_observation(self):
        r=self.row();self.assertTrue(c.parse_rows([r])['original_comparison']['matches'])
        r[3]=3000
        got=c.parse_rows([r])
        self.assertEqual(got['item']['price'],3000)
        self.assertFalse(got['original_comparison']['matches'])
        self.assertFalse(got['production_profile_enabled'])

    def test_bad_identity_shape_null_duplicate(self):
        for rows in ([],[self.row(),self.row()],[self.row()[:-1]]):
            with self.assertRaises(Exception):c.parse_rows(rows)
        for index,value in ((0,3781),(1,357),(2,-1),(3,-1),(4,65536),(6,256),(7,-1),(10,2),(10,True)):
            r=self.row();r[index]=value
            with self.assertRaises(Exception):c.parse_rows([r])

    def test_only_fixed_read_query(self):
        q=c.QUERY
        self.assertEqual(q.count(';'),1)
        self.assertTrue(q.startswith('SELECT 1797,'))
        self.assertEqual(q.count('WHERE idx=5917'),2)
        self.assertNotIn('s_npc',q)
        for forbidden in ('INSERT','UPDATE','DELETE','CALL','INTO','DROP','ALTER'):
            self.assertNotIn(forbidden,q)
        self.assertEqual(c.FIELDS,('idx','type','price','maxCnt','duration','duration_type','restrict_type','make_synergy_type','make_synergy_level'))

    def test_unreviewed_or_incomplete_never_enters_adapter(self):
        with patch.object(c,'bind_legacy_adapter',side_effect=AssertionError('network boundary entered')) as bind:
            with patch.object(c.legacy,'run',side_effect=AssertionError('live run entered')) as run:
                for args in ([],['--execute-fixed-query'],['--root-reviewed'],['--print-source-digest','--root-reviewed']):
                    with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(c.main(args),1)
                bind.assert_not_called();run.assert_not_called()


if __name__=='__main__':unittest.main()
