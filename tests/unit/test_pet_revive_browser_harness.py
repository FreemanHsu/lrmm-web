"""T232 pure guards; must not start a browser, socket, or local server."""
import ast
import importlib.util
from pathlib import Path
import sys
import tempfile
import json
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PATH=Path(__file__).resolve().parents[1]/'browser/test_pet_revive_offline.py'


def load():
    spec=importlib.util.spec_from_file_location('t232_harness',PATH)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


probe=load()


class PetReviveBrowserHarnessTests(unittest.TestCase):
    def test_import_is_inert(self):
        with patch('socket.socket',side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen',side_effect=AssertionError('No process')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('No asset read')), \
             patch.dict(sys.modules,{'playwright.sync_api':None}):
            load()

    def test_allow_only_static_get_on_random_loopback(self):
        origin='http://127.0.0.1:39210';allowed={'/','/index.html','/pet-ui.js','/api/pets/summon','/api/state'}
        for path in ('/','/index.html','/pet-ui.js'):
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'static')
        for method in ('POST','HEAD','PUT','DELETE','OPTIONS','PATCH','CONNECT'):
            self.assertEqual(probe.request_kind(method,origin+'/index.html',origin,allowed),'blocked')
        for path in ('/api/pets/summon','/api/state','/api/events','/api/config','/api/login','/missing',
                     '/%69ndex.html','/../index.html','//index.html','/index.html?x=1','/index.html#x'):
            self.assertEqual(probe.request_kind('GET',origin+path,origin,allowed),'blocked')
        for url in ('http://127.0.0.1:18800/','https://remote.invalid/','ws://127.0.0.1:39210/',
                    'http://localhost:39210/','http://127.0.0.1:39211/','file:///index.html'):
            self.assertEqual(probe.request_kind('GET',url,origin,allowed),'blocked')

    def test_gateway_or_external_origin_cannot_be_authorized(self):
        for origin in ('http://127.0.0.1:18800','http://localhost:39210','http://127.0.0.1',
                       'https://127.0.0.1:39210','http://user@127.0.0.1:39210','http://127.0.0.1:bad'):
            self.assertEqual(probe.request_kind('GET',origin+'/',origin,{'/'}),'blocked')

    def test_output_rejects_overwrite_and_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve();(root/'var/t232-pet-revive-browser-existing').mkdir(parents=True)
            (root/'var/link').symlink_to(root.parent,target_is_directory=True)
            with patch.object(probe,'ROOT',root):
                for value in ('var/t232-pet-revive-browser-existing','var/link/t232-pet-revive-browser-new',
                              'var/t208-npc-browser-new','../t232-pet-revive-browser-new','.'):
                    with self.assertRaises(ValueError):probe.fresh_output(value)
                self.assertEqual(probe.fresh_output('var/t232-pet-revive-browser-new'),root/'var/t232-pet-revive-browser-new')

    def test_cli_has_no_live_url_or_network_override(self):
        with patch('socket.socket',side_effect=AssertionError('No socket')),patch.object(Path,'mkdir',side_effect=AssertionError('No output')):
            for args in (['--live'],['--url','http://127.0.0.1:18800'],['--output','var/wrong']):
                with self.assertRaises(SystemExit) as error:probe.main(args)
                self.assertEqual(error.exception.code,2)

    def test_hashes_cover_all_static_assets_tool_and_guard(self):
        sample=probe.ROOT/'web/synthetic-test-only.js'
        with patch.object(probe._guard,'static_files',return_value=[sample]),patch.object(probe,'sha',return_value='hash'):
            result=probe.hashes()
            self.assertEqual(set(result),{'web/synthetic-test-only.js',
                'gateway/pet_revive.py','gateway/pet_revive_session.py','tests/js/test_pet_revive_ui.js',
                'tests/browser/test_pet_revive_offline.py','tests/browser/test_hair_avatar_offline.py',
                'tests/unit/test_pet_revive_browser_harness.py'})

    def test_transport_and_component_boundaries_are_explicit(self):
        # Static policy check complements (and does not claim) a real browser run.
        self.assertIn('worldPreview.live',probe.SETUP_JS)
        self.assertIn('await live.sync(',probe.SETUP_JS)
        self.assertIn('await live.event(',probe.SETUP_JS)
        self.assertNotIn('new PetReviveUI',probe.SETUP_JS)
        self.assertNotIn('fetch(',probe.SETUP_JS)
        self.assertIn("window.fetch=()=>deny('fetch')",probe.GUARD_JS)
        self.assertIn('NO ACTUAL GAME',probe.SETUP_JS)
        self.assertIn("'GET',path,synthetic:true,actual_network:false",probe.SETUP_JS)
        ast.parse(PATH.read_text())

    def test_actual_4b_codec_fixture_and_forbidden_surfaces(self):
        self.assertEqual(probe.service_projection(),dict(synthetic=True,wire_hex='9c07007d',
            projection={'npc':7,'mode':0,'tax_ratio_raw':125},actual_game_packet=False))
        # Execute the installed JS guard, not a string-only assertion.
        code="global.window={};global.navigator={};"+probe.GUARD_JS+"""
          const calls=[()=>window.fetch('/api/state'),()=>new window.XMLHttpRequest(),
            ()=>new window.WebSocket('ws://invalid'),()=>new window.EventSource('/api/events'),
            ()=>navigator.sendBeacon('/api/state')];
          let caught=0;for(const call of calls){try{call()}catch(e){caught++}}
          if(caught!==5||window.__t232Forbidden.length!==5)process.exit(1);
        """
        subprocess.run(['node','-e',code],check=True,capture_output=True,text=True,timeout=10)

    def test_failure_retains_report_and_closes_only_owned_server(self):
        class Server:
            server_port=39210
            def __init__(self,*args,**kwargs):self.shutdown_called=False;self.closed=False;servers.append(self)
            def serve_forever(self):pass
            def shutdown(self):self.shutdown_called=True
            def server_close(self):self.closed=True
        class Thread:
            def __init__(self,*args,**kwargs):pass
            def start(self):pass
            def join(self,timeout):pass
            def is_alive(self):return False
        servers=[]
        # Fail at Chrome launch without any socket, real process or asset access.
        chromium=SimpleNamespace(launch=lambda **kwargs:(_ for _ in ()).throw(RuntimeError('mock launch failure')))
        lifecycle=[]
        driver=SimpleNamespace(chromium=chromium,stop=lambda:lifecycle.append('driver stopped'))
        api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:driver))
        with tempfile.TemporaryDirectory() as temp,patch.object(probe,'ROOT',Path(temp).resolve()), \
             patch.object(probe.platform,'platform',return_value='Mock OS'), \
             patch.object(probe,'hashes',return_value={'source':'stable'}), \
             patch.object(probe,'service_projection',return_value={}), \
             patch.object(probe._guard,'static_files',return_value=[]), \
             patch.object(probe.http.server,'ThreadingHTTPServer',Server), \
             patch.object(probe.threading,'Thread',Thread), \
             patch.dict(sys.modules,{'playwright.sync_api':api}), \
             patch('socket.socket',side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen',side_effect=AssertionError('No process')):
            output='var/t232-pet-revive-browser-mock-failure'
            self.assertEqual(probe.main(['--output',output]),1)
            report=json.loads((Path(temp)/output/'report.json').read_text())
            self.assertEqual(report['status'],'failed')
            self.assertEqual(report['failed_stage'],'launch_chrome')
            self.assertEqual(report['error_type'],'RuntimeError')
            self.assertTrue(report['source_hashes_stable'])
            self.assertTrue(report['cleanup']['server_closed'])
            self.assertFalse(report['actual_browser'])
            self.assertTrue(servers[0].closed and servers[0].shutdown_called)
            self.assertEqual(lifecycle,['driver stopped'])
            with self.assertRaises(ValueError):probe.fresh_output(output)


if __name__=='__main__':unittest.main()
