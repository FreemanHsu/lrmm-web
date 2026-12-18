"""No live desktop, account or browser required."""
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from . import console


class Console(TestCase):
    def test_parse(self):
        self.assertEqual(console.state(b'"IOConsoleLocked" = No'), 'open')
        self.assertEqual(console.state(b'"IOConsoleLocked" = Yes'), 'locked')
        self.assertEqual(console.state(b'"IOConsoleLocked"=No "CGSSessionScreenIsLocked"=Yes'), 'locked')
        self.assertEqual(console.state(b'no record'), 'unknown')

    def test_window(self):
        good = [[n*5_000_000_000, 'open'] for n in range(121)]
        verify = lambda samples: console.continuous(dict(folder='x', samples=samples), 'x')
        self.assertTrue(verify(good))
        self.assertFalse(verify(good[:-1]))
        self.assertFalse(verify(good[:89]+good[91:]))
        self.assertFalse(verify(good[:45]+good[44:]))
        self.assertFalse(verify(good[:45]+[[good[45][0], 'locked']]+good[46:]))
        with self.assertRaises(AssertionError):
            console.continuous(dict(folder='x', samples=good), 'y')

    def test_locked_before_launch(self):
        with TemporaryDirectory() as tmp, patch.object(console, 'sample', return_value='locked'), \
                patch.object(console.subprocess, 'Popen') as popen:
            with self.assertRaises(SystemExit):
                console.launch([], {}, Path(tmp), 'test-')
            popen.assert_not_called()

    def test_interrupt_preserves_report_after_exit(self):
        with TemporaryDirectory() as tmp, patch.object(console, 'sample', side_effect=['open','locked','open']), \
                patch.object(console.time, 'time_ns', side_effect=[0,5_000_000_000,9_000_000_000]), \
                patch.object(console.subprocess, 'Popen') as popen:
            process = popen.return_value.__enter__.return_value
            folder = Path(tmp)/'test-unique'

            def wait(timeout):
                if not folder.exists():
                    folder.mkdir()
                    raise console.subprocess.TimeoutExpired('trial', timeout)
                (folder/'closed.json').write_text('{}')
                return 0

            process.wait.side_effect = wait
            with patch.object(console.lab, 'owned', side_effect=lambda p, **kwargs:p):
                with self.assertRaisesRegex(SystemExit, 'during'):
                    console.launch([], {}, Path(tmp), 'test-')
            self.assertTrue((folder/'closed.json').exists())
            self.assertEqual(console.json.loads((folder/'console.json').read_text())['samples'][1][1], 'locked')
            process.terminate.assert_not_called()

    def test_failure_before_folder_creation(self):
        with TemporaryDirectory() as tmp, patch.object(console, 'sample', return_value='open'), \
                patch.object(console.subprocess, 'Popen') as popen:
            popen.return_value.__enter__.return_value.wait.return_value = 17
            with self.assertRaises(console.subprocess.CalledProcessError) as failure:
                console.launch(['trial'], {}, Path(tmp), 'test-')
            self.assertEqual(failure.exception.returncode, 17)

    def test_fixed_pair_and_alerts(self):
        from . import compare
        base = dict(issues=[['solo', 1, 'document.hidden not observed']],
                    identity=dict(chrome_args=compare.FIXED), usable=dict(p95=10), position_rate=0)
        self.assertEqual(compare.formal(base, base), ([], []))
        alert = ['pair', 2, 'continuous foreground window']
        relative, flags = compare.formal(base, base | dict(usable=dict(p95=13), issues=[alert]))
        self.assertTrue(relative)
        self.assertEqual(flags, [alert])
        old = base | dict(identity=dict(chrome_args=compare.DEFAULT))
        with self.assertRaises(AssertionError):
            compare.formal(old,old)
        meta = dict(installation=str(compare.LAB/'base2'), chrome_args=compare.FIXED)
        with patch.object(console, 'verified', return_value=False):
            with self.assertRaisesRegex(AssertionError, 'console'):
                compare.check_launch(meta, Path('sample'), 'base2')
        with self.assertRaises(AssertionError):
            compare.check_launch(meta, Path('sample'), 'rc6perf')
