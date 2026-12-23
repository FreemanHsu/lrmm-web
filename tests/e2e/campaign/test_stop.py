"""Offline tests of the process manager. No real processes or clusters."""
from pathlib import Path
import runpy
import signal
import subprocess
import unittest
from unittest.mock import Mock, call, patch


class StopTests(unittest.TestCase):
    def setUp(self):
        script = Path(__file__).resolve().parents[3] / 'server/s1'
        with patch('os.chdir'), patch('os.umask'), patch.dict('os.environ'):
            manager = runpy.run_path(str(script))
        local = manager['Local']
        self.profile = local.__new__(local)
        self.profile.name = 'e2e'
        self.profile.pid = Mock()
        self.profile.pid.exists.return_value = True
        self.profile.pid.read_text.return_value = '42'
        self.profile.data = Mock()
        self.profile.data.__truediv__ = Mock(return_value=Mock())
        self.profile.pg = Mock()
        self.owner = subprocess.CompletedProcess([], 0, str(manager['BINARY']) + ' serve e2e')
        self.kill = self.enterContext(patch('os.kill'))
        self.ps = self.enterContext(patch('subprocess.run'))
        self.enterContext(patch('time.sleep'))

    def test_unrelated_pid_is_never_signalled(self):
        self.ps.return_value = subprocess.CompletedProcess([], 0, 'different program')
        with self.assertRaisesRegex(SystemExit, 'no longer belongs'):
            self.profile.stop()
        self.kill.assert_not_called()
        self.profile.pg.assert_not_called()
        self.profile.pid.unlink.assert_not_called()

    def test_parent_has_not_reaped_server(self):
        self.ps.side_effect = [self.owner, subprocess.CompletedProcess([], 0, 'Z+\n')]
        self.profile.stop()
        self.assertEqual(self.kill.call_args_list, [call(42, signal.SIGTERM), call(42, 0)])
        self.profile.pg.assert_called_once()

    def test_exit_during_ps(self):
        self.ps.side_effect = [self.owner, subprocess.CompletedProcess([], 1, '')]
        self.kill.side_effect = [None, None, ProcessLookupError()]
        self.profile.stop()
        self.assertEqual(self.kill.call_args_list, [call(42, signal.SIGTERM), call(42, 0), call(42, 0)])
        self.profile.pg.assert_called_once()

    def test_wait_timeout_preserves_cluster(self):
        self.ps.side_effect = [self.owner] + [subprocess.CompletedProcess([], 0, 'S')] * 150
        with self.assertRaisesRegex(SystemExit, 'leaving database running'):
            self.profile.stop()
        self.profile.pg.assert_not_called()
        self.profile.pid.unlink.assert_not_called()


if __name__ == '__main__':
    unittest.main()
