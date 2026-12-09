#!/usr/bin/env python3
"""Build pinned owner28/lv3 original resources into a fresh checkout var/t967 directory."""
import argparse
import io
import json
from pathlib import Path
import shutil
import tempfile
import wave
from build_pet_target_assets import require, sha, crypt, TABLE
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes, resolve, duration_ms
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'owner28lv3-spl292-ef256-ef556-double-v1'
EVIDENCE = ROOT / 'docs/evidence/t965-speed-presentation/source.json'
EVIDENCE_SHA256 = '96658d2d4a6b27994429aaf7d7652465d1c470fe0892e50753d18bdb8b810c34'
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct',
          'data/script/spl290.sct', 'data/script/spl291.sct', 'data/script/spl292.sct',
          'data/sprite/ef256.ina', 'data/sprite/ef556.an', 'data/sprite/hg000.ina', 'data/effect/0237.wav')
FILES = ('0237.wav', 'owner-speed-assets.js', 'manifest.json')
CASTER = dict(type=0, action=3, direction=0, step_ms=[50, 25] * 10)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T965 evidence SHA256 differs')
    return json.loads(raw)


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported owner speed profile')
    ref = evidence()
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    def plaintext(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    require([r for r in plaintext('skillinfo').splitlines() if r.startswith('28\t')] == [ref['skill28_row']], 'Skill28 mapping differs')
    require([r for r in plaintext('Sound').splitlines() if r.split('\t')[-1] == '237'] == ['184\t237'], 'Sound237 mapping differs')
    text = plaintext('spl292')
    slots = list(map(list, zip(*[list(map(int, r.split())) for r in text.splitlines()[1:13]])))
    require(text == ref['scripts']['spl292']['plaintext'] and slots == ref['scripts']['spl292']['slots'] ==
            [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, 237, 256]] + [[0] * 12 for _ in range(5)], 'Owner SCT slots differ')
    # The original header's MP60 is intentionally not a runtime cost source (current cost70).
    original = ref['effect']
    ina = parse_ina_bytes(sources['data/sprite/ef256.ina'])
    require(ina == original['ina'] and ina['enabled'] == [1] + [0] * 7 and
            ina['names'][0] == 'ef556' and ina['banks'][0] == 0, 'Complete INA/alias differs')
    action = ina['actions'][0]
    require(len(ina['actions']) == 1 and action['id'] == 0 and len(action['steps']) == 16, 'Effect action differs')
    require(all(s['events'] == [-1] * 5 and s['layers'][0]['flags'] == 32 and
                all(resolve(ina, action, s, 0, d) == (i, False) for d in range(8))
                for i, s in enumerate(action['steps'])), 'Enabled layer references differ')
    frames = decode_marked_an(sources['data/sprite/ef556.an'], max_frames=16, max_pixels=204254)['frames']
    require([{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')} for f in frames] == original['frames'] and
            len(frames) == 16 and sum(len(f['pixels']) for f in frames) == 204254, 'Original AN pixels differ')
    effect = dict(resource='ef256', an_resource='ef556', script='spl292', format='marked_rgb565',
                  active=1, trigger=1, attach=2, **{'pass': 1}, action=0, direction=0,
                  offset=[0, 0], posture=1, motion=0, ticks_per_step=2, completion_step=15,
                  creation_sound=237, steps=[dict(frame=i, flags=32, visible=True) for i in range(16)],
                  frames=[{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in frames])
    caster = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    action3 = next(a for a in caster['actions'] if a['id'] == 3)
    require(action3 == ref['caster']['action3'] and len(action3['steps']) == 20 and
            all(s['events'] == [-1] * 5 for s in action3['steps']), 'Caster action3 differs')
    require([duration_ms('player', i) for i in range(20)] == ref['caster']['step_ms'] == CASTER['step_ms'], 'Caster timing differs')
    raw = sources['data/effect/0237.wav']
    with wave.open(io.BytesIO(raw)) as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes(), wav.getcomptype()) ==
                (22050, 2, 2, 17640, 'NONE'), 'Sound237 PCM metadata differs')
    sound = dict(id=237, file='0237.wav', sha256=sha(raw), sample_rate=22050, channels=2, sample_width=2, sample_frames=17640)
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256={n: ref['source_sha256'][n] for n in INPUTS}, effect=effect,
                creation_count=2, caster={**CASTER, 'step_ms': list(CASTER['step_ms'])}, sound=sound), {'0237.wav': raw}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated T967 pinned original resources. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.OWNER_SPEED_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_owner_speed_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t967'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var/t967')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output overlaps source')
    pack, files = build_pack(client_root, profile=profile)
    files['owner-speed-assets.js'] = javascript(pack).encode()
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], output_sha256={n: sha(b) for n, b in files.items()},
                    metadata=dict(script=ref['scripts']['spl292'], effect=ref['effect'], caster=ref['caster'],
                                  sound=ref['sound'], skill28_row=ref['skill28_row']))
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.owner-speed-', dir=output_dir.parent))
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
    pack = build_owner_speed_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=len(pack['effect']['frames']),
                          pixels=sum(len(f['pixels']) for f in pack['effect']['frames']), output=str(args.output_dir.resolve()))))
