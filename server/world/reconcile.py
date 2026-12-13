"""Offline recheck of the two historically divergent XMP pairs. No database access."""
import base64
import json
import struct
import sys
from collections import Counter
from publish import HERE, ROOT, S0, check, read, rows

sys.path.insert(0, str(S0 / 'h'))
from clients import IMAGE, LAB, RawExt, digest, segments


def review(key, server, client):
    old, new = segments(server), segments(client)
    for i in (0, 2, 4, 5):
        check(old[i] == new[i], f'{key}: header, objects16, regions or tail changed')
    blocked = []
    for i, (a, b) in enumerate(zip(*(struct.iter_unpack('<BHH', z[1]) for z in (old, new)), strict=True)):
        if a != b:
            check((a[0], b[0]) == (0, 7) and a[1:] == b[1:], f'{key}: unsafe collision change')
            blocked.append(list(divmod(i, 256)))
    check(len(blocked) == {'031': 0, '038': 11}[key], f'{key}: collision count')
    world = read(ROOT / f'web/maps/{key}/world.json')
    flags = base64.b64decode(world['flags_b64'])
    attrs = base64.b64decode(world['metadata_b64'])
    check(new[1][::5] == flags and attrs == b''.join(
          new[1][i+1:i+3] for i in range(0, len(new[1]), 5)), f'{key}: Web grid')
    objects = b''.join(bytes(o['raw']) for o in world['objects'])
    check(new[3][4:] == objects, f'{key}: Web objects')
    # Exclude the three-byte prefix to distinguish the 031 bulk header
    # difference from changes to positions, actions or other record fields.
    a, b = [Counter(z[3][i+3:i+34] for i in range(4, len(z[3]), 34)) for z in (old, new)]
    changed = [sum((a-b).values()), sum((b-a).values())]
    check(changed == {'031': [7, 4], '038': [3, 3]}[key], f'{key}: object deltas')
    return dict(server=digest(server), client=digest(client), grid=digest(flags+attrs),
                objects34=digest(objects), counts=[sum(a.values()), sum(b.values())],
                payload_deltas=changed, blocked=blocked)


def main():
    records = {r['id']: r for r in rows(S0 / 'c/maps.csv')}
    clients = {r['id']: r for r in rows(S0 / 'h/client-maps.tsv', '\t')}
    result = {}
    fs = RawExt(IMAGE)
    try:
        for key in ('031', '038'):
            server = fs.load(f'/root/mm2/server/zs1/map/{key}.xmp')
            client = (LAB / f'{key}.xmp').read_bytes()
            check(digest(server) == records[key]['sha256'] and
                  digest(client) == clients[key]['client_sha256'], f'{key}: S0 version')
            result[key] = review(key, server, client)
    finally:
        fs.f.close()
    path = HERE / 'reconciled.json'
    if '--write' in sys.argv:
        path.write_text(json.dumps(result, indent=2)+'\n')
    check(read(path) == result, 'XMP review changed')
    print('031 / 038 offline source and Web projections match review')


if __name__ == '__main__':
    main()
