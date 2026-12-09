#!/usr/bin/env python3
"""Pinned pet18/lv3, pet278 -> owner type0 resources; fresh isolated output only."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import wave
sys.dont_write_bytecode = True
from build_pet_target_assets import require, sha, validate_references, crypt, TABLE
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes, resolve

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'pet18lv3-278-owner-type0-ef190-v1'
EVIDENCE = ROOT / 'docs/evidence/t1023-pet18-presentation/source.json'
EVIDENCE_SHA256 = '54fcf3034bb92acab987494462b4970a72a1b23a40d80bbd9a4f5ba91d81d28b'
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/monster.sct',
          'data/script/Sound.sct', 'data/script/spl042.sct',
          'data/sprite/ef190.an', 'data/sprite/ef190.ina',
          'data/sprite/mh243.an', 'data/sprite/mh243.ina',
          'data/effect/0096.wav', 'data/effect/0169.wav')
FILES = ('0096.wav', '0169.wav', 'pet-positive-assets.js', 'manifest.json')


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T1023 evidence SHA256 differs')
    return json.loads(raw)


def decode_effect(raw):
    """Thirty bounded envelopes reuse the existing marked parser, without widening it."""
    require(isinstance(raw, bytes) and len(raw) == 596975, 'ef190 AN size differs')
    require(struct.unpack_from('<I', raw)[0] == 30, 'ef190 AN frame count differs')
    frames, pos, total = [], 4, 0
    for index in range(30):
        require(pos + 14 <= len(raw), 'Truncated ef190 frame header')
        require(struct.unpack_from('<H', raw, pos)[0] == 0x7531, 'ef190 marker differs')
        size = struct.unpack_from('<I', raw, pos + 10)[0]
        end = pos + 14 + size
        require(size >= 2 and end <= len(raw), 'ef190 frame boundary differs')
        frame = decode_marked_an(struct.pack('<I', 1) + raw[pos:end],
                                 max_frames=1, max_pixels=181373)['frames'][0]
        frame.pop('record_stream')  # envelope offsets are local, not source offsets
        frame.update(index=index, source_offset=pos, next_offset=end)
        total += len(frame['pixels'])
        require(total <= 181373, 'ef190 pixel budget exceeded')
        frames.append(frame)
        pos = end
    require(pos == len(raw) and total == 181373, 'ef190 EOF/pixel count differs')
    return frames


def inspect_sources(sources):
    def txt(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    skill = [r for r in txt('skillinfo').splitlines() if r.split('\t')[0] == '18']
    monster = [r for r in txt('monster').splitlines() if r.split('\t')[0] == '278']
    require(len(skill) == len(monster) == 1 and skill[0].split('\t')[3:10] == list(map(str, range(40, 47)))
            and monster[0].split('\t')[2:6] == ['243', '243', '5', '35'], 'Original skill/caster mapping differs')
    text = txt('spl042')
    rows = [list(map(int, row.split())) for row in text.splitlines()[1:13]]
    require(len(rows) == 12 and all(len(row) == 6 for row in rows), 'SCT slot shape differs')
    slots = list(map(list, zip(*rows)))
    require(slots == [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, 96, 190]] + [[0] * 12 for _ in range(5)], 'SCT slot differs')
    ina = parse_ina_bytes(sources['data/sprite/ef190.ina'])
    require(ina['enabled'] == [1] + [0] * 7 and ina['banks'][0] == 0 and ina['names'][0] == 'ef190', 'Effect INA binding differs')
    require(len(ina['actions']) == 1 and ina['actions'][0]['id'] == 0, 'Effect actions differ')
    action = ina['actions'][0]
    require(len(action['steps']) == 30 and all(s['events'] == [-1] * 5 and s['layers'][0]['flags'] == 32
            and all(resolve(ina, action, s, 0, d) == (i, False) for d in range(ina['directions']))
            for i, s in enumerate(action['steps'])), 'Effect sequence/events differ')
    frames = decode_effect(sources['data/sprite/ef190.an'])
    validate_references(ina, 30, 0)
    actor_ina = parse_ina_bytes(sources['data/sprite/mh243.ina'])
    require(actor_ina['enabled'] == [1] + [0] * 7 and actor_ina['directions'] == 8
            and actor_ina['names'][0] == 'mh243', 'Caster INA binding differs')
    actor_action = next(a for a in actor_ina['actions'] if a['id'] == 3)
    require(len(actor_action['steps']) == 17, 'Caster action length differs')
    validate_references(actor_ina, struct.unpack_from('<I', sources['data/sprite/mh243.an'])[0], 0)
    directions = [[[f, bool(m)] for f, m in (resolve(actor_ina, actor_action, s, 0, d)
                    for s in actor_action['steps'])] for d in range(8)]
    events = [dict(step=i, id=s['events'][0]) for i, s in enumerate(actor_action['steps']) if s['events'][0] >= 0]
    require(events == [dict(step=6, id=169)] and all(s['events'][1:] == [-1] * 4 for s in actor_action['steps']), 'Caster sound events differ')
    sound_rows = [list(map(int, r.split())) for r in txt('Sound').splitlines()
                  if len(r.split()) == 2 and int(r.split()[1]) in (96, 169)]
    require({r[1] for r in sound_rows} == {96, 169}, 'Sound index missing')
    sounds = {}
    for n in (96, 169):
        raw = sources[f'data/effect/{n:04}.wav']
        with wave.open(io.BytesIO(raw)) as w:
            pcm = w.readframes(w.getnframes())
            require(w.getcomptype() == 'NONE' and len(pcm) == w.getnframes() * w.getnchannels() * w.getsampwidth(), 'Incomplete PCM')
            sounds[str(n)] = dict(rate=w.getframerate(), frames=w.getnframes(), channels=w.getnchannels(), width=w.getsampwidth(), pcm_sha256=sha(pcm))
    metadata = dict(skill_rows=skill, monster_rows=monster, sound_rows=sound_rows,
        scripts={'spl042': dict(plaintext=text, slots=slots)},
        effect=dict(ina=ina, frames=[{k: v for k, v in f.items() if k != 'pixels'} for f in frames],
                    pixels=181373, format='marked-rgb565', keep_counts=dict(Counter(str(p[2]) for f in frames for p in f['pixels']))),
        caster=dict(sprite='mh243', layer=0, ina_header={k: v for k, v in actor_ina.items() if k != 'actions'},
                    action3=actor_action, resolved=directions, sound_events=events), sounds=sounds)
    effect = dict(resource='ef190', script='spl042', format='marked_rgb565', active=1, trigger=1,
        attach=2, **{'pass': 1}, action=0, direction=0, offset=[0, 0], posture=1, motion=0,
        ticks_per_step=2, completion_step=29, creation_sound=96, successor_trigger=None,
        steps=[dict(frame=i, flags=32, visible=True) for i in range(30)],
        frames=[{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in frames])
    actor = dict(resource=278, sprite='mh243', layer=0, action=3, ticks_per_step=2,
                 step_count=17, sound_events=events, direction_frames=directions)
    return metadata, effect, actor


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported pet positive profile')
    ref = evidence()
    require(set(ref['source_sha256']) == set(INPUTS), 'Source inventory differs')
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    metadata, effect, actor = inspect_sources(sources)
    require(metadata == ref['metadata'], 'Original metadata differs')
    sounds, files = {}, {}
    for n in (96, 169):
        m = metadata['sounds'][str(n)]
        filename = f'{n:04}.wav'
        raw = sources[f'data/effect/{filename}']
        sounds[str(n)] = dict(id=n, file=filename, sha256=sha(raw), sample_rate=m['rate'],
                             channels=m['channels'], sample_width=m['width'], sample_frames=m['frames'])
        files[filename] = raw
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256=ref['source_sha256'], skill=18, level=3, pet_level=35,
                target=dict(kind=3, type=0, posture_action=0, preserve_direction=True),
                effects={'ef190': effect}, actors={'278': actor}, sounds=sounds), files


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated fixed T1023 original assets. */\n(function(root){"use strict";const pack=' + payload +
            ';root.PET_POSITIVE_ASSETS=pack;if(typeof module!=="undefined"&&module.exports)module.exports=pack;'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_pet_positive_assets(client_root, output_dir):
    client = Path(client_root).resolve()
    output = Path(output_dir).absolute()
    require(not any(p.is_symlink() for p in (output, *output.parents)), 'Output must not use symlinks')
    output = output.resolve()
    require(output.parent == ROOT.resolve() / 'var' and output.name.startswith('t1023-'), 'Output must be checkout var/t1023-*')
    require(not output.exists(), 'Output must be fresh')
    require(not output.is_relative_to(client) and not client.is_relative_to(output), 'Output overlaps source')
    pack, files = build_pack(client)
    files['pet-positive-assets.js'] = javascript(pack).encode()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], metadata=evidence()['metadata'],
                    output_sha256={n: sha(b) for n, b in files.items()})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.t1023-', dir=output.parent))
    try:
        for name in FILES:
            (stage / name).write_bytes(files[name])
        require(not output.exists(), 'Output appeared during build')
        stage.rename(output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return pack


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--client-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    pack = build_pet_positive_assets(a.client_root, a.output)
    print(json.dumps(dict(profile=pack['profile'], sources=len(INPUTS), frames=30, pixels=181373,
                         caster_steps=17, sounds=list(pack['sounds']), output=str(a.output))))


if __name__ == '__main__':
    main()
