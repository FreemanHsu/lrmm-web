"""Offline checks only. No actor, service, database or candidate."""
from copy import deepcopy
from pathlib import Path
import json
from unittest.mock import Mock,patch
from . import main, proof, verify as check
import tempfile
import unittest

from server.acceptance.client11.progression.main import RouteClock
from server.acceptance.client11.progression.verify import seed_assets, session, threshold
from server.acceptance.v010.play.timing import replay
from server.acceptance.v010.play.test_timing import row


def network():
    events = []
    for path, status in [('login',200), ('characters/select',202), ('logout',200)]:
        events.extend([dict(player='primary', path=path, event='request'),
                       dict(player='primary', path=path, event='response', status=status)])
    events.extend([dict(player='primary', path='events', event='response', status=200)]*3)
    events.append(dict(player='primary', path='game', event='request', epoch=5))
    return events


class Evidence(unittest.TestCase):
    def test_one_epoch(self):
        net = network()
        self.assertEqual(session(net,'primary',5,True), 3)
        for extra in [net[0], net[1], dict(net[-1], epoch=6), dict(net[-1], event='failed')]:
            with self.assertRaises(AssertionError):
                session(net+[extra], 'primary', 5, True)
        # Grouping peer is a separate identity.
        self.assertEqual(session(net+[dict(net[-1], player='guest', epoch=6)],'primary',5,True), 3)

    def test_reconnect(self):
        net = network()
        del net[-2]
        with self.assertRaises(AssertionError):
            session(net,'primary',5,True)

    def test_no_split_credit(self):
        quests = {1:2, 401:2}
        self.assertFalse(threshold('restored', 50, 7199.999, quests, 3))
        self.assertFalse(threshold('restored', 50, 7201, {1:2}, 3))
        self.assertTrue(threshold('restored', 7, 7200, quests, 1))

    def test_growth_gate(self):
        quests = {n:2 for n in (1, 2, 401, 138, 139, 201, 202)}
        self.assertFalse(threshold('lv50',49,40000,quests,3))
        self.assertFalse(threshold('lv50',50,40000,quests,2))
        self.assertTrue(threshold('lv50',50,14343,quests,3))
        for k in (1, 2, 3):
            self.assertFalse(threshold(f'sample{k}',2,310,quests,3))
            self.assertTrue(threshold(f'sample{k}',3,310,quests,3))

    def test_seed(self):
        seed = dict(hero=dict(template='0', map='057', gold='1000', level=1, experience='0'),
                    version=2, grants=dict(supplies=True,gold=True), bound=1000,
                    bag=[dict(kind=k,qty=q,bound=True) for k,q in [(8344,10),(8345,10),(431,1)]])
        seed_assets(seed)
        for field, value in [('bound',False),('kind',2),('qty',20)]:
            bad = deepcopy(seed)
            bad['bag'][0][field] = value
            with self.assertRaises(AssertionError):
                seed_assets(bad)

    def test_wait_excluded(self):
        with tempfile.TemporaryDirectory() as root:
            clock = RouteClock(Path(root))
            clock.begin('1')
            clock.phase = 'walk'
            clock.phase = None
            for t in (1,2):
                r = row(t, click=t)
                clock.receive(dict(doc=r['doc'],sample=r['sample'],at=r['at'], loss=0))
            clock.phase = 'select'
            self.assertEqual(clock.waits,1)
            clock.stop()
            self.assertEqual(replay(Path(root)),0)


def records():
    rows = []
    def action(path,rid,wall,status=200,**fields):
        row = dict(path=path,player='primary',epoch=1,request_id=rid,**fields)
        rows.extend([dict(row,event='request',wall=wall,status=None),
                     dict(row,event='response',wall=wall+.1,status=status)])
    action('login','login',1)
    action('characters/create','create',2,201)
    action('characters/select','select',3,202)
    for t in (3.2,4.1,4.5,9.2):
        for path in ('events','state'):
            rows.append(dict(player='primary',event='response',path=path,status=200,wall=t))
    action('game','gold',6,action='grant')
    action('game','supplies',7,action='grant')
    action('logout','out',10,version=51,entry_generation=1)
    return sorted(rows,key=lambda r:r['wall'])


def hero(template):
    stats = dict(str=5,dex=5,aim=5,luck=5,hp=100,mp=50)
    stats[('str','dex','aim','luck')[template]] = 6
    return dict(stats=stats,type=template,template=str(template),id='1',name='example',level=1,
                gold='0',experience='0',map='057',cell=[91,110],entry_layer=254,content_version=2,
                head=[8569,10719,5624,605][template])


