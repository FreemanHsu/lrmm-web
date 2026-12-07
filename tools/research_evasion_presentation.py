#!/usr/bin/env python3
"""Verify bounded T447 archive, optionally reauthenticate original resources."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from build_evasion_assets import SOURCE_SHA256, build_pack, javascript
from evasion_effect import decode_evasion_an, blend_rgb565, require
from research_inventory import virtual_read
from protocol import crypt, TABLE


def sha(data):
    return hashlib.sha256(data).hexdigest()


def native_oracle(source, keep, destination):
    """Transcribe 454d40 conversion + 4561b0 x86 registers, independently.

    Signed IMUL high32, ADD/SAR/sign correction, SHR AL, ADD AL, MOVZX SI/DX/CX,
    SHL/OR and MOV WORD. No emulator or original Windows execution is claimed.
    """
    converted = (((source >> 10) & 31) << 11) | (((source >> 5) & 31) << 6) | (source & 31)
    sums = []
    for background, contribution in (((destination >> 8) & 0xf8, (converted >> 11) & 31),
                                     ((destination >> 3) & 0xf8, (converted >> 6) & 31),
                                     ((destination & 31) << 3, converted & 31)):
        operand = background * keep
        edx = ((operand * -2004318071) >> 32) + operand
        edx >>= 4
        eax = edx + ((edx & 0xffffffff) >> 31)
        al = ((eax & 0xff) >> 3)
        sums.append((al + contribution) & 0xff)
    esi = (sums[0] << 5) | sums[1]
    esi = (esi << 6) | sums[2]
    return esi & 0xffff


def source_summary(client_root):
    root = Path(client_root)
    pack, wav = build_pack(root)
    an_bytes = (root / 'data/sprite/ef413.an').read_bytes()
    an = decode_evasion_an(an_bytes)
    def rows(name):
        return [r.split('\t') for r in crypt((root / ('data/script/' + name + '.sct')).read_bytes(),
                                             123, TABLE[500]).decode('gb18030').splitlines()]
    def pixel_offset(frame, wanted_x, wanted_y):
        pos = frame['source_offset'] + 16
        x = y = 0
        while pos < frame['next_offset']:
            _, skip, run = struct.unpack_from('<HHH', an_bytes, pos)
            pos += 6
            x += skip
            if run == 0xffff:
                pos += 2
                x, y = 0, y + 1
            else:
                if y == wanted_y and x <= wanted_x < x + run:
                    return pos + (wanted_x - x) * 3
                pos += run * 3
                x += run
        raise ValueError('Pixel source offset not found')
    frames = []
    examples = []
    for f in an['frames']:
        entry = {k: f[k] for k in ('index', 'x', 'y', 'width', 'height', 'source_offset',
                                  'next_offset', 'decoded_xy_keep_rgb555_sha256')}
        entry['recorded_pixels'] = len(f['pixels'])
        entry['overflow_possible_pixels'] = 0
        for x, y, keep, color in f['pixels']:
            if any(((color >> shift) & 31) + 31 * keep // 30 > 31 for shift in (10, 5, 0)):
                entry['overflow_possible_pixels'] += 1
                if len(examples) < 4 and [keep, color] not in [e['pixel'][2:] for e in examples]:
                    examples.append(dict(frame=f['index'], pixel=[x, y, keep, color],
                                         source_offset=pixel_offset(f, x, y),
                                         backgrounds={str(d): native_oracle(color, keep, d)
                                                      for d in (0, 0x20, 0x7e0, 0x1f, 0xf800, 0xffff)}))
        frames.append(entry)
    return dict(skill1=rows('skillinfo')[0], spl100=rows('spl100'),
                frames=frames, overflow_examples=examples, actor=pack['actor'], sound=pack['sound'],
                timing={k: pack['metadata'][k] for k in ('completion_ms', 'cleanup_ms', 'nominal_duration_ms')},
                outputs={'evasion-assets.js': sha(javascript(pack).encode()), '0088.wav': sha(wav)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path)
    args = parser.parse_args()
    archive = json.loads((ROOT / 'docs/evidence/t447-evasion-presentation.json').read_text())
    require(archive['source_sha256'] == SOURCE_SHA256, 'Source pins differ')
    for anchor in archive['anchors']:
        require(sha(bytes.fromhex(anchor['hex'])) == anchor['sha256'], 'Corrupt anchor')
    if args.client_root:
        client = (args.client_root / 'MixMaster.exe').read_bytes()
        for anchor in archive['anchors']:
            raw = bytes.fromhex(anchor['hex'])
            require(virtual_read(client, int(anchor['va'], 16), len(raw)) == raw, 'Original window differs')
        require(source_summary(args.client_root) == archive['source_summary'], 'Resource summary differs')
    for example in archive['source_summary']['overflow_examples']:
        _, _, keep, color = example['pixel']
        for background, expected in example['backgrounds'].items():
            require(blend_rgb565(color, keep, int(background)) == expected
                    == native_oracle(color, keep, int(background)), 'Native arithmetic differs')
    print(('Full-source' if args.client_root else 'Archive-only') + ' PASS; no live or Windows playback claim.')


if __name__ == '__main__':
    main()
