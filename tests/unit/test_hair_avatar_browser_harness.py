"""T198 pure isolation/budget/input checks; never launch Chrome or a server."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1]/'browser/test_hair_avatar_offline.py'


def load():
    spec = importlib.util.spec_from_file_location('t198_harness', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()


class HairAvatarHarnessTests(unittest.TestCase):
    def test_import_inert(self):
        with patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('No process')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('No source read')), \
             patch.dict(sys.modules, {'playwright.sync_api':None}):
            load()

    def test_canonical_same_origin_static_get_only(self):
        origin = 'http://127.0.0.1:39198'
        allowed = {'/', '/index.html', '/appearance/profile/atlas.png', '/api/config'}
        for path in ('/', '/index.html', '/appearance/profile/atlas.png'):
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'static')
            for method in ('POST','PUT','HEAD','OPTIONS','DELETE','PATCH','CONNECT'):
                self.assertEqual(probe.request_kind(method,origin+path,origin,allowed),'blocked')
        for path in ('/api/config','/api/events','/api/state','/api/login','/api/characters/select',
                     '/index.html?secret=redacted','/index.html#fragment','/%69ndex.html',
                     '/../index.html','//index.html','/missing','/appearance\\profile/atlas.png'):
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'blocked')
        for other in ('http://127.0.0.1:18800','http://localhost:39198','http://127.0.0.1:39199',
                      'https://127.0.0.1:39198','ws://127.0.0.1:39198','wss://remote.invalid',
                      'http://user@127.0.0.1:39198','https://remote.invalid','data:text/plain,hi',
                      'file:///index.html'):
            self.assertEqual(probe.request_kind('GET',other+'/',origin,allowed),'blocked')

    def test_invalid_origin_cannot_authorize_18800_or_nonloopback(self):
        for origin in ('http://127.0.0.1:18800','http://127.0.0.1','http://127.0.0.1:bad',
                       'http://127.0.0.1:99999','http://localhost:39198','http://user@127.0.0.1:39198',
                       'http://127.0.0.1:39198/path','http://127.0.0.1:39198?x=1',
                       'http://127.0.0.1:39198#fragment'):
            self.assertEqual(probe.request_kind('GET',origin+'/',origin,{'/'}),'blocked')

    def test_fresh_output_rejects_overwrite_wrong_prefix_and_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/'var/t198-hair-avatar-browser-existing').mkdir(parents=True)
            (root/'var/link').symlink_to(root.parent,target_is_directory=True)
            with patch.object(probe,'ROOT',root):
                for value in ('var/t198-hair-avatar-browser-existing','var/link/t198-hair-avatar-browser-new',
                              '../t198-hair-avatar-browser-new','var/t192-map130-browser-new','.'):
                    with self.assertRaises(ValueError):
                        probe.fresh_output(value)
                self.assertEqual(probe.fresh_output('var/t198-hair-avatar-browser-new'),root/'var/t198-hair-avatar-browser-new')

    def test_empty_equipment_requires_constructed_complete_snapshot(self):
        world=probe.synthetic_world('0:0:0:8569')
        self.assertEqual(world['inventory'],dict(pocket={},equipment={}))
        self.assertTrue(world['pets_snapshot_complete'])
        self.assertEqual(world['player'],dict(type=0,color=8569,name='OFFLINE SYNTHETIC'))
        world['inventory']['equipment']['1']={'item':123}
        self.assertEqual(probe.synthetic_world('0:0:0:8569')['inventory']['equipment'],{})

    def test_exact_old_tinted_and_sentinel_cases(self):
        self.assertEqual(probe.CASES,('0:9315:9001:8569','0:9315:9001:65535','0:0:0:8569'))
        for key in probe.CASES[:2]:
            world=probe.synthetic_world(key)
            self.assertEqual(world['inventory']['equipment'],{'1':{'item':9315},'3':{'item':9001}})
            self.assertEqual(world['player']['color'],int(key.rsplit(':',1)[1]))

    def test_hashes_cover_source_and_static_but_no_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            sources=[probe.SELF,'tests/unit/test_hair_avatar_browser_harness.py','tools/build_avatar.py','tools/build_supported_avatars.py']
            for name in sources+['web/index.html','web/appearance/example/atlas.png']:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(name)
            (root/'private').write_text('not served')
            (root/'web/escape').symlink_to(root/'private')
            with patch.object(probe,'ROOT',root):
                self.assertEqual(set(probe.hashes()),set(sources+['web/index.html','web/appearance/example/atlas.png']))

    def test_static_file_and_byte_budgets_fail_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve();(root/'web').mkdir();(root/'web/index.html').write_text('1234')
            with patch.object(probe,'ROOT',root), patch.object(probe,'MAX_FILES',0):
                with self.assertRaises(ValueError):probe.static_files()
            with patch.object(probe,'ROOT',root), patch.object(probe,'MAX_STATIC_BYTES',3):
                with self.assertRaises(ValueError):probe.static_files()

    def test_cli_has_no_live_or_arbitrary_url_mode(self):
        with patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch.object(Path,'mkdir', side_effect=AssertionError('No output')):
            for args in (['--live'],['--url','http://127.0.0.1:18800'],['--output','var/wrong-prefix']):
                with self.assertRaises(SystemExit) as result:probe.main(args)
                self.assertEqual(result.exception.code,2)


if __name__ == '__main__':
    unittest.main()
