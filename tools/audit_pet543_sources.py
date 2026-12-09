"""T929 finite read-only source audit; no gameplay pack publication."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
from collections import Counter
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import build_gameplay_assets as builder
from research_core_icons import an_frames
from fireball_effect import decode_marked_an

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
OUT = args.output.resolve()
if OUT.exists(): raise ValueError('Fresh audit output directory required')
OUT.mkdir(parents=True)
PINS = {
 'script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
 'sprite/mh124.ina': 'cb87af80fce0df873af6e07e958f2c5af6d54337afa636937718269cdad7d631',
 'sprite/mh124.an': '86ac134552d0df95119797f68424200d5383c89230310773e261160ef393c2e8',
 'sprite/mh248.an': 'ef7e70e3f1a797a002d2e0f4e8caf21dc0939c64607e667d2f8ad80a26ef374b',
}
for name, digest in PINS.items():
 assert builder.sha256(builder.ROOT / name) == digest, name
row = next(r for r in builder.rows('monster') if r[0] == '543')
ina = builder.parse_ina(builder.ROOT / 'sprite/mh124.ina')
ordinary = an_frames((builder.ROOT / 'sprite/mh124.an').read_bytes())
raw = (builder.ROOT / 'sprite/mh248.an').read_bytes()
count, = struct.unpack_from('<I', raw)
assert count == 340
pos = 4
marked = []
keeps = Counter()
# Finite audit: each complete, independently bounded frame goes through the
# existing marked parser as a one-frame container. No shared cap is changed.
for index in range(count):
 start = pos
 marker, = struct.unpack_from('<H', raw, pos)
 if marker == 0x7530:
  pos += 2
  marked.append(dict(index=index, source_offset=start, next_offset=pos, empty=True, pixels=0))
  continue
 marker, x, y, w, h, size = struct.unpack_from('<HhhHHI', raw, pos)
 assert marker == 0x7531
 pos += 14 + size
 assert pos <= len(raw)
 frame = decode_marked_an(struct.pack('<I', 1) + raw[start:pos], max_frames=1, max_pixels=1000000)['frames'][0]
 keeps.update(p[2] for p in frame['pixels'])
 marked.append(dict(index=index, source_offset=start, next_offset=pos,
                    x=x, y=y, width=w, height=h, pixels=len(frame['pixels']),
                    decoded_xy_keep_rgb555_sha256=frame['decoded_xy_keep_rgb555_sha256']))
assert pos == len(raw)
refs = []
for act in ina['actions']:
 for direction in range(8):
  for i, step in enumerate(act['steps']):
   for layer in (0, 1):
    rec = step['layers'][layer]
    visible = rec['frame'] >= 0 and rec['flags'] & 0xf0 > 0x10
    if not visible:
     assert rec['frame'] == -1 and rec['flags'] == 0
     refs.append(dict(action=act['id'], direction=direction, step=i, layer=layer, visible=False))
     continue
    # Independent bank computation, not builder.resolve.
    d = (direction + act['direction_offsets'][direction] + rec['rotation']) % 8
    mirror = d >= 5
    bank = 4 - d % 4 if mirror else d
    index = rec['frame'] + ina['strides'][layer] * bank
    assert 0 <= index < (len(ordinary) if layer == 0 else len(marked))
    refs.append(dict(action=act['id'], direction=direction, step=i, layer=layer,
                     visible=True, frame=index, mirror=mirror,
                     empty=(ordinary[index] is None) if layer == 0 else marked[index]['pixels'] == 0))
report = dict(scope='Read-only source audit only; unsupported mixed ordinary/marked actor; no actor output',
 source_sha256=PINS, monster_row=row, ina=ina,
 ordinary=dict(frames=len(ordinary), empty_frames=[i for i,f in enumerate(ordinary) if f is None]),
 marked=dict(frames=count, pixels=sum(f['pixels'] for f in marked), keep_counts=dict(sorted(keeps.items())), frame_audit=marked),
 references=refs,
 summary=dict(clips=48, steps=sum(len(a['steps']) for a in ina['actions'])*8,
  visible_layer_references=sum(r['visible'] for r in refs), hidden_layer_references=sum(not r['visible'] for r in refs),
  empty_layer_references=sum(r.get('empty',False) for r in refs)),
 limitations=['mixed ordinary/marked layers require destination-aware draw order',
 'action4 nonzero raw_aux placement unimplemented/unverified', 'INA sound175 unplayed',
 'generic timing is not original combat speed', 'no skill19 effects, live or Windows visual acceptance'])
(OUT / 'source-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('scope','source_sha256','summary')},ensure_ascii=False,indent=2))
print('marked',count,'pixels',report['marked']['pixels'],'keep',report['marked']['keep_counts'])
