"""Synthetic window, HTTP and database doubles only. No I/O to the lab."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from . import drain as d


def sample(end, pending=0, online=0):
    return dict(name='viewer',role='viewer',test_world=False,build=dict(id=d.lab.CONTENT),
                current=dict(version=1,values=d.STANDARD),data={'private':'redacted'},
                online=online,metrics=dict(end_ms=end,pending_max=pending,online=online,
                                            truncated=0,overflow=0,checkpoints=[44]))


class DrainTests(TestCase):
    def test_lease_guard(self):
        db = Mock()
        db.query.return_value = [dict(leases=2,epochs=7,unreleased=0)]
        self.assertEqual(d.assert_idle(db)['epochs'],7)
        sql = db.query.call_args.args[0]
        self.assertIn('expires_at IS NOT NULL',sql)
        self.assertNotIn('now()',sql)
        for bad in (1,False,None,-1):
            db.query.return_value = [dict(leases=2,epochs=7,unreleased=bad)]
            with self.assertRaises(AssertionError):
                d.assert_idle(db)

    def windows(self, rows):
        with patch.object(d.time,'sleep'):
            return d._windows(Mock(side_effect=rows),1,1000)

    def test_two_whole_intervals(self):
        rows = [sample(500,2),sample(2500,1),sample(2500,1),sample(4500),sample(4500),sample(6500)]
        result = self.windows(rows)
        self.assertEqual([(r['start_ms'],r['end_ms']) for r in result],[(2500,4500),(4500,6500)])
        self.assertNotIn('checkpoints',result[0])

    def test_no_credit_on_bad_sample(self):
        for bad in (sample(3100,1),sample(3100,online=1),sample(5100),sample(501),
                    dict(sample(2500),role='operator'),dict(sample(2500),test_world=True),
                    dict(sample(2500),current=dict(version=2,values=d.STANDARD)),
                    dict(sample(2500),build=dict(id='x'))):
            with self.subTest(bad=bad),self.assertRaises(AssertionError):
                self.windows([sample(1100),bad,sample(4500),sample(6500)])
        for key in ('overflow','truncated','pending_max'):
            bad = sample(3100)
            bad['metrics'][key] = 1
            with self.assertRaises(AssertionError):
                self.windows([sample(1100),bad,sample(5100)])

    def test_stale_window(self):
        with patch.object(d.time,'monotonic',side_effect=[1,2,20]),self.assertRaises(TimeoutError):
            self.windows([sample(1100)])

    @patch.object(d,'HTTPConnection')
    def test_pinned_transport(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{}'
        response.headers.get_content_type.return_value = 'application/json'
        response.getheader.return_value = 'lrmm_ops_18975=fakeCookie123456789; HttpOnly; Path=/ops/; SameSite=Strict'
        client = d._Viewer()
        client.post('login',dict(name='viewer',password='fake'))
        client.post('read')
        connection.assert_called_with('127.0.0.1',18975,timeout=5)
        args = connection.return_value.request.call_args.args
        self.assertEqual(args[:3],('POST','/ops/read',b'{}'))
        self.assertEqual(args[3]['Cookie'],client.cookie)
        with self.assertRaises(AssertionError):
            client.post('confirm')
        response.status = 302
        with self.assertRaises(AssertionError):
            client.post('read')
        self.assertEqual(connection.return_value.close.call_count,3)

    @patch.object(d.lab,'save')
    @patch.object(d.lab,'owned')
    @patch.object(d,'_Viewer')
    @patch.object(d,'assert_idle')
    @patch.object(d,'_identity')
    def test_redaction_logout_and_recheck(self,identity,idle,viewer,owned,save):
        site = Mock(spec=d.lab.Installation)
        site.proof = dict(package='f'*64)
        site.system_id = '55'
        site.profile = Path('/synthetic')
        folder = d.lab.ROOT/'var/client11/restart-fake0000'
        private = Mock()
        private.read_bytes.return_value = b'[{"name":"viewer","role":"viewer","password":"fakeSecret"}]'
        owned.side_effect = lambda p,**kwargs:private if p.name=='initial-access.json' else p
        identity.return_value = dict(rules_digest='a'*64,rules_version=1)
        idle.return_value = dict(leases=2,epochs=9,unreleased=0)
        client = viewer.return_value
        client.cookie = 'cookieSecret'
        login = dict(name='viewer',role='viewer')
        client.post.side_effect = [login,sample(1100),sample(3100),sample(5100),dict(ok=True)]
        with patch.object(d.os.path,'lexists',return_value=False),patch.object(d.time,'sleep'), \
             patch.object(d.time,'time_ns',side_effect=[n*1000000 for n in (1000,1101,3101,5101)]):
            result = d.verify(site,folder)
        save.assert_called_once_with(folder/'drain.json',result)
        self.assertNotRegex(json.dumps(result),'Secret|redacted|checkpoints')
        self.assertEqual(identity.call_count,idle.call_count)
        self.assertEqual(identity.call_count,2)
        client.cookie = 'fake'
        client.post.side_effect = [login,RuntimeError('fixture failure'),dict(ok=True)]
        with patch.object(d.os.path,'lexists',return_value=False),self.assertRaises(RuntimeError):
            d.verify(site,folder)
        client.post.assert_called_with('logout')
        save.assert_called_once()

    @patch.object(d.os.path,'lexists',return_value=False)
    @patch.object(d.subprocess,'check_output')
    def test_identity_fails_before_credentials(self,command,exists):
        site = Mock(spec=d.lab.Installation)
        site.root = d.lab.LAB/'restore1'
        site.profile = site.root/'var/s1/candidate'
        site.pids = [321,322]
        package = d.lab.PINS[site.root.name]
        site.proof = dict(package=package,binary=d.lab.binary_for(package))
        base = dict(active=0,schema=15,manifest=d.lab.CONTENT,rules_version=1,
                    rules_digest=d.revision(1,d.lab.CONTENT)['digest'])
        site.check.return_value = base
        command.return_value = 'p321\nn[::1]:18974\nn127.0.0.1:18975\n'
        self.assertEqual(d._identity(site),base)
        for diff in (dict(active=1),dict(schema=14),dict(manifest='other'),dict(rules_digest='other')):
            site.check.return_value = dict(base,**diff)
            with self.assertRaises(AssertionError):
                d._identity(site)
        site.check.return_value = base
        folder = d.lab.ROOT/'var/client11/restart-fake0000'
        command.return_value += 'n*:18976\n'
        with patch.object(d.lab,'owned',return_value=folder) as owned, \
             patch.object(d,'HTTPConnection') as http,self.assertRaises(AssertionError):
            d.verify(site,folder)
        owned.assert_called_once_with(folder,directory=True,private=True)
        http.assert_not_called()
