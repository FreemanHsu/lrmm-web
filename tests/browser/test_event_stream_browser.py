"""Real Chrome/SSE transport test with an isolated local synthetic state server.

No login/game connection exists in this harness. This is browser transport
evidence, not gameplay or economic-result evidence.
"""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
import bridge as module
from bridge import Bridge, now

OUT = ROOT / 'var/event-stream-browser'
OUT.mkdir(parents=True, exist_ok=True)
CHROME = os.environ.get('LRMM_CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')


class Harness(Bridge):
    def __init__(self):
        super().__init__()
        self.log = OUT / 'events.ndjson'
        self.posts = 0

    def state(self):
        return {'mode': 'legacy', 'phase': 'online', 'ready': True, 'epoch': 1,
                'metrics': [], 'latest': [], 'world': {'clock': {'source': 'map_entry', 'server_tick': 1000, 'received_ms': now()}},
                'bridge_ms': now(), 'last_event_id': self.serial}

    async def api_post(self, path, obj):
        self.posts += 1
        raise ValueError('The isolated transport harness cannot send game intents')


async def main():
    harness = Harness()
    server = await asyncio.start_server(harness.http, '127.0.0.1', 0, limit=8192)
    module.HTTP_PORT = server.sockets[0].getsockname()[1]
    async with server, async_playwright() as p:
        browser = await p.chromium.launch(executable_path=CHROME, headless=True)
        page = await browser.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        await page.goto(f'http://127.0.0.1:{module.HTTP_PORT}/')
        await page.wait_for_function('!!window.LiveConnection')
        await page.evaluate('''async()=>{
          window.snapshots=[];window.phases=[];
          window.probe=new LiveConnection(s=>snapshots.push(s.last_event_id),()=>{},()=>{},e=>{if(e.type==='phase')phases.push(e.phase)});
          await probe.connect();
        }''')
        await page.wait_for_function('probe.ready && snapshots.length===1')
        assert len(harness.listeners) == 1
        failed_states = 0

        async def fail_once(route):
            nonlocal failed_states
            if not failed_states:
                failed_states += 1
                await route.abort('failed')
            else:
                await route.continue_()

        await page.route('**/api/state', fail_once)
        # One synchronous producer turn fills the real subscriber queue before
        # the HTTP consumer can drain it. No artificial browser close is used.
        for slot in range(513):
            harness.emit('inventory_delta', slot=slot % 80, item=None)
        assert len(harness.listeners) == 0
        await page.wait_for_function('probe.ready && snapshots.at(-1)===513', timeout=20000)
        assert failed_states == 1 and harness.posts == 0
        result = await page.evaluate('({snapshots,phases,ready:probe.ready,lastId:probe.lastId})')
        assert 'reconnecting' in result['phases']
        # A locally closed failed stream is detected by the server at its next
        # heartbeat/write, not synchronously when Chrome calls close().
        result['listeners_before_idle_cleanup'] = len(harness.listeners)
        async def idle_cleanup():
            while len(harness.listeners) != 1:
                await asyncio.sleep(.1)
        await asyncio.wait_for(idle_cleanup(), 15)
        assert not errors, errors
        await page.evaluate('probe.close()')
        await browser.close()
        report = {'real_browser': True, 'actual_game_server': False, 'status': 'passed',
                  'overflow_events': 513, 'snapshot_failures_injected': failed_states,
                  'game_intents_sent': harness.posts, 'result': result, 'js_errors': errors,
                  'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                    for name in ['gateway/bridge.py', 'web/live-connection.js']}}
        (OUT / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report))


if __name__ == '__main__':
    asyncio.run(main())
