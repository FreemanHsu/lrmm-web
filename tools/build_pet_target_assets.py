#!/usr/bin/env python3
"""Build fixed T904 pet20/lv2 original assets offline; explicit source/output only."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import wave
sys.dont_write_bytecode = True
from ina import FormatError, parse_ina_bytes, resolve
from fireball_effect import decode_marked_an
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from protocol import TABLE, crypt
PROFILE = 'pet20lv2-ef090-ef091-v1'
EVIDENCE = ROOT / 'docs/evidence/t904-pet20-presentation/source.json'
EVIDENCE_SHA256 = '9756fcf5133471ae1931da9bd3bb22da44902daf1bafb2a08081c6eee065f48f'
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/monster.sct',
          'data/script/Sound.sct', 'data/script/spl061.sct', 'data/script/spl185.sct',
          'data/script/etcspl007.sct') + tuple(
    f'data/sprite/{name}.{ext}' for name in ('ef090', 'ef091', 'ef308', 'mh137', 'mh067')
    for ext in ('an', 'ina')) + tuple(f'data/effect/{n:04}.wav' for n in (97, 148, 190))
FILES = ('0097.wav', '0148.wav', '0190.wav', 'manifest.json', 'pet-target-assets.js')
EFFECTS = {'ef090': ('spl061', 21, 29423, 42, 97),
           'ef091': ('spl185', 14, 23006, 38, 0), 'ef308': ('etcspl007', 9, 4792, 30, 0)}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise FormatError(message)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T904 evidence SHA256 differs')
    return json.loads(raw)


def decode_ordinary_an(raw):
    """T904 bounded ordinary subset: retain zero dimensions and full u16 colors."""
    require(isinstance(raw, bytes) and len(raw) <= 1024 * 1024, 'Invalid ordinary AN bytes')
    pos, limit = 0, len(raw)
    def take(fmt):
        nonlocal pos
        size = struct.calcsize(fmt)
        require(pos + size <= limit, 'Truncated ordinary AN')
        values = struct.unpack_from(fmt, raw, pos)
        pos += size
        return values
    count, = take('<I')
    require(1 <= count <= 9, 'Invalid ordinary frame count')
    frames, total = [], 0
    for index in range(count):
        start = pos
        x, y, width, height, size = take('<hhHHI')
        require((width == height == 0) or (0 < width <= 512 and 0 < height <= 512), 'Invalid ordinary dimensions')
        end = pos + size
        require(size >= 2 and end <= len(raw), 'Invalid ordinary payload boundary')
        payload, limit = raw[pos:end], end
        take('<H')  # Original ordinary prefix is preserved by payload digest.
        px = py = 0
        pixels = []
        while pos < end:
            op, = take('<H')
            if op == 0:
                skip, = take('<H')
                px += skip
                require(py < height and px <= width, 'Ordinary skip crosses row')
            elif op == 0xffff:
                row_width, = take('<H')
                require(row_width == px == width and py < height, 'Ordinary EOL differs')
                px = 0
                py += 1
            else:
                require(py < height and px + op <= width and total + op <= 4792, 'Ordinary run crosses bounds')
                for color in take('<' + 'H' * op):
                    pixels.append([px, py, color])
                    px += 1
                total += op
        require(pos == end and py == height and px == 0, 'Incomplete ordinary frame')
        digest = sha(b''.join(struct.pack('<HHH', *p) for p in pixels))
        frames.append(dict(index=index, x=x, y=y, width=width, height=height,
                           source_offset=start, next_offset=end, pixels=pixels,
                           payload_sha256=sha(payload), decoded_xy_rgb555_sha256=digest))
        limit = len(raw)
    require(pos == len(raw), 'Unexpected ordinary AN tail')
    return frames


def validate_references(ina, frame_count, layer):
    for action in ina['actions']:
        for direction in range(ina['directions']):
            for step in action['steps']:
                rec = step['layers'][layer]
                if rec['frame'] == -1 and rec['flags'] == 0:
                    continue  # Original unused action placeholders have no image reference.
                frame, _ = resolve(ina, action, step, layer, direction)
                require(0 <= frame < frame_count, 'INA frame outside AN')


def effect_pack(sources, resource, ref):
    require(resource in EFFECTS, 'Unknown effect')
    script, frame_count, pixels, step_count, sound = EFFECTS[resource]
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina == ref['ina'], 'Complete effect INA differs from T904')
    require(ina['enabled'] == [1] + [0] * 7 and ina['banks'][0] == 0, 'Unsupported effect layers')
    raw = sources[f'data/sprite/{resource}.an']
    ordinary = resource == 'ef308'
    frames = decode_ordinary_an(raw) if ordinary else decode_marked_an(
        raw, max_frames=frame_count, max_pixels=pixels)['frames']
    summaries = []
    for frame in frames:
        summary = {k: v for k, v in frame.items() if k not in ('pixels', 'record_stream')}
        if ordinary:
            summary['pixels'] = len(frame['pixels'])
        summaries.append(summary)
    require(len(frames) == frame_count and summaries == ref['frames'], 'AN frame layout/pixel digest differs')
    require(sum(len(f['pixels']) for f in frames) == pixels == ref['pixels'], 'AN pixel count differs')
    if not ordinary:
        require(dict(Counter(str(p[2]) for f in frames for p in f['pixels'])) == ref['keep_counts'], 'Marked keep counts differ')
    validate_references(ina, len(frames), 0)
    action = next(a for a in ina['actions'] if a['id'] == 0)
    require(len(action['steps']) == step_count, 'Effect action0 step count differs')
    steps = [dict(frame=s['layers'][0]['frame'], flags=s['layers'][0]['flags'],
                  visible=(s['layers'][0]['flags'] & 0xf0) > 0x10) for s in action['steps']]
    return dict(resource=resource, script=script, format='ordinary_rgb555' if ordinary else 'marked_rgb565',
                active=1, trigger=1, attach=2, **{'pass': 1}, action=0, direction=0, offset=[0, 0],
                posture=1, motion=0, ticks_per_step=2, completion_step=step_count - 1,
                creation_sound=sound, steps=steps,
                frames=[{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in frames])


def actor_pack(sources, resource, ref):
    sprite, layer, count = {269: ('mh137', 0, 8), 208: ('mh067', 1, 12)}[resource]
    ina = parse_ina_bytes(sources[f'data/sprite/{sprite}.ina'])
    require({k: v for k, v in ina.items() if k != 'actions'} == ref['ina_header'], 'Actor INA header differs')
    require(ina['enabled'] == [int(i == layer) for i in range(8)] and ina['directions'] == 8, 'Actor layer/directions differ')
    action = next(a for a in ina['actions'] if a['id'] == 3)
    require(action == ref['action3'] and len(action['steps']) == count, 'Actor action3 differs')
    frame_count, = struct.unpack_from('<I', sources[f'data/sprite/{sprite}.an'])
    validate_references(ina, frame_count, layer)
    directions = [[[frame, bool(mirror)] for frame, mirror in
                   (resolve(ina, action, step, layer, d) for step in action['steps'])] for d in range(8)]
    require(directions == ref['resolved'], 'Actor direction references differ')
    events = [dict(step=i, id=s['events'][0]) for i, s in enumerate(action['steps']) if s['events'][0] >= 0]
    require(events == {269: [dict(step=5, id=190)], 208: [dict(step=i, id=148) for i in (2, 6, 10)]}[resource],
            'Actor sound events differ')
    return dict(resource=resource, sprite=sprite, layer=layer, action=3, ticks_per_step=2,
                step_count=count, sound_events=events, direction_frames=directions)


def validate_scripts(sources, ref):
    def text(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    for resource, (script, _, _, _, sound) in EFFECTS.items():
        plaintext = text(script)
        rows = [list(map(int, row.split())) for row in plaintext.splitlines()[1:13]]
        require(len(rows) == 12 and all(len(r) == 6 for r in rows), 'SCT slot layout differs')
        slots = [list(v) for v in zip(*rows)]
        require(plaintext == ref['scripts'][script]['plaintext'] and slots == ref['scripts'][script]['slots']
                == [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, sound, int(resource[2:])]] + [[0] * 12 for _ in range(5)],
                'SCT effect mapping differs')
    require([r for r in text('skillinfo').splitlines() if r.startswith('20\t')] == [ref['skill20_row']], 'Skill20 mapping differs')
    require([r for r in text('monster').splitlines() if r.split('\t')[0] in ('269', '208')] == ref['monster_rows'], 'Actor SCT mapping differs')
    rows = [list(map(int, row.split())) for row in text('Sound').splitlines()]
    require(rows == ref['sound_rows'] and all(any(row[1] == n for row in rows) for n in (97, 148, 190)), 'Sound SCT differs')


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported pet target profile')
    ref = evidence()
    require(set(ref['source_sha256']) == set(INPUTS), 'T904 source inventory differs')
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    validate_scripts(sources, ref)
    effects = {n: effect_pack(sources, n, ref['effects'][n]) for n in EFFECTS}
    actors = {str(n): actor_pack(sources, n, ref['actors'][str(n)]) for n in (269, 208)}
    sounds, files = {}, {}
    for n, frames, channels in ((97, 52754, 2), (148, 9637, 1), (190, 8829, 2)):
        name = f'{n:04}.wav'
        raw = sources[f'data/effect/{name}']
        with wave.open(io.BytesIO(raw)) as wav:
            require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                    == (22050, frames, channels, 2, 'NONE'), 'Original PCM metadata differs')
            pcm = wav.readframes(frames)
            require(len(pcm) == frames * channels * 2 and sha(pcm) == ref['sounds'][str(n)]['pcm_sha256'], 'Original PCM digest differs')
        sounds[str(n)] = dict(id=n, file=name, sha256=sha(raw), sample_rate=22050,
                             channels=channels, sample_width=2, sample_frames=frames)
        files[name] = raw
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256=ref['source_sha256'], effects=effects, actors=actors, sounds=sounds), files


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_pet_target_assets.py; fixed T904 original resources. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.PET_TARGET_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_pet_target_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output must not overlap read-only source')
    pack, files = build_pack(client_root, profile=profile)
    files = dict(files)
    files['pet-target-assets.js'] = javascript(pack).encode('utf-8')
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, source_sha256=pack['source_sha256'],
                    evidence_sha256=EVIDENCE_SHA256, output_sha256={n: sha(b) for n, b in files.items()},
                    metadata={k: ref[k] for k in ('scripts', 'effects', 'actors', 'sounds', 'skill20_row', 'monster_rows', 'sound_rows')})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.pet-target-', dir=output_dir.parent))
    try:
        for name in FILES:  # JS marker last; publish entire new directory atomically.
            (stage / name).write_bytes(files[name])
        require(not output_dir.exists(), 'Output appeared during build')
        stage.rename(output_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return pack


def build_pet_target_cache(client_root):
    """Explicit normal rebuild; validate a fresh pack before replacing fixed cache files."""
    cache = ROOT / 'web/pet-target'
    client = Path(client_root).resolve()
    require(not cache.is_relative_to(client) and not client.is_relative_to(cache), 'Cache must not overlap read-only source')
    require(not any(p.is_symlink() for p in (ROOT / 'var', ROOT / 'web', cache)), 'Cache paths must not be symlinks')
    if cache.exists():
        require(cache.is_dir() and all(p.name in FILES and p.is_file() and not p.is_symlink() for p in cache.iterdir()), 'Unexpected cache entry')
    (ROOT / 'var').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pet-target-rebuild-', dir=ROOT / 'var') as temporary:
        stage = Path(temporary) / 'pack'
        pack = build_pet_target_assets(client_root, stage)
        cache.mkdir(parents=True, exist_ok=True)
        # The fixed source pins make files immutable within this profile. JS is last.
        for name in FILES:
            (stage / name).replace(cache / name)
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument('--output-dir', type=Path)
    output.add_argument('--cache', action='store_true', help='Rebuild this checkout web/pet-target after full validation')
    args = parser.parse_args()
    pack = build_pet_target_cache(args.client_root) if args.cache else build_pet_target_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects'].values()),
                          pixels=sum(len(f['pixels']) for e in pack['effects'].values() for f in e['frames']), output=str((ROOT / 'web/pet-target') if args.cache else args.output_dir.resolve()))))


if __name__ == '__main__':
    main()
