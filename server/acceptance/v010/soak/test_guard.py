import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import backup_cycle as backup
import watch


class Safety(unittest.TestCase):
    def test_limits(self):
        ok = dict(t=500,cpu=5,disk=40*watch.GIB,free=6*watch.GIB,rss=20000,age=0)
        def seq(n,**updates):
            return [dict(ok,t=500+1000*i,**updates) for i in range(n)]
        self.assertIsNone(watch.guard(seq(4,cpu=501),[]))
        self.assertEqual(watch.guard(seq(5,cpu=501),[]),'cpu')
        for a in (dict(disk=19*watch.GIB),dict(free=2*watch.GIB),dict(age=1501),dict(rss=2097153)):
            self.assertTrue(watch.guard(seq(1,**a),[]))
        window = dict(steps=[100001],end_ms=1,truncated=0)
        self.assertIsNone(watch.guard([ok],[window]*2))
        self.assertEqual(watch.guard([ok],[window]*3),'world_step')
        self.assertTrue(watch.guard(seq(50),[]))
        self.assertEqual(watch.guard(seq(10),[window]),'world_gap')

    def test_contiguous_only(self):
        rows = [dict(end_ms=1000+i*2000,online=50,steps=[1200]*40,truncated=0) for i in range(7)]
        self.assertEqual(watch.sustained(rows,50)['ms'],12000)
        self.assertEqual(watch.sustained(rows,50)['hz'],20)
        rows[3]['online'] = 49
        self.assertEqual(watch.sustained(rows,50)['ms'],4000)
        self.assertEqual(watch.sustained(rows[:3]+rows[4:],50)['ms'],4000)
        self.assertEqual(watch.sustained(rows[:2]+rows[4:],50)['ms'],4000)

    def test_per_player(self):
        first = dict(phase='baseline',counts={})
        second = dict(phase='move',counts={'active_players':50})
        self.assertTrue(watch.activity([first,second]*2,2,50))
        self.assertFalse(watch.activity([second,first],1,50))
        self.assertFalse(watch.activity([first,second],2,50))
        second['counts']['active_players']=49
        self.assertFalse(watch.activity([first,second],1,50))

    def test_fixture_cash(self):
        delta = dict(characters=25,trade=12,gp_in=2559,gp_out=34,combat_gp=35,
                     revival_gp=10,forfeit_gp=0,kills=7)
        self.assertTrue(watch.accounting(delta,25,'same',1))
        for key in ('gp_out','gp_in','combat_gp','revival_gp','trade','forfeit_gp','characters'):
            self.assertFalse(watch.accounting(dict(delta,**{key:delta[key]+1}),25,'same',1))
        self.assertFalse(watch.accounting(delta,25,'spread',1))

        self.assertFalse(watch.accounting(dict(delta,gp_in=3559,gp_out=1034),25,'same',1))
        self.assertTrue(watch.accounting(dict(delta,gp_in=2557,gp_out=32,simultaneous=1),25,'same',1))

    def test_movement_only(self):
        delta=dict(characters=50,collection=50,operations=50,gp_in=5000,gp_out=0)
        self.assertTrue(watch.accounting(delta,50,'spread',433))
        for k in ('operations','pickups','gp_in','gp_out','trade','revival','kills','craft'):
            self.assertFalse(watch.accounting(dict(delta,**{k:delta.get(k,0)+1}),50,'spread',433))

    def test_retention(self):
        now = 1800000000
        entries = [dict(name=str(i),at=(now-i*21600)*1000) for i in range(135)]
        plan = backup.rotation(entries,now)
        self.assertTrue(all(str(i) in plan['retain'] for i in range(28)))
        self.assertTrue(all(str(i) in plan['review'] for i in range(120,135)))
        self.assertEqual(len(plan['retain'])+len(plan['review']),135)
        self.assertEqual(len(backup.rotation(entries[-2:],now)['retain']),2)

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as path:
            d = Path(path).resolve()/'b-20261214T140000Z-1234567890abcdef'
            d.mkdir(mode=0o700)
            dump = d/'database.dump'
            dump.write_bytes(b'sample')
            m = dict(name=d.name,database='lrmm_s1_candidate',bytes=6,software_sha256='f'*64,
                     at=1,completed_at=2,sha256=hashlib.sha256(b'sample').hexdigest())
            info = d/'metadata.json'
            info.write_text(json.dumps(m))
            for f in (dump,info):
                os.chmod(f,0o600)
            self.assertEqual(backup.verify(d,'f'*64),m)
            dump.write_bytes(b'broken')
            with self.assertRaises(ValueError):
                backup.verify(d,'f'*64)

    def test_exact_interleaved_histograms(self):
        with tempfile.TemporaryDirectory() as path:
            folder=Path(path)
            phases=[dict(started_utc='2026-12-14T00:00:00Z',finished_utc='2026-12-14T00:00:02Z'),
                    dict(started_utc='2026-12-14T00:00:02Z',finished_utc='2026-12-14T00:00:04Z')]
            base=watch.dt.datetime.fromisoformat(phases[0]['started_utc']).timestamp()*1000
            def host(i):
                return dict(t=base+i,cpu=8.5,rss=22,locks=0,age=0,active=2,free=8,disk=100)
            def world(i):
                return dict(end_ms=base+i,online=50,steps=[i]*39+[i+1],commits=None,checkpoints=[90],
                            channel_max=8,pending_max=1,overflow=0,truncated=0,overruns=0)
            rows=[host(1000),host(2500),world(1500),world(3500),host(4000)]
            (folder/'measure.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
            stats,span=watch.measure(folder,phases,50)
            self.assertEqual(stats['steps'],watch.q([1500]*39+[1501]+[3500]*39+[3501]))
            self.assertEqual(stats['commits'],dict(n=0))
            self.assertEqual(span,dict(ms=2000,ticks=40,hz=20.0))
            self.assertEqual([p['service']['cpu']['n'] for p in phases],[1,2])
            self.assertEqual([p['service']['steps']['p99'] for p in phases],[1501,3501])
