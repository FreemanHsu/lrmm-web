"""Synthetic data only. No browser, service, or private run."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import check_scope as c


def synthetic():
    start = dict(active=0, schema=15, manifest=c.CONTENT, rules_version=1,
                 rules_digest='synthetic', bank=0, characters=0, accounts=2, gold=0)
    accounts = []
    run = dict(c.PROOF, source=c.contracts(), scripts=c.scripts(), baseline=start,
               chrome='synthetic',system='synthetic')
    report = dict(run=run, observed=dict(counts=c.catalog.COUNTS, screens=list(c.catalog.SCREENS),
                  accounts=accounts, verdict=None, after=dict(start,characters=2,gold=1000)),
                  before={}, after={}, requests={})
    for k,n,gold in [('A',6,1000), ('B',0,0)]:
        report['requests'][k] = dict(sent=c.sequence(k), blocked=0, remaining=[], reads={'social/view':3})
        hero = dict(id=k, map='057', cell=[91,110], gold=str(gold))
        assets = dict(hero=hero, version=n, bag=[1] if n else [], grants=dict(gold=n,equipment=n,supplies=n,pet=n),
                      bound=0, points={}, gear={}, pets=[dict(id='test',place='team')] if n else [],
                      pity=0, quests={'401':1} if n else {})
        report['before'][k] = dict(epoch=1, assets=copy.deepcopy(assets))
        report['after'][k] = dict(epoch=2, assets=assets, guild='test', role='leader' if n else 'member')
        accounts.append(dict(wallet=str(gold), bank='0', kills=0, picks=0, trades=[], receipts=n,
                             map='057',cell=[91,110]))
    for key,(root,anchor,role) in c.catalog.SCREENS.items():
        report[key] = dict(root=root,anchor=anchor,role=role,
            controls=[dict(state=s,label='全服喇叭 SECRET',id='',action='')
                      for s in ('enabled','disabled','hidden')],
            lines=['禁止全服喇叭 SECRET'], hints=[0])
    report['rows'] = [c.catalog.observe(r, report) for r in c.catalog.rows()]
    return report


class TestScope(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            for key,data in synthetic().items():
                (Path(d)/(key+'.json')).write_text(json.dumps(data))
            rows = c.load(Path(d))
        self.assertEqual(len(rows),75)
        self.assertEqual({r['id'] for r in rows},c.catalog.PATTERNS.keys())
        self.assertNotIn('SECRET',str(rows))
        item = next(row for row in rows if row['id']=='I50')
        self.assertIn('enabled=0 disabled=1 hidden=2 copy=0 hints=0',item['screens'])
        self.assertIn('优先核可用控件',item['gap'])

    def test_drift(self):
        sample = synthetic()
        for path,bad in [('run.package','old'), ('run.scripts',{}), ('observed.after.gold',7),
                         ('requests.B.sent',[]), ('requests.A.blocked',1), ('after.B.epoch',1),
                         ('before.A.assets.points',7), ('chat.lines',[]), ('rows',[]),
                         ('observed.accounts',[]), ('observed.screens',[])]:
            with self.subTest(path=path):
                data = copy.deepcopy(sample)
                node = data
                *parts,key = path.split('.')
                for p in parts:
                    node = node[p]
                node[key] = bad
                with self.assertRaises(AssertionError):
                    c.verify(data.__getitem__)


if __name__ == '__main__':
    unittest.main()
