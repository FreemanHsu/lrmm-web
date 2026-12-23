"""No browser, database, credentials or network."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from server.acceptance.client11.performance.compare import compare
from server.acceptance.client11.performance.report import stats, summary, assess


class Performance(TestCase):
    def test_nearest_rank(self):
        self.assertEqual(stats([]), {'n':0})
        self.assertEqual(stats(range(20)),dict(p50=9,p95=18,max=19,n=20))

    def test_discarded_background_and_real_controls(self):
        data = dict(frames=[[0,16,'chase','ready'],[1,1500,'chase','hidden'],[2,20,'warmup','ready']],
                    events=[dict(kind='gap',group='hidden',phase='background'),
                            dict(kind='position',phase='chase',cell='215,30',moving='true'),
                            dict(kind='usable',phase='travel',ms=51,map='066')],
                    inputs=[dict(button='battle-approach',phase='chase',mode='ready',after='ready',ms=30),
                            dict(button='battle-approach',phase='chase',mode='hidden',after='ready',ms=999),
                            dict(button='path-go',phase='chase')],
                    metrics=[dict(at=3,phase='cold',http=2),dict(at=4,phase='travel',http=0)])
        with TemporaryDirectory() as path:
            root = Path(path)
            (root/'samples.jsonl').write_text(json.dumps(data))
            (root/'network.jsonl').write_text(json.dumps(dict(kind='approach',species=41)))
            row = summary(root)
        self.assertEqual(row['ready_ms'],16)
        self.assertEqual(row['gaps'],[])
        self.assertEqual(row['second_frame']['p95'],30)
        self.assertEqual(row['position_rate'],1)
        self.assertEqual(row['usable']['max'],51)
        self.assertEqual(row['metrics']['http']['last'],0)
        self.assertIn('smoke only',assess(row,'solo',True))

    def test_boundaries(self):
        row = dict(ready_ms=600000, interruptions=[], ready=dict(p50=16.7,p95=33.4),
                   second_frame=dict(n=601,p95=100), maps=['066','050']*3, species={'41':301,'77':300},
                   gaps=[], cells=16, moving=450, presence={'3/1/3':600})
        self.assertFalse(assess(row,'pair',False))
        self.assertTrue(assess(row,'solo',False))
        for diff in [dict(ready_ms=599999),dict(interruptions=['sync']),dict(gaps=[1500]),
                     dict(ready=dict(p50=16.7,p95=34)),dict(second_frame=dict(n=600,p95=101))]:
            self.assertTrue(assess(row|diff,'pair',False))

    def test_zero_baseline_is_not_a_ratio(self):
        before = dict(usable=dict(p95=100),position_rate=0)
        after = dict(usable=dict(p95=120),position_rate=0)
        self.assertFalse(compare(before,after))
        self.assertEqual(len(compare(before,after|dict(position_rate=.01))),1)
        self.assertEqual(len(compare(before,after|dict(usable=dict(p95=121)))),1)

    def test_interrupted_round_selection(self):
        from .series import include
        row = dict(issues=['document.hidden not observed'],interruptions=[])
        self.assertTrue(include(row))
        row['issues'].append('continuous foreground window')
        for kind in ['hidden','unfocused']:
            row['interruptions']=[dict(kind=kind)]
            self.assertFalse(include(row))
        for kind in ['sync','loading']:
            with self.assertRaises(ValueError):
                include(dict(row,interruptions=[dict(kind=kind)]))
        row['issues'].append('frame or response threshold')
        with self.assertRaises(ValueError):
            include(row)

class Placement(TestCase):
    def test_distinct_launch_sets(self):
        from .positioned import matching, POSITION
        from .run import CHROME_ARGS
        fixed = [*CHROME_ARGS, POSITION]
        for mode in (True, False):
            self.assertEqual(matching(fixed, mode),mode)
            self.assertNotEqual(matching(CHROME_ARGS, mode),mode)
            with self.assertRaises(ValueError):
                matching(['--window-position=0,0'], mode)

    def test_refresh_mismatch_is_blocking(self):
        from .series import include
        with self.assertRaises(ValueError):
            include(dict(issues=['60 Hz not confirmed']))
