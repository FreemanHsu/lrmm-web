"""T871 one real isolated build and independent output audit; no network/config."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import build_area_heal_assets as builder
from research_inventory import CLIENT


def snapshot():
    result = {}
    for name in builder.INPUTS:
        path = CLIENT.parent / name
        stat = path.stat()
        result[name] = dict(sha256=builder.sha(path.read_bytes()), bytes=stat.st_size,
                            mtime_ns=stat.st_mtime_ns, mode=stat.st_mode)
    return result


before = snapshot()
out = ROOT / 'var/t871/build-real'
pack = builder.build_area_heal_assets(CLIENT.parent, out)
after = snapshot()
assert before == after
ref = builder.evidence()
assert pack['source_sha256'] == ref['source_sha256']
assert {p.name for p in out.iterdir()} == set(builder.FILES)
manifest = json.loads((out / 'manifest.json').read_bytes())
output_hashes = {p.name: builder.sha(p.read_bytes()) for p in out.iterdir()}
for name, digest in manifest['output_sha256'].items():
    assert output_hashes[name] == digest
assert output_hashes['area-heal-assets.js'] == builder.sha(builder.javascript(pack).encode())
assert (out / '0095.wav').read_bytes() == (CLIENT.parent / 'data/effect/0095.wav').read_bytes()
expected_steps = [[i for i in range(15) for _ in range(2)],
                  [i for i in range(19) for _ in range(2)], [0] * 6 + [i for i in range(1, 6) for _ in range(5)]]
expected_completion = [29, 37, 30]
audited = []
for i, e in enumerate(pack['effects']):
    assert [s['frame'] for s in e['steps']] == expected_steps[i]
    assert all(s['flags'] == 32 and s['visible'] and s['events'] == [-1] * 5 for s in e['steps'])
    assert e['completion_step'] == expected_completion[i]
    assert e['ticks_per_step'] == 2 and e['timer_calls_per_tick'] == (2 if i == 2 else 1)
    assert e['creation_sound'] == (0 if i == 2 else 95) and e['successor_trigger'] is None
    frame_hashes = []
    for frame, original in zip(e['frames'], ref['effects'][e['resource']]['frames']):
        h = hashlib.sha256()
        for pixel in frame['pixels']:
            h.update(struct.pack('<HHBH', *pixel))
        assert h.hexdigest() == original['decoded_xy_keep_rgb555_sha256']
        frame_hashes.append(h.hexdigest())
    assert frame_hashes == e['metadata']['decoded_frame_sha256']
    audited.append(dict(resource=e['resource'], frames=len(e['frames']),
                        frame_sha256=frame_hashes, metadata=e['metadata']))
result = dict(task='T871', offline_only=True, original_windows_playback_verified=False,
              evidence_sha256=builder.EVIDENCE_SHA256, source_before=before, source_after=after,
              sources_unchanged=before == after, output_directory='var/t871/build-real',
              output_sha256=output_hashes, effects=audited,
              total_frames=sum(x['frames'] for x in audited),
              total_pixels=sum(x['metadata']['recorded_pixels'] for x in audited),
              deterministic_serialization=True, manifest_hashes_verified=True,
              tools_sha256={name: builder.sha((ROOT / name).read_bytes()) for name in
                            ('tools/area_heal_effect.py', 'tools/build_area_heal_assets.py',
                             'tests/unit/test_area_heal_effect.py', 'var/t871/reproduce.py')})
(ROOT / 'var/t871/index.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps({k: result[k] for k in ('total_frames', 'total_pixels', 'sources_unchanged',
                                        'output_sha256')}, indent=2))
