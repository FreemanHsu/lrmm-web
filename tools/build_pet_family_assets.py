#!/usr/bin/env python3
"""Build fixed T920 pet15/21 assets offline; explicit fresh output or cache publication."""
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
from build_pet_target_assets import decode_ordinary_an, require, sha, validate_references
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes, resolve
from protocol import TABLE, crypt

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'pet15-21-levels3-7-original-v1'
EVIDENCE = ROOT / 'docs/evidence/t920-pet15-21-presentation/source.json'
EVIDENCE_SHA256 = 'c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b'
SCRIPTS = ('spl012', 'spl016', 'spl072', 'spl076') + tuple(f'spl{n}' for n in range(200, 206)) + ('etcspl007',)
RESOURCES = ('ef160', 'ef161', 'ef170', 'ef171', 'ef070', 'ef080',
             'ef061', 'ef062', 'ef063', 'ef071', 'ef072', 'ef073', 'ef308')
ACTORS = {327: ('mh160', 10), 341: ('mh180', 12), 2034: ('mh735', 20), 2035: ('mh731', 17)}
SOUNDS = {92: 15126, 93: 19784, 98: 37703, 189: 9565}
INPUTS = ('MixMaster.exe', 'data/script/skillinfo.sct', 'data/script/monster.sct', 'data/script/Sound.sct') + tuple(
    f'data/script/{n}.sct' for n in SCRIPTS) + tuple(
    f'data/sprite/{n}.{ext}' for n in RESOURCES + tuple(a[0] for a in ACTORS.values())
    for ext in ('an', 'ina')) + tuple(f'data/effect/{n:04}.wav' for n in SOUNDS)
FILES = tuple(f'{n:04}.wav' for n in SOUNDS) + ('manifest.json', 'pet-family-assets.js')


def evidence():
    raw = EVIDENCE.read_bytes()
    require(sha(raw) == EVIDENCE_SHA256, 'T920 evidence SHA256 differs')
    return json.loads(raw)


def validate_scripts(sources, ref):
    def text(name):
        return crypt(sources[f'data/script/{name}.sct'], 123, TABLE[500]).decode('gb18030')
    expected = {'spl012': [(0, 1, 0, 92, 160), (1, 2, 1, 93, 161)],
                'spl016': [(0, 1, 0, 92, 170), (1, 2, 1, 93, 171)],
                'spl072': [(0, 1, 0, 98, 70)], 'spl076': [(0, 1, 0, 98, 80)],
                'etcspl007': [(0, 1, 0, 0, 308)]}
    expected.update({f'spl{n}': [(0, 1, 0, 98, 61 + n - 200)] for n in range(200, 203)})
    expected.update({f'spl{n}': [(0, 1, 0, 98, 71 + n - 203)] for n in range(203, 206)})
    scripts = {}
    for name in SCRIPTS:
        plaintext = text(name)
        rows = [list(map(int, row.split())) for row in plaintext.splitlines()[1:13]]
        require(len(rows) == 12 and all(len(r) == 6 for r in rows), 'SCT slot layout differs')
        slots = [list(v) for v in zip(*rows)]
        want = [[0] * 12 for _ in range(6)]
        for index, trigger, action, sound, resource in expected[name]:
            want[index] = [1, trigger, 2, 0, 1, action, 2, 0, 1, 0, sound, resource]
        require(plaintext == ref['scripts'][name]['plaintext'] and slots == ref['scripts'][name]['slots'] == want,
                'SCT family mapping differs')
        scripts[name] = slots
    require([r for r in text('skillinfo').splitlines() if r.split('\t')[0] in ('15', '21')]
            == ref['skill_rows'], 'Skill mapping differs')
    require([r for r in text('monster').splitlines() if r.split('\t')[0] in tuple(map(str, ACTORS))]
            == ref['monster_rows'], 'Actor SCT mapping differs')
    sound_rows = [list(map(int, r.split())) for r in text('Sound').splitlines()
                  if len(r.split()) == 2 and int(r.split()[1]) in SOUNDS]
    require(sound_rows == ref['sound_rows'] and {r[1] for r in sound_rows} == set(SOUNDS), 'Sound SCT differs')
    return scripts


