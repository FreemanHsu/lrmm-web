#!/usr/bin/env python3
"""T860 finite offline evidence/export; writes only beside this script.

No client execution, network, shared cache or production changes. ef810 only.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'var/t860'
OUT.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from protocol import crypt, TABLE
from ina import parse_ina_bytes
from fireball_effect import decode_marked_an, blend_rgb565
from research_effect_timing import PE
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from PIL import Image, ImageDraw

PINS = {
 'MixMaster.exe':'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
 'data/script/monster.sct':'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
 'data/sprite/ef810.ina':'c383533704d59106aea10dc4942859f022ca0949b234e0996271aa443573f37c',
 'data/sprite/ef810.an':'8742bd277f552ba3c5d004f73c21598eb5845444a9532f732f3bc735ed0b41b4',
}
WINDOWS = {
 'sct_effect_column8':(0x425ac2,0x425ae2),
 'constructor':(0x4178ff,0x417978),
 'entity_creation_resource':(0x41118b,0x4111e3),
 'entity_list_insert':(0x42d4ab,0x42d501),
 'effect_load_and_draw':(0x4174e0,0x41755b),
 'effect_before_body':(0x417600,0x41761d),
 'effect_tick':(0x417830,0x417896),
 'effect_reset':(0x417760,0x417797),
 'effect_destructor':(0x4176be,0x4176fc),
 'pose_setter':(0x416a70,0x416b1c),
 'resource_type9_switch':(0x45ae87,0x45ae9e),
 'resource_type9_format':(0x45aef8,0x45af03),
 'ina_action_step_gate':(0x45b870,0x45b8c3),
 'ina_visible_direction':(0x45b95b,0x45b99e),
 'marked_draw_branch':(0x45ba5c,0x45bab1),
 'rgb565_marked_setup':(0x45ac19,0x45ac62),
 'rgb565_marked_arithmetic':(0x4561b0,0x456274),
 'scene_40hz':(0x42f608,0x42f614),
 'period_ms':(0x44d740,0x44d750),
 'accumulated_tick':(0x44d780,0x44d7e0),
 'scene_update_dispatch':(0x47c8b9,0x47c8c0),
 'entity_tick_list':(0x478dd1,0x478dff),
 'visible_entity_collection':(0x478f10,0x478f76),
 'world_draw_dispatch':(0x475cdd,0x475d7d),
 'entity_shadow':(0x416e90,0x416ee5),
 'body_visibility_separate':(0x451340,0x451368),
}
sha = lambda b: hashlib.sha256(b).hexdigest()
def write(name, obj):
 (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def rgb(v):
 r,g,b=(v>>11)&31,(v>>5)&63,v&31
 return ((r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2))

client = Path(json.loads((ROOT/'config.local.json').read_text())['client_root'])
sources = {n:(client/n).read_bytes() for n in PINS}
assert {n:sha(b) for n,b in sources.items()} == PINS
rows = [r.split('\t') for r in crypt(sources['data/script/monster.sct'],123,TABLE[500]).decode('gb18030').splitlines()]
row = next(r for r in rows if r[0]=='422')
assert row[2]=='175' and row[8]=='810'
ina = parse_ina_bytes(sources['data/sprite/ef810.ina'])
assert ina['directions']==1 and ina['enabled']==[1,0,0,0,0,0,0,0]
assert ina['names'][0]=='ef810' and ina['strides']==[8,0,0,0,0,0,0,0] and ina['banks']==[0]*8
assert len(ina['actions'])==1 and ina['actions'][0]['id']==1
action=ina['actions'][0]
assert action['direction_offsets']==[0] and len(action['steps'])==6
for i,s in enumerate(action['steps']):
 assert s['events']==[-1]*5
 for j,l in enumerate(s['layers']):
  assert l['order']==[j] and l['rotation']==0 and l['raw_aux']==[0]*3
  assert l['frame']==(i if j==0 else -1) and l['flags']==(32 if j==0 else 0)
an=decode_marked_an(sources['data/sprite/ef810.an'],max_frames=8,max_pixels=31170)
assert len(an['frames'])==8 and sum(len(f['pixels']) for f in an['frames'])==31170
assert all(all(((c>>s)&31)+31*k//30<=31 for s in (10,5,0)) for f in an['frames'] for x,y,k,c in f['pixels'])
pe=PE(sources['MixMaster.exe']); dis=Cs(CS_ARCH_X86,CS_MODE_32)
assert pe.u32(0x45b72c+9*4)==0x45aef8
assert pe.read(0x51d2f0,10)==b'ef%03d.ina'
assert pe.u32(0x51ba88+8)==0x417830 and pe.u32(0x51ba88+0x14)==0x417600
assert pe.u32(0x51c154+8)==0x47c790
blocks={}
for name,(start,end) in WINDOWS.items():
 b=pe.read(start,end-start)
 blocks[name]={'start':hex(start),'end_exclusive':hex(end),'file_offset':pe.offset(start),'sha256':sha(b),'hex':b.hex(),
               'asm':[f'{i.address:08x} {i.mnemonic} {i.op_str}'.rstrip() for i in dis.disasm(b,start)]}
pack={'schema_version':1,'resource':422,'effect':810,'source':'ef810','action':1,'direction':0,
 'draw_order':'before_actor_body','offset':[0,0],'tick_ms':25,'steps':[0,1,2,3,4,5],
 'period_ms':150,'clock':'per_entity_from_first_effect_draw; persists_across_body_action_changes',
 'pixel_fields':['x','y','keep','rgb555'],'source_sha256':PINS,
 'frames':[{k:f[k] for k in ('index','x','y','width','height','pixels')} for f in an['frames'][:6]],
 'limitations':['offline source export only','RGB565 branch only','no original Windows playback or browser acceptance']}
(OUT/'ef810-pack.json').write_text(json.dumps(pack,separators=(',',':'))+'\n')
write('ef810-ina.json',ina)
refs=('docs/tasks/T844-forest-actors.md','var/milestone-archives/t842/t844/var/t844-assets/inspection.json',
      'var/milestone-archives/t842/t842/var/t842-assets/research-summary.json',
      'tools/ina.py','tools/fireball_effect.py','tools/research_effect_timing.py',
      'tools/build_gameplay_assets.py','web/world-player.js','web/gameplay-ui.js','web/effects.js','web/counter-presentation.js','web/npc-marked-renderer.js')
write('evidence.json',{'scope':'T860 offline original static source evidence, no Windows or live client execution',
 'reused_evidence_and_implementation_sha256':{n:sha((ROOT/n).read_bytes()) for n in refs},
 'source_sha256':PINS,'monster422_sct_row':row,'code':blocks,
 'data':{'monster_vtable':{'va':'0x51ba88','hex':pe.read(0x51ba88,0x44).hex()},
         'scene_vtable':{'va':'0x51c154','hex':pe.read(0x51c154,16).hex()},
         'type9_table_entry':{'va':hex(0x45b72c+9*4),'hex':pe.read(0x45b72c+9*4,4).hex()},
         'type9_filename':{'va':'0x51d2f0','hex':pe.read(0x51d2f0,11).hex()}},
 'an':{k:v for k,v in an.items() if k!='frames'},
 'frames':[{k:v for k,v in f.items() if k not in ('pixels','record_stream')}|{'pixel_count':len(f['pixels'])} for f in an['frames']],
 'used_frames':[0,1,2,3,4,5],'unreferenced_frames':[6,7],
 'all_frame_recorded_pixels':31170,'exported_recorded_pixels':23334,'overflow_possible_pixels':0})
# Reference only: three exact 565 destination colors, original pixels at their
# original anchors. This is deliberately not a transparent PNG runtime asset.
sheet=Image.new('RGB',(6*128,3*100),(24,28,32));draw=ImageDraw.Draw(sheet)
for rowidx,bg in enumerate((0,0x4208,0xffff)):
 for idx,f in enumerate(pack['frames']):
  x0,y0=idx*128,rowidx*100
  draw.rectangle((x0,y0+20,x0+127,y0+99),fill=rgb(bg))
  draw.text((x0+3,y0+3),f'frame {idx} / {bg:04x}',fill=(230,230,230))
  for x,y,keep,color in f['pixels']:
   # Independent integer formula checked against the established helper.
   r=((color>>10)&31)+((bg>>11)&31)*keep//30
   g=((color>>5)&31)+((bg>>6)&31)*keep//30
   b=(color&31)+(bg&31)*keep//30
   v=((r<<11)|(g<<6)|b)&65535
   assert v==blend_rgb565(color,keep,bg)
   sheet.putpixel((x0+64+f['x']+x,y0+60+f['y']+y),rgb(v))
sheet.save(OUT/'ef810-contact-reference.png')
files=('ef810-pack.json','ef810-ina.json','evidence.json','ef810-contact-reference.png','reproduce.py')
write('manifest.json',{'outputs':{n:sha((OUT/n).read_bytes()) for n in files},'status':'PASS',
 'validation':'Pinned sources; original type9/vtables; exact 6 INA refs; bounded full 8-frame AN; no overflow; 70002 RGB565 background comparisons',
 'limitations':'Only finite offline extraction/reference. No production changes, Windows playback, browser or server validation.'})
print(json.dumps({'status':'PASS','source_pins':len(PINS),'code_blocks':len(blocks),'source_frames':8,'exported_frames':6,'exported_pixels':23334,'output':str(OUT)}))
