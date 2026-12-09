#!/usr/bin/env python3
"""Fixed owner5/lv7 original presentation; fresh local var output only."""
import argparse
import io
import json
from pathlib import Path
import shutil
import tempfile
import wave
from build_pet_target_assets import require, sha, crypt, TABLE
from fireball_effect import decode_marked_an
from build_pet_target_assets import validate_references
from ina import parse_ina_bytes, duration_ms
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'owner5lv7-spl146-ef230-v1'
EVIDENCE = ROOT / 'docs/evidence/t993-snatcher-presentation/source.json'
EVIDENCE_SHA256 = 'db799a65d9f059417507e72106c9cd5a6e6832817c021f31b6770e2bc140853d'
SCRIPTS = ('spl146',)
RESOURCES = ('ef230',)
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct') + tuple(
    f'data/script/{n}.sct' for n in SCRIPTS) + tuple(
    f'data/sprite/{n}.{ext}' for n in RESOURCES for ext in ('an', 'ina')) + (
    'data/effect/0094.wav', 'data/sprite/hg000.ina')
FILES = ('0094.wav', 'owner-snatcher-assets.js', 'manifest.json')
CASTER = dict(type=0, action=3, step_ms=[50, 25] * 10)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T993 evidence SHA256 differs')
    return json.loads(raw)


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported owner snatcher profile')
    ref = evidence()
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    def plaintext(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    require([r for r in plaintext('skillinfo').splitlines() if r.startswith('5\t')] == [ref['skill5_row']], 'Skill5 mapping differs')
    require('83\t94' in plaintext('Sound').splitlines(), 'Sound94 mapping differs')
    for script, resource in zip(SCRIPTS, (230,)):
        sound = 94
        text = plaintext(script)
        slots = list(map(list, zip(*[list(map(int, r.split())) for r in text.splitlines()[1:13]])))
        require(text == ref['scripts'][script]['plaintext'] and slots == ref['scripts'][script]['slots'] ==
                [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, sound, resource]] + [[0] * 12 for _ in range(5)], 'Owner SCT slots differ')
    # Compare every original sparse pixel digest, not an alpha conversion.
    original = ref['effects']['ef230']
    ina = parse_ina_bytes(sources['data/sprite/ef230.ina'])
    require(ina == original['ina'], 'Complete effect INA differs')
    frames = decode_marked_an(sources['data/sprite/ef230.an'], max_frames=19, max_pixels=123701)['frames']
    summaries = [{**{k: v for k, v in f.items() if k not in ('pixels', 'record_stream')},
                  'pixel_count': len(f['pixels'])} for f in frames]
    require(summaries == original['frames'] and sum(len(f['pixels']) for f in frames) == 123701,
            'AN frame layout/pixel digest differs')
    validate_references(ina, len(frames), 0)
    action = ina['actions'][0]
    require(action['id'] == 0 and len(action['steps']) == 38 and
            all(s['events'] == [-1] * 5 for s in action['steps']), 'Effect action differs')
    steps = [dict(frame=s['layers'][0]['frame'], flags=s['layers'][0]['flags'],
                  visible=(s['layers'][0]['flags'] & 0xf0) > 0x10) for s in action['steps']]
    require(steps == [{k: s[k] for k in ('frame', 'flags', 'visible')} for s in original['steps']] and
            original['completion_step'] == 37, 'Effect steps differ')
    effects = {'ef230': dict(resource='ef230', script='spl146', format='marked_rgb565',
        active=1, trigger=1, attach=2, **{'pass': 1}, action=0, direction=0, offset=[0, 0],
        posture=1, motion=0, ticks_per_step=2, completion_step=37, creation_sound=94,
        steps=steps, frames=[{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in frames])}
    caster_ina = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    caster_action = next(a for a in caster_ina['actions'] if a['id'] == 3)
    require(caster_action == ref['caster_type0']['ina_action'] and len(caster_action['steps']) == 20 and
            all(s['events'] == [-1] * 5 for s in caster_action['steps']), 'Caster action3 differs')
    require([duration_ms('player', i) for i in range(20)] == CASTER['step_ms'] and
            sum(CASTER['step_ms']) == ref['caster_type0']['total_ms'] == 750, 'Caster timing differs')
    raw = sources['data/effect/0094.wav']
    with wave.open(io.BytesIO(raw)) as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes(), wav.getcomptype()) ==
                (22050, 2, 2, 40435, 'NONE'), 'Sound94 PCM metadata differs')
        require(sha(wav.readframes(wav.getnframes())) == ref['sounds']['94']['pcm_sha256'], 'Sound94 PCM digest differs')
    sound = dict(id=94, file='0094.wav', sha256=sha(raw), sample_rate=22050, channels=2, sample_width=2, sample_frames=40435)
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256={n: ref['source_sha256'][n] for n in INPUTS}, effects=effects,
                base='ef230',
                caster=CASTER.copy(), sounds={'94': sound}), {'0094.wav': raw}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated fixed T997 original resources; local compatibility only. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.OWNER_SNATCHER_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_owner_snatcher_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t997-assets'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var/t997-assets')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output overlaps source')
    pack, files = build_pack(client_root, profile=profile)
    files['owner-snatcher-assets.js'] = javascript(pack).encode()
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], output_sha256={n: sha(b) for n, b in files.items()},
                    metadata=dict(scripts={k: ref['scripts'][k] for k in SCRIPTS},
                                  effects={k: {**ref['effects'][k], 'script': pack['effects'][k]['script']} for k in pack['effects']},
                                  caster=CASTER, sound94=ref['sounds']['94'], skill5_row=ref['skill5_row']))
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.owner-snatcher-', dir=output_dir.parent))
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
    pack = build_owner_snatcher_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects'].values()),
                          pixels=sum(len(f['pixels']) for e in pack['effects'].values() for f in e['frames']), output=str(args.output_dir.resolve()))))