def resource_pack(sources, resource, ref):
    ina = parse_ina_bytes(sources[f'data/sprite/{resource}.ina'])
    require(ina == ref['ina'], 'Complete effect INA differs from T920')
    require(ina['enabled'] == [1] + [0] * 7 and ina['banks'][0] == 0, 'Unsupported effect layers')
    ordinary = resource == 'ef308'
    raw = sources[f'data/sprite/{resource}.an']
    frames = decode_ordinary_an(raw) if ordinary else decode_marked_an(
        raw, max_frames=len(ref['frames']), max_pixels=ref['pixels'])['frames']
    summaries = []
    for frame in frames:
        summary = {k: v for k, v in frame.items() if k not in ('pixels', 'record_stream')}
        if ordinary:
            summary['pixels'] = len(frame['pixels'])
        summaries.append(summary)
    require(summaries == ref['frames'], 'AN frame layout/pixel digest differs')
    require(sum(len(f['pixels']) for f in frames) == ref['pixels'], 'AN pixel count differs')
    require(ref['format'] == ('ordinary-rgb555' if ordinary else 'marked-rgb565'), 'AN format differs')
    if not ordinary:
        require(dict(Counter(str(p[2]) for f in frames for p in f['pixels'])) == ref['keep_counts'], 'Marked keep counts differ')
    validate_references(ina, len(frames), 0)
    action_id = 1 if resource in ('ef161', 'ef171') else 0
    action = next(a for a in ina['actions'] if a['id'] == action_id)
    require(all(s['events'] == [-1] * 5 for s in action['steps']), 'Unexpected effect sound events')
    steps = [dict(frame=s['layers'][0]['frame'], flags=s['layers'][0]['flags'],
                  visible=(s['layers'][0]['flags'] & 0xf0) > 0x10) for s in action['steps']]
    return dict(resource=resource, format='ordinary_rgb555' if ordinary else 'marked_rgb565',
                frames=[{k: f[k] for k in ('x', 'y', 'width', 'height', 'pixels')} for f in frames],
                steps=steps, action=action_id, ticks_per_step=2, completion_step=len(steps) - 1)


def family_pack(scripts, resources):
    def slot(script, index=0):
        active, trigger, attach, motion, pass_, action, ticks, direction, posture, offset, sound, number = scripts[script][index]
        resource = f'ef{number:03}'
        require(active == 1 and resource in resources and resources[resource]['action'] == action, 'Slot resource/action differs')
        require(offset == 0, 'Unsupported slot offset')
        # Native completion tries trigger+1; expose only an actual active matching slot.
        successor = trigger + 1 if any(s[0] == 1 and s[1] == trigger + 1 for s in scripts[script]) else None
        return dict(resource=resource, script=script, slot=index, trigger=trigger, active=active, attach=attach,
                    **{'pass': pass_}, motion=motion, posture=posture, direction=direction, action=action,
                    offset=[0, 0], ticks_per_step=ticks, completion_step=resources[resource]['completion_step'],
                    creation_sound=sound, successor_trigger=successor)
    families = {}
    for skill, level, script, extras in ((15, 3, 'spl012', ()), (15, 7, 'spl016', ()),
                                         (21, 3, 'spl072', (203, 204, 205)), (21, 7, 'spl076', (200, 201, 202))):
        families[f'{skill}:{level}'] = dict(skill=skill, level=level, base=slot(script),
            successor=slot(script, 1) if skill == 15 else None,
            random_extras=[slot(f'spl{n}') for n in extras], resisted_extra=slot('etcspl007'))
    return families


def actor_pack(sources, resource, ref):
    sprite, count = ACTORS[resource]
    ina = parse_ina_bytes(sources[f'data/sprite/{sprite}.ina'])
    require({k: v for k, v in ina.items() if k != 'actions'} == ref['ina_header'], 'Actor INA header differs')
    require(ref['sprite'] == sprite and ref['layer'] == 0 and ina['enabled'] == [1] + [0] * 7
            and ina['directions'] == 8, 'Actor layer/directions differ')
    action = next(a for a in ina['actions'] if a['id'] == 3)
    require(action == ref['action3'] and len(action['steps']) == count, 'Actor action3 differs')
    frame_count, = struct.unpack_from('<I', sources[f'data/sprite/{sprite}.an'])
    validate_references(ina, frame_count, 0)
    directions = [[[f, bool(m)] for f, m in (resolve(ina, action, s, 0, d) for s in action['steps'])] for d in range(8)]
    require(directions == ref['resolved'], 'Actor direction references differ')
    events = [dict(step=i, id=s['events'][0]) for i, s in enumerate(action['steps']) if s['events'][0] >= 0]
    require(events == ([dict(step=6, id=189)] if resource == 327 else []), 'Actor sound events differ')
    return dict(resource=resource, sprite=sprite, layer=0, action=3, ticks_per_step=2,
                step_count=count, sound_events=events, direction_frames=directions)


