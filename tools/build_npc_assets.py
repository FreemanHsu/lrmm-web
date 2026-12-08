#!/usr/bin/env python3
"""Offline, explicit-root NPC art builder for explicitly reviewed NPC art.

Pure mapping/validation imports need neither Pillow nor resource configuration.
Adding an NPC requires reviewed SCT/INA/AN fingerprints, not a monster-ID fallback.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from protocol import TABLE, crypt
from ina import parse_ina_bytes, resolve
from research_inventory import virtual_read
from research_core_icons import an_frames

PROFILE = '1707-npc-original-rgb555-v1'
EXE_SHA256 = '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
NP003_FILES = {
    'data/sprite/np003.ina': '54f471c1034d20bc4b91e6389fb35ea2728084f491ec55fdc3c0b06e8d52803d',
    'data/sprite/np003.an': '3b7b36d5eaac871ed924999c3e45a38a0d31ce5cf6fc4e2ad09c9992cbd778c8',
}
NP005_FILES = {
    'data/sprite/np005.ina': 'bab55a3ff60f72ef93523be10ea1c8b15bec5fa932430729d9bd4f234cbb8695',
    'data/sprite/np005.an': '4c4aec91fa64b0372fe4c72f15d12eafcc3b62bf47206d672e1b48ebb584cc37',
}
VERIFIED = {
    16: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0016.sct': '188286fd7d8d33474513f5ebb04b2c50aa48fe176c8ff50cea2329d443178914',
        **NP003_FILES}},
    17: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0017.sct': 'a3118879511c898cc9805bd878e4111d60b79703b2903cde875d2de6e254b93e',
        **NP003_FILES}},
    18: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0018.sct': '9ebfadb8965bef2726cad5abf6ace8082110975cc5385dd2b12db245a8a47b81',
        **NP003_FILES}},
    19: {'sprite': 11, 'menu_type': 4, 'files': {
        'data/script/N0019.sct': 'e56f26b3b264b6bcc1023115361e01504654553a696c33286a467d705c7cb942',
        'data/sprite/np011.ina': '952da0bce640114ca8c74b7831535625a55f3160775573b451ad027c2cfd75c8',
        'data/sprite/np011.an': 'be2832c4d97467b6bde55b16eaefca115075eafd3af739ac2038123385e5c99b'}},
    28: {'sprite': 3, 'menu_type': 4, 'files': {
        'data/script/N0028.sct': 'fde02623c2873603aaf4d7ef114ccdf7e1b8c8e643b7dbefd05eeecd3c5a3e6b',
        **NP003_FILES}},
    39: {'sprite': 5, 'menu_type': 8, 'files': {
        'data/script/N0039.sct': 'bc9b437ad800960c288d01403c47245a809ace4ade3c5b3ec6068acb7d5b79a5',
        **NP005_FILES}},
    84: {'sprite': 4, 'menu_type': 3, 'files': {
        'data/script/N0084.sct': '1ba90506ae40cb2f71d92103af2c378a85b5dc3f0acd8ae5a3ad1d00a6be3ed0',
        'data/sprite/np004.ina': '02ab2e70b3a165affbab138d8a0b05063a0906ce50434ede266282cb4a423146',
        'data/sprite/np004.an': '6d34fb427cbe802898e965d57e0328a21b2d5f5bc5386e2c30410fcf4ee7cdb6'}},
    90: {'sprite': 44, 'menu_type': 2, 'files': {
        'data/script/N0090.sct': 'd7c22ff9e23de84093b99ac4404d26f987338f82de272eceede160294a208925',
        'data/sprite/np044.ina': '917e7a6bd4a3e1bbcb6318e8cdc55b89c93ff46afc44f4281a8c5351b4eaea68',
        'data/sprite/np044.an': '66e0869ffa2317eb0f4c50ae995556e44f282b263ce5690169674c20f7e6379c'}},
    # T676 actual057 entities 5:18/5:19 carry resources 201/207, not 18/19.
    201: {'sprite': 45, 'menu_type': 51, 'files': {
        'data/script/N0201.sct': 'f5c01a4bb446efd52137959f4e58f95d49cf424819d117b8d730cc5df4382442',
        'data/sprite/np045.ina': 'e5f1e5a932933dbf75648c4f5cda2f062055ec1e919a76beeb16da735e928e04',
        'data/sprite/np045.an': '2d8698d2047a54932a6f735f3626b5f3b06e3a7f068112df24616b73dcf1789d'}},
    207: {'sprite': 1, 'menu_type': 51, 'files': {
        'data/script/N0207.sct': 'b6b87e6f395bfb2f007a0ff1a9e87b01e769d6301ef687fd1b4d7093b93de810',
        'data/sprite/np001.ina': 'd58bc1b7012a6ef09de6a5934e08a1c56a35d733367c1c30c9fb966ce6df02f5',
        'data/sprite/np001.an': 'f39f348ffa86935541479c4fbdd39437d6482f1213033b987faafe0bfbadbc52'}},
    210: {'sprite': 5, 'menu_type': 51, 'files': {
        'data/script/N0210.sct': '9b5fc1c5a4bc189dbd9b8a3d4bfd97e9e2f29365796239d28801cb8a4650abb3',
        **NP005_FILES}},
    223: {'sprite': 5, 'menu_type': 51, 'files': {
        'data/script/N0223.sct': 'c0b742e6dd6a5699dc8b30d4f4d0ed012c9c74da6139edd80e24c69106a6c2e9',
        **NP005_FILES}},
    251: {'sprite': 30, 'menu_type': 51, 'files': {
        'data/script/N0251.sct': '90b880d8a567f33a2e2eb3749a6bc44df06afc0f3558dae574e5454f36913ffd',
        'data/sprite/np030.ina': 'a79f65a2fd283e8d42e70f0f8849bee5b87cf815b95924825a153a33d2f36251',
        'data/sprite/np030.an': 'ce3540e7455b745d4dd68879663edeb09af8085211a42cd02cf3a4e19fe292e3'}},
    267: {'sprite': 56, 'menu_type': 51, 'files': {
        'data/script/N0267.sct': '43c629e68d6f2be3e3d598a20d9a1a9528410f74d5c5bdfb3d02eb3924936bf5',
        'data/sprite/np056.ina': '89dd0c311c40509852d2df5de1a8881d6ff1c08c2f166d1193c6af33999929b8',
        'data/sprite/np056.an': '501e23d6b91d9bc4b99c8157132055ba3bafbd5b5ab0523d0a11d239335056cb'}},
    383: {
        'sprite': 28,
        'menu_type': 51,
        'files': {
            'data/script/N0383.sct': 'abde6e37c8ec50328b3ef4c765337ac2730650a5787e14a3748cf3e36f9dc33a',
            'data/sprite/np028.ina': 'deb35987a9b282173593f307f4f080aebf25ce4d750cfcb66ad1e4980ada63f6',
            'data/sprite/np028.an': '2200f1a6b64b47886a9e94ec87f1f7fb0db690088aba238477d4f563aa5a9bc0',
        },
    },
}
LIMITATIONS = [
    'Only explicitly fingerprinted NPC art is reviewed; no service authorization implied.',
    'RGB555 source-color export; active Windows display-mode equivalence unverified.',
    'Timing is the ideal 25ms logical-tick model, not a Windows runtime capture.',
    'Initial phase, wall-clock stalls/catch-up and GetTickCount wrap are not reproduced.',
]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def npc_key(resource):
    require(type(resource) is int and 0 < resource < 10000, 'Invalid NPC resource')
    return f'npc:{resource}'


def parse_npc(data, resource):
    npc_key(resource)
    lines = crypt(data, 123, TABLE[500]).decode('gb18030').splitlines()
    require(lines, 'Missing NPC SCT header')
    row = lines[0].split('\t')
    require(len(row) == 7 and int(row[0]) == resource, 'NPC SCT identity/shape mismatch')
    values = [int(row[i]) for i in (2, 3, 4, 5, 6)]
    require(0 <= values[0] < 1000, 'Invalid NPC sprite')
    require(all(0 <= v <= 255 for v in values[1:]), 'Invalid NPC byte field')
    # Only reviewed layouts; this parser never establishes a service policy.
    menu_type, body_count = values[3:]
    text_rows = [line.split('\t') for line in lines[1:]]
    if menu_type in (2, 3):
        # T555: original strtok delimiter bytes are TAB/CR/LF (4215b3).
        # N0084 has one empty physical row; N0090 has unpadded text rows.
        # Keep exact observed shapes instead of accepting every type2/3 SCT.
        layouts = {84: (3, 4, [7]*6, [2]), 90: (2, 2, [1, 6, 7], [])}
        require(resource in layouts, 'Unsupported NPC SCT layout')
        kind, count, widths, blanks = layouts[resource]
        require((menu_type, body_count) == (kind, count) and
                [len(r) for r in text_rows] == widths and
                [i for i, r in enumerate(text_rows) if not r[0]] == blanks and
                all(not any(r[1:]) for r in text_rows), 'Invalid service NPC SCT shape')
        require(sum(bool(r[0]) for r in text_rows) == body_count + 1,
                'NPC SCT body/menu count mismatch')
    else:
        require(all(len(r) == 7 and r[1:] == [''] * 6 for r in text_rows),
                'Invalid NPC SCT text row')
        if menu_type == 8:
            # T637/T638: only N0039's two nonempty, TAB-padded text rows.
            # Parsing its art metadata does not authorize its NPC service.
            require(resource == 39 and body_count == 1 and len(text_rows) == 2
                    and all(r[0] for r in text_rows), 'Unsupported NPC SCT layout')
        elif menu_type == 4:
            require(len(text_rows) == body_count + 1, 'NPC SCT body/menu count mismatch')
        else:
            require(menu_type == 51 and body_count == 0 and not text_rows,
                    'Unsupported NPC SCT layout')
    return dict(resource=resource, name=row[1], sprite=values[0],
                loop_delay_flag=values[1], raw_field4=values[2], menu_type=menu_type,
                body_count=body_count, raw_fields=row)


def verify_exe(data):
    require(digest(data) == EXE_SHA256, 'Client fingerprint changed')
    require(struct.unpack('<I', virtual_read(data, 0x45b734, 4))[0] == 0x45aec6,
            'NPC loader dispatch changed')
    require(virtual_read(data, 0x51d308, 11) == b'np%03d.ina\0', 'NPC filename changed')
    require(struct.unpack('<I', virtual_read(data, 0x51bc2c, 4))[0] == 0x41e520,
            'NPC update vtable changed')
    require(virtual_read(data, 0x41e555, 6).hex() == '66c746440200', 'NPC threshold changed')


def source_references(ina):
    """Preserve INA order, visibility and direction resolution; no synthetic banks."""
    result = {}
    require(len({a['id'] for a in ina['actions']}) == len(ina['actions']), 'Duplicate action')
    for action in ina['actions']:
        for direction in range(ina['directions']):
            timeline = []
            for step in action['steps']:
                require(all(v == -1 for v in step['events']), 'Unimplemented NPC event')
                parts = []
                for layer, enabled in enumerate(ina['enabled']):
                    rec = step['layers'][layer]
                    if not enabled or rec['frame'] == -1 or rec['flags'] & 0xf0 <= 0x10:
                        continue
                    require(rec['flags'] == 0x20 and rec['raw_aux'] == [0, 0, 0],
                            'Unsupported NPC layer effect/offset')
                    frame, mirror = resolve(ina, action, step, layer, direction)
                    require(frame >= 0, 'Negative resolved NPC frame')
                    parts.append(dict(layer=layer, order=rec['order'][direction],
                                      frame=frame, mirror=mirror, an=ina['names'][layer]))
                require(len({p['order'] for p in parts}) == len(parts), 'Ambiguous layer order')
                require(all(0 <= p['order'] < 8 for p in parts), 'Invalid layer order')
                timeline.append(dict(ina_step_offset=step['offset'],
                                     parts=sorted(parts, key=lambda p: p['order'])))
            result[f"{action['id']}:{direction}"] = timeline
    return result


def compile_actor(meta, ina, banks):
    # Reuse strict ordinary AN pixel codec without importing config-reading decode.py.
    from PIL import Image
    from build_core_icons import decode_words
    references = source_references(ina)
    textures, images, unique, clips = [], [], {}, {}
    decoded = {}
    for name, frames in banks.items():
        for index, frame in enumerate(frames):
            if frame is None:
                continue
            words = decode_words(frame)
            im = Image.new('RGBA', (frame['w'], frame['h']))
            im.putdata([(0, 0, 0, 0) if word is None else
                        tuple((word >> s & 31) * 255 // 31 for s in (10, 5, 0)) + (255,)
                        for word in words])
            decoded[name, index] = im
    for key, refs in references.items():
        timeline = []
        for index, ref in enumerate(refs):
            signature = json.dumps(ref['parts'], sort_keys=True)
            if signature not in unique:
                parts = []
                for part in ref['parts']:
                    frames = banks[part['an']]
                    require(part['frame'] < len(frames), 'NPC frame beyond AN')
                    frame = frames[part['frame']]
                    if frame is None:
                        continue
                    im = decoded[part['an'], part['frame']]
                    x, y = frame['x'], frame['y']
                    if part['mirror']:
                        x = -x - im.width
                        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    parts.append((x, y, im))
                bounds = ([min(p[0] for p in parts), min(p[1] for p in parts),
                           max(p[0] + p[2].width for p in parts),
                           max(p[1] + p[2].height for p in parts)] if parts else [0, 0, 1, 1])
                x0, y0, x1, y1 = bounds
                im = Image.new('RGBA', (x1-x0, y1-y0))
                for x, y, piece in parts:
                    im.alpha_composite(piece, (x-x0, y-y0))
                unique[signature] = len(textures)
                images.append(im)
                textures.append(dict(dx=x0, dy=y0-7, w=im.width, h=im.height,
                                     source_bounds=bounds, anchor=[-x0, 7-y0],
                                     parts=ref['parts']))
            timeline.append(dict(texture=unique[signature], ms=50, ina_step=index))
        if meta['loop_delay_flag']:
            timeline.append(dict(texture=timeline[0]['texture'], ms=3000, hold='loop_pause'))
        clips[key] = dict(steps=timeline, duration=sum(s['ms'] for s in timeline),
                          ina_steps=len(refs), loop_delay_ms=3000 if meta['loop_delay_flag'] else 0)
    x = y = row = 0
    for tex in textures:
        require(tex['w'] <= 2048, 'NPC texture wider than atlas')
        if x + tex['w'] > 2048:
            x, y, row = 0, y + row + 2, 0
        tex.update(sx=x, sy=y)
        x += tex['w'] + 2
        row = max(row, tex['h'])
    atlas = Image.new('RGBA', (min(2048, max(t['sx']+t['w'] for t in textures)), y+row))
    for tex, im in zip(textures, images):
        atlas.alpha_composite(im, (tex['sx'], tex['sy']))
    actor = dict(key=npc_key(meta['resource']), resource=meta['resource'], source=f"np{meta['sprite']:03d}",
                 name=meta['name'], atlas=f"npc/{meta['resource']}.png", profile=PROFILE,
                 directions=ina['directions'], clips=clips, textures=textures,
                 source_references=references, placement_offset=[0, -7],
                 timing=dict(tick_ms=25, ticks_per_step=2, loop_delay_ms=3000 if meta['loop_delay_flag'] else 0,
                             basis='41e520 NPC update via 478df2, 47c8bb, 44d7c3; 40Hz at 42f608',
                             first_cycle='INA steps first, then reset-to-step0 pause; no initial pause',
                             phase_verified=False), limitations=LIMITATIONS)
    return actor, atlas


def build_npc_assets(client_root, output_dir, resources=None):
    resources = tuple(VERIFIED) if resources is None else tuple(resources)
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir).resolve()
    require(output_dir != client_root and client_root not in output_dir.parents and
            output_dir not in client_root.parents, 'Output overlaps original client')
    require(resources and len(set(resources)) == len(resources), 'Empty/duplicate NPC selection')
    require(all(type(r) is int and r in VERIFIED for r in resources), 'Unreviewed NPC resource')
    exe = (client_root / 'MixMaster.exe').read_bytes()
    verify_exe(exe)
    actors, atlases = {}, {}
    hashes = {'MixMaster.exe': digest(exe)}
    for resource in resources:
        registry = VERIFIED[resource]
        blobs = {name: (client_root/name).read_bytes() for name in registry['files']}
        for name, blob in blobs.items():
            hashes[name] = digest(blob)
            require(hashes[name] == registry['files'][name], f'Changed source: {name}')
        meta = parse_npc(blobs[f'data/script/N{resource:04d}.sct'], resource)
        require(meta['sprite'] == registry['sprite'], 'NPC sprite mapping changed')
        require(meta['menu_type'] == registry['menu_type'], 'NPC menu type changed')
        ina = parse_ina_bytes(blobs[f"data/sprite/np{meta['sprite']:03d}.ina"])
        names = {ina['names'][i] for i, enabled in enumerate(ina['enabled']) if enabled}
        require(all(f'data/sprite/{name}.an' in blobs for name in names), 'Unreviewed NPC layer source')
        banks = {name: an_frames(blobs[f'data/sprite/{name}.an']) for name in names}
        actor, atlas = compile_actor(meta, ina, banks)
        actor['source_sha256'] = {name: hashes[name] for name in registry['files']}
        actors[npc_key(resource)] = actor
        atlases[resource] = atlas
    # Publish only after every selected source and reference validates.
    (output_dir/'npc').mkdir(parents=True, exist_ok=True)
    for resource, atlas in atlases.items():
        atlas.save(output_dir/f'npc/{resource}.png')
    payload = json.dumps(actors, ensure_ascii=False, separators=(',', ':'))
    (output_dir/'npc-assets.json').write_text(payload+'\n', encoding='utf-8')
    (output_dir/'npc-assets.js').write_text('window.NPC_ASSETS='+payload+';\n', encoding='utf-8')
    (output_dir/'npc-assets-validation.json').write_text(json.dumps(dict(
        profile=PROFILE, resources=list(resources), source_sha256=hashes,
        scope='Static source/pixel export only; no browser/game/Windows acceptance',
        limitations=LIMITATIONS), ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return actors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--resource', type=int, action='append')
    args = parser.parse_args()
    result = build_npc_assets(args.client_root, args.output_dir, args.resource)
    print(json.dumps({k: dict(source=v['source'], textures=len(v['textures']), directions=v['directions'])
                      for k, v in result.items()}))


if __name__ == '__main__':
    main()
