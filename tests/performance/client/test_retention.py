"""Replay synthetic CDP windows only."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
from . import retention as r


def fixture():
    windows = []
    def add(stage, cycle):
        x = {k:1 for k in r.METRICS}
        x.update(ready=True, foreground=True, zone='050', cell='215,30', moving='false',
                 entry=1+cycle*2, pets='3', peers='0', pending=0, Nodes=5362,
                 JSEventListeners=320, JSHeapUsedSize=18000000)
        before = dict(x, Nodes=5362+cycle*2000,JSEventListeners=320+cycle*198)
        windows.append(dict(stage=stage,cycle=cycle,collected=deepcopy(x),
                       before=[dict(before) for _ in range(r.WINDOW)],
                       after=[dict(x) for _ in range(r.WINDOW)]))
    add('initial',0)
    for cycle in range(1,r.ROUNDS+1):
        add('travel',cycle)
        add('reconnect',cycle)
    add('idle',r.ROUNDS)
    return windows


class Retention(TestCase):
    def test_churn_not_retention(self):
        summary = r.summarize(fixture())
        self.assertEqual(summary['review'],[])
        for key in ('Nodes','JSEventListeners'):
            row = summary['reconnect'][key]
            self.assertTrue(row['before']['rising'])
            self.assertEqual(row['collected']['delta'],0)
            self.assertFalse(row['after']['rising'])
            self.assertGreater(row['released'][-1],0)

    def test_review_persistent_signals(self):
        windows = fixture()
        for i,w in enumerate(windows):
            if w['stage']=='travel':
                w['collected']['JSEventListeners'] += i
            if w['stage']=='reconnect':
                for x in w['after']:
                    x['JSHeapUsedSize'] += i
        windows[0]['before'][0]['streams'] = 2
        windows[1]['after'][0]['ready'] = False
        for sample in [windows[-1]['collected']] + windows[-1]['after'] + windows[-1]['before']:
            sample['pending'] = 1
        self.assertCountEqual(r.summarize(windows)['review'],[
            'travel rising JSEventListeners','reconnect rising JSHeapUsedSize',
            'subscription count','unstable foreground','persistent pending requests'])

    def test_no_incomplete_or_mixed_series(self):
        for k,v in [('entry',4),('zone','066'),('cell','214,30'),('peers','1'),('pets','2')]:
            windows = fixture()
            windows[1]['collected'][k] = v
            with self.assertRaises(AssertionError):
                r.summarize(windows)
        with self.assertRaises(AssertionError):
            r.summarize(fixture()[:-1])

    def test_same_machine_compare(self):
        windows = fixture()
        with TemporaryDirectory() as td:
            left,right = Path(td)/'base',Path(td)/'rc1'
            meta = dict(platform='mac',chrome='1',viewport=r.run.VIEW,screen={},scripts={},args=[],
                        headed=True,origin=r.lab.BASE,schema=15,binary=r.lab.BINARY,catalog=r.lab.CONTENT)
            for f in (left,right):
                f.mkdir()
                (f/'windows.jsonl').write_text('\n'.join(map(json.dumps,windows)))
                (f/'retention.json').write_text(json.dumps(r.summarize(windows)))
                (f/'closed.json').write_text('{"clean":true}')
                (f/'meta.json').write_text(json.dumps(dict(meta,package=r.lab.PINS[f.name])))
            self.assertEqual(r.compared(left,right)['candidateReview'],[])
            (right/'meta.json').write_text(json.dumps(dict(meta,chrome='2',package=r.lab.PINS['rc1'])))
            with self.assertRaises(AssertionError):
                r.compared(left,right)
