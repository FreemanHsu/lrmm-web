#!/usr/bin/env python3
"""Build pinned owner29/lv2 original resources into a fresh checkout var/t980 directory."""
import argparse
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
import wave
from build_pet_target_assets import require, sha, crypt, TABLE
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes, resolve, duration_ms
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'owner29lv2-spl301-ef257-ef557-double-v1'
EVIDENCE = ROOT / 'docs/evidence/t977-haste-presentation/source.json'
EVIDENCE_SHA256 = '721a512e095c75c08982aee682c0305f2e9d5d2ea45e43edcfb98e823bd8fdd4'
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct',
          'data/script/spl300.sct', 'data/script/spl301.sct',
          'data/sprite/ef257.ina', 'data/sprite/ef557.an', 'data/sprite/hg000.ina', 'data/effect/0238.wav')
FILES = ('0238.wav', 'owner-haste-assets.js', 'manifest.json')
CASTER = dict(type=0, action=3, direction=0, step_ms=[50, 25] * 10)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T977 evidence SHA256 differs')
    return json.loads(raw)


def decode_haste_an(raw, expected_frames):
    """Only the pinned 34-frame source; leave the shared 26-frame cap unchanged."""
    require(sha(raw) == '6f187b6a8dfef3b2767338ce0c66bb02224bc229653b4cf449e631cb96addc72', 'Haste AN SHA256 differs')
    require(len(raw) == 1264542 and struct.unpack_from('<I', raw)[0] == 34, 'Haste AN count/size differs')
    require(len(expected_frames) == 34, 'Expected frame count differs')
    pos, total, frames = 4, 0, []
    for index in range(34):
        require(pos + 14 <= len(raw), 'Truncated frame header')
        require(struct.unpack_from('<H', raw, pos)[0] == 0x7531, 'Frame marker differs')
        size = struct.unpack_from('<I', raw, pos + 10)[0]
        end = pos + 14 + size
        require(size >= 2 and end <= len(raw), 'Frame payload boundary differs')
        frame = decode_marked_an(struct.pack('<I', 1) + raw[pos:end], max_frames=1, max_pixels=400376)['frames'][0]
        frame.update(index=index, source_offset=pos, next_offset=end)
        # Record offsets are relative to the single-frame envelope; do not export them.
        frame.pop('record_stream')
        require({k: v for k, v in frame.items() if k != 'pixels'} == expected_frames[index], 'Original frame digest/metadata differs')
        total += len(frame['pixels'])
        require(total <= 400376, 'Original pixel budget exceeded')
        frames.append(frame)
        pos = end
    require(pos == len(raw) and total == 400376, 'Original EOF/pixel total differs')
    return frames


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported owner haste profile')
    ref = evidence()
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    def plaintext(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    require([r for r in plaintext('skillinfo').splitlines() if r.startswith('29\t')] == [ref['skill29_row']], 'Skill29 mapping differs')
    require([r for r in plaintext('Sound').splitlines() if r.split('\t')[-1] == '238'] == ['185\t238'], 'Sound238 mapping differs')
    text = plaintext('spl301')
    slots = list(map(list, zip(*[list(map(int, r.split())) for r in text.splitlines()[1:13]])))
    require(text == ref['scripts']['spl301']['plaintext'] and slots == ref['scripts']['spl301']['slots'] ==
            [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, 238, 257]] + [[0] * 12 for _ in range(5)], 'Owner SCT slots differ')
    # Runtime MP70/effect14 are independently verified service receipt fields.
    original = ref['effect']
    ina = parse_ina_bytes(sources['data/sprite/ef257.ina'])
    require(ina == original['ina'] and ina['enabled'] == [1] + [0] * 7 and
            ina['names'][0] == 'ef557' and ina['banks'][0] == 0, 'Complete INA/alias differs')
    action = ina['actions'][0]
    require(len(ina['actions']) == 1 and action['id'] == 0 and len(action['steps']) == 34, 'Effect action differs')
    require(all(s['events'] == [-1] * 5 and s['layers'][0]['flags'] == 32 and
                all(resolve(ina, action, s, 0, d) == (i, False) for d in range(8))
                for i, s in enumerate(action['steps'])), 'Enabled layer references differ')
    frames = decode_haste_an(sources['data/sprite/ef557.an'], original['frames'])
    require([{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')} for f in frames] == original['frames'] and
            len(frames) == 34 and sum(len(f['pixels']) for f in frames) == 400376, 'Original AN pixels differ')
    effect = dict(resource='ef257', an_resource='ef557', script='spl301', format='marked_rgb565',
                  active=1, trigger=1, attach=2, **{'pass': 1}, action=0, direction=0,
                  offset=[0, 0], posture=1, motion=0, ticks_per_step=2, completion_step=33,
                  creation_sound=238, steps=[dict(frame=i, flags=32, visible=True) for i in range(34)],
                  frames=[{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in frames])
    caster = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    action3 = next(a for a in caster['actions'] if a['id'] == 3)
    require(action3 == ref['caster']['action3'] and len(action3['steps']) == 20 and
            all(s['events'] == [-1] * 5 for s in action3['steps']), 'Caster action3 differs')
    require([duration_ms('player', i) for i in range(20)] == ref['caster']['step_ms'] == CASTER['step_ms'], 'Caster timing differs')
    raw = sources['data/effect/0238.wav']
    with wave.open(io.BytesIO(raw)) as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes(), wav.getcomptype()) ==
                (44100, 2, 2, 76255, 'NONE'), 'Sound238 PCM metadata differs')
        require(sha(wav.readframes(wav.getnframes())) == ref['sound']['pcm_sha256'], 'Sound238 PCM digest differs')
    sound = dict(id=238, file='0238.wav', sha256=sha(raw), sample_rate=44100, channels=2, sample_width=2, sample_frames=76255)
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256={n: ref['source_sha256'][n] for n in INPUTS}, effect=effect,
                creation_count=2, caster={**CASTER, 'step_ms': list(CASTER['step_ms'])}, sound=sound), {'0238.wav': raw}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated T980 pinned original resources. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.OWNER_HASTE_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_owner_haste_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t980'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var/t980')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output overlaps source')
    pack, files = build_pack(client_root, profile=profile)
    files['owner-haste-assets.js'] = javascript(pack).encode()
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], output_sha256={n: sha(b) for n, b in files.items()},
                    metadata=dict(script=ref['scripts']['spl301'], effect=ref['effect'], caster=ref['caster'],
                                  sound=ref['sound'], skill29_row=ref['skill29_row']))
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.owner-haste-', dir=output_dir.parent))
    try:
        for name in FILES:
            (stage / name).write_bytes(files[name])
        require(not output_dir.exists(), 'Output appeared during build')
        stage.rename(output_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return pack


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    pack = build_owner_haste_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=len(pack['effect']['frames']),
                          pixels=sum(len(f['pixels']) for f in pack['effect']['frames']), output=str(args.output_dir.resolve()))))
