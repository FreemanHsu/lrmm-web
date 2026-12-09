#!/usr/bin/env python3
"""Audit a serialized T921 pack against pinned T920 metadata; stdout only."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import wave

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE_SHA = 'c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(directory):
    evidence_raw = (ROOT / 'docs/evidence/t920-pet15-21-presentation/source.json').read_bytes()
    assert sha(evidence_raw) == EVIDENCE_SHA
    evidence = json.loads(evidence_raw)
    raw = (directory / 'pet-family-assets.js').read_text()
    pack = json.loads(raw.split('const pack=', 1)[1].split(';\nroot.PET_FAMILY_ASSETS=pack;', 1)[0])
    manifest = json.loads((directory / 'manifest.json').read_bytes())
    assert pack['evidence_sha256'] == manifest['evidence_sha256'] == EVIDENCE_SHA
    assert pack['source_sha256'] == manifest['source_sha256'] == evidence['source_sha256']
    assert len(pack['source_sha256']) == 53
    assert set(pack['resources']) == set(evidence['effects'])
    assert set(pack['actors']) == set(evidence['actors'])
    assert set(pack['sounds']) == set(evidence['sounds'])
    assert set(pack['families']) == {'15:3', '15:7', '21:3', '21:7'}
    for key, value in manifest['metadata'].items():
        assert value == evidence[key]
    files = {p.name: dict(bytes=p.stat().st_size, sha256=sha(p.read_bytes())) for p in directory.iterdir()}
    assert set(files) == {'manifest.json', 'pet-family-assets.js', '0092.wav', '0093.wav', '0098.wav', '0189.wav'}
    for name, digest in manifest['output_sha256'].items():
        assert files[name]['sha256'] == digest
    resources = {}
    for name, resource in pack['resources'].items():
        ref = evidence['effects'][name]
        ordinary = name == 'ef308'
        assert resource['format'] == ('ordinary_rgb555' if ordinary else 'marked_rgb565')
        assert len(resource['frames']) == len(ref['frames'])
        fmt, field = ('<HHH', 'decoded_xy_rgb555_sha256') if ordinary else ('<HHBH', 'decoded_xy_keep_rgb555_sha256')
        for frame, expected in zip(resource['frames'], ref['frames']):
            assert all(frame[k] == expected[k] for k in ('x', 'y', 'width', 'height'))
            assert sha(b''.join(struct.pack(fmt, *p) for p in frame['pixels'])) == expected[field]
        action = next(a for a in ref['ina']['actions'] if a['id'] == resource['action'])
        assert resource['steps'] == [dict(frame=s['layers'][0]['frame'], flags=s['layers'][0]['flags'],
            visible=(s['layers'][0]['flags'] & 0xf0) > 0x10) for s in action['steps']]
        first = next(i for i, s in enumerate(resource['steps']) if s['visible'] and resource['frames'][s['frame']]['pixels'])
        pixels = sum(len(f['pixels']) for f in resource['frames'])
        assert pixels == ref['pixels']
        resources[name] = dict(format=resource['format'], frames=len(resource['frames']), pixel_hashes_checked=len(resource['frames']),
            pixels=pixels, action=resource['action'], steps=len(resource['steps']), first_visible_tick=first * 2,
            completion_tick=resource['completion_step'] * 2)
    actors = {}
    for key, actor in pack['actors'].items():
        ref = evidence['actors'][key]
        assert actor['direction_frames'] == ref['resolved']
        assert actor['sound_events'] == [dict(step=i, id=s['events'][0]) for i, s in enumerate(ref['action3']['steps']) if s['events'][0] >= 0]
        actors[key] = dict(sprite=actor['sprite'], directions=len(actor['direction_frames']), steps=actor['step_count'],
            references_checked=sum(len(d) for d in actor['direction_frames']), sound_events=actor['sound_events'])
    for key, sound in pack['sounds'].items():
        wav_raw = (directory / sound['file']).read_bytes()
        assert sha(wav_raw) == sound['sha256'] == pack['source_sha256']['data/effect/' + sound['file']]
        with wave.open(io.BytesIO(wav_raw)) as wav:
            pcm = wav.readframes(wav.getnframes())
            assert wav.getcomptype() == 'NONE'
            assert dict(rate=wav.getframerate(), frames=wav.getnframes(), channels=wav.getnchannels(),
                        width=wav.getsampwidth(), pcm_sha256=sha(pcm)) == evidence['sounds'][key]
    return dict(task='T921', baseline='d8f702cc', pack_path=str(directory.resolve()), evidence_sha256=EVIDENCE_SHA,
        serialized_audit='passed',
        artifact_code_sha256={name: sha((ROOT / name).read_bytes()) for name in
            ('tools/build_pet_family_assets.py', 'tests/unit/test_pet_family_assets.py')},
        resources=resources, actors=actors, sounds=pack['sounds'], families=pack['families'], files=files,
        total_frames=sum(r['frames'] for r in resources.values()), total_pixels=sum(r['pixels'] for r in resources.values()),
        live_verified=False, windows_playback_verified=False, product_published=False,
        limitations=['Windows visual/audio phase and mixer not verified', 'Target species action2 and audio not implemented by this builder',
                     'Live 0/1/14 and economy/recovery outside this offline task', 'Browser/product integration is root-owned and not performed'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', type=Path, required=True)
    print(json.dumps(verify(parser.parse_args().pack), ensure_ascii=False, indent=2) + '\n', end='')
