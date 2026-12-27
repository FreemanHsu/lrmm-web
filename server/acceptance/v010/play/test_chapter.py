"""Offline only. No browser, account or transport."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch

if __package__:
    from . import chapter as c
else:
    import chapter as c

from tests.e2e.campaign.maps import walk,station,sail


def actions(cap):
    xp=0
    for zone,kind in [('001',125),('183',256),('251',225),('252',221)]:
        xp+=10
        yield dict(event='kill',zone=zone,kind=kind,xp=xp,reward=10)
    paid=Counter()
    for n in c.plan(cap):
        if n!=401:
            yield dict(event='quest',quest=n,state=1,round=paid[n],xp=xp,reward=0)
        if n==1:
            yield dict(event='quest',quest=401,state=1,round=0,xp=xp,reward=0)
        reward=c.TASK[n]['xp']
        paid[n]+=1
        xp+=reward
        yield dict(event='quest',quest=n,state=2,round=paid[n],xp=xp,reward=reward)


def fake_events(cap):
    for row in actions(cap):
        if row['event']=='quest':
            q=c.TASK[row['quest']]
            step=row['state']-1
            row.update(core=q['core'] if step else 0,zone=q['map'],
                       title=q['title_reward'] if step else '',
                       costs=[[k,v,0 if q['consume'][step] else v] for k,v in q['materials'][step]])
        yield row


class Dry(c.Chapter):
    """Exercise the control sequence without opening a page."""
    def __init__(self):
        self.level=1
        self.paid=Counter()
        self.seq=[]
        self.checked=[]
    def mark(self,*args,**kwargs):pass
    def reach(self,n):
        self.level=max(n,self.level)
    def start(self):pass
    def supply(self):pass
    def gather(self,*args):pass
    def progress(self):pass
    def turn(self,n,finish):
        if finish:
            self.seq.append(n)
            self.paid[n]+=1
    def collection(self,cap):
        self.checked.append(cap)
    def mission(self,n):
        self.reach(c.TASK[n]['level'])
        self.turn(n,True)
    def team(self):
        return [dict(hp='1')]*3


class TestChapter(TestCase):
    def test_station_and_catalog(self):
        c.validate()
        self.assertEqual(c.route('001','183'),['130','183'])
        self.assertEqual(c.route('252','246'),['130','057','246'])
        self.assertEqual(c.route('096','096'),[])
        self.assertEqual(c.route('057','251'),['130','251'])
        for z,k,x in [('003',5,376),('003',149,354),('003',201,355),('003',252,356),
                      ('023',197,357),('025',101,4418),('052',259,8624),('033',109,8624)]:
            self.assertGreater(dict(c.MOBS[z,k]['Drops'])[x],0)

    def test_nearest(self):
        for lv in range(1,50):
            z,k=c.nearest(lv)
            m=c.MOBS[z,k]
            self.assertFalse(m['Boss'])
            self.assertEqual(lv<=20,m['Level']<=20)
            if lv<=20:
                self.assertLessEqual(m['Level'],lv)
            walk(z,*m['Cell'])
        # Several level-5 species exist, including the original 017/53 source.
        choices=[m for m in c.CAT['encounters'] if not m['Boss'] and m['Level']==5]
        self.assertIn(('017',53),[(m['Zone'],m['Kind']) for m in choices])
        self.assertEqual((choices[0]['Zone'],choices[0]['Kind']),('001',232))
        for lv in (5,6):
            self.assertEqual(c.nearest(lv),('001',232))
        with self.assertRaises(AssertionError):
            c.nearest(50)
        with self.assertRaises(AssertionError):
            c.verify_flow([dict(event='training',level=6,zone='025',kind=101)],20,0,0,True)

    def test_all_patrol_origins_are_retained(self):
        self.assertEqual(sum(map(len,c.PATROLS.values())),len(c.CAT['encounters']))
        for key in [('017',53),('003',85),('025',101),('023',197)]:
            rows=c.PATROLS[key]
            self.assertGreater(len(rows),1)
            self.assertIs(c.MOBS[key],rows[0])
            self.assertEqual(len({tuple(m['Cell']) for m in rows}),len(rows))
            for m in rows:
                walk(key[0],*m['Cell'])

    def test_all_destinations(self):
        for _,zone,kind in c.TRAIN:
            walk(zone,*c.MOBS[zone,kind]['Cell'])
        for q in c.TASK.values():
            z=q['map']
            walk(z,*q['cell'])
            for k in [q['kill'],q['boss'],*c.SOURCES.get(q['id'],{}).values()]:
                if k:
                    walk(z,*c.MOBS[z,k]['Cell'])
        for z,hub in c.HUB.items():
            station(z)
            sail(z,hub)
        walk('025',162,222)
        walk('003',27,182)

    def test_first_and_optional_second(self):
        for cap in (20,50):
            g=Dry()
            g.explore(cap)
            self.assertEqual(tuple(g.seq),c.plan(cap))
            self.assertEqual(g.checked,[0,20]+([50] if cap==50 else []))
            self.assertEqual(g.paid[405],2)
            self.assertEqual(g.paid[510],int(cap==50))

    def test_concurrent_open_and_repeat(self):
        for cap in (20,50):
            events=list(fake_events(cap))
            result=c.verify_flow(events,cap,events[-1]['xp'],4)
            self.assertEqual(result['xp_by_action']['kill'],40)
            self.assertEqual(sum(result['xp_by_action'].values()),events[-1]['xp'])
            self.assertEqual(result['rounds'][405],2)

    def test_reject_duplicate_or_missing(self):
        base=list(fake_events(20))
        for bad in ([base[0]]+base,base[:-1],base[:5]+base[4:],
                    [dict(base[0],kind=53)]+base[1:],base[1:],
                    [dict(r,round=1) if r.get('round')==2 else r for r in base]):
            with self.assertRaises(AssertionError):
                c.verify_flow(bad,20,base[-1]['xp'],4)

    def test_wrong_title_cost_or_pet(self):
        for n,k,v in [(407,'title',''),(403,'core',0),(406,'costs',[]),(1,'costs',[[354,1,0],[355,1,0],[356,1,0]])]:
            rows=list(fake_events(20))
            row=next(r for r in rows if r.get('quest')==n and r['state']==2)
            row[k]=v
            with self.assertRaises(AssertionError):
                c.verify_flow(rows,20,rows[-1]['xp'],4)

    def test_timing_bands_and_skipped_threshold(self):
        rows=[dict(level=i,observed_level=11 if i==10 else i,active=60*i,
                   wall=90*i,kills=i,xp=3*i,zone='001') for i in range(1,21)]
        result=c.milestones(rows,20,1200)
        self.assertEqual(result[10]['delta_to_band'],-10)
        self.assertEqual(set(result),{10,20})
        with self.assertRaises(AssertionError):
            c.milestones(rows,20,1199)
        with self.assertRaises(AssertionError):
            c.milestones(rows[:2]+rows[3:],20,1200)

    def test_replay_comparison_only(self):
        rows=list(fake_events(20))
        with TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            folder=Path(tmp)
            def save(file,values):
                (folder/file).write_text(''.join(json.dumps(x)+'\n' for x in values))
            save('events.jsonl',rows)
            save('levels.jsonl',[dict(level=i,observed_level=i,active=1,samples=2,
                wall=1,kills=4,xp=3*i,zone='001') for i in range(1,21)])
            (folder/'duration.json').write_text(json.dumps(dict(cid='test',samples=2,
                bad=False,wall=3,active=1,by_action={'walk':1},
                start_epoch_seconds=1,end_epoch_seconds=4)))
            save('activity.jsonl',[dict(doc='same',loss=0,sample=['test',i,0,0,0,'',0,0,0,0,0,None],
                t=i+1,at=(i+1)*1000,phase='walk',windows={'walk':i},credit=i,active=i)
                for i in (0,1)])
            result=c.summary(folder,20,rows[-1]['xp'],4)
            self.assertEqual(result['observed_active_seconds'],1)
            self.assertEqual(result['formal_credit_seconds'],0)
            path=folder/'levels.jsonl'
            path.write_text(path.read_text().replace('"samples": 2','"samples": 1'))
            with self.assertRaises(AssertionError):
                c.summary(folder,20,rows[-1]['xp'],4)

    def test_bounty_must_earn_second_round(self):
        g=Dry()
        g.a=object();g.paid[405]=1;g.prepare=lambda:None
        calls=[]
        def fight(z,k):
            calls.append((z,k))
        g.fight=fight
        def snapshot(_):
            return {'world':{'game':{'quests':{'flags':{'4405':4+len(calls)}}}}}
        with patch.object(c.levels,'snapshot',snapshot):
            c.Chapter.mission(g,405)
        self.assertEqual(calls,[('251',225)]*4)
        self.assertEqual(g.paid[405],2)


if __name__=='__main__':
    main()
