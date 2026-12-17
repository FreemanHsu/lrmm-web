"""Trial export to a private scratch directory. No art is retained."""
import argparse
import contextlib
import csv
import functools
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from probe import ROOT, HERE, digest, save

ZONES = ('001 009 183 096 097 098 099 180 115 116 117 181 150 151 152 153 '
         '095 118 176 177 200 238 239 240 103 104 105 106 107 108 109 110 247').split()
ALTERNATES = '168 204 208 243 246 251 252'.split()


def test_maps(data):
    import decode
    from build_minimap_assets import an_frames, rgba
    from server.world.export_frontier import world
    source = {r['key']: r for r in csv.DictReader(
        (ROOT/'server/content/inventory/maps.tsv').open(), delimiter='\t')}
    decode.tiles = functools.lru_cache(3)(decode.tiles)
    for zone in ZONES + ALTERNATES:
        r = source[zone]
        xmp = data/f'map/{zone}.xmp'
        assert digest(xmp) == r['client_sha256'] == r['server_sha256']
        parsed = world.parse_map(xmp.read_bytes())
        tail = parsed['tail']
        extra = len(tail) - 2 - 10 * tail[0]
        mini = data/f'map/mm{zone}.an'
        hint = data/f'script/{zone}.sct'
        status, assets, dims = 'ok', '-', '-'
        try:
            frame, = an_frames(mini.read_bytes())
            size = frame['w'], frame['h']
            assert rgba(frame, size).getbbox()
            dims = '%dx%d' % size
            spec = dict(label=r['name'], preview=world.MAPS['017']['preview'])
            with tempfile.TemporaryDirectory(dir=HERE) as temp, patch.dict(world.MAPS, {zone:spec}):
                with contextlib.redirect_stdout(io.StringIO()):
                    result = world.build(zone, output_dir=temp, ina_profile=world.PROFILE)
                directory = Path(temp)/'maps'/zone
                assert result['objects'] and result['textures']
                manifest = json.loads((directory/'world-validation.json').read_bytes())
                assets = hashlib.sha256(json.dumps(manifest['source_sha256'], sort_keys=True).encode()).hexdigest()
        except (ValueError, OSError, AssertionError, IndexError, StopIteration) as exc:
            status = type(exc).__name__
            print(zone, status, str(exc)[:160], flush=True)
        print(zone, status, dims, extra, flush=True)
        yield [zone,status,extra,dims,int(hint.is_file()),digest(mini) if mini.is_file() else '-',assets]


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Do not use -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    os.environ.update(LRMM_CONFIG=os.devnull, LRMM_CLIENT_ROOT=str(args.client.resolve()))
    save('maps.tsv', 'zone status suffix mini hints mini_sha256 sources_sha256',
         test_maps(args.client.resolve()/'data'), args.write)
