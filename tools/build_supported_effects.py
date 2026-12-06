"""Publish only the verified es017 RGB565 contribution cache for the browser."""
import json
from pathlib import Path
from build_effect import build_effect, OUTPUT_ROOT
from decode import CLIENT, OUT


def build():
    output = OUTPUT_ROOT / 'es017'
    manifest = build_effect(CLIENT, output)
    pixels = json.loads((output / 'pixels.json').read_text())
    runtime = {'profile': manifest['profile'], 'source_sha256': manifest['source_sha256'],
               'tick_ms': 25, 'timing_basis': 'T010 original EXE 40Hz scene-update call chain; not a new native runtime sample',
               'steps': [step['frame'] for step in manifest['timeline']['steps']],
               'offset': manifest['draw']['logical_offset'], 'after_actor': None,
               'frames': [{key: frame[key] for key in ('x', 'y', 'width', 'height', 'pixels')}
                          for frame in pixels['frames']],
               'limits': ['RGB565 semantics only', 'other effects unsupported', 'complete pose/status protocol not yet mapped']}
    (OUT / 'effect-assets.js').write_text('window.LRMM_EFFECTS=' + json.dumps({'17': runtime}, separators=(',', ':')) + ';\n')
    return runtime


if __name__ == '__main__':
    pack = build()
    print(json.dumps({'effect': 17, 'frames': len(pack['frames']), 'steps': len(pack['steps']), 'tick_ms': pack['tick_ms']}))
