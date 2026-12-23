"""Isolated heap attribution, never a foreground benchmark.

Take snapshots only in a fresh browser context with the synthetic perf role.
No snapshot strings, object IDs, edges, URLs or object names go to disk.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import tempfile

from tests.e2e.client import lab
from . import compare, retention, run
from tests.e2e.login import browser as ui


STOPS = (1, 4, 8, 16, 24, 32)
KINDS = frozenset(('array', 'string', 'object', 'code', 'closure', 'native',
                   'hidden', 'number', 'regexp', 'concatenated string', 'sliced string',
                   'symbol', 'bigint', 'object shape', 'synthetic'))
CLASSES = frozenset(('Array', 'Object', 'Map', 'Set', 'Promise', 'ArrayBuffer',
                     'EventSource', 'PerformanceResourceTiming', 'HTMLCanvasElement',
                     'HTMLImageElement', 'ImageBitmap', 'WebSocket', 'Document',
                     'HTMLDocument', 'Uint8Array', 'Uint8ClampedArray', 'Float32Array'))


def totals(snapshot):
    meta = snapshot['snapshot']['meta']
    fields = meta['node_fields']
    t, n, size = (fields.index(k) for k in ('type', 'name', 'self_size'))
    kinds = meta['node_types'][t]
    nodes = snapshot['nodes']
    assert len(nodes) == snapshot['snapshot']['node_count'] * len(fields)
    counts, sizes = Counter(), Counter()
    for i in range(0, len(nodes), len(fields)):
        kind = kinds[nodes[i+t]]
        label = kind if kind in KINDS else 'other'
        if kind in ('object', 'native'):
            name = snapshot['strings'][nodes[i+n]]
            if name in CLASSES:
                label += '.'+name
        amount = nodes[i+size]
        assert type(amount) is int and amount >= 0
        counts[label] += 1
        sizes[label] += amount
    return dict(counts=dict(counts), shallow_bytes=dict(sizes))


def capture(m, cycle, stage):
    m.p.locator(retention.STABLE).wait_for()
    m.p.wait_for_timeout(1700)
    m.flush()
    retention.collect(m)
    check = retention.metrics(m)
    assert check['ready'] and check['streams'] == 1 and not m.errors
    metrics = {k:check[k] for k in retention.METRICS}
    resources = m.p.evaluate("performance.getEntriesByType('resource').length")
    chunks = []
    def receive(event):
        chunks.append(event['chunk'])
    m.session.on('HeapProfiler.addHeapSnapshotChunk', receive)
    try:
        m.session.send('HeapProfiler.takeHeapSnapshot', {'reportProgress':False})
        summary = totals(json.loads(''.join(chunks)))
    finally:
        m.session.remove_listener('HeapProfiler.addHeapSnapshotChunk', receive)
        chunks.clear()
    print(stage, cycle, metrics['JSHeapUsedSize'], resources, flush=True)
    return dict(stage=stage, cycle=cycle, metrics=metrics, resources=resources, **summary)


def collect(site, browser, out):
    page, monitor = run.login(browser, 'A', out)
    try:
        run.population(page, False)
        monitor.session.send('HeapProfiler.enable')
        start = monitor.paths['/api/move']
        records = []
        for cycle in range(1, STOPS[-1]+1):
            retention.trip(monitor)
            if cycle in STOPS:
                records.append(capture(monitor, cycle, 'travel'))
            retention.reconnect(monitor, site.proof['package'])
            if cycle in STOPS:
                records.append(capture(monitor, cycle, 'reconnect'))
            else:
                monitor.flush()
        page.wait_for_timeout(6000)
        records.append(capture(monitor, STOPS[-1], 'idle'))
        assert monitor.paths['/api/move'] == start+2*STOPS[-1]
        assert monitor.paths['/api/login'] == 1 and not monitor.paths['/api/game']
        assert not monitor.errors
        return records
    finally:
        try:
            ui.logout(page)
            page.context.close()
        finally:
            monitor.trace.close()
            monitor.samples.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation', choices=compare.INSTALLATIONS)
    parser.add_argument('--headed', action='store_true')
    args = parser.parse_args()
    site = lab.Installation(args.installation)
    assert site.baseline['active'] == 0
    ui.BASE, ui.URL = lab.BASE, lab.BASE+'/?mode=remake'
    ui.credentials = {'A':site.players('perf')['A']}
    for key in list(os.environ):
        if key.startswith(('S1_', 'PG', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            del os.environ[key]
    parent = lab.ROOT/'var/client11'
    assert parent.resolve() == parent
    out = Path(tempfile.mkdtemp(prefix='heap-'+args.installation+'-', dir=parent))
    print(out, flush=True)
    with ui.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=ui.CHROME, headless=not args.headed,
                    args=run.CHROME_ARGS, ignore_default_args=run.NORMAL_BACKGROUND)
        try:
            lab.save(out/'meta.json',dict(site.proof, chrome=browser.version, headed=args.headed,
                stops=STOPS, viewport=run.VIEW, args=run.CHROME_ARGS,
                scripts={k:lab.digest(run.HERE/k) for k in
                         ('run.py','observe.js','retention.py','heap_profile.py')}))
            lab.save(out/'categories.json', collect(site, browser, out))
        finally:
            browser.close()
    final = site.check()
    for key in ('active','characters','accounts','gold','bank'):
        assert final[key] == site.baseline[key]
    lab.save(out/'closed.json',dict(clean=True))


if __name__ == '__main__':
    main()
