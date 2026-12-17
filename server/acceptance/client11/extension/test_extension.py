"""Offline tests only. No lab, database, browser or credential access."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os

from . import build, deploy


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


if __name__=='__main__':
    unittest.main()
