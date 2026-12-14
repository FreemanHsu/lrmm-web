"""Read the v0.9 Web cache in place. Rerun only against that build."""
import argparse
import csv
import json
from pathlib import Path

from PIL import Image
from probe import HERE, ROOT, digest
from server.content.inventory import build


def check_cache(web):
    manifest = json.loads((ROOT/'assets-manifest.json').read_bytes())['files']
    catalog = json.loads((ROOT/'server/content/v07.json').read_bytes())['catalog']
    assets = json.loads((ROOT/'server/content/inventory/assets.json').read_bytes())
    for path, pin in catalog['resources'].items():
        assert digest(web/path) == pin, path
    for path in ('game-catalog.js', 'gameplay/items.png', 'gameplay-assets.js'):
        assert digest(web/path) == manifest[path]['sha256'], path
    sprites = json.loads((web/'gameplay-assets.js').read_text().split('=',1)[1].strip().rstrip(';'))
    assert sprites.keys() == assets['atlases'].keys()
    for key, sprite in sprites.items():
        path = sprite['atlas']
        assert path == 'gameplay/' + build.ALIASES.get(key,key) + '.png'
        assert digest(web/path) == assets['atlases'][key] == manifest[path]['sha256']
        with Image.open(web/path) as atlas:
            atlas.verify()
        for a in range(6):
            for d in range(8):
                steps = sprite['clips'][f'{a}:{d}']['steps']
                assert steps and all(0 <= s['texture'] < len(sprite['textures']) for s in steps)
    items = json.loads((web/'game-catalog.js').read_text().split('=',1)[1].strip().rstrip(';'))['items']
    missing, blank = [], []
    with Image.open(web/'gameplay/items.png') as icons:
        for r in csv.DictReader((ROOT/'research/s0/c/item.csv').open()):
            key = r['idx']
            idx = items.get(key,{}).get('icon')
            if idx is None:
                missing.append(int(key))
                continue
            x,y = idx % 32 * 40, idx // 32 * 40
            if not icons.crop((x,y,x+40,y+40)).getbbox():
                blank.append(int(key))
    return dict(no_icon=missing, empty_icon=blank,
                files={p:manifest[p]['sha256'] for p in ('game-catalog.js','gameplay/items.png','gameplay-assets.js')})


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Do not use -O')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--web', type=Path, default=ROOT/'web')
    p.add_argument('--write', action='store_true')
    args = p.parse_args()
    report = json.dumps(check_cache(args.web), indent=2, sort_keys=True)+'\n'
    path = HERE/'cache.json'
    if args.write:
        path.write_text(report)
    elif path.read_text() != report:
        raise ValueError('Web cache differs')
    print('cache verified')
