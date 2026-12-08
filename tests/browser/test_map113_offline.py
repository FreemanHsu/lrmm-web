"""Normal-page registered map loading, navigation data and real local atlases.
Root-only offline Chrome; no game session or simulated server success.
"""
import argparse
import json
from pathlib import Path
from offline_page import ROOT, run_page, sha
from test_map003_offline import MEASURE, TEXTURES, validate_textures

MAP='113'
EVIDENCE = 'docs/evidence/t795-map113-source.json'


def verify(page, out, report):
    expected = json.loads((ROOT/f'web/maps/{MAP}/world.json').read_text())
    evidence = json.loads((ROOT/EVIDENCE).read_text())
    actual = {name: sha(ROOT/f'web/maps/{MAP}'/name) for name in evidence['output_sha256']}
    # Exact historic bytes apart from the independently pinned manifest SHA.
    import hashlib
    current=hashlib.sha256((ROOT/'tools/map-registered-regions.json').read_bytes()).hexdigest()
    old=evidence['manifest_sha256']
    for name,digest in evidence['output_sha256'].items():
        raw=(ROOT/f'web/maps/{MAP}'/name).read_bytes()
        if name in ('world.json','world-data.js','world-validation.json'):
            assert raw.count(current.encode())==1
            raw=raw.replace(current.encode(),old.encode(),1)
        assert hashlib.sha256(raw).hexdigest()==digest,name
    report.update(output_sha256=actual, measurements=[], limits=[
        'Offline preview only; preview coordinates are not server spawn.',
        'No real transition, movement ACK or recovery evidence.',
        'No original Windows visual comparison.'])
    page.evaluate("""mid=>{worldPreview.setPaused(true);const n=document.createElement('p');
      n.textContent='OFFLINE · 原资源'+mid+'加载检查 · 无实服';document.querySelector('.stage').prepend(n)}""", MAP)
    page.locator('#debug-tools > summary').click()
    for map_id in (MAP, '111', MAP):
        page.locator('#map').select_option(map_id)
        page.wait_for_function('id=>worldPreview.data.map===id', arg=map_id)
        m = page.evaluate(MEASURE, expected if map_id == MAP else None)
        assert m['map'] == map_id and m['offline'] and m['nav_matches'] and m['source_matches']
        assert m['preview_walkable'] and m['stationary'] and m['sample_colors'] > 30
        assert m['title'] == m['label'] and m['flags_length'] == 65536
        if map_id == MAP:
            assert m['label'] == expected['label'] and m['objects'] == len(expected['objects']) and m['ground_tiles'] == 16384
            assert m['flags'] == evidence['flags'] and m['spawn'] == expected['spawn']
            assert m['preview']['purpose'] == 'offline preview only, not server spawn'
            assert {'character','pet','pet-2','pet-3'} <= {x['id'] for x in m['draw_order']}
        report['measurements'].append(m)
        report['checks'].append('normal map selection and data/render/nav: '+map_id)
    report['textures'] = page.evaluate(TEXTURES)
    validate_textures(report['textures'], expected)
    report['checks'].append('both original atlases loaded; every texture lies within image')
    page.locator('.stage').screenshot(path=str(out/f'map{MAP}-offline.png'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True)
    p.add_argument('--map', choices=['113','114'], default='113')
    a = p.parse_args()
    global MAP,EVIDENCE
    MAP=a.map;EVIDENCE='docs/evidence/'+('t795-map113-source.json' if MAP=='113' else 't803-map114-source.json')
    return run_page(a.output, 't795-map113-browser-' if MAP=='113' else 't803-map114-browser-',
                    [str(Path(__file__).relative_to(ROOT)), EVIDENCE,
                     'tests/browser/test_map003_offline.py'], verify)


if __name__ == '__main__':
    raise SystemExit(main())
