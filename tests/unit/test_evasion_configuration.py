"""T442 synthetic-only configuration, console and opt-in boundary tests."""
import _paths
import copy
import importlib
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import check_evasion_configuration as d


def encoded(text):
    return [len(text), *text.encode('ascii'), *([0] * (8-len(text)))]


def rows():
    # Deliberately not the historical 7 MP / 3000 ms / 5000 ms candidates.
    return [[1, 1, 23, 9, 2, 345, 123456789, 4000000001,
             1, 4, 2, 255, 128, *encoded('t1010101'), *encoded('t0000001'), 1, 1]]


class EvasionConfigurationTests(unittest.TestCase):
    def test_full_numeric_values_and_strings_preserved(self):
        value = d.parse_rows(rows())
        self.assertEqual(value['skill_data'], dict(zip(d.DATA_FIELDS, rows()[0][:8])))
        self.assertEqual(value['skill_property']['pkTargetClass'], 't0000001')
        self.assertEqual(value['skill_data']['coolTime'], 4000000001)
        self.assertEqual(value['skill_property']['effectingStat'], 128)
        self.assertEqual(value['bounded_row_counts'], dict(skill_data=1, skill_property=1))

    def test_boundary_numeric_values_not_historical_constants(self):
        r = rows()
        r[0][2:8] = list(d.DATA_LIMITS[2:8])
        r[0][9:13] = [255]*4
        self.assertEqual(d.parse_rows(r)['skill_data']['continuityTime'], 2**32-1)
        r[0][2:8] = [0]*6
        self.assertEqual(d.parse_rows(r)['skill_data']['consumedMp'], 0)

    def test_missing_duplicate_truncated_and_extra_rows(self):
        for bad in ([], rows()*2, rows()*4, [rows()[0][:-1]], [rows()[0]+[0]],
                    tuple(rows()), [tuple(rows()[0])]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.parse_rows(bad)

    def test_null_bool_float_negative_text_and_overflow_every_column(self):
        for i in range(33):
            for bad in (None, True, 1.0, '1', -1, 2**32):
                r = rows(); r[0][i] = bad
                with self.subTest(index=i, bad=bad), self.assertRaises(ValueError):
                    d.parse_rows(r)

    def test_identity_count_and_original_width_fail_closed(self):
        cases = [(0,2), (1,2), (8,2), (31,0), (31,2), (32,0), (32,2)]
        cases += [(i,256) for i in (2,3,4,9,10,11,12)] + [(5,65536)]
        for i, bad in cases:
            r = rows(); r[0][i] = bad
            with self.subTest(index=i, bad=bad), self.assertRaises(ValueError):
                d.parse_rows(r)

    def test_strings_strict_length_bytes_padding_and_no_semantic_guess(self):
        for at in (13,22):
            for bad in ([0]+[0]*8, [9]+[65]*8, [8,0]+[65]*7,
                        [8,31]+[65]*7, [8,127]+[65]*7, [8,233]+[65]*7,
                        [1,65,66]+[0]*6):
                r = rows(); r[0][at:at+9] = bad
                with self.subTest(at=at, bad=bad), self.assertRaises(ValueError):
                    d.parse_rows(r)
        # A printable alternative is retained literally, not normalized to t1110000.
        r = rows(); r[0][13:22] = encoded('other')
        self.assertEqual(d.parse_rows(r)['skill_property']['targetClass'], 'other')

    def test_fixed_query_scope_bounds_and_numeric_projection(self):
        q = d.QUERY
        self.assertEqual(q.count(';'), 1)
        self.assertEqual(q.count('LIMIT 2'), 4)
        self.assertEqual(q.count('WHERE skill_index=1 AND level=1'), 2)
        self.assertEqual(q.count('WHERE skillIndex=1'), 2)
        self.assertEqual(q.count('ASCII(SUBSTRING(CAST('), 16)
        self.assertEqual(len(d.PROJECTIONS), 33)
        for word in ('UPDATE ', 'INSERT ', 'DELETE ', 'DROP ', 'ALTER ',
                     'SELECT *', 'gamedata', 'password', 'maxLevel', 'learningGold'):
            self.assertNotIn(word, q)

    def test_import_help_digest_are_offline_and_mixed_mode_refused(self):
        with patch.object(d.subprocess, 'run', side_effect=AssertionError('network')), \
             patch.object(d.offline, 'offline_state', side_effect=AssertionError('gateway')), \
             patch.object(d.prior, 'load_credentials', side_effect=AssertionError('credentials')), \
             patch('sys.stdout', io.StringIO()) as out:
            importlib.reload(d)
            with self.assertRaises(SystemExit) as exit:
                d.main(['--help'])
            self.assertEqual(exit.exception.code, 0)
            out.seek(0); out.truncate(0)
            self.assertEqual(d.main(['--print-source-digest']), 0)
            self.assertRegex(out.getvalue().strip(), r'^[0-9a-f]{64}$')
            for argv in ([], ['--execute-fixed-query'],
                         ['--print-source-digest','--execute-fixed-query'],
                         ['--print-source-digest','--print-source-digest'], ['--query','SELECT 1']):
                self.assertEqual(d.main(argv), 1)

    def test_console_one_attempt_private_stdin_and_exact_reply(self):
        credentials = {k:'synthetic_'+k for k in
                       ('system_user','system_password','db_user','db_password')}
        reply = dict(read_only=True, console_logged_out=True, npc_columns=[], tabular_rows=rows())
        def transport(argv, **kw):
            self.assertEqual(argv, ['ssh','-o','BatchMode=yes','mini','python3','-'])
            self.assertTrue(all(v not in ' '.join(argv) for v in credentials.values()))
            self.assertIn(repr(d.QUERY), kw['input'])
            self.assertEqual(kw['timeout'], 50)
            return SimpleNamespace(returncode=0, stdout=json.dumps(reply))
        with patch.object(d.subprocess, 'run', side_effect=transport) as call:
            self.assertEqual(d.run_console(credentials)['skill'], 1)
            self.assertEqual(call.call_count, 1)
        self.assertEqual(len(credentials), 4)
        for mutate in (lambda r:r.update(console_logged_out=False),
                       lambda r:r.update(tabular_rows=[]), lambda r:r.update(extra=1)):
            bad = copy.deepcopy(reply); mutate(bad)
            with patch.object(d.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout=json.dumps(bad))), self.assertRaises(d.transport.ConsoleFailure):
                d.run_console(credentials)

    def test_console_failure_never_retries(self):
        credentials = {k:'synthetic' for k in ('system_user','system_password','db_user','db_password')}
        with patch.object(d.subprocess,'run',side_effect=TimeoutError()) as call:
            with self.assertRaises(d.transport.ConsoleFailure): d.run_console(credentials)
            self.assertEqual(call.call_count,1)

    def test_offline_epoch_and_sources_guard_credentials_and_console(self):
        args = SimpleNamespace(expected_offline_epoch=2, expected_close_epoch=1,
                               expected_retry=0, setup_doc='synthetic')
        expected = d.offline.expected_offline(2,1,0)
        with patch.object(d,'source_fingerprints',return_value={'source':'hash'}), \
             patch.object(d.offline,'offline_state',return_value=expected), \
             patch.object(d.prior,'load_credentials',return_value={'synthetic':'private'}), \
             patch.object(d,'run_console',return_value=d.parse_rows(rows())) as call:
            result={};d.run(result,args,{'source':'hash'})
            self.assertEqual(call.call_count,1)
            self.assertEqual(result['status'],'configuration_observed')
            self.assertIn('configuration_read_end_utc',result)
        with patch.object(d,'source_fingerprints',return_value={'source':'changed'}), \
             patch.object(d.prior,'load_credentials',side_effect=AssertionError('credentials')):
            with self.assertRaises(ValueError):d.run({},args,{'source':'hash'})


if __name__ == '__main__':
    unittest.main()
