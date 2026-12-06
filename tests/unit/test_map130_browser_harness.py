"""T192 guard checks; no browser, socket, server, production write or live helper."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'browser/test_map130_offline.py'


def load():
    spec = importlib.util.spec_from_file_location('t192_harness', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()


class Map130HarnessTests(unittest.TestCase):
    def test_import_inert(self):
        with patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('No process')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('No source read')), \
             patch.dict(sys.modules, {'playwright.sync_api':None}):
            load()

    def test_only_self_static_get_never_api(self):
        origin = 'http://127.0.0.1:39192'
        allowed = {'/', '/index.html', '/maps/130/world-data.js', '/api/config', '/api/characters/create'}
        for path in ('/', '/index.html', '/maps/130/world-data.js'):
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'static')
            for method in ('POST','PUT','HEAD','OPTIONS','DELETE','PATCH'):
                self.assertEqual(probe.request_kind(method,origin+path,origin,allowed),'blocked')
        for path in ('/api/config','/api/characters/create','/api/events','/api/state','/api/login','/api/move',
                     '/index.html?token=secret','/index.html#secret','/%69ndex.html','/../index.html',
                     '//index.html','/unknown','/maps\\130/world-data.js'):
            for method in ('GET','POST'):
                self.assertEqual(probe.request_kind(method,origin+path,origin,allowed),'blocked')
        for remote in ('http://127.0.0.1:18800','http://localhost:39192','http://127.0.0.1:39193',
                       'https://127.0.0.1:39192','ws://127.0.0.1:39192','http://user@127.0.0.1:39192',
                       'https://remote.invalid'):
            self.assertEqual(probe.request_kind('GET',remote+'/',origin,allowed),'blocked')
        for bad in ('http://127.0.0.1:18800','http://127.0.0.1','http://127.0.0.1:bad',
                    'http://localhost:39192','http://user@127.0.0.1:39192','http://127.0.0.1:39192/path'):
            self.assertEqual(probe.request_kind('GET',bad+'/',bad,allowed),'blocked')

    def test_fresh_output_refuses_overwrite_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/'var/t192-map130-browser-existing').mkdir(parents=True)
            (root/'var/link').symlink_to(root.parent,target_is_directory=True)
            with patch.object(probe,'ROOT',root):
                for value in ('var/t192-map130-browser-existing','var/link/t192-map130-browser-new',
                              '../t192-map130-browser-new','var/wrong-prefix','.'):
                    with self.assertRaises(ValueError):
                        probe.fresh_output(value)
                self.assertEqual(probe.fresh_output('var/t192-map130-browser-new'),root/'var/t192-map130-browser-new')

    def test_synthetic_zero_pet_state_does_not_alias_inputs(self):
        cell=[100,101]
        state=probe.synthetic_state(cell)
        cell[0]=0
        self.assertEqual(state['latest'][0]['cell'],[100,101])
        self.assertEqual([u['slot'] for u in state['latest']],[0])
        self.assertEqual(state['world']['pets'],{})
        self.assertEqual(state['world']['pet_roster_revision'],0)
        self.assertTrue(state['offline'] and state['synthetic'])
        self.assertEqual(state['world']['player']['name'],'OFFLINE SYNTHETIC')
        state['latest'][0]['cell'][0]=99
        self.assertEqual(state['world']['player']['cell'],[100,101])
        self.assertEqual(state['latest'][0]['target'],[100,101])

    def test_hashes_cover_tool_and_all_safe_static_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/'web/maps/130').mkdir(parents=True)
            (root/'tests/browser').mkdir(parents=True)
            (root/probe.SELF).write_text('tool')
            (root/'web/index.html').write_text('index')
            (root/'web/maps/130/world-data.js').write_text('map')
            (root/'private').write_text('not served')
            (root/'web/escape').symlink_to(root/'private')
            with patch.object(probe,'ROOT',root):
                self.assertEqual(set(probe.hashes()),{probe.SELF,'web/index.html','web/maps/130/world-data.js'})


if __name__ == '__main__':
    unittest.main()
