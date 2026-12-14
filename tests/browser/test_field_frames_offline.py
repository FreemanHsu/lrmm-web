"""Check field observer with synthetic 052/050 data in an isolated browser."""
import argparse

from offline_page import ROOT, run_page
from test_chase_frames_offline import SAMPLE, ENTER, entry

PROBE = 'tests/browser/field_frames.js'


def verify(page, out, report):
    page.set_viewport_size(dict(width=1440, height=900))
    page.evaluate('()=>{window.samples=[];window.recordSample=s=>samples.push(s)}')
    page.evaluate((ROOT/PROBE).read_text())
    for i, (key, cell) in enumerate([('052',[155,231]),('050',[83,229])], 1):
        state = entry(i, key, cell)
        assert page.evaluate(ENTER, state)['ready']
    page.evaluate("""async ()=>{
       const next=()=>new Promise(r=>requestAnimationFrame(r));
       const hp=document.querySelectorAll('#battle-hud .party-card .hp')[2];
       const before=hp.textContent;
       hp.textContent='HP 0 / 9';await next();
       hp.textContent=before;await next();
       await next();
    }""")
    page.evaluate(ENTER, entry(3,'052',[158,23]))
    rows = page.evaluate('samples')
    assert [r['series'] for r in rows]==list(range(1,len(rows)+1))
    assert all(r['to']>=r['from'] and 1<=len(r['intervals'])<=120 for r in rows)
    fields = [r['field'] for r in rows]
    report['checks'] = fields
    assert {r['map'] for r in fields if r['bars']=='===' and r['open']}=={'050','052'}
    assert any(r['bars']=='=!=' and r['map']=='050' for r in fields)
    assert any(r['nearest'] and r['map']=='050' for r in fields)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    raise SystemExit(run_page(args.output,'field-frames-',[
        'tests/browser/test_field_frames_offline.py','tests/browser/test_chase_frames_offline.py',
        SAMPLE,PROBE,'web/maps/052/world.json','web/maps/050/world.json'],verify))
