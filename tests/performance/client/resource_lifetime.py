"""Resource lifetime in a fresh headless game tab. No raw snapshots on disk."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import os
import argparse

from tests.e2e.client import lab
from . import compare, retention, run
from tests.e2e.login import browser as ui


# Only these fixed labels can leave the snapshot parser. More specific first.
KEYS = ('performanceresourcetiming', 'resourcetiming', 'resourcefetcher',
        'resourceclient', 'resourcefinish', 'resourcerequest', 'resourceresponse',
        'resourceloader', 'scriptresource', 'imageresource', 'rawresource', 'resource',
        'arraybuffer', 'array', 'eventsource', 'observer', 'timing', 'script')


def native_counts(snapshot):
    meta = snapshot['snapshot']['meta']
    fields = meta['node_fields']
    t, n, size = (fields.index(k) for k in ('type', 'name', 'self_size'))
    kinds = meta['node_types'][t]
    nodes = snapshot['nodes']
    assert len(nodes) == snapshot['snapshot']['node_count'] * len(fields)
    counts, sizes = Counter(), Counter()
    for i in range(0, len(nodes), len(fields)):
        if kinds[nodes[i+t]] != 'native':
            continue
        name = snapshot['strings'][nodes[i+n]].lower()
        key = next((k for k in KEYS if k in name), 'other')
        amount = nodes[i+size]
        assert type(amount) is int and amount >= 0
        sizes[key] += amount
        counts[key] += 1
    return dict(counts=dict(counts), shallow=dict(sizes))


def capture(m, stage):
    m.p.locator(retention.STABLE).wait_for()
    m.p.wait_for_timeout(1700)
    m.flush()
    retention.collect(m)
    view = retention.metrics(m)
    assert view['ready'] and view['streams']==1 and not m.errors
    count = m.p.evaluate("performance.getEntriesByType('resource').length")
    chunks = []

    def receive(event):
        chunks.append(event['chunk'])

    m.session.on('HeapProfiler.addHeapSnapshotChunk', receive)
    try:
        m.session.send('HeapProfiler.takeHeapSnapshot', {'reportProgress':False})
        report = native_counts(json.loads(''.join(chunks)))
    finally:
        m.session.remove_listener('HeapProfiler.addHeapSnapshotChunk', receive)
        chunks.clear()
    print(stage, count, sum(v for k,v in report['shallow'].items() if 'resource' in k),flush=True)
    return dict(stage=stage,resources=count,metrics={k:view[k] for k in retention.METRICS},**report)


def probe(site, browser, out):
    p, m = run.login(browser,'A',out)
    try:
        run.population(p,False)
        m.session.send('HeapProfiler.enable')
        start = m.paths['/api/move']
        rows = []
        for cycle in range(1,81):
            retention.trip(m)
            retention.reconnect(m,site.proof['package'])
            if cycle in (4,16,32,48,64,80):
                rows.append(capture(m,str(cycle)))
            else:
                m.flush()
        # Only the test document's performance timeline, never the HTTP cache.
        p.evaluate('performance.clearResourceTimings()')
        rows.append(capture(m,'cleared'))
        p.wait_for_timeout(60000)
        rows.append(capture(m,'idle'))
        assert p.reload().status==200
        ui.phase(p,'online')
        run.population(p,False)
        p.evaluate((run.HERE/'observe.js').read_text())
        rows.append(capture(m,'reload'))
        assert m.paths['/api/login']==1 and m.paths['/api/move']==start+160
        assert not m.paths['/api/game'] and not m.errors
        return rows
    finally:
        try:
            ui.logout(p)
            p.context.close()
        finally:
            m.trace.close()
            m.samples.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('installation',choices=compare.INSTALLATIONS)
    args=parser.parse_args()
    site=lab.Installation(args.installation)
    assert site.baseline['active']==0
    ui.BASE,ui.URL=lab.BASE,lab.BASE+'/?mode=remake'
    ui.credentials={'A':site.players('perf')['A']}
    for key in list(os.environ):
        if key.startswith(('S1_', 'PG', 'LRMM_', 'DEBUG', 'PWDEBUG')):
            del os.environ[key]
    parent=lab.ROOT/'var/client11'
    assert parent.resolve()==parent
    out=Path(tempfile.mkdtemp(prefix='lifetime-'+args.installation+'-',dir=parent))
    print(out,flush=True)
    with ui.sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=ui.CHROME,headless=True,args=run.CHROME_ARGS,
                                   ignore_default_args=run.NORMAL_BACKGROUND)
        try:
            lab.save(out/'meta.json',dict(site.proof,chrome=browser.version,headed=False,
                     viewport=run.VIEW,args=run.CHROME_ARGS,
                     scripts={k:lab.digest(run.HERE/k) for k in
                              ('run.py','observe.js','retention.py','resource_lifetime.py')}))
            lab.save(out/'resources.json',probe(site,browser,out))
        finally:
            browser.close()
    final=site.check()
    for key in ('active','characters','accounts','gold','bank'):
        assert final[key]==site.baseline[key]
    lab.save(out/'closed.json',dict(clean=True))


if __name__=='__main__':
    main()
