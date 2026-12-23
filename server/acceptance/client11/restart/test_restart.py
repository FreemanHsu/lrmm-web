"""No filesystem writes or live services. Fake observations and fake control only."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch, call

from . import main, verify, checks as c, linked


def audit(stage):
    return dict(format='v010-web-1',fields=len(c.web_audit.FIELDS),digest=stage*64)


def snapshot(version=40, logins=0):
    return (dict(active=0),
            dict(hashes=dict(receipts=str(version),character_assets=str(version),progress='constant')),
            dict(receipts=dict(count=version+2*logins),login_leases=dict(count=2,hash=logins),
                 guilds=dict(count=1)),[dict(seq=1)])


class TestRestart(unittest.TestCase):
    def setUp(self):
        self.pins = patch.dict(c.PINS,{'restore91':'a'*64,'withdraw91':'a'*64})
        self.pins.start()
        self.addCleanup(self.pins.stop)
        self.actor = dict(cid='2',version=40,epoch=13)
        self.row = dict(owner=c.fingerprint('sample'),epoch=13,released=True,busy=0,version=40,
                        unchanged='a'*64,auto=True,games=40,receipt=None,saved=121)
        self.new = dict(self.row,epoch=14,auto=False,version=41,games=41,saved=42,
                        receipt=dict(version=41,epoch=14,result=c.message(False),request_sha256=c.fingerprint('fake')))

    def test_restricted_installations(self):
        c.restore_name('restore91')
        for name in ('withdraw91','base','rc1','restore0','restore091','restore9123456','../restore91'):
            with self.subTest(name=name),self.assertRaises(AssertionError):
                c.restore_name(name)
        for name in ('high7','perf','source','../sample',''):
            with self.assertRaises(AssertionError):
                c.group_name(name)
        with self.assertRaises(AssertionError):
            c.directory(Path('/tmp/progression-sample00'),c.OUTPUT,'progression')

    def test_single_login_threshold_and_serialization(self):
        prior = dict(mode='restored',active=7200,wall=8000,quests={1:2},logins=1)
        with patch.object(c,'directory'),patch.object(c,'owned'),patch.object(c.os.path,'lexists',return_value=False), \
             patch.object(c,'read',return_value=dict(prior,quests={'1':2})),patch.object(c,'verify',return_value=prior):
            self.assertEqual(c.verified_run(Path('/dummy'),True),prior)
            for key,value in [('logins',2),('active',7199),('mode','seed')]:
                invalid = dict(prior,**{key:value})
                with patch.object(c,'read',return_value=dict(invalid,quests={'1':2})),patch.object(c,'verify',return_value=invalid):
                    with self.assertRaises(AssertionError):
                        c.verified_run(Path('/dummy'),True)

    def test_selector_sql(self):
        for cid,rid in [('1;',None),('0',None),('1',"x'"),('2','x'*81)]:
            with self.assertRaises(AssertionError):
                c.query(cid,rid)
        stmt = c.query('1','fake-id')
        self.assertNotRegex(stmt.lower(),r'\b(insert|delete|update|drop|commit|rollback|alter)\b|;')
        for term in ('expires_at IS NULL','character_assets','login_leases','receipts','state-ARRAY'):
            self.assertIn(term,stmt)

    def test_ledger(self):
        c.check_row(self.row,self.actor,'sample',13,None,None,None)
        c.check_row(self.new,self.actor,'sample',14,'fake',self.row,42)
        c.check_row(dict(self.new,epoch=15,saved=80),self.actor,'sample',15,'fake',self.row,80)
        for change in [dict(owner='other'),dict(epoch=13),dict(version=42),dict(auto=True),dict(games=42),
                       dict(receipt=None),dict(unchanged='c'*64),dict(busy=1),dict(released=False),dict(saved=41)]:
            with self.subTest(change=change),self.assertRaises(AssertionError):
                c.check_row(dict(self.new,**change),self.actor,'sample',14,'fake',self.row,42)

    def test_web_action(self):
        old = dict(epoch=14,last_event_id=1,entry_generation=2,
                   world=dict(game=dict(version=40,auto=True),player=dict(id='2')))
        ack = dict(version=41,result=c.message(False),request_id='req')
        new = dict(old,last_event_id=2,receipts=[dict(ack,kind='game',character_id='2')],
                   world=dict(game=dict(version=41,auto=False)))
        payload = dict(action='auto',epoch=14,entry_generation=2,asset_version=40,request_id='req')
        self.assertEqual(c.check_action(old,new,payload,ack),'req')
        for change in (dict(action='move'),dict(epoch=13),dict(asset_version=39),dict(request_id='other')):
            with self.assertRaises(AssertionError):
                c.check_action(old,new,dict(payload,**change),ack)
        with self.assertRaises(AssertionError):
            c.check_action(old,new,payload,dict(ack,replayed=True))
        with self.assertRaises(AssertionError):
            c.check_action(old,dict(new,last_event_id=1),payload,ack)

    def test_only_auto_and_version(self):
        left = dict(actor='a',rules='rules',fields=dict.fromkeys(c.web_audit.FIELDS,'x'))
        right = dict(left,fields=dict(left['fields'],auto='new',version='new'))
        c.verify_projection(left,right)
        for phase in [left,dict(right,actor='b'),dict(right,fields=dict(right['fields'],bank='new'))]:
            with self.assertRaises(AssertionError):
                c.verify_projection(left,phase)

    def test_cookie_retained_but_invalid(self):
        context = Mock()
        response = context.request.get.return_value
        response.status=401
        response.json.return_value={'code':'SESSION_EXPIRED','committed':False}
        context.cookies.return_value=[dict(name='demo_sid')]
        self.assertEqual(401,main.invalid(context))
        context.cookies.return_value=[]
        with self.assertRaises(AssertionError):
            main.invalid(context)
        response.status=200
        with self.assertRaises(AssertionError):
            main.invalid(context)
        context.request.post.assert_not_called()

    def test_deltas(self):
        c.difference(snapshot(),snapshot(41,1),increment=True)
        c.difference(snapshot(41,1),snapshot(41,2),increment=False)
        for stage in (snapshot(),snapshot(41,2),snapshot(42,1)):
            with self.assertRaises(AssertionError):
                c.difference(snapshot(),stage,increment=True)
        changed = snapshot(41,1)
        changed[1]['hashes']['progress']='different'
        with self.assertRaises(AssertionError):
            c.difference(snapshot(),changed,increment=True)

    def test_fail_closed_stop(self):
        site = SimpleNamespace(root=c.LAB/'restore91',profile=Path('/dummy'),proof=dict(package='a'*64),
             baseline=dict(active=0),check=Mock(return_value=dict(active=0)),system_id='3',pids=[4,5])
        with patch.object(c,'read',return_value=dict(system_id='3',package='a'*64)), \
             patch.object(main.os.path,'lexists',return_value=False),patch.object(main.recovery,'command') as command, \
             patch.object(main,'Installation',return_value=SimpleNamespace(**dict(vars(site),pids=[6,7]))):
            main.restart(site)
            self.assertEqual(command.call_args_list,[call(site.root,'stop'),call(site.root,'start')])
            command.reset_mock()
            site.check.return_value=dict(active=1)
            with self.assertRaises(AssertionError):
                main.restart(site)
            command.assert_not_called()
            site.check.return_value=site.baseline
            command.side_effect=RuntimeError('PID check failed')
            with self.assertRaises(RuntimeError):
                main.restart(site)
            command.assert_called_once_with(site.root,'stop')

    def test_foreign_marker_prevents_stop(self):
        site = SimpleNamespace(root=c.LAB/'restore91',profile=Path('/dummy'),proof=dict(package='a'*64),
             baseline=dict(active=0),check=Mock(return_value=dict(active=0)),system_id='3',pids=[4,5])
        with patch.object(c,'read',return_value=dict(system_id='4',package='a'*64)), \
             patch.object(main.os.path,'lexists',return_value=False),patch.object(main.recovery,'command') as command:
            with self.assertRaises(AssertionError):
                main.restart(site)
            command.assert_not_called()

    def test_replay(self):
        inc = dict(epoch=14,saved_version=42,version=41,auto=False,before=audit('a'),after=audit('b'),
                   event=9,request_sha256='c'*64)
        result = dict(action='auto',writes=1,credit_seconds=0,active=0,relogin=True,old_state=[200,401,401,401],
                      auto_before=True,auto_after=False,version_before=40,version_after=41,epochs=[13,14,15],
                      saved_versions=[42,88],readback=inc['after'])
        verify.check_result(result,inc,self.actor)
        for diff in (dict(active=1),dict(credit_seconds=10),dict(old_state=[401]*4),
                     dict(readback=inc['before']),dict(epochs=[13,14,14])):
            with self.assertRaises(AssertionError):
                verify.check_result(dict(result,**diff),inc,self.actor)

    def test_quiet_windows(self):
        leases = dict(leases=2,epochs=18,unreleased=0)
        meta = dict(system_id='7',package='a',rules='b')
        totals = dict(active=0,rules_digest='b',rules_version=1)
        a = dict(start_ms=2100,end_ms=4100,online=0,pending_max=0,truncated=0,overflow=0)
        b = dict(a,start_ms=4100,end_ms=6100)
        record = dict(role='viewer',system_id='7',package='a',rules_digest='b',rules_version=1,
                      leases=dict(leases),started_ms=200,windows=[a,b])
        linked.quiet(record,leases,meta,totals)
        for diff in (dict(system_id='6'),dict(leases=dict(leases,epochs=19)),dict(started_ms=2100),
                     dict(windows=[a,dict(b,start_ms=4101)]),dict(windows=[a,dict(b,pending_max=1)]),
                     dict(windows=[dict(a,overflow=1),b]),dict(windows=[a,dict(b,end_ms=6999)])):
            with self.assertRaises(AssertionError):
                linked.quiet(dict(record,**diff),leases,meta,totals)

    def test_receipt_chain(self):
        seed,prior,first,last = expected = [linked.receipt(i,'r'+str(i),n)
                                     for i,n in [(3,4),(13,121),(14,42),(15,88)]]
        stmt = linked.receipt_query('2',expected)
        self.assertIn("s.kind='select'",stmt)
        self.assertIn('s.epoch=r.epoch',stmt)
        self.assertIn('s.account=r.account',stmt)
        self.assertNotIn('r13',stmt)
        for bad in [[dict(seed,epoch="1'")],[prior,seed],[first,first]]:
            with self.assertRaises(AssertionError):
                linked.receipt_query('2',bad)
        rows = [dict(x,selected='2',last=True) for x in expected]
        source = dict(owner='a'*64,seed=dict(logout=seed),restored=dict(logout=prior))
        result = dict(logouts=[first,last],saved_versions=[42,88],epochs=[13,14,15],auto_before=True)
        inc = dict(logout=first,epoch=14,version=41,request_sha256=c.fingerprint('fake'),auto=False)
        initial = dict(owner='a'*64,auto=True,unchanged='a'*64,games=40,version=40,game=None,logouts=rows[:2])
        after = dict(initial,auto=False,games=41,version=41,game=self.new['receipt'],logouts=rows[:3])
        stages = dict(before=initial,committed=after,restarted=deepcopy(after),final=dict(after,logouts=rows))
        with patch.object(c,'read',side_effect=lambda path,key: stages[path.name]):
            verify.receipts(Path('/dummy'),source,result,inc,self.actor)
            for diff in (dict(last=False),dict(selected='3'),dict(request_sha256=c.fingerprint('wrong')),
                         dict(saved_version=120)):
                with patch.dict(stages['before']['logouts'][1],diff),self.assertRaises(AssertionError):
                    verify.receipts(Path('/dummy'),source,result,inc,self.actor)
            with patch.dict(stages['restarted']['game'],version=43),self.assertRaises(AssertionError):
                verify.receipts(Path('/dummy'),source,result,inc,self.actor)

    def test_independent_projection(self):
        audit = c.web_audit
        def sample(version,auto):
            fields = dict.fromkeys(audit.FIELDS,'a'*64)
            fields.update(version=audit.digest(version),auto=audit.digest(auto))
            proof = dict(actor=audit.digest('2'),directions=[[1,2]],rules='b'*64,fields=fields)
            rows = [dict(saved='c'*64,errors=[],collection=True)]
            return dict(proof=proof,rows=rows),audit.verify(proof,rows)
        entry,before = sample(40,True)
        changed,after = sample(41,False)
        records = dict(entry=entry,changed=changed,readback=deepcopy(changed))
        result = dict(auto_before=True,readback=after)
        inc = dict(before=before,after=after,version=41,auto=False)
        with patch.object(c,'read',side_effect=lambda path,key: records[key]):
            verify.projections(None,result,inc,self.actor)
            with patch.dict(records['readback']['rows'][0],saved='e'*64),self.assertRaises(audit.Mismatch):
                verify.projections(None,result,inc,self.actor)
            with patch.dict(changed['proof']['fields'],auto=audit.digest(True)),self.assertRaises(AssertionError):
                verify.projections(None,result,inc,self.actor)

    def test_prior_session_link(self):
        folder = Path('/dummy')
        names = ('run.json','initial.json','final.json','confirmed.json','network.jsonl','saved.json',
                 'result.json','duration.json','restore.json','levels.jsonl',
                 'events.jsonl','activity.jsonl')
        files = {name:'e'*64 for name in names}
        actor = dict(self.actor,mode='restored')
        saved = dict(revoked=True,epoch=13,cid='2',session_version=100,saved_version=121,
                     asset_version=40,request_id='r13')
        with patch.object(linked.progression,'evidence',return_value=files), \
             patch.object(linked.progression,'logout_id',return_value='r13'), \
             patch.object(c,'read',side_effect=lambda _,key:dict(saved=saved,seal=files)[key]), \
             patch.object(linked,'digest',return_value='f'*64):
            self.assertEqual(linked.session(folder,actor)['logout'],linked.receipt(13,'r13',121))
            for key in ('activity.jsonl','network.jsonl','duration.json','restore.json'):
                with patch.dict(files):
                    del files[key]
                    with self.assertRaises(AssertionError):
                        linked.session(folder,actor)
            for diff in (dict(epoch=12),dict(request_id='r12'),dict(saved_version=99),dict(asset_version=41)):
                with patch.dict(saved,diff),self.assertRaises(AssertionError):
                    linked.session(folder,actor)

    def test_archive_metadata(self):
        marker = dict(source='rc5',archive='b-20261217T120000Z-'+'b'*16,
                      sha256='c'*64,package=c.PINS['rc5'])
        rules = linked.revision(1,c.CONTENT)['digest']
        meta = dict(name=marker['archive'],database='lrmm_s1_candidate',schema=15,manifest=c.CONTENT,
                    software_sha256=linked.binary_for(marker['package']),rules_version=1,
                    rules_digest=rules,sha256=marker['sha256'],gold=3)
        with patch.object(c,'owned',side_effect=lambda path,**kw:path),patch.object(c,'read',return_value=meta), \
             patch.object(linked,'digest',return_value=marker['sha256']):
            linked.archive(marker,rules,dict(gold=3,active=0))
            for diff in (dict(name='wrong'),dict(software_sha256='a'*64),dict(sha256='a'*64),dict(gold=4)):
                with patch.dict(meta,diff),self.assertRaises(AssertionError):
                    linked.archive(marker,rules,dict(gold=3,active=0))

    def test_withdrawal(self):
        final = snapshot(41,2)
        meta = dict(system_id='1',installation=str(c.LAB/'restore91'),package='a'*64)
        archive='b-20261217T120000Z-'+'b'*16
        result = dict(source='restore91',target='withdraw91',package=meta['package'],system_id='2',
                      totals=final[0],archive=archive,sha256='3'*64)
        op = dict(seq=2,local=True,at=2,end=3,action='backup',status='success',dest='',archive=archive)
        closed = (*final[:3],final[3]+[op,dict(op,seq=3,dest='r1234abcd',action='restore')])
        adopted = (*final[:3],final[3]+[dict(op,status='pending',archive='',end=0)])
        stages = dict(before=final,drained=final,closed=closed,fallback=closed,adopted=adopted)
        verify.match_withdraw(meta,result,final,stages)
        for diff in (dict(system_id='1'),dict(target='restore91'),dict(source='rc4')):
            with self.assertRaises(AssertionError):
                verify.match_withdraw(meta,dict(result,**diff),final,stages)
        altered=deepcopy(stages)
        altered['adopted'][1]['hashes']['character_assets']='lost'
        with self.assertRaises(AssertionError):
            verify.match_withdraw(meta,result,final,altered)


if __name__=='__main__':
    unittest.main()
