"""Both doors, both landings for eight directed edges, with an offline three-pet party."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import defaultdict
from struct import unpack_from
import sys

from offline_page import ROOT, run_page
from test_gate_ready_offline import ENTER, HANDOFF, SAMPLE, SOURCE, VIEWPORTS, close, front, scene
sys.path.insert(0,str(ROOT/'tools'))
from client_terrain_audit import CROSSINGS, fixture


def cell(box,projection,attr=None):
    flags=b64decode(projection['flags_b64'],validate=True)
    meta=b64decode(projection['metadata_b64'],validate=True)
    x0,x1,y0,y1=box
    options=[]
    for x in range(x0,x1+1):
        for y in range(y0,y1+1):
            i=x*256+y
            mark=unpack_from('<H',meta,2*i)[0]
            if flags[i]&1 or (mark!=attr if attr else mark>=100):
                continue
            options.append(((x*2-x0-x1)**2+(y*2-y0-y1)**2,[x,y]))
    return min(options)[1]


def cases():
    maps={zone:fixture(zone,crossings=True) for zone in CROSSINGS}
    pairs=defaultdict(list)
    for src,m in maps.items():
        for e in m['exits']:
            if e['to'] in maps:
                pairs[src,e['to']].append(e)
    shared={p:v for p,v in pairs.items() if len(v)==2}
    assert len(shared)==8
    for (src,dest),pair in shared.items():
        projections=[maps[k]['projections']['npc'] for k in (src,dest)]
        for chosen,other in (pair,pair[::-1]):
            alt=chosen['attr'] in CROSSINGS[src]
            assert (other['attr'] in CROSSINGS[src])!=alt
            origin=cell(chosen['bounds'],projections[0],chosen['attr'])
            for arrival in (chosen,other):
                target=cell(arrival['arrival'],projections[1])
                x0,x1,y0,y1=chosen['arrival']
                matched=arrival==chosen
                assert (x0<=target[0]<=x1 and y0<=target[1]<=y1)==matched
                yield dict(src=src,dest=dest,attr=chosen['attr'],origin=origin,alt=alt,matched=matched,
                           layer=arrival['arrivalLayer'],target=target),projections


def ready(zone,xy,ep,projection,n):
    s=scene(n,zone,xy,ep,ep)
    s['world']['map_collision']=dict(projection,epoch=ep,entry_generation=ep)
    return s


def verify(page,out,report):
    width,height=next(row for row in VIEWPORTS if row[0]==args.width)
    page.set_viewport_size(dict(width=width,height=height))
    page.set_default_timeout(5500)
    report.update(synthetic=True,actual_accounts=0,player_time_seconds=0,width=width,height=height)
    for i,(case,(old,new)) in enumerate(cases(),1):
        ep=i*10
        before=ready(case['src'],case['origin'],ep,old,1)
        after=ready(case['dest'],case['target'],ep+1,new,2)
        assert page.evaluate(ENTER,before)['ready']
        front(page,'npc-panel')
        dest=page.locator('#daily-destination')
        gate=page.locator('#daily-gate')
        dest.select_option(case['dest'])
        assert gate.input_value()=='main'
        gate.select_option('other' if case['alt'] else 'main')
        hint=page.locator('#daily-route-next').inner_text()
        assert ('备选出口' in hint)==case['alt'] and '预计落点' in hint
        page.locator('#daily-route-preview').click()
        assert '等待服务器切图' in page.locator('#daily-route-status').inner_text(),case
        page.locator('#daily-route-start').click()
        assert gate.is_disabled() and dest.is_disabled()
        result=page.evaluate(HANDOFF,dict(s=after,action='transfer'))
        report['checks'].append(dict(**case,**result))
        assert result['leaving']['actors']==0 and not result['leaving']['ready']
        for stage in ('end','first','later'):
            data=result[stage]
            assert data['ready'] and data['actors']==4 and data['map']==case['dest'] and data['entry']==ep+1
            assert not data['disabled'] and not data['waiting'] and data['stop']
            expected='落点相符' if case['matched'] else '落点待核'
            assert expected in data['status'] and expected in data['hud'],(case,stage,data)
        assert gate.is_hidden() and gate.input_value()=='main'
        assert not page.evaluate('__offlineForbidden')
        assert page.evaluate('()=>!scrollY')
        page.screenshot(path=out/f'{width}-{i}.png')
        # The opposite hop is a fresh decision. No alternate choice is inherited.
        dest.select_option(case['src'])
        assert gate.is_visible() and gate.is_enabled() and gate.input_value()=='main'
        close(page,'npc-panel')
    assert len(report['checks'])==32


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--width',required=True,type=int,choices=[w for w,h in VIEWPORTS])
    args=parser.parse_args()
    sources=(__file__,SOURCE,SAMPLE,'tools/client_terrain_audit.py','research/s0/c/gates.csv',
             'tests/browser/test_chase_frames_offline.py','tests/browser/test_pet_entry_frames_offline.py',
             'tests/browser/test_gate_ready_offline.py','tests/browser/test_world_shell_offline.py',
             *(f'web/maps/{zone}/world.json' for zone in CROSSINGS))
    raise SystemExit(run_page(args.output,'paired-entry-',sources,verify))
