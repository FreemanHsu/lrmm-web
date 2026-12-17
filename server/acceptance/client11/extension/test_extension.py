"""Offline tests only. No lab, database, browser or credential access."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os

from . import build, deploy, evidence


class EditionTest(unittest.TestCase):
    def test_pair(self):
        source = build.SOURCE.read_bytes()
        old,new = [build.edition(source,k) for k in ('old','new')]
        expected = json.loads(source)
        self.assertEqual(new.pop('quests')[-1],build.MISSION)
        self.assertEqual(old['quests'],expected['quests'])
        for k in ('pets','spawns'):
            self.assertEqual(len(new[k]),len(old[k])+1)
        for k in ('format','base','items','recipes'):
            self.assertEqual(old[k],new[k])
        self.assertEqual(build.SOURCE.read_bytes(),source)

    def test_collision(self):
        with self.assertRaises(AssertionError):
            build.edition(json.dumps(build.edition(build.SOURCE.read_bytes(),'new')),'new')

    def test_missing_old(self):
        with self.assertRaises(ValueError):
            build.edition(json.dumps(build.edition(build.SOURCE.read_bytes(),'old')),'new')

    def test_invalid_names(self):
        for token in ('a/0000','abc1234','RC-111','../abc','rc1','abcde'):
            with self.assertRaises(AssertionError):
                build.paths(token)

    def test_new_packages_only(self):
        build.guard()
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            lab = Path(tmp)
            source = lab/'rc9'
            (source/'web').mkdir(parents=True)
            files = {'lrmm':'test binary','control':'test control','prepare':'test prepare',
                     'assets.txt':'web/a.js\n','web/a.js':'// test'}
            manifest = source/'SHA256SUMS'
            for name,data in files.items():
                (source/name).write_text(data)
            os.utime(source/'web/a.js',(1700000000,1700000000))
            manifest.write_text(''.join(build.digest(source/k)+'  '+k+'\n' for k in files))
            editions = {k:{'id':k} for k in ('old','new','read')}
            def fake(*args):
                Path(args[args.index('-o')+1]).write_text(args[args.index('-overlay')+1])
            with patch.object(build,'LAB',lab),patch.object(build,'PINS',{'rc9':build.digest(manifest)}), \
                 patch.object(build,'binary_for',return_value=build.digest(source/'lrmm')),patch.object(build,'go',fake), \
                 patch.object(build,'catalogs',return_value=editions),patch('builtins.print'):
                build.build('rc9','ef1234')
                with self.assertRaises(AssertionError):
                    build.build('rc9','ef1234')
                for key,dest in build.paths('ef1234').items():
                    if key!='plan':
                        self.assertEqual((dest/'web/a.js').stat().st_mtime,1700000000)
                        self.assertFalse((dest/'var').exists())

    def test_compiler_and_drift(self):
        build.guard()
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            folder = Path(tmp)
            old,new,read = build.catalogs(folder).values()
            self.assertEqual(read['id'],deploy.READ)
            self.assertEqual((old['id'],new['id']),(deploy.OLD,deploy.NEW))
            diff = json.loads((folder/'diff.json').read_bytes())
            self.assertEqual(diff['changed'],['companions','encounters','extension','quests'])
            for key in ('atlas','market','skills','maps'):
                edited = copy.deepcopy(new)
                edited['catalog'][key] = {}
                with self.assertRaises(AssertionError):
                    build.compare(old,edited)
            for tag in ('old','new','read'):
                binary = folder/(tag+'-lrmm')
                build.go('build','-trimpath','-buildvcs=false','-overlay',str(folder/(tag+'.overlay')),
                         '-o',str(binary),'./cmd/lrmm')
                data = (folder/(tag+'.json')).read_bytes()
                self.assertIn(data,binary.read_bytes())
                self.assertNotEqual(build.digest(binary),build.BINARY)
            self.assertNotEqual(build.digest(folder/'old-lrmm'),build.digest(folder/'new-lrmm'))


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        a,b = deploy.OLD,deploy.NEW
        self.trace = [['frame'],['config',200,a],['state',401,a],['post','/api/login'],
            ['state',200,a],['freeze'],['sibling_logout',200],['resume'],['state',401,b],
            ['frame'],['config',200,b],['state',401,b]]

    def check(self,events,kind='reload'):
        return evidence.transition(events,deploy.OLD,deploy.NEW,kind)

    def test_transition(self):
        self.assertEqual(self.check(self.trace),[['state',401,deploy.NEW]])
        self.trace[8] = ['config',200,deploy.NEW]
        self.assertEqual(self.check(self.trace),[['config',200,deploy.NEW]])

    def test_reject_bad_evidence(self):
        for bad in ([],[['state',401,deploy.OLD]],[['state',401,None]],
                    [['state',401,deploy.NEW],['post','/api/game']],
                    [['post','/api/login'],['config',200,deploy.NEW]],
                    [['state',401,deploy.NEW],['frame']]):
            with self.subTest(bad=bad),self.assertRaises(AssertionError):
                self.check(self.trace[:8]+bad+self.trace[9:])
        with self.assertRaises(AssertionError):
            self.check(self.trace,'navigate')
        with self.assertRaises(AssertionError):
            self.check(self.trace[:7]+[['state',401,deploy.OLD]]+self.trace[7:])
        with self.assertRaises(AssertionError):
            self.check(self.trace[:-1])

    def test_cache(self):
        existing = {'/game.js','/new.png','/old.css','/image.webp','/api/config'}
        requests = {'a':('old','/old.css'),'b':('new','/game.js'),'c':('new','/new.png')}
        got = evidence.reused(existing,'new',requests,{'a','b','c'},{'b'},['/image.webp','/other.js'])
        self.assertEqual(got,dict(cache_hits=['/image.webp','/new.png'],revalidated=['/game.js']))
        with self.assertRaises(AssertionError):
            evidence.reused(existing,'new',requests,{'a'},set(),['/other.js','/api/config'])

    def test_digest(self):
        row = evidence.revision(1,deploy.OLD)
        self.assertEqual(row['digest'],'92ff785a2e3fc5dd1414df74a38538a4f778f66bd66703fdfde102e7772aec21')
        self.assertEqual(row['digest'],evidence.revision(8,deploy.OLD)['digest'])
        self.assertNotEqual(row['digest'],evidence.revision(1,deploy.NEW)['digest'])
        self.assertNotEqual(row['digest'],evidence.revision(1,deploy.OLD,evidence.PRESETS['casual'])['digest'])

    def test_legacy_import_and_observer(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        with patch.object(Path,'mkdir'):
            from . import play
        page = Mock()
        play.observe(page)
        callbacks = dict(call.args for call in page.on.call_args_list)
        with patch.object(play.ui,'paths',play.ui.paths.copy()):
            callbacks['request'](SimpleNamespace(url=play.BASE+'/api/login',method='POST'))
            callbacks['response'](SimpleNamespace(url=play.BASE+'/api/state',status=401,
                headers={'x-lrmm-content':deploy.NEW,'set-cookie':'do not log'}))
            callbacks['framenavigated'](page.main_frame)
        self.assertEqual(page.timeline,[['post','/api/login'],['state',401,deploy.NEW],['frame']])


if __name__=='__main__':
    unittest.main()
