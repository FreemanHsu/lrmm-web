"""Bounded offline T297 verification. Reads 17 selected XMPs, never scans all maps.

Uses the checked-in T295 finite fixture (13 PE windows / 1157 bytes); no
execution/disassembly of EXE. Output is stdout JSON, optional 48-frame atlas
only under this checkout's var/t297. No server, configuration or shared cache.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct

from an_container import parse_an_container
from audit_map_references import Auditor
from ina import resolve
from ina_enabled_projection import PROFILE, project_ob138_enabled

REPO = Path(__file__).resolve().parents[1]
EVIDENCE_SHA = '8b236de5676ce9dfea00d8dcceb644108e4eea47de56b9838ca2e227b820480f'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_native(exe, evidence):
    require(sha(exe) == evidence['native_sources']['exe_sha256'], 'EXE identity mismatch')
    pe, = struct.unpack_from('<I', exe, 0x3c)
    require(exe[pe:pe+4] == b'PE\0\0', 'PE signature')
    count, = struct.unpack_from('<H', exe, pe+6)
    opt_size, = struct.unpack_from('<H', exe, pe+20)
    base, = struct.unpack_from('<I', exe, pe+24+28)
    sections = []
    for i in range(count):
        size, rva, raw_size, raw_offset = struct.unpack_from('<4I', exe, pe+24+opt_size+40*i+8)
        sections.append((rva, raw_size, raw_offset))
    for w in evidence['native_windows']:
        rva = int(w['start_va'], 16)-base
        matches = [(start, raw) for start, size, raw in sections if start <= rva and rva+w['bytes'] <= start+size]
        require(len(matches) == 1, 'PE window not file-backed')
        start, raw = matches[0]
        actual = exe[raw+rva-start:raw+rva-start+w['bytes']]
        require(actual == bytes.fromhex(w['hex']) and sha(actual) == w['sha256'], 'native window mismatch')
    return dict(exe_sha256=sha(exe), windows=len(evidence['native_windows']),
                bytes=sum(w['bytes'] for w in evidence['native_windows']))


def reference_rgba(payload, width, height):
    """Independent row decoder for original ordinary RGB555 runs, no decode.py."""
    pixels = bytearray(width*height*4)
    words = list(struct.unpack('<'+'H'*(len(payload)//2), payload))
    p, x, y = 1, 0, 0
    while p < len(words):
        op = words[p]; p += 1
        if op == 0:
            x += words[p]; p += 1
        elif op == 0xffff:
            require(words[p] == x == width, 'reference row width')
            p += 1; x = 0; y += 1
        else:
            require(p+op <= len(words) and y < height and x+op <= width, 'reference run bounds')
            for v in words[p:p+op]:
                k = 4*(y*width+x)
                pixels[k:k+4] = bytes(((v >> 10 & 31)*255//31, (v >> 5 & 31)*255//31, (v & 31)*255//31, 255))
                x += 1
            p += op
    require(y == height and x == 0, 'reference final row')
    return bytes(pixels)


def verify(client_root, atlas_dir=None):
    raw = (REPO/'docs/evidence/t295-map-resource-gaps.json').read_bytes()
    require(sha(raw) == EVIDENCE_SHA, 'T295 fixture changed')
    evidence = json.loads(raw)
    root = Path(client_root)/'data'
    before = {}
    def read(path):
        path = Path(path)
        require(not any(p.is_symlink() for p in (path, *path.parents)), 'source symlink rejected')
        b = path.read_bytes(); before[str(path)] = sha(b); return b
    native = verify_native(read(Path(client_root)/'MixMaster.exe'), evidence)
    data, an = read(root/'objects/ob138.ina'), read(root/'objects/ob138.an')
    projection = project_ob138_enabled(data, an)
    for aid, action in enumerate(projection['actions']):
        step = action['steps'][0]
        require(resolve(projection, action, step, 0, 0) == (aid, False), 'action resolution')
        require(len(step['layers']) == 1, 'disabled fields must be omitted')
        record = evidence['resources']['ob138']['ina']['records'][aid]
        offset = record['enabled_layer0_offset']
        require(data[offset:offset+8].hex() == record['enabled_layer0_hex'], 'enabled source record')
    strict, compat = Auditor(root), Auditor(root, ina_profile=PROFILE)
    changes, counts = [], Counter()
    actual_groups = {}
    for m in evidence['maps']:
        b = read(root/m['path'])
        require(sha(b) == m['sha256'], 'map identity changed')
        old, new = strict.map(root/m['path']), compat.map(root/m['path'])
        require(len(old['objects']) == len(new['objects']), 'group count changed')
        for a, z in zip(old['objects'], new['objects']):
            key = (m['map_id'], z['name_index'], z['action'], z['step'], z['direction'])
            actual_groups[key] = z
            if a != z:
                require(a['resource'] == z['resource'] == 'ob138' and a['status'] == 'ina_unavailable' and
                        z['status'] == 'compat_enabled_references_in_bounds', 'unrelated audit change')
                require(a['object_ids'] == z['object_ids'], 'object identities changed')
                changes.append(dict(map=m['map_id'], action=z['action'], object_ids=z['object_ids']))
                counts[m['map_id']] += len(z['object_ids'])
        require(old['declared_resources'] == new['declared_resources'], 'declaration changed')
        if m['map_id'] == '101':
            ob155 = [d for d in new['declared_resources'] if d['resource'] == 'ob155']
            require(len(ob155) == 1 and ob155[0]['object_references'] == 0, 'ob155 unused declaration changed')
    require(len(changes) == 182 and sum(counts.values()) == 2714, 'projection coverage')
    residual = Counter()
    for g in evidence['initial_groups']:
        z = actual_groups[(g['map_id'], g['name_index'], g['action'], g['step'], g['direction'])]
        require(z['object_ids'] == g['object_ids'], 'T295 identity mismatch')
        if g['resource'] != 'ob138':
            require(z['status'] == g['status'], 'unrelated diagnostic changed')
            residual[z['status']] += 1
    require(dict(residual) == dict(ina_unavailable=12, invalid_or_unresolved_frames=6, missing_action=7), 'residual diagnosis')
    require(compat.resources['ob362']['status'] == 'parse_failure', 'ob362 must fail strict')
    require(compat.resources['ob155']['status'] == 'missing', 'ob155 declaration retained')
    # Configuration is explicitly disabled before production ordinary pixel decoding.
    config = REPO/'var/t297/config-must-not-exist.json'
    require(not config.exists(), 'verification config sentinel exists')
    os.environ['LRMM_CONFIG'] = str(config)
    os.environ['LRMM_CLIENT_ROOT'] = str(client_root)
    from map_object_assets import decode_map_an, map_texture
    frames = decode_map_an(an)
    container = parse_an_container(an)
    hashes = []
    for i, (frame, bounds) in enumerate(zip(frames, container['frames'])):
        t = map_texture(frame, 'ob138', i, False, dict(fade_enabled=False), projection)
        w, h = bounds['dimensions']
        expected = reference_rgba(an[bounds['payload_offset']:bounds['next_offset']], w, h)
        require(t['image'].tobytes() == expected, 'production/reference RGBA mismatch')
        require((t['dx'], t['dy']) == tuple(bounds['anchor']), 'anchor mismatch')
        hashes.append(dict(frame=i, width=w, height=h, dx=t['dx'], dy=t['dy'], rgba_sha256=sha(expected)))
    if atlas_dir is not None:
        from PIL import Image
        target = Path(atlas_dir).resolve()
        require(REPO/'var/t297' in target.parents and not target.exists(), 'atlas output must be new under var/t297')
        target.mkdir(parents=True)
        width, height = max(f[2].width for f in frames), max(f[2].height for f in frames)
        image = Image.new('RGBA', (width*8, height*6))
        for i, (_, _, frame) in enumerate(frames):
            image.alpha_composite(frame, ((i%8)*width, (i//8)*height))
        image.save(target/'ob138-48-frames.png')
    for path, digest in before.items():
        require(sha(Path(path).read_bytes()) == digest, 'source changed during verification')
    return dict(profile=PROFILE, projection=projection['projection'], native=native,
                action_count=48, groups=182, objects=2714, objects_by_map=dict(counts),
                residual_groups=dict(residual), ob155='missing declaration retained; zero placed references',
                changed_groups=changes, source_sha256=before, frames=hashes,
                validation='48 resource frames match independent RGB555-to-RGBA decoder and production texture anchors; not Windows or full-map rendering')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', required=True, type=Path)
    parser.add_argument('--atlas-dir', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.client_root, args.atlas_dir), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
