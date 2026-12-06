"""T128 read-only browser observer, called by the owner of a recovered T118 Probe.

No CLI, login, game intent, SQL, shared HTTP port, synthetic state or event injection.
Importing this module starts nothing. The caller owns the live Probe and its cleanup.
"""
import asyncio
import copy
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'web'
STATIC_SUFFIXES = {'.html', '.js', '.css', '.png', '.jpg', '.jpeg', '.webp',
                   '.gif', '.svg', '.ico', '.woff', '.woff2', '.ttf', '.wav', '.ogg'}
ITEM_FIELDS = ('slot', 'item', 'count', 'option', 'option_level', 'duration',
               'synergy', 'synergy_level')
OP_FIELDS = ('kind', 'request_id', 'epoch', 'source_slot', 'target_slot', 'count',
             'mode', 'status')
HISTORY_TEXT = '此前操作未完整确认；当前背包已重新同步，请核对后重新选择'


def _require(condition):
    # Fixed error text: never include a transport exception, URL, token or state.
    if not condition:
        raise AssertionError('Read-only history observation failed')


def _item(slot, count):
    return dict(slot=slot, item=3704, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def _history(value):
    """Only explicitly public receipt fields may enter the returned report."""
    operation = value['operation']
    projected = {key: operation[key] for key in OP_FIELDS if key in operation}
    for key in ('item', 'target_item'):
        row = operation[key]
        projected[key] = None if row is None else {k: row[k] for k in ITEM_FIELDS}
    return dict(original_epoch=value['original_epoch'], prior_session=value['prior_session'],
                operation=projected)


def _probe_checkpoint(probe, epoch=None, previous=None):
    state = probe.state()
    world = state.get('world') or {}
    history = world.get('inventory_previous')
    archived = probe.prior_intent_evidence
    intent = probe.intent
    _require(state.get('mode') == 'standalone' and state.get('phase') == 'online'
             and state.get('ready') is True and state.get('connected') is True
             and world.get('pets_snapshot_complete') is True
             and world.get('skills_snapshot_complete') is True)
    _require(type(state.get('epoch')) is int and isinstance(history, dict)
             and set(history) == {'original_epoch', 'prior_session', 'operation'}
             and type(history.get('original_epoch')) is int
             and 0 <= history['original_epoch'] < state['epoch']
             and history.get('prior_session') is True)
    _require(isinstance(archived, dict) and archived.get('prior_session') is True
             and archived.get('source_observed') is True
             and archived.get('target_observed') is False
             and history['original_epoch'] == archived.get('original_epoch')
             and history['operation'] == archived.get('operation'))
    op = history['operation']
    _require(isinstance(intent, dict) and op.get('kind') == 'transfer'
             and op.get('status') == 'unconfirmed' and op.get('mode') == 'split'
             and op.get('request_id') == intent.get('request_id') == 't118-split-once'
             and op.get('source_slot') == intent.get('source_slot') == 18
             and op.get('target_slot') == intent.get('target_slot') == 79
             and op.get('count') == intent.get('count') == 1
             and op.get('item') == intent.get('expected_source') == _item(18, 986)
             and op.get('target_item') is intent.get('expected_target') is None
             and intent.get('epoch') == history['original_epoch'])
    _require(probe.bound_operation is not None
             and probe.bound_operation._state == 'unconfirmed'
             and probe.bound_operation._observed == {18}
             and probe.inventory_intent is None and world.get('inventory_operation') is None
             and intent['request_id'] not in probe.inventory_requests
             and probe.transfer_sends == 1 and probe.send_epochs == [history['original_epoch']])
    pocket = world['inventory']['pocket']
    _require(pocket.get('18') == _item(18, 985) and pocket.get('79') == _item(79, 1))
    _require(epoch is None or state['epoch'] == epoch)
    _require(previous is None or history == previous)
    return state['epoch'], copy.deepcopy(history)


def _static_file(target):
    """The HTTP server and browser route share one strict static whitelist."""
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc or '?' in target or '#' in target:
        return None
    path = unquote(parsed.path)
    if not path.startswith('/') or '\\' in path or '\x00' in path:
        return None
    parts = Path(path).parts[1:]
    if any(part.startswith('.') for part in parts):
        return None
    candidate = (WEB / (path.lstrip('/') or 'index.html')).resolve()
    if (candidate.is_relative_to(WEB.resolve()) and candidate.is_file()
            and candidate.suffix.lower() in STATIC_SUFFIXES):
        return candidate
    return None


class _ReadOnlyHTTP:
    """Separate observer surface: never constructs a Bridge or dispatches api_post."""
    def __init__(self, probe):
        self.probe = probe
        self.server = None
        self.port = None
        self.tasks = set()
        self.writers = set()
        self.queues = set()
        self.audit = dict(state_gets=0, event_streams=0, static_gets=0,
                          posts=0, denied=0, errors=[])

    async def start(self):
        self.server = await asyncio.start_server(self.handle, '127.0.0.1', 0, limit=8192)
        self.port = self.server.sockets[0].getsockname()[1]
        return f'http://127.0.0.1:{self.port}'

    async def reply(self, writer, code, payload=b'', kind='text/plain'):
        writer.write((f'HTTP/1.1 {code}\r\nContent-Type: {kind}\r\n'
                      f'Content-Length: {len(payload)}\r\nCache-Control: no-store\r\n'
                      'X-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n').encode()
                     + payload)
        await asyncio.wait_for(writer.drain(), 10)

    async def events(self, reader, writer):
        # A subscription to the supplied Probe, never a fabricated event source.
        # Current T118 Probe.emit does not fan out: fresh GETs remain authoritative.
        queue = asyncio.Queue(maxsize=512)
        self.queues.add(queue)
        self.probe.listeners.add(queue)
        eof = asyncio.create_task(reader.read(1))
        pending = None
        try:
            writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\n'
                         b'Cache-Control: no-store\r\nConnection: keep-alive\r\n\r\n')
            await asyncio.wait_for(writer.drain(), 10)
            while True:
                pending = asyncio.create_task(queue.get())
                done, _ = await asyncio.wait((eof, pending), timeout=5,
                                             return_when=asyncio.FIRST_COMPLETED)
                if eof in done:
                    break
                if pending in done:
                    event = pending.result()
                    if event is None:
                        break
                    payload = ('id: ' + str(event['id']) + '\ndata: '
                               + json.dumps(event) + '\n\n').encode()
                else:
                    pending.cancel()
                    await asyncio.gather(pending, return_exceptions=True)
                    payload = b': keepalive\n\n'
                writer.write(payload)
                await asyncio.wait_for(writer.drain(), 10)
        finally:
            for task in (eof, pending):
                if task:
                    task.cancel()
            await asyncio.gather(*(t for t in (eof, pending) if t), return_exceptions=True)
            self.probe.listeners.discard(queue)
            self.queues.discard(queue)

    async def handle(self, reader, writer):
        task = asyncio.current_task()
        self.tasks.add(task)
        self.writers.add(writer)
        try:
            head = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 5)
            lines = head.decode('latin1').split('\r\n')
            method, target, version = lines[0].split()
            headers = {}
            for line in lines[1:]:
                if line:
                    key, value = line.split(':', 1)
                    key = key.lower()
                    _require(key not in headers)
                    headers[key] = value.strip()
            # Refuse every POST before reading its body or considering authentication.
            if method == 'POST':
                self.audit['posts'] += 1
            parsed = urlsplit(target)
            if (method != 'GET' or version != 'HTTP/1.1'
                    or headers.get('host') != f'127.0.0.1:{self.port}'
                    or headers.get('origin') not in (None, f'http://127.0.0.1:{self.port}')
                    or parsed.scheme or parsed.netloc or '?' in target or '#' in target
                    or 'upgrade' in headers or 'transfer-encoding' in headers
                    or headers.get('content-length', '0') != '0'):
                self.audit['denied'] += 1
                await self.reply(writer, '403 Forbidden')
                return
            if target == '/api/state':
                self.audit['state_gets'] += 1
                await self.reply(writer, '200 OK', json.dumps(self.probe.state()).encode(),
                                 'application/json')
            elif target == '/api/events':
                self.audit['event_streams'] += 1
                await self.events(reader, writer)
            elif target == '/favicon.ico' and _static_file(target) is None:
                await self.reply(writer, '204 No Content')
            else:
                asset = _static_file(target)
                if asset is None:
                    self.audit['denied'] += 1
                    await self.reply(writer, '403 Forbidden')
                else:
                    self.audit['static_gets'] += 1
                    await self.reply(writer, '200 OK', asset.read_bytes(),
                                     mimetypes.guess_type(asset.name)[0] or 'application/octet-stream')
        except (ConnectionError, asyncio.IncompleteReadError):
            pass  # Browser reload/close ends SSE and ordinary asset requests.
        except Exception as error:
            self.audit['errors'].append(type(error).__name__)
        finally:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), 5)
            except (ConnectionError, asyncio.TimeoutError) as error:
                self.audit['errors'].append(type(error).__name__)
            finally:
                self.writers.discard(writer)
                self.tasks.discard(task)

    async def close(self):
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        for writer in list(self.writers):
            writer.close()
        tasks = list(self.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for queue in list(self.queues):
            self.probe.listeners.discard(queue)
        self.queues.clear()


# Reading production state only. No assignments to world/live/UI or synthetic sync/events.
_BROWSER_CHECKPOINT = '''() => {
 const w=worldPreview, u=inventoryTransferUI, g=gameplay;
 const fields=['kind','request_id','epoch','source_slot','target_slot','count','mode','status'];
 const itemFields=['slot','item','count','option','option_level','duration','synergy','synergy_level'];
 const item=r=>r==null?null:Object.fromEntries(itemFields.map(k=>[k,r[k]]));
 const history=h=>h==null?null:({original_epoch:h.original_epoch,prior_session:h.prior_session,
   operation:{...Object.fromEntries(fields.filter(k=>Object.hasOwn(h.operation,k)).map(k=>[k,h.operation[k]])),
              item:item(h.operation.item),target_item:item(h.operation.target_item)}});
 const $=id=>document.getElementById('inventory-transfer-'+id);
 return {epoch:w.live.epoch,ready:w.live.ready,ui_ready:u.ready(),locked:u.locked(),
   live_mode:w.liveMode,pets_complete:g.world?.pets_snapshot_complete,
   skills_complete:g.world?.skills_snapshot_complete,history:history(u.previous),
   world_history:history(w.liveWorld.inventory_previous),
   operation_null:u.operation===null,world_operation_null:w.liveWorld.inventory_operation===null,
   flight_null:u.flight===null,source:u.source,target:u.target,quantity:u.quantity,
   choice:u.choice?{source_slot:u.choice.source_slot,target_slot:u.choice.target_slot,
                   count:u.choice.count,mode:u.choice.mode}:null,
   counts:{'18':w.liveWorld.inventory.pocket['18']?.count,'79':w.liveWorld.inventory.pocket['79']?.count},
   ui_counts:{'18':u.pocket['18']?.count,'79':u.pocket['79']?.count},
   dom:{status:$('status').textContent,preview:$('preview').textContent,
        source_disabled:$('source').disabled,target_disabled:$('target').disabled,
        count_disabled:$('count').disabled,confirm_disabled:$('confirm').disabled,
        cancel_disabled:$('cancel').disabled,
        source_value:$('source').value,target_value:$('target').value,count_value:$('count').value}}
}'''


async def verify_history_view(probe, output_path):
    """Return a safe result; save three panel PNGs in the caller's existing var directory.

    Call only after T118 automatic recovery, before manual logout. The root caller
    checks result['status'], records source hashes, and still owns all game cleanup.
    Failure information contains class names only. This helper never logs out Probe.
    """
    result = dict(status='failed', real_browser=False, browser_read_only=True,
                  browser_game_intents=0, synthetic_state=False, synthetic_events=False,
                  steps=[], screenshots=[], errors=[],
                  scope='Recovered Probe state via real HTTP GET and production refresh; local selection/cancel only',
                  limitations=['The original TCP split/recovery was performed by Probe, not by the browser.',
                               'Current Probe.emit does not fan out SSE; this does not verify SSE incremental updates.',
                               'Source hashes, live operation lease and final SQL belong to the root caller.'])
    surface = _ReadOnlyHTTP(probe)
    playwright = browser = context = None
    stage = 'preflight'
    epoch = previous = None
    audit = dict(posts=0, denied=0, websockets=0, page_errors=[], http_errors=[])
    try:
        output = Path(output_path).resolve()
        _require(output.is_relative_to((ROOT / 'var').resolve()) and output != (ROOT / 'var').resolve())
        output.mkdir(parents=True, exist_ok=True)
        _require(all(not (output / f'history-view-{label}.png').exists()
                     for label in ('initial', 'refresh', 'reload')))
        epoch, previous = _probe_checkpoint(probe)
        history = _history(previous)
        original_sends = probe.transfer_sends
        origin = await surface.start()
        from playwright.async_api import async_playwright
        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(
            executable_path=os.environ.get('LRMM_CHROME',
                '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
            headless=True, args=['--disable-background-networking',
                                 '--disable-component-update', '--no-first-run'])
        result['browser_version'] = browser.version
        context = await browser.new_context(viewport={'width': 1440, 'height': 1100},
                                            service_workers='block', accept_downloads=False)

        async def route_request(route):
            request = route.request
            url = urlsplit(request.url)
            if request.method == 'POST':
                audit['posts'] += 1
            path = url.path
            allowed = (request.method == 'GET' and url.scheme == 'http'
                       and url.netloc == f'127.0.0.1:{surface.port}'
                       and '?' not in request.url and '#' not in request.url
                       and (path in ('/api/state', '/api/events', '/favicon.ico')
                            or _static_file(path) is not None))
            if allowed:
                await route.continue_()
            else:
                audit['denied'] += 1
                await route.abort()

        async def refuse_websocket(ws):
            audit['websockets'] += 1
            await ws.close()

        await context.route('**/*', route_request)
        await context.route_web_socket('**/*', refuse_websocket)
        page = await context.new_page()
        result['real_browser'] = True
        page.set_default_timeout(15000)
        page.on('pageerror', lambda error: audit['page_errors'].append(type(error).__name__))
        page.on('response', lambda response: audit['http_errors'].append(response.status)
                if response.status >= 400 else None)

        async def refresh():
            await page.wait_for_function('!!window.worldPreview && !!window.inventoryTransferUI && !!window.gameplay')
            before = surface.audit['state_gets']
            await page.evaluate('worldPreview.live.refresh()')
            await page.wait_for_function('worldPreview.live.ready && inventoryTransferUI.ready() && '
                                         'gameplay.world?.pets_snapshot_complete && gameplay.world?.skills_snapshot_complete')
            _require(surface.audit['state_gets'] > before)

        async def checkpoint(label, selected=False):
            _probe_checkpoint(probe, epoch, previous)
            row = await page.evaluate(_BROWSER_CHECKPOINT)
            _require(row['epoch'] == epoch and row['ready'] and row['ui_ready'] and not row['locked']
                     and row['live_mode'] and row['pets_complete'] and row['skills_complete']
                     and row['history'] == history and row['world_history'] == history
                     and row['operation_null'] and row['world_operation_null'] and row['flight_null']
                     and row['counts'] == row['ui_counts'] == {'18': 985, '79': 1})
            dom = row['dom']
            _require(HISTORY_TEXT in dom['status'] and '上次记录' in dom['status']
                     and '不会自动重发，也不表示操作成功' in dom['status']
                     and not dom['source_disabled'])
            if selected:
                _require(row['choice'] == dict(source_slot=79, target_slot=18, count=1, mode='merge')
                         and row['source'] == 79 and row['target'] == 18 and row['quantity'] == '1'
                         and not dom['confirm_disabled'] and not dom['cancel_disabled']
                         and not dom['target_disabled'] and not dom['count_disabled']
                         and dom['source_value'] == '79' and dom['target_value'] == '18'
                         and dom['count_value'] == '1')
            else:
                _require(row['choice'] is None and row['source'] is None and row['target'] is None
                         and row['quantity'] == '' and dom['confirm_disabled'] and dom['cancel_disabled'])
            _require(probe.transfer_sends == original_sends == 1
                     and not any(audit[key] for key in audit)
                     and not surface.audit['posts'] and not surface.audit['denied']
                     and not surface.audit['errors'])
            result['steps'].append(dict(step=label, phase=probe.phase, packet83_count=probe.transfer_sends, **row))

        async def screenshot(label):
            filename = f'history-view-{label}.png'
            await page.locator('#inventory-transfer-panel').screenshot(path=str(output / filename))
            result['screenshots'].append(filename)

        stage = 'initial_hydrate'
        await page.goto(origin + '/', wait_until='load')
        await refresh()
        await checkpoint('initial')
        await screenshot('initial')
        stage = 'local_selection_cancel'
        await page.select_option('#inventory-transfer-source', '79')
        await page.select_option('#inventory-transfer-target', '18')
        await page.locator('#inventory-transfer-count').fill('1')
        await checkpoint('local_selection_only', selected=True)
        await page.locator('#inventory-transfer-cancel').click()
        await checkpoint('cancelled_without_submit')
        stage = 'read_refresh'
        await refresh()
        await checkpoint('refresh')
        await screenshot('refresh')
        stage = 'page_reload'
        await page.reload(wait_until='load')
        await refresh()
        await checkpoint('reload')
        await screenshot('reload')
        _require(surface.audit['state_gets'] >= 3 and surface.audit['event_streams'] >= 3)
        result.update(status='passed', packet83_before=original_sends,
                      packet83_after=probe.transfer_sends)
    except BaseException as error:
        result.update(status='failed', failed_stage=stage)
        result['errors'].append(type(error).__name__)
    finally:
        # Close browser/SSE first, then the loopback listener and all owned handlers.
        # Every cleanup is independent: a browser close error cannot retain the server.
        for resource in (context, browser):
            if resource is not None:
                try:
                    await asyncio.wait_for(resource.close(), 10)
                except BaseException as error:
                    result['errors'].append(type(error).__name__)
        if playwright is not None:
            try:
                await asyncio.wait_for(playwright.stop(), 10)
            except BaseException as error:
                result['errors'].append(type(error).__name__)
        try:
            await surface.close()
        except BaseException as error:
            result['errors'].append(type(error).__name__)
        if epoch is not None:
            try:
                _probe_checkpoint(probe, epoch, previous)
                result['packet83_after'] = probe.transfer_sends
            except BaseException as error:
                result['errors'].append(type(error).__name__)
        result.update(browser_audit=audit, http_audit=surface.audit,
                      cleanup_complete=not surface.tasks and not surface.writers and not surface.queues
                      and (surface.server is None or not surface.server.is_serving()),
                      bridge_http_port_modified=False)
        if (result['errors'] or not result['cleanup_complete'] or any(audit.values())
                or surface.audit['posts'] or surface.audit['denied'] or surface.audit['errors']):
            result['status'] = 'failed'
    return result
