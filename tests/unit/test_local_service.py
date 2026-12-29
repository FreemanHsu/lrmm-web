"""Exercise the local launcher without a live server, database or account."""
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch


class LocalService(unittest.TestCase):
    def setUp(self):
        script = Path(__file__).resolve().parents[2] / 'server/s1'
        with patch.dict(os.environ), patch('os.chdir'), patch('os.umask'):
            self.main = runpy.run_path(str(script))['main']
        home = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(self.main.__globals__, HOME=Path(home), build=self.fail))
        self.probe = self.enterContext(patch('socket.socket')).return_value.__enter__.return_value

    def test_busy_game_port_aborts_before_setup(self):
        self.probe.bind.side_effect = OSError('busy')
        with patch('sys.argv', ['s1', 'demo']), self.assertRaisesRegex(SystemExit, '19374'):
            self.main()
        self.probe.bind.assert_called_once_with(('::1', 19374))
        self.probe.connect.assert_not_called()

    def test_busy_admin_port_aborts_before_setup(self):
        self.probe.listen.side_effect = [None, OSError('busy')]
        with patch('sys.argv', ['s1', 's8a']), self.assertRaisesRegex(SystemExit, '19375'):
            self.main()
        self.assertEqual([call.args[0] for call in self.probe.bind.call_args_list],
                         [('::1', 19370), ('127.0.0.1', 19375)])
