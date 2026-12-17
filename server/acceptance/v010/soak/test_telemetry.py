"""Offline synthetic telemetry only. No real process, service, log or DB."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import watch

def host(ms):
    return dict(t=ms,cpu=5,disk=40*watch.GIB,free=6*watch.GIB,rss=20000,age=0,active=0,locks=0)


def world(ms,value=5000):
    return dict(end_ms=ms,online=50,steps=[value]*40,commits=None,checkpoints=None,
                pending_max=0,channel_max=0,overflow=0,truncated=0,overruns=0)


class Telemetry(unittest.TestCase):
    def coverage(self,rows):
        phases=[dict(started_utc='2026-12-14T00:00:00Z',finished_utc='2026-12-14T00:00:20Z'),
                dict(started_utc='2026-12-14T00:00:20Z',finished_utc='2026-12-14T00:00:40Z')]
        base=watch.dt.datetime.fromisoformat(phases[0]['started_utc']).timestamp()*1000
        with tempfile.TemporaryDirectory() as path:
            folder=Path(path)
            with (folder/'measure.jsonl').open('w') as f:
                for r in rows:
                    r=r.copy()
                    r['t' if 'cpu' in r else 'end_ms']+=base
                    print(json.dumps(r),file=f)
            out={}
            watch.measure(folder,phases,50,out)
            return out

    def test_coverage(self):
        h=[host(ms) for ms in range(500,40000,1000)]
        w=[world(ms) for ms in range(1000,40000,2000)]
        self.assertEqual(self.coverage([host(-44000)]+h+w+[world(50000)])['issues'],[])
        for rows in (w[2:],w[:-2],w[:10]+w[11:]):
            self.assertIn('world_gap',self.coverage(h+rows)['issues'])
        self.assertIn('missing_phase',self.coverage(h+w[10:])['issues'])
        self.assertIn('host_gap',self.coverage(h[6:]+w)['issues'])
        self.assertIn('world_order',self.coverage(h+w[:3]+w[2:])['issues'])
        self.assertIn('empty_steps',self.coverage(h+[dict(w[0],steps=None)]+w[1:])['issues'])

    def test_buffered_world_guard(self):
        def synthetic(values,tail=False):
            with tempfile.TemporaryDirectory() as path:
                folder=Path(path)
                stream=folder/'synthetic'
                stream.touch()
                def emit(*args,**kwargs):
                    with stream.open('a') as f:
                        for i,x in enumerate(values):
                            print('lrmm_sample',json.dumps(world(1000+2000*i,x)),file=f)
                    return host(7100)
                # Fully stub OS/process hooks, including final drain and delays.
                seq=iter([0,0] if tail else [None,0,0])
                stub=SimpleNamespace(pid=0,poll=lambda:next(seq),returncode=0)
                with patch.object(watch,'LOG',stream),patch.object(watch,'sample',emit), \
                     patch.object(watch,'subprocess',SimpleNamespace(DEVNULL=None,Popen=lambda *a,**k:stub)), \
                     patch.object(watch,'time',SimpleNamespace(monotonic=lambda:0,sleep=emit if tail else lambda _:None)):
                    return watch.monitor(folder,[],None)[1]
        self.assertIsNone(synthetic([100000]*3+[1]))
        self.assertEqual(synthetic([100001]*3+[1]),'world_step')
        self.assertEqual(synthetic([100001]*3+[1],True),'world_step')
