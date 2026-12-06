"""T183 offline harness safety guards; no browser/process/network on import."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'browser/test_character_creation_submit_browser.py'


def load():
    spec = importlib.util.spec_from_file_location('t183_harness', PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()


class CreationSubmitBrowserHarnessTests(unittest.TestCase):
    def test_import_inert(self):
        with patch('socket.socket', side_effect=AssertionError('No sockets')), \
             patch('subprocess.check_output', side_effect=AssertionError('No processes')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('No source read')), \
             patch.dict(sys.modules, {'playwright.sync_api':None}):
            load()

    def test_routes_exact_self_origin_static_and_three_intercepted_apis_only(self):
        origin = 'http://127.0.0.1:39527'
        allowed = {'/','/index.html','/world-player.js','/api/config'}
        for path in ('/','/index.html','/world-player.js'):
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'static')
        for path in ('/api/characters/create','/api/characters/templates','/api/characters/cancel'):
            self.assertEqual(probe.request_kind('POST',origin+path,origin,allowed),'synthetic_api')
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'blocked')
        for path in ('/api/config','/api/login','/api/state','/api/events','/api/characters/select','/api/characters/delete','/api/move',
                     '/world-player.js?token=secret','/%77orld-player.js','/../index.html','/index.html#secret','/unknown'):
            for method in ('GET','POST'):
                self.assertEqual(probe.request_kind(method,origin+path,origin,allowed),'blocked')
        for foreign in ('http://127.0.0.1:18800','http://127.0.0.1:39528','https://127.0.0.1:39527',
                        'http://localhost:39527','http://user@127.0.0.1:39527','http://remote.invalid','ws://127.0.0.1:39527'):
            self.assertEqual(probe.request_kind('GET',foreign+'/',origin,allowed),'blocked')
        for bad_origin in ('http://127.0.0.1:18800','http://remote.invalid','http://127.0.0.1','http://u@127.0.0.1:39527'):
            self.assertEqual(probe.request_kind('GET',bad_origin+'/',bad_origin,allowed),'blocked')

    def test_fresh_output_no_overwrite_or_symlink_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            (root/'var/t183-creation-submit-browser-existing').mkdir(parents=True)
            (root/'var/link').symlink_to(root.parent,target_is_directory=True)
            with patch.object(probe,'ROOT',root):
                for value in ('var/t183-creation-submit-browser-existing','var/link/t183-creation-submit-browser-new',
                              '../t183-creation-submit-browser-new','var/wrong-prefix','.'):
                    with self.assertRaises(ValueError):
                        probe.fresh_output(value)
                self.assertEqual(probe.fresh_output('var/t183-creation-submit-browser-new'),root/'var/t183-creation-submit-browser-new')

    def test_create_body_rejects_extra_keys_boolean_identity_non_uuid_wrong_allocation(self):
        body=dict(epoch=183,selection_id=1,slot=1,type=0,head=8569,attributes=dict(str=11,dex=23,aim=31,luck=41),name='Test1',request_id='12345678-1234-4234-8234-123456789abc')
        self.assertTrue(probe.valid_create(body))
        for change in ({'epoch':True},{'selection_id':False},{'slot':0},{'type':1},{'head':0},{'request_id':'uuid'},
                       {'attributes':{}},{'name':'bad name'},{'token':'secret'}):
            self.assertFalse(probe.valid_create({**body,**change}))

    def test_hash_scope_covers_every_executed_js_and_tool(self):
        values=probe.hashes()
        for name in (probe.SELF,'web/index.html','web/world-player.js','web/live-connection.js',
                     'web/character-creation-ui.js','web/character-selection-ui.js','web/gameplay-ui.js',
                     'web/character-creation/type0-head8569-rgb565.png'):
            self.assertIn(name,values)
        self.assertFalse(any(name.startswith(('config','gateway/')) for name in values))


if __name__=='__main__':
    unittest.main()
