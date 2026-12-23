"""Version grouping must preserve the pinned script and single-round safeguards."""
import json
from pathlib import Path
import plistlib
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import series


class Versions(TestCase):
    def test_version_and_bundle(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'Info.plist').write_bytes(plistlib.dumps({'CFBundleShortVersionString':'159.0.8154.113'}))
            with patch.object(series.run.ui,'CHROME',str(p/'MacOS'/'Google Chrome')):
                self.assertEqual(series.installed(),'159.0.8154.113')
        for invalid in [None,'159.0.8154','159.0.8154.*','159.0.8154.113\n']:
            with self.assertRaises(ValueError):
                series.version(invalid)

    def test_exact_build_and_no_skipped_integrity_checks(self):
        with TemporaryDirectory() as tmp, \
                patch.object(series.lab,'owned',side_effect=lambda p,**kw:p), \
                patch.object(series.compare,'summary',return_value={}), \
                patch.object(series.compare,'assess',return_value=[]), \
                patch.object(series.console,'verified',return_value=True):
            def sample(name,version):
                path=Path(tmp)/('perf-base2-solo-1-'+name)
                path.mkdir()
                package=series.lab.PINS['base2']
                meta=dict(chrome=version,chrome_args=series.compare.FIXED,mode='solo',trial=1,
                          smoke=False,package=package,binary=series.lab.binary_for(package),
                          scripts={k:series.lab.digest(series.run.HERE/k)
                                   for k in ('run.py','report.py','observe.js')})
                (path/'meta.json').write_text(json.dumps(meta))
                (path/'run.json').write_text('{"issues":[]}')
                (path/'closed.json').write_text('{"clean":true}')
                return path
            def select(v=None):
                return series.select(Path(tmp),'base2',fixed=True,chrome=v)
            old='159.0.8154.112'
            new='159.0.8154.113'
            prior=sample('1',old)
            self.assertEqual(select(new),{})
            current=sample('2',new)
            self.assertEqual(select(new),{('solo',1):current})
            self.assertEqual(select(old),{('solo',1):prior})
            with self.assertRaises(ValueError):
                select()
            sample('3',new)
            with self.assertRaisesRegex(AssertionError,'multiple qualifying'):
                select(new)
            (prior/'closed.json').write_text('{"clean":false}')
            with self.assertRaises(AssertionError):
                select(new)

    def test_candidate_selection(self):
        from .traceaudit import __main__ as audit
        from . import compare
        folders=['a','b','c','d','e','f']
        for candidate,flags in [('rc6perf',[]),('rc7perf',['--candidate','rc7perf'])]:
            args=['audit','base2',*folders,'--current',*folders,*flags]
            identity=dict(chrome='159.0.8154.113',chrome_args=compare.FIXED)
            with patch('sys.argv',args), patch.object(audit,'group') as group, \
                 patch.object(compare,'compare',return_value=[]), patch('builtins.print'):
                group.return_value=dict(identity=identity,rounds=[])
                audit.main()
                self.assertEqual([c.args[1] for c in group.call_args_list],['base2',candidate])

    def test_cache_pair(self):
        from .cachecheck import __main__ as cache
        from . import compare
        for candidate in compare.CANDIDATES:
            args=['cache','--candidate',candidate,'--compare','left','right']
            with patch('sys.argv',args), patch.dict('os.environ'), patch('builtins.print'), \
                 patch.object(cache.probe,'replay') as replay, patch.object(cache.probe,'same_machine') as check:
                replay.side_effect=[(dict(system_id=i,chrome='159.0.8154.113'),{}) for i in (1,2)]
                cache.main()
                self.assertEqual([c.args[1] for c in replay.call_args_list],['base2',candidate])
                check.assert_called_once()
        self.assertEqual(cache.probe.NAMES,('base2','rc6perf'))
        self.assertEqual(cache.probe.scripts()['main.py'],
                         '70a29b4e729ca0a3617016e3c24940c60630029cda7bb473fc88da842dc7f7b8')
