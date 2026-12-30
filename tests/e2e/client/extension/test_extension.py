"""Offline tests only. No lab, database, browser or credential access."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os

from . import build, deploy, evidence
from ..source_catalog import prior_edition, fingerprint, strip_items, strip_town, strip_story


HEAD_EDITIONS = {
    'old': '919395291ba650d4a70faadf4e38bacf59f32b281cfa80561718fcfaf3ac19eb',
    'new': '7bc192b6814568e3c3a01c0c7d184dddfe959755be2e1091bd935e0a825d4828',
    'read': 'd8246a1806b7fbd42302f3b42a314302b799b9e14c069a9680daaf5f3b4e089a',
}
EDITION_19 = {
    'old': '12230874021223c3607c06d1cf74222892514df5e8c9e371a3bf5e7dc7f8093b',
    'new': '9e8ca5e3ddbaa12b0afb058a739341b09f7599aa503d74b66ef6824363b661c4',
    'read': '413fc8e4e5ab662230c6b75b34035901f2aa486783962d81d351777ca18df949',
}
EDITION_18 = {
    'old': '0902c77cf6fc257556cefe5deff90ebd8f3d22c3a1a67a2b609c6e7b7500c7f6',
    'new': '8dcd0e5af432651f5d1a7b60a0e11eb19974460cf42cb24096341a919ea08260',
    'read': 'cfa9278de5b2bdd1560e504b112ef8f447559b9e1eb4b3a87dd7b30b75e813aa',
}
EDITION_17 = {
    'old': '7509fafc598d63a155c10f53553ec9ed166d7157576fc9eee74136d76aac1e38',
    'new': '65c2b9e369eb3fe6d1ed66e9d5366fac409d5fe6e364e182744e0a2c5fba754b',
    'read': 'bf015ad311ef6b8a71cd0739b5ae954c6bf218eeb66e222bc1fa6b42f8793e6a',
}


class EditionTest(unittest.TestCase):
    def test_training_encounter(self):
        zone,x,y,kind = evidence.training_site
        catalog = json.loads(build.CATALOG.read_bytes())['catalog']
        encounter, = (r for r in catalog['encounters'] if r['Zone']==zone and r['Kind']==kind)
        self.assertEqual((encounter['Cell'],encounter['Level'],encounter['XP']),([x,y],7,24))
        self.assertNotIn(kind,(113,232))
        self.assertFalse(encounter['Boss'])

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

    def test_build_rejects_another_worktree_before_reading_lab(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, 'ROOT', Path(tmp)), \
             patch.object(build, 'owned') as owned:
            with self.assertRaisesRegex(SystemExit, 'client-11 worktree'):
                build.build('rc9', 'ef1234')
            owned.assert_not_called()

    def test_new_packages_only(self):
        # Keep the fixture as private as guard() would, then restore the caller's mask.
        previous = os.umask(0o077)
        self.addCleanup(os.umask, previous)
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp).resolve()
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
                 patch.object(build,'catalogs',return_value=editions),patch('builtins.print'), \
                 patch.object(build,'guard') as guard:
                build.build('rc9','ef1234')
                guard.assert_called_once_with()
                with self.assertRaises(AssertionError):
                    build.build('rc9','ef1234')
                for key,dest in build.paths('ef1234').items():
                    if key!='plan':
                        self.assertEqual((dest/'web/a.js').stat().st_mtime,1700000000)
                        self.assertFalse((dest/'var').exists())

    def test_compiler_and_drift(self):
        # Compile overlays in a private directory without opening a live installation.
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            # Never mix today's compiler output into the installed client-11 package.
            with self.assertRaises(AssertionError):
                build.catalogs(folder)
            self.assertEqual(list(folder.iterdir()), [])
            editions = build.source_catalogs(folder)
            self.assertEqual({tag:pub['id'] for tag,pub in editions.items()}, HEAD_EDITIONS)
            for tag, copy18 in copy.deepcopy(editions).items():
                strip_story(copy18)
                self.assertEqual(fingerprint(copy18['catalog']), EDITION_19[tag])
                strip_town(copy18)
                self.assertEqual(fingerprint(copy18['catalog']), EDITION_18[tag])
                strip_items(copy18)
                self.assertEqual(fingerprint(copy18['catalog']), EDITION_17[tag])
            prior = {tag:prior_edition(pub) for tag,pub in editions.items()}
            self.assertEqual(prior['read']['id'],deploy.READ)
            self.assertEqual((prior['old']['id'],prior['new']['id']),(deploy.OLD,deploy.NEW))
            build.compare(prior['old'],prior['new'])
            old,new = editions['old'],editions['new']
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


class GuardTest(unittest.TestCase):
    def test_quote_window(self):
        self.assertIsNone(evidence.fresh_delay(90100,210000))
        self.assertEqual(evidence.fresh_delay(90100,180000),0)
        self.assertEqual(evidence.fresh_delay(115100,210000),5000)
        self.assertEqual(evidence.quote_window(210000,90100,209900,209999),
                         dict(expires_ms=210000,freeze_ms=119900,before_reject_ms=100,after_reject_ms=1))
        for stamps in [(90100,209900,210000),(90100,210001,210002),(90100,91000,90900),
                       (90100,90099,91000),(89999,91000,92000)]:
            with self.assertRaises(AssertionError):
                evidence.quote_window(210000,*stamps)

    def setUp(self):
        self.drop = dict(id='drop',kind=100232,cell=[55,188],mine=True,qty=1,protected=120,expires=120)
        self.egg = dict(id='pet',kind=232,place='pocket',hp=0)
        self.receipt = dict(character_id='7',kind='game',result='拾取 山参核心 ×1',request_id='tick-ok')

    def state(self, ground=False, pocket=False, **pity):
        world = dict(player=dict(id='7'),drops=[self.drop] if ground else [],
                     game=dict(auto=True,pets=dict(list=[self.egg] if pocket else [],pity=pity)))
        return dict(world=world,receipts=[self.receipt])

    def test_only_miss_can_continue(self):
        self.assertEqual(evidence.core_state(self.state(**{'232':24})['world'],232,24),('miss',None))
        self.assertEqual(evidence.core_state(self.state(**{'5':1})['world'],5,1),('miss',None))
        for state in [self.state(),self.state(**{'232':25}),self.state(True,True),
                      self.state(True,False,**{'232':1}),self.state(False,True,**{'232':1})]:
            with self.assertRaises(AssertionError):
                evidence.core_state(state['world'],232,25)
        self.drop['mine'] = False
        with self.assertRaises(AssertionError):
            evidence.core_state(self.state(True)['world'],232,25)

    def test_ground_before_pocket(self):
        from unittest.mock import Mock
        with patch.object(Path,'mkdir'):
            from . import play
        for delayed in (True,False):
            p,g = Mock(),Mock()
            g.counts = {232:25}
            p.locator.return_value.get_attribute.return_value = self.egg['id']
            sequence = [self.state(True), self.state(delayed,not delayed), self.state(False,True)]
            with patch.object(play,'snapshot',side_effect=sequence), patch.object(play,'move') as move:
                self.assertEqual(play.acquired(p,g,232),self.egg)
                if delayed:
                    move.assert_called_once_with(p,55,188)
                else:
                    move.assert_not_called()
                g.hunt.assert_not_called()
                g.cmd.assert_not_called()
        self.receipt['character_id'] = 'wrong'
        with patch.object(play,'snapshot',return_value=self.state(False,True)),self.assertRaises(AssertionError):
            play.acquired(p,g,232)

    def test_no_retired_pity_counters(self):
        people = dict(A=dict(pets=[self.egg],pity={'113':1}),B=dict(pets=[],pity={}))
        counts = dict(characters=2,pending_232=0)
        evidence.retirement(people,counts)
        with self.assertRaises(AssertionError):
            evidence.retirement(people,dict(counts,pending_232=1))
        for key in 'AB':
            with self.assertRaises(AssertionError):
                evidence.retirement(dict(people,**{key:dict(people[key],pity={'232':0})}),counts)
        people['A']['pets'].append(self.egg)
        with self.assertRaises(AssertionError):
            evidence.retirement(people,counts)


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
