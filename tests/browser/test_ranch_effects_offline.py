"""Chrome compares attack composition to the ordinary atlas plus a direct pixel walk."""
from argparse import ArgumentParser
import base64
import struct

from offline_page import ROOT, run_page
from test_world_shell_offline import VIEWPORTS

ACTORS = (1005,1016,1026,1029,1054)
DRAW = 'tests/browser/ranch_effect_fixture.js'


def frames(rid):
    encoded = (ROOT/f'web/ranch-effects/{rid}.js').read_bytes().split(b'"')[1]
    data = base64.b64decode(encoded, validate=True)
    magic, owner, steps, count = struct.unpack_from('<4sHBB',data)
    assert magic == b'RE01' and owner == rid
    result = []
    offset = 8 + steps*32
    for i in range(count):
        x,y,w,h,n = struct.unpack_from('<hhHHI',data,offset)
        offset += 12
        result.append([x,y,base64.b64encode(data[offset:offset+n*7]).decode('ascii')])
        offset += n*7
    assert offset == len(data)
    return result


def verify(page, out, report):
    report.update(synthetic=True,player_time_seconds=0)
    assert not page.evaluate("performance.getEntriesByType('resource').some(r=>r.name.includes('/ranch-effects/'))")
    page.evaluate((ROOT/DRAW).read_text())
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        results = []
        for rid in ACTORS:
            result = page.evaluate('args=>window.ranchCheck(...args)',[rid,frames(rid)])
            assert result['directions']==8 and result['comparisons']>0 and result['painted']>0
            results.append(dict(resource=rid,viewport=[width,height],**result))
        assert sum(r['comparisons'] for r in results)==720
        assert sum(r['painted'] for r in results)==368
        report['checks'].extend(results)
    assert page.evaluate("performance.getEntriesByType('resource').filter(r=>r.name.includes('/ranch-effects/')).length")==5
    assert page.evaluate('!RanchEffects.supports(355)&&!RanchEffects.supports("1005")')
    page.locator('#ranch-strip').screenshot(path=str(out/'attacks.png'))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    raise SystemExit(run_page(parser.parse_args().output,'ranch-effects-',(__file__,DRAW),verify))
