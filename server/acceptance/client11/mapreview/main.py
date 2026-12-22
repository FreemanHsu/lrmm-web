"""Read a pinned rc6/rc7 package only. Region changes below are offline model inputs."""
import argparse
from base64 import b64encode, b64decode
from collections import Counter
import csv
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import struct
import tempfile

from gateway.map_regions import RegionGrid, parse_region_update
from tools import research_map_region_updates as oracle
from .. import lab

HERE = Path(__file__).resolve().parent
PAINT = ('014', '112')


def pinned(candidate='rc6'):
    assert candidate in ('rc6','rc7')
    root = lab.ROOT/'var'/candidate
    sums = (root/'SHA256SUMS').read_bytes()
    assert sha256(sums).hexdigest() == lab.PINS[candidate]
    files = {name:digest for digest,name in
             (line.split('  ',1) for line in sums.decode().splitlines())}
    assert len(files)==563
    return root,files


def read(files, key):
    root,checksums = files
    path = root/key
    assert path.resolve()==path and path.is_relative_to(root)
    data = path.read_bytes()
    assert sha256(data).hexdigest()==checksums[key]
    return data


def overlap(a,b):
    return all(max(a[c+'min'],b[c+'min'])<=min(a[c+'max'],b[c+'max']) for c in 'xy')


def projection(g):
    s = g.snapshot()
    return tuple(zip(s.channel0,s.primary_1,s.primary_2,s.primary_4,s.attributes,strict=True))


def compare(world, label, regions):
    # Reference cases use inclusive boundaries, x-major 256x256 and little-endian words.
    w,h = world['width'],world['height']
    assert w==h==256
    flags = b64decode(world['flags_b64'],validate=True)
    meta = struct.unpack('<65536H',b64decode(world['metadata_b64'],validate=True))
    args = w,h,flags,meta,regions,world['region_metadata']['static_label']
    grid = RegionGrid(*args)
    base = state = oracle.initial_cells(flags,meta,w,h,regions,args[-1])
    assert projection(grid)==base
    counts = Counter(x*h+y for r in regions if r['label']==label
                     for x in range(r['xmin'],r['xmax']+1) for y in range(r['ymin'],r['ymax']+1))
    multi = [i for i,n in counts.items() if n>1]
    assert multi
    delta = []
    def digest(cells):
        return sha256(b''.join(struct.pack('<BBBBH',*cell) for cell in cells)).hexdigest()
    hashes = [digest(state)]
    for mode,op,value in [(1,2,7),(1,2,7),(2,2,7),(2,2,7),(1,1,101),(2,1,101)]:
        body = bytes([238,mode,1,0,label,op,value,0])
        grid.apply(parse_region_update(body))
        state = oracle.native_apply(state,w,h,regions,body)
        assert projection(grid)==state
        hashes.append(digest(state))
        if op==2:
            delta.append(max(state[i][1]-base[i][1] for i in multi))
            if len(delta)==4:
                assert state==base
    assert delta==[2,4,2,0]
    assert all(state[i][4]==0 and state[i][3]==base[i][3]+counts[i] for i in counts)
    assert projection(RegionGrid(*args))==base
    return f'{label}/{len(multi)}',dict(label=label,overlap_cells=len(multi),max_delta=delta,
                                       snapshots=hashes)


def coverage(files):
    rows, selected, history = [],{},{}
    _,checksums = files
    for name in sorted(k for k in checksums if k.endswith('/world-data.js')):
        raw = read(files,name).decode()
        head,body = raw.split('"] = ',1)
        world,_ = json.JSONDecoder().raw_decode(body)
        key = world['map']
        assert head.endswith('MAP_WORLDS["'+key)
        assert name==('web/world-data.js' if key=='057' else f'web/maps/{key}/world-data.js')
        meta = world['region_metadata']
        assert meta['map']==key and meta['scope']=='region_geometry_and_static_label_only'
        regions = meta['ordered_regions']
        pairs = [(a,b) for a,b in combinations(regions,2) if overlap(a,b)]
        same = [a['label'] for a,b in pairs if a['label']==b['label']]
        checks = [compare(world,label,regions) for label in sorted(set(same))]
        if checks:
            history[key]=[c[1] for c in checks]
        objects = world['objects']
        rows.append(dict(map=key,regions=len(regions),pairs=len(pairs),same_label=len(same),
                         label_cells=','.join(c[0] for c in checks) or '-',objects=len(objects),
                         file_visible=sum(o['file_visible'] for o in objects),
                         visible=sum(o['visible'] for o in objects),
                         positive_speed=sum(o['speed']>0 for o in objects),
                         enabled_true=sum(o.get('animation_enabled') is True for o in objects)))
        if key in PAINT:
            selected[key]=name
    assert len(rows)==len({r['map'] for r in rows})==81
    assert {r['map'] for r in rows if r['same_label']}=={'017','036','131','204'}
    return rows,selected,history


def paint(files,selected):
    from playwright.sync_api import sync_playwright
    events,results = [],[]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome',headless=True,args=['--no-proxy-server'])
        context = browser.new_context(offline=True,service_workers='block')
        context.route('**/*',lambda route:route.abort())
        page = context.new_page()
        page.on('request',lambda _:events.append('request'))
        page.on('pageerror',lambda _:events.append('error'))
        for key in (*('web/'+s+'.js' for s in ['navigation','effects','map-object-renderer','world-scene']),
                    *selected.values()):
            page.add_script_tag(content=read(files,key).decode())
        for key in PAINT:
            payload = {s:b64encode(read(files,'web/maps/'+key+'/'+s+'-atlas.png')).decode()
                       for s in ['ground','objects']}
            result = page.evaluate((HERE/'paint.js').read_text(),dict(key=key,**payload))
            assert result['objects']=={'014':1702,'112':1014}[key]
            assert len(result['targets'])=={'014':6,'112':2}[key]
            assert result['elapsed']>=12000 and result['times']>=40
            assert 0<=result['changed']<=len(result['targets'])*(result['times']-1)
            assert all(ms>=12000 for _,_,ms in result['targets'])
            results.append(result)
        browser.close()
        assert not events
        return dict(chrome=browser.version,rows=results)


if __name__=='__main__':
    if not __debug__ or Path.cwd()!=lab.ROOT:
        raise SystemExit('Run from the client 11 worktree with assertions enabled')
    parser=argparse.ArgumentParser()
    parser.add_argument('candidate',choices=('rc6','rc7'),nargs='?',default='rc6')
    candidate=parser.parse_args().candidate
    os.umask(0o077)
    files = pinned(candidate)
    rows,selected,history = coverage(files)
    dest = Path(tempfile.mkdtemp(dir=lab.ROOT/'var/client11',prefix='mapreview-'))
    print(dest,flush=True)
    with (dest/'coverage.tsv').open('x',newline='') as out:
        writer = csv.DictWriter(out,list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    lab.save(dest/'region-checks.json',history)
    results = paint(files,selected)
    results.update(candidate=candidate,package=lab.PINS[candidate])
    lab.save(dest/'paint.json',results)
    print(json.dumps(results))
