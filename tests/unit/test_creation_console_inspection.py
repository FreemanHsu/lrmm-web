"""The recovery probe cannot be used for arbitrary console failures."""
import _paths
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import inspect_creation_console as probe
import check_created_character_save as save


FAILURE = dict(tool='T190', status='failed', inspection_stage='console_read',
               query_step='hero_count_after', console_failure_stage='login_or_shell',
               exclusive_root_lease_attested=True, read_only=True)


class CreationConsoleInspectionTests(unittest.TestCase):
    def test_only_exact_owned_final_login_failure_is_accepted(self):
        self.assertTrue(probe.validate_failure(FAILURE))
        for key in FAILURE:
            changed = dict(FAILURE)
            changed.pop(key)
            self.assertFalse(probe.validate_failure(changed), key)
        for key, value in [('tool', 'T167'), ('query_step', 'hero'),
                           ('console_failure_stage', 'query'), ('status', 'passed')]:
            self.assertFalse(probe.validate_failure(dict(FAILURE, **{key: value})))

    def run_probe(self, prompt, after=None, owned=True):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            failed, out = root/'failed.json', root/'out.json'
            failed.write_text(json.dumps(FAILURE))
            argv = ['probe', '--failed-report', str(failed), '--output', str(out)]
            if owned:
                argv.append('--root-owned-console')
            before = {'phase': 'offline', 'epoch': 4}
            with patch('sys.argv', argv), patch.object(save, 'validate_output', return_value=out), \
                    patch.object(save, 'validate_evidence', return_value=before), \
                    patch.object(save, 'offline_state', side_effect=[before, after or copy.deepcopy(before)]), \
                    patch.object(probe.subprocess, 'run') as remote, patch('builtins.print'):
                remote.return_value.returncode = 0
                remote.return_value.stdout = json.dumps(dict(prompt=prompt,
                    console_logged_out=prompt == 'login', newline_sent=True))
                if not owned:
                    with self.assertRaises(ValueError):
                        probe.main()
                    remote.assert_not_called()
                    return
                result = probe.main()
                self.assertEqual(remote.call_args.kwargs['input'], probe.REMOTE)
                return result, json.loads(out.read_text())

    def test_missing_ownership_stops_before_remote_io(self):
        self.run_probe('login', owned=False)

    def test_only_login_prompt_with_unchanged_offline_state_is_success(self):
        result, report = self.run_probe('login')
        self.assertEqual(result, 0)
        self.assertTrue(report['offline_unchanged'])
        self.assertNotIn('raw', report)
        for prompt in ('root_shell', 'password', 'unrecognized', 'closed'):
            self.assertEqual(self.run_probe(prompt)[0], 1)

    def test_state_change_prevents_clean_result(self):
        result, report = self.run_probe('login', after={'phase': 'selecting', 'epoch': 5})
        self.assertEqual(result, 1)
        self.assertFalse(report['offline_unchanged'])


if __name__ == '__main__':
    unittest.main()