class Chain(unittest.TestCase):
    def test_each_template(self):
        for t in range(4):
            h = hero(t)
            proof.fresh_hero(h,t)
            for mismatch in [dict(stats={}),dict(type=(t+1)%4),dict(head=0),dict(map='003')]:
                with self.assertRaises(AssertionError):
                    proof.fresh_hero(dict(h,**mismatch),t)

    def test_session_envelope(self):
        duration = dict(start_epoch_seconds=5,end_epoch_seconds=9)
        connection = dict(started=4,ended=4.9)
        def validate(net,**changes):
            return proof.timeline(net,'primary','lv50',1,dict(duration,**changes),connection)
        self.assertEqual(validate(records())['request_id'],'out')
        for change in [dict(start_epoch_seconds=4),dict(end_epoch_seconds=11),dict(end_epoch_seconds=6)]:
            with self.assertRaises(AssertionError):
                validate(records(),**change)
        for bad in (dict(request_id='other'),dict(status=500),dict(epoch=2),dict(wall=2)):
            net = records()
            next(r for r in net if r.get('request_id')=='gold' and r['event']=='response').update(bad)
            with self.assertRaises(AssertionError):
                validate(net)

    def test_reject_traffic_after_guest(self):
        net = [dict(r,player='guest') for r in records()]
        for r in net:
            if r['path']=='game':
                r.update(path='party',action='accept' if r['request_id']=='gold' else 'leave')
        duration = dict(start_epoch_seconds=12,end_epoch_seconds=14)
        proof.timeline(net,'guest','restored',1,duration,dict(started=11,ended=11.5))
        with self.assertRaises(AssertionError):
            proof.timeline(net,'guest','restored',1,duration,dict(started=9,ended=11.5))

    def test_saved_and_account(self):
        net = records()
        final = dict(entry=1,epoch=1,assets=dict(version=2,hero=hero(0)))
        command = net[-2]
        response = dict(phase='offline',saved_version=52,revoked=True)
        saved = proof.saved_record(final,50,command,response)
        self.assertEqual(saved['saved_version'],52)
        for bad in (dict(saved_version=50),dict(revoked=False),dict(replayed=True)):
            with self.assertRaises(AssertionError):
                proof.saved_record(final,50,command,dict(response,**bad))
        site = Mock()
        site.query.return_value = [dict(epoch=1,actors=1,cid='1',released=True,assets=2,
                                        logout=dict(request_id='out',saved_version=52))]
        uid = 'test-player'
        with patch.object(main,'read',side_effect=lambda _,k:saved if k=='saved' else dict(owner=main.owner(uid))):
            self.assertEqual(main.account(site,uid,prior=Path('x')),main.owner(uid))
            self.assertNotIn(uid,site.query.call_args.args[0])
            site.query.return_value[0]['released']=False
            with self.assertRaises(AssertionError):
                main.account(site,uid,prior=Path('x'))

    def test_clock_cross_checks(self):
        samples = [dict(row(i,click=i),active=i-1,loss=0,wall=100+i) for i in (1,2)]
        duration = dict(start_epoch_seconds=100,end_epoch_seconds=103,gaps=0,unready=0,samples=2,
                        active=1,wall=3,excluded=2,by_action={'combat':1})
        self.assertEqual(proof.activity(samples,duration),([0,0,1],2))
        for bad in (dict(wall=99),dict(phase='idle'),dict(loss=None),dict(windows={'offline':1})):
            with self.assertRaises(AssertionError):
                proof.activity([samples[0],dict(samples[1],**bad)],duration)
        for bad in (dict(gaps=1),dict(unready=1),dict(excluded=1)):
            with self.assertRaises(AssertionError):
                proof.activity(samples,dict(duration,**bad))

    def test_seed_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            def put(name,data):
                path = folder/(name+'.json')
                path.write_text(json.dumps(data))
                path.chmod(0o600)
            net = records()
            log = folder/'network.jsonl'
            log.write_text(''.join(json.dumps(r)+'\n' for r in net))
            log.chmod(0o600)
            package = check.PINS['rc5']
            confirmed = dict(installation=str(check.LAB/'rc5'),system_id='456',package=package,
                             origin=check.BASE,catalog=check.CONTENT,schema=15,binary=check.binary_for(package))
            put('run',dict(confirmed,mode='seed',rules_version=1,
                           rules_digest=check.revision(1,check.CONTENT)['digest']))
            put('confirmed',confirmed)
            init = dict(version=0,hero=hero(0),bag=[],pets=[],quests={},grants={})
            put('initial',dict(epoch=1,assets=init))
            end = dict(init,version=2,hero=dict(hero(0),gold='1000'),bound=1000,grants=dict(gold=True,supplies=True),
                       bag=[dict(kind=k,qty=q,bound=True) for k,q in [(431,1),(8344,10),(8345,10)]])
            final = dict(epoch=1,entry=1,assets=end)
            put('final',final)
            put('saved',proof.saved_record(final,50,net[-2],dict(phase='offline',saved_version=52,revoked=True)))
            put('result',check.compute(folder))
            put('seal',check.evidence(folder))
            self.assertEqual(check.verify(folder)['epoch'],1)
            self.assertEqual(check.logout_id(folder),'out')
            log.write_text(log.read_text()+' ')
            with self.assertRaises(AssertionError):
                check.verify(folder)


if __name__=='__main__':
    unittest.main()
