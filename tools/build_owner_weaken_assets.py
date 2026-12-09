#!/usr/bin/env python3
"""Fixed owner9/lv1 original presentation; fresh local var output only."""
import argparse
import io
import json
from pathlib import Path
import shutil
import tempfile
import wave
from build_pet_target_assets import effect_pack, evidence as pixel_evidence, require, sha, crypt, TABLE
ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'owner9lv1-ef090-ef091-v1'
EVIDENCE = ROOT / 'docs/evidence/t955-weaken-presentation/source.json'
EVIDENCE_SHA256 = '9453fd5581db2e2af3b74ae6442168a0e1721d6e96b9223bb089bed47a1f7cad'
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/Sound.sct',
          'data/script/spl180.sct', 'data/script/spl185.sct',
          'data/sprite/ef090.an', 'data/sprite/ef090.ina',
          'data/sprite/ef091.an', 'data/sprite/ef091.ina', 'data/effect/0097.wav')
FILES = ('0097.wav', 'owner-weaken-assets.js', 'manifest.json')
CASTER = dict(type=0, action=3, step_ms=[50, 25] * 10)


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T955 evidence SHA256 differs')
    return json.loads(raw)


def build_pack(client_root, *, profile=PROFILE):
    require(profile == PROFILE, 'Unsupported owner weaken profile')
    ref = evidence()
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    def plaintext(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    require([r for r in plaintext('skillinfo').splitlines() if r.startswith('9\t')] == [ref['skill9_row']], 'Skill9 mapping differs')
    require('86\t97' in plaintext('Sound').splitlines(), 'Sound97 mapping differs')
    for script, sound, resource in [('spl180', 97, 90), ('spl185', 0, 91)]:
        text = plaintext(script)
        slots = list(map(list, zip(*[list(map(int, r.split())) for r in text.splitlines()[1:13]])))
        require(text == ref['scripts'][script]['plaintext'] and slots == ref['scripts'][script]['slots'] ==
                [[1, 1, 2, 0, 1, 0, 2, 0, 1, 0, sound, resource]] + [[0] * 12 for _ in range(5)], 'Owner SCT slots differ')
    # Reuse the fixed decoder, never the pet receipt or actor wrapper.
    pixel_ref = pixel_evidence()
    require(ref['reused_t904_evidence_sha256'] == sha((ROOT / 'docs/evidence/t904-pet20-presentation/source.json').read_bytes()), 'Pixel evidence differs')
    effects = {}
    for key, script in [('ef090', 'spl180'), ('ef091', 'spl185')]:
        effect = effect_pack(sources, key, pixel_ref['effects'][key])
        require(effect['steps'] == ref['effects'][key]['steps'], 'T955 steps differ')
        require(pixel_ref['effects'][key]['frames'] == ref['effects'][key]['original_frame_proofs'], 'T955 pixel proofs differ')
        effect['script'] = script  # T955 comparison label spl061 is not owner9's script.
        effects[key] = effect
    raw = sources['data/effect/0097.wav']
    with wave.open(io.BytesIO(raw)) as wav:
        require((wav.getframerate(), wav.getnchannels(), wav.getsampwidth(), wav.getnframes(), wav.getcomptype()) ==
                (22050, 2, 2, 52754, 'NONE'), 'Sound97 PCM metadata differs')
    sound = dict(id=97, file='0097.wav', sha256=sha(raw), sample_rate=22050, channels=2, sample_width=2, sample_frames=52754)
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256={n: ref['source_sha256'][n] for n in INPUTS}, effects=effects,
                caster=CASTER.copy(), sounds={'97': sound}), {'0097.wav': raw}


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated fixed T956 original resources; local compatibility only. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.OWNER_WEAKEN_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_owner_weaken_assets(client_root, output_dir, *, profile=PROFILE):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir)
    require(not output_dir.is_symlink(), 'Output must not be a symlink')
    output_dir = output_dir.resolve()
    allowed = ROOT / 'var'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output overlaps source')
    pack, files = build_pack(client_root, profile=profile)
    files['owner-weaken-assets.js'] = javascript(pack).encode()
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], output_sha256={n: sha(b) for n, b in files.items()},
                    metadata=dict(scripts={k: ref['scripts'][k] for k in ('spl180', 'spl185')},
                                  effects={k: {**ref['effects'][k], 'script': pack['effects'][k]['script']} for k in pack['effects']},
                                  caster=CASTER, sound97=ref['sounds']['97'], skill9_row=ref['skill9_row']))
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.owner-weaken-', dir=output_dir.parent))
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
    pack = build_owner_weaken_assets(args.client_root, args.output_dir)
    print(json.dumps(dict(profile=pack['profile'], frames=sum(len(e['frames']) for e in pack['effects'].values()),
                          pixels=sum(len(f['pixels']) for e in pack['effects'].values() for f in e['frames']), output=str(args.output_dir.resolve()))))
