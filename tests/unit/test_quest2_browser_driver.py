"""T606 pure driver/fixture boundaries; no Chrome, server, network or cache writes."""
import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'browser/test_quest2_ui.py'


def load():
    spec = importlib.util.spec_from_file_location('t606_driver', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Quest2BrowserDriverTests(unittest.TestCase):
    def test_import_and_help_never_start_browser_process_socket_or_read_assets(self):
        with patch('socket.socket', side_effect=AssertionError('no socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('no process')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('no assets')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            module = load()
            with self.assertRaises(SystemExit) as result:
                module.main(['--help'])
        self.assertEqual(result.exception.code, 0)
        self.assertIn('--asset-root', output.getvalue())
        self.assertIn('OFFLINE/SYNTHETIC', output.getvalue())

    def test_fresh_output_is_only_this_worktree_var(self):
        module = load()
        with tempfile.TemporaryDirectory() as tmp, patch.object(module, 'ROOT', Path(tmp).resolve()):
            self.assertEqual(module.fresh_output('var/t606-quest2-browser-01'), Path(tmp).resolve() / 'var/t606-quest2-browser-01')
            for value in ('var/t568-quest-browser-01', '/tmp/t606-quest2-browser-01', '../var/t606-quest2-browser-01', 'var/t606-quest2-browser-01/nested'):
                with self.assertRaises(ValueError):
                    module.fresh_output(value)
            existing = Path(tmp) / 'var/t606-quest2-browser-existing'
            existing.mkdir(parents=True)
            with self.assertRaises(ValueError):
                module.fresh_output(existing)

    def test_synthetic_replay_only_final85_confirms_exact_first_stack(self):
        module = load()
        with patch('socket.socket', side_effect=AssertionError('no socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('no process')):
            fixture = module.build_fixture()
        self.assertTrue(fixture['synthetic'])
        self.assertFalse(fixture['actual_game'])
        self.assertEqual([x['operation']['status'] for x in fixture['steps']], ['pending'] * 4 + ['confirmed'])
        self.assertEqual([x['packet_hex'][:2] for x in fixture['steps']], ['42', 'a7', '85', '85', '85'])
        before, after = fixture['expected']['inventory'], fixture['after']
        self.assertEqual(len(before['pocket']), 17)
        self.assertEqual(after['pocket']['14'], dict(before['pocket']['14'], count=1))
        self.assertEqual(after['pocket']['16'], before['pocket']['16'])
        self.assertEqual(after['equipment'], before['equipment'])
        for slot, row in before['pocket'].items():
            if slot not in ('13', '14', '15'):
                self.assertEqual(after['pocket'][slot], row)
        self.assertNotIn('13', after['pocket'])
        self.assertNotIn('15', after['pocket'])
        consumed = fixture['steps'][-1]['operation']['observed']['consumed']
        self.assertEqual([(x['item'], x['slot'], x['quantity']) for x in consumed], [(354, 14, 1), (355, 15, 1), (356, 13, 1)])
        self.assertTrue(all(x['synthetic'] for x in fixture['steps']))

    def test_refusal_has_no_consumption_or_log_confirmation(self):
        fixture = load().build_fixture()
        refusal = fixture['rejection']
        self.assertEqual(refusal['status'], 'rejected')
        self.assertEqual(refusal['expected']['inventory'], fixture['after'])
        self.assertEqual(refusal['observed']['consumed'], [])
        self.assertIsNone(refusal['observed']['quest'])
        self.assertEqual(refusal['observed']['dialog']['text'], '我需要恢复之叶，在大头鹰那里可以得到')

    def test_reused_runner_still_rejects_generic_write_choices_and_unarmed_api(self):
        runner = load().load_runner()
        body = dict(epoch=606, npc_key='5:3', expected_resource=251, revision=101,
                    choice=101, request_id='12345678-1234-1234-1234-123456789abc')
        expected = {k: v for k, v in body.items() if k != 'request_id'}
        for choice in (32, 101):
            with self.assertRaises(ValueError):
                runner.validate_post('/api/npc/select', dict(body, choice=choice), dict(expected, choice=choice))
        self.assertEqual(runner.MAX_SECONDS, 180)
        self.assertEqual(runner.MAX_REQUESTS, 1024)


if __name__ == '__main__':
    unittest.main()
