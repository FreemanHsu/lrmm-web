#!/usr/bin/env python3
"""Fixed owner10/lv1 original presentation; fresh local var output only."""
import argparse
import io
import json
from pathlib import Path
import shutil
import tempfile
import wave
from build_pet_target_assets import require, sha, crypt, TABLE
from build_pet_family_assets import resource_pack
from ina import parse_ina_bytes, duration_ms
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'owner10lv1-ef060-random061-063-v1'
EVIDENCE = ROOT / 'docs/evidence/t957-bind-presentation/source.json'
EVIDENCE_SHA256 = '21a73b41114fb638a6d7a445453e748623746c0bdd0b6376bd5ca794300ac4bb'
SCRIPTS = ('spl190', 'spl200', 'spl201', 'spl202')
RESOURCES = ('ef060', 'ef061', 'ef062', 'ef063')
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct') + tuple(
    f'data/script/{n}.sct' for n in SCRIPTS) + tuple(
    f'data/sprite/{n}.{ext}' for n in RESOURCES for ext in ('an', 'ina')) + (
    'data/effect/0098.wav', 'data/sprite/hg000.ina')
FILES = ('0098.wav', 'owner-bind-assets.js', 'manifest.json')
CASTER = dict(type=0, action=3, step_ms=[50, 25] * 10)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T957 evidence SHA256 differs')
    return json.loads(raw)


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported owner bind profile')
    ref = evidence()
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    def plaintext(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    require([r for r in plaintext('skillinfo').splitlines() if r.startswith('10\t')] == [ref['skill10_row']], 'Skill10 mapping differs')
    require('87\t98' in plaintext('Sound').splitlines(), 'Sound98 mapping differs')
    for script, resource in zip(SCRIPTS, range(60, 64)):
        sound = 98
        text = plaintext(script)
        slots = list(map(list, zip(*[list(map(int, r.split())) for r in text.splitlines()[1:13]])))
        require(text == ref['scripts'][script]['plaintext'] and slots == ref['scripts'][script]['slots'] ==
                [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, sound, resource]] + [[0] * 12 for _ in range(5)], 'Owner SCT slots differ')
    # Pure bounded original AN/INA decoder; no pet business receipt or actor wrapper.
    effects = {}
    for key, script in zip(RESOURCES, SCRIPTS):
        original = ref['effects'][key]
        effect = resource_pack(sources, key, original)
        require(effect['steps'] == original['steps'] and effect['completion_step'] == 47,
                'T957 steps differ')
        effect.update(script=script, active=1, trigger=1, attach=2, **{'pass': 1},
                      direction=0, offset=[0, 0], posture=1, motion=0, creation_sound=98)
        effects[key] = effect
    ina = parse_ina_bytes(sources['data/sprite/hg000.ina'])
    action = next(a for a in ina['actions'] if a['id'] == 3)
    require({k: v for k, v in ina.items() if k != 'actions'} == ref['caster']['header'] and
            action == ref['caster']['action3'] and len(action['steps']) == 20 and
            all(s['events'] == [-1] * 5 for s in action['steps']), 'Caster action3 differs')
    require([duration_ms('player', i) for i in range(20)] == ref['caster']['step_ms'] == CASTER['step_ms'],
            'Caster timing differs')
    raw = sources['data/effect/0098.wav']
    with wave.open(io.BytesIO(raw)) as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes(), wav.getcomptype()) ==
                (22050, 2, 2, 37703, 'NONE'), 'Sound98 PCM metadata differs')
    sound = dict(id=98, file='0098.wav', sha256=sha(raw), sample_rate=22050, channels=2, sample_width=2, sample_frames=37703)
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256={n: ref['source_sha256'][n] for n in INPUTS}, effects=effects,
                base='ef060', random_extras=['ef061', 'ef062', 'ef063'],
                caster=CASTER.copy(), sounds={'98': sound}), {'0098.wav': raw}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated fixed T958 original resources; local compatibility only. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.OWNER_BIND_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_owner_bind_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var/t958-assets'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var/t958-assets')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output overlaps source')
    pack, files = build_pack(client_root, profile=profile)
    files['owner-bind-assets.js'] = javascript(pack).encode()
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], output_sha256={n: sha(b) for n, b in files.items()},
                    metadata=dict(scripts={k: ref['scripts'][k] for k in SCRIPTS},
                                  effects={k: {**ref['effects'][k], 'script': pack['effects'][k]['script']} for k in pack['effects']},
                                  caster=CASTER, sound98=ref['sounds']['98'], skill10_row=ref['skill10_row']))
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.owner-bind-', dir=output_dir.parent))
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
    pack = build_owner_bind_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects'].values()),
                          pixels=sum(len(f['pixels']) for e in pack['effects'].values() for f in e['frames']), output=str(args.output_dir.resolve()))))
