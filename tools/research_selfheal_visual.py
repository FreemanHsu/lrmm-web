#!/usr/bin/env python3
"""T064 bounded static evidence for original 1707 skill 6/lv5 presentation.

Archive-only by default; --full-source --client-root PATH reauthenticates
explicit original files. No networking, configuration, client execution,
SQL, generated cache or writes. Not a gameplay renderer/general parser.
"""
import argparse
from collections import Counter
import hashlib
import itertools
import json
from pathlib import Path
import struct
import sys
import wave

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from research_inventory import virtual_read
from ina import parse_ina_bytes, duration_ms
from protocol import crypt, TABLE


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def marked_frames(data):
    """Only the pinned ef140 marked AN, retaining keep30 writes as evidence."""
    require(struct.unpack_from('<I', data)[0] == 21, 'Expected 21 ef140 frames')
    pos, frames = 4, []
    for index in range(21):
        start = pos
        marker, x, y, width, height, size = struct.unpack_from('<HhhHHI', data, pos)
        require(marker == 0x7531 and 0 < width < 512 and 0 < height < 512,
                'Unexpected marked frame header')
        pos += 14
        end = pos + size
        require(end <= len(data), 'Truncated frame')
        records, = struct.unpack_from('<H', data, pos)
        pos += 2
        px = py = pixels = 0
        keep_counts, color_sums = Counter(), [0, 0, 0]
        digest = hashlib.sha256()
        for _ in range(records):
            require(pos + 6 <= end and py < height, 'Invalid record boundary')
            high, skip, run = struct.unpack_from('<HHH', data, pos)
            pos += 6
            px += skip
            require(high == 0 and px <= width, 'Invalid skip')
            if run == 0xffff:
                require(pos + 2 <= end, 'Truncated EOL')
                row_width, = struct.unpack_from('<H', data, pos)
                pos += 2
                require(row_width == px == width, 'Invalid EOL')
                px, py = 0, py + 1
                continue
            require(run > 0 and px + run <= width and pos + 3 * run <= end,
                    'Invalid pixel run')
            for _ in range(run):
                keep, color = struct.unpack_from('<BH', data, pos)
                pos += 3
                require(0 <= keep <= 30 and color < 32768, 'Invalid pixel')
                channels = [(color >> shift) & 31 for shift in (10, 5, 0)]
                require(all(c + 31 * keep // 30 <= 31 for c in channels),
                        'Blend overflow outside reviewed subset')
                require(keep != 30 or color == 0, 'Unexpected keep30 contribution')
                for channel, value in enumerate(channels):
                    color_sums[channel] += value
                keep_counts[keep] += 1
                digest.update(struct.pack('<HHBH', px, py, keep, color))
                pixels, px = pixels + 1, px + 1
        require(pos == end and py == height and px == 0, 'Incomplete frame')
        frames.append(dict(index=index, offset=start, next_offset=end,
                           anchor=[x, y], dimensions=[width, height], pixels=pixels,
                           keep_counts={str(k): v for k, v in sorted(keep_counts.items())},
                           rgb5_contribution_sums=color_sums,
                           decoded_xy_keep_rgb555_sha256=digest.hexdigest()))
    require(pos == len(data), 'Unexpected AN tail')
    return frames


def timeline(data, action_id):
    ina = parse_ina_bytes(data)
    actions = [a for a in ina['actions'] if a['id'] == action_id]
    require(len(actions) == 1, 'Missing/duplicate action')
    a = actions[0]
    return dict(directions=ina['directions'], strides=ina['strides'], banks=ina['banks'],
                direction_offsets=a['direction_offsets'], step_count=len(a['steps']),
                layer_runs={str(i): [[f, len(list(g))] for f, g in itertools.groupby(
                    step['layers'][i]['frame'] for step in a['steps'])]
                    for i in range(8) if any(s['layers'][i]['frame'] >= 0 for s in a['steps'])},
                events=sorted([list(v) for v in set(tuple(s['events']) for s in a['steps'])]),
                action_id=action_id)


def source_summary(root):
    def read(name):
        return (root / name).read_bytes()
    def text(name):
        return crypt(read('data/script/' + name + '.sct'), 123, TABLE[500]).decode('gb18030')
    skill6 = next(r.split('\t') for r in text('skillinfo').splitlines() if r.startswith('6\t'))
    spl = [r.split('\t') for r in text('spl154').splitlines()]
    sounds = [list(map(int, r.split('\t'))) for r in text('Sound').splitlines() if r]
    require([84, 95] in sounds and [95, 121] in sounds, 'Sound source rows differ')
    with wave.open(str(root / 'data/effect/0095.wav')) as wav:
        sound = dict(channels=wav.getnchannels(), sample_bytes=wav.getsampwidth(),
                     rate=wav.getframerate(), sample_frames=wav.getnframes(),
                     compression=wav.getcomptype())
    return dict(skill6=skill6, spl154_rows=spl, sound_rows=[[84, 95], [95, 121]],
                wav95=sound, effect_timeline=timeline(read('data/sprite/ef140.ina'), 0),
                actor_timelines={f'hg{i}00.ina': timeline(read(f'data/sprite/hg{i}00.ina'), 3)
                                 for i in range(4)},
                effect_frames=marked_frames(read('data/sprite/ef140.an')))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full-source', action='store_true')
    ap.add_argument('--client-root', type=Path)
    args = ap.parse_args()
    require(bool(args.client_root) == args.full_source, 'Use both source options, or neither')
    report = (ROOT / 'docs/research/selfheal-visual.md').read_text()
    archive = json.loads(report.split('<!-- T064-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
    for a in archive['anchors']:
        require(sha(bytes.fromhex(a['hex'])) == a['sha256'], 'Corrupt anchor: ' + a['label'])
    by_name = {a['label']: bytes.fromhex(a['hex']) for a in archive['anchors']}
    require(by_name['skill6 switch slot'] == bytes([10]), 'Skill6 must take default effect branch')
    require(by_name['result1 gate slot'] == struct.pack('<I', 0x4014ce), 'Result1 gate differs')
    require(by_name['effect draw gate'].startswith(bytes.fromhex('6683b926010000007505')),
            'Effect drawing is gated on resource id, not completion byte')
    require(by_name['effect vtable'][8:16] == struct.pack('<II', 0x436870, 0x436180),
            'Effect update vtable differs')
    s = archive['source_summary']
    require(s['skill6'][7] == '154', 'Level5 mapping differs')
    require(s['spl154_rows'][0][11:15] == ['65', '70', '0', '4000'], 'Header offsets differ')
    require(s['effect_timeline']['layer_runs']['0'] == [[i, 2] for i in range(21)],
            'Effect frame order differs')
    require(s['effect_timeline']['events'] == [[-1] * 5], 'Unexpected INA sound event')
    require(sum(f['pixels'] for f in s['effect_frames']) == 183322, 'Pixel count differs')
    require(sum(f['keep_counts'].get('30', 0) for f in s['effect_frames']) == 24332,
            'Keep30 population differs')
    # Verified arithmetic includes the newly encountered endpoint k=30.
    for d in range(32):
        for k in range(31):
            n = d * 8 * k
            q = ((((n * (0x88888889 - (1 << 32))) >> 32) + n) >> 4) >> 3
            require(q == d * k // 30, 'RGB565 blend arithmetic differs')
    for destination in (0x0000, 0x0020, 0x07ff, 0xffff):
        channels = [(destination >> shift) & 31 for shift in (11, 6, 0)]
        out = (channels[0] << 11) | (channels[1] << 6) | channels[2]
        require(out == destination & 0xffdf, 'Keep30 zero must clear green low bit')
    require([sum(duration_ms('player', j) for j in range(n)) for n in (20, 21)] == [750, 800],
            'Default actor timing differs')
    # Native count-1 comparison flags completion at step41; parent deletes next tick.
    require((s['effect_timeline']['step_count'] - 1) * 2 * 25 == 2050,
            'Effect completion threshold differs')
    if args.full_source:
        for name, expected in archive['source_sha256'].items():
            require(sha((args.client_root / name).read_bytes()) == expected, name + ' SHA differs')
        client = (args.client_root / 'MixMaster.exe').read_bytes()
        for a in archive['anchors']:
            raw = bytes.fromhex(a['hex'])
            require(virtual_read(client, int(a['va'], 16), len(raw)) == raw,
                    'Original window differs: ' + a['label'])
        require(source_summary(args.client_root) == s, 'Original resource structure differs')
        print('Full-source PASS: pinned PE windows, SCT mappings, all ef140 pixels/timelines, four actor action3 timelines, WAV95.')
    else:
        print('Archive-only PASS: pins, dispatch/constants, fixed timelines and 992 blend cases. Originals NOT reauthenticated.')
    print('Static research only; no Windows runtime, gameplay, audio/visual playback or network verification.')


if __name__ == '__main__':
    main()