def build_pack(client_root):
    ref = evidence()
    require(set(ref['source_sha256']) == set(INPUTS) and len(INPUTS) == 53, 'T920 source inventory differs')
    sources = {}
    for name in INPUTS:
        raw = (Path(client_root) / name).read_bytes()
        require(sha(raw) == ref['source_sha256'][name], name + ' SHA256 differs')
        sources[name] = raw
    scripts = validate_scripts(sources, ref)
    resources = {n: resource_pack(sources, n, ref['effects'][n]) for n in RESOURCES}
    actors = {str(n): actor_pack(sources, n, ref['actors'][str(n)]) for n in ACTORS}
    sounds, files = {}, {}
    for n, frames in SOUNDS.items():
        name = f'{n:04}.wav'
        raw = sources[f'data/effect/{name}']
        with wave.open(io.BytesIO(raw)) as wav:
            require((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth(), wav.getcomptype())
                    == (22050, frames, 2, 2, 'NONE'), 'Original PCM metadata differs')
            pcm = wav.readframes(frames)
            require(dict(rate=22050, frames=frames, channels=2, width=2, pcm_sha256=sha(pcm)) == ref['sounds'][str(n)]
                    and len(pcm) == frames * 4, 'Original PCM digest differs')
        sounds[str(n)] = dict(id=n, file=name, sha256=sha(raw), sample_rate=22050,
                             channels=2, sample_width=2, sample_frames=frames)
        files[name] = raw
    return dict(schema_version=1, profile=PROFILE, tick_ms=25, evidence_sha256=EVIDENCE_SHA256,
                source_sha256=ref['source_sha256'], resources=resources, families=family_pack(scripts, resources),
                actors=actors, sounds=sounds), files


def javascript(pack):
    payload = json.dumps(pack, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Generated by tools/build_pet_family_assets.py; fixed T920 original resources. */\n'
            '(function(root){"use strict";const pack=' + payload + ';\nroot.PET_FAMILY_ASSETS=pack;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=pack;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_pet_family_assets(client_root, output_dir):
    client_root, output_dir = Path(client_root).resolve(), Path(output_dir).absolute()
    require(not any(p.is_symlink() for p in (output_dir, *output_dir.parents)), 'Output must not use symlinks')
    output_dir = output_dir.resolve()
    allowed = ROOT.resolve() / 'var'
    require(output_dir.is_relative_to(allowed) and output_dir != allowed, 'Output must be below this checkout var')
    require(not output_dir.exists(), 'Isolated output must be new')
    require(not output_dir.is_relative_to(client_root) and not client_root.is_relative_to(output_dir), 'Output must not overlap read-only source')
    pack, files = build_pack(client_root)
    files = dict(files)
    files['pet-family-assets.js'] = javascript(pack).encode('utf-8')
    ref = evidence()
    manifest = dict(schema_version=1, profile=PROFILE, evidence_sha256=EVIDENCE_SHA256,
                    source_sha256=pack['source_sha256'], output_sha256={n: sha(b) for n, b in files.items()},
                    metadata={k: ref[k] for k in ('scripts', 'effects', 'actors', 'sounds', 'skill_rows', 'monster_rows', 'sound_rows')})
    files['manifest.json'] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.pet-family-', dir=output_dir.parent))
    try:
        for name in FILES:
            (stage / name).write_bytes(files[name])
        require(not output_dir.exists(), 'Output appeared during build')
        stage.rename(output_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return pack


def build_pet_family_cache(client_root):
    """Validate a fresh isolated pack before publishing the six fixed cache files."""
    cache = ROOT / 'web/pet-family'
    client = Path(client_root).resolve()

    def check_destination():
        require(not any(p.is_symlink() for p in (ROOT / 'var', ROOT / 'web', cache)),
                'Cache paths must not be symlinks')
        require(not cache.is_relative_to(client) and not client.is_relative_to(cache),
                'Cache must not overlap read-only source')
        if cache.exists():
            require(cache.is_dir() and all(p.name in FILES and p.is_file() and not p.is_symlink()
                    for p in cache.iterdir()), 'Unexpected cache entry')

    check_destination()
    (ROOT / 'var').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pet-family-rebuild-', dir=ROOT / 'var') as temporary:
        stage = Path(temporary) / 'pack'
        pack = build_pet_family_assets(client_root, stage)
        check_destination()
        cache.mkdir(parents=True, exist_ok=True)
        # Fixed source pins make this profile immutable. Publish the JS entry last.
        for name in FILES:
            (stage / name).replace(cache / name)
    return pack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument('--output', type=Path)
    output.add_argument('--cache', action='store_true', help='Rebuild this checkout web/pet-family after full validation')
    args = parser.parse_args()
    pack = build_pet_family_cache(args.client_root) if args.cache else build_pet_family_assets(args.client_root, args.output)
    destination = ROOT / 'web/pet-family' if args.cache else args.output.resolve()
    print(json.dumps(dict(profile=pack['profile'], source_files=len(pack['source_sha256']),
        families=len(pack['families']), resources=len(pack['resources']), actors=len(pack['actors']), sounds=len(pack['sounds']),
        frames=sum(len(r['frames']) for r in pack['resources'].values()),
        pixels=sum(len(f['pixels']) for r in pack['resources'].values() for f in r['frames']), output=str(destination))))


if __name__ == '__main__':
    main()
