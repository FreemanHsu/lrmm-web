"""Short synthetic samples only. Never creates a duration or acceptance report."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2]))
from timing import TripleClock, rows


class ActivityRules(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.clock = TripleClock(self.folder)
        self.addCleanup(self.clock.file.close)
        self.addCleanup(self.clock.peers.close)
        self.ids = ['a','b','c']
        self.clock.begin(self.ids)
        self.start = self.clock.start
        self.now = self.start
        mono = patch('time.monotonic', side_effect=lambda:self.now)
        mono.start()
        self.addCleanup(mono.stop)

    def emit(self, t, i=0, *, name=None, doc=1, cell=1, click=0, ready=True, at=None):
        self.now = self.start + t
        sample = [name or self.ids[i], '057', cell, 1, 0, '', click, '0', 2, 0, '']
        self.clock.receive(i, dict(doc=doc, at=t*1000 if at is None else at,
                                   sample=sample if ready else None))

    def sync(self, t, **kw):
        for i in (1,2):
            self.emit(t, i, click=int(t*100))
        self.emit(t, **kw)

    def test_click_and_movement_only(self):
        self.sync(.2)
        self.sync(1)
        self.sync(1.9, click=1)
        self.sync(2.8, click=1, cell=2)
        self.assertAlmostEqual(self.clock.active, 1.8, places=5)
        self.assertEqual([x['credit'] for x in rows(self.folder/'activity.jsonl')], [0,0,.9,.9])

    def test_missing_peer_or_document_invalidates_pair(self):
        self.emit(.1, 1)
        self.emit(.1)
        self.emit(.9, click=1)
        self.sync(1.2)
        self.emit(1.3, 2, ready=False)
        self.sync(2.1, click=1)
        self.emit(2.2, 2, doc=3)
        self.emit(2.9, click=2)
        self.assertEqual(self.clock.active, 0)

    def test_reload_drop_pause_and_browser_gap(self):
        self.sync(.2)
        self.sync(1.1, doc=2, click=1)
        self.sync(2.0, ready=False)
        self.sync(2.9, click=3)
        self.sync(5.2, click=4)
        self.sync(6.1, click=5, at=8000)
        with self.clock.excluded():
            self.sync(7, click=6)
        self.sync(7.9, click=7)
        self.assertEqual(self.clock.active, 0)
        self.sync(8.8, click=8, at=8500)
        self.assertAlmostEqual(self.clock.active, .6)
        self.emit(9, 2, name='a')
        self.assertTrue(self.clock.bad)

    def test_short_run_never_qualifies(self):
        self.sync(.2)
        self.sync(1.1, cell=2)
        with self.assertRaises(AssertionError):
            self.clock.end(self.folder)
        self.assertFalse((self.folder/'duration.json').exists())


if __name__ == '__main__':
    unittest.main()
