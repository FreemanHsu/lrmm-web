"""Offline resource probes. Keep only identifiers, verdicts and hashes."""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(ROOT/'tools')]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def actors(data):
    import build_gameplay_assets as art
    from ina import resolve
    assert digest(data/'script/monster.sct') == art.QUEST_MONSTER_SCT_SHA256
    mapping = {int(r[0]): int(r[2]) for r in art.rows('monster')}
    cache = {}
    for r in csv.DictReader((ROOT/'research/s0/c/monster.csv').open()):
        kind = int(r['type'])
        sprite = mapping.get(kind)
        if sprite is None:
            yield [kind, '-', 'no-sct', '-', '-']
            continue
        name = f'mh{sprite:03d}'
        key = (name, kind == 287)  # approved base layer exception
        if key not in cache:
            ina_path, an_path = [data/'sprite'/f'{name}.{ext}' for ext in ('ina','an')]
            status = 'ok'
            try:
                ina = art.parse_ina(ina_path)
                if sum(bool(x) for x in ina['enabled']) != 1 and kind != 287:
                    status = 'layers'
                elif ina['directions'] != 8 or not set(range(6)) <= {a['id'] for a in ina['actions']}:
                    status = 'clips'
                else:
                    _, ina, images, layer = art.load_actor(kind, {'sprite': sprite})
                    for act in ina['actions']:
                        if act['id'] not in range(6):
                            continue
                        for direction in range(8):
                            refs = [images[resolve(ina,act,s,layer,direction)[0]] for s in act['steps']]
                            if any(not f or f[2].width > 2048 for f in refs) or not any(
                                    f and f[2].getbbox() for f in refs):
                                status = 'empty'
            except (ValueError, AssertionError, IndexError, OSError) as exc:
                status = type(exc).__name__
            cache[key] = [status, *(digest(p) if p.is_file() else '-' for p in (ina_path,an_path))]
            if len(cache) % 50 == 0:
                print(len(cache), 'sprite sources', flush=True)
        yield [kind, name, *cache[key]]


def save(name, columns, rows, write):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter='\t', lineterminator='\n')
    w.writerow(columns.split())
    w.writerows(rows)
    path = HERE/name
    if write:
        path.write_bytes(buf.getvalue().encode())
    elif path.read_bytes() != buf.getvalue().encode():
        raise ValueError('resource evidence changed: '+name)
    print(name, 'ok')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Do not use -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('client', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    os.environ.update(LRMM_CONFIG=os.devnull, LRMM_CLIENT_ROOT=str(args.client.resolve()))
    save('actors.tsv', 'kind source status ina_sha256 an_sha256', actors(args.client.resolve()/'data'), args.write)
