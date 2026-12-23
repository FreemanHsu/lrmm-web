"""Export the base monster atlases in catalog order."""
import hashlib
import json
from pathlib import Path
from PIL import Image
from decode import ROOT, an
from ina import parse_ina, resolve, duration_ms
from sct import crypt, TABLE

SOURCES = json.loads(Path(__file__).with_name('actor-sources.json').read_text())
VERIFIED_ACTORS = {int(k): v for k, v in SOURCES['verified'].items()}
QUEST_MONSTER_SCT_SHA256 = 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820'

def rows(name):
 b=(ROOT/'script'/f'{name}.sct').read_bytes()
 return [r.split('\t')for r in crypt(b,123,TABLE[500]).decode('gb18030',errors='replace').splitlines()if r.split('\t')[0].isdigit()]

def sha256(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()

def load_actor(resource,meta):
 name=f"mh{meta['sprite']:03d}"
 if resource in VERIFIED_ACTORS:
  sprite,ina_sha,an_sha=VERIFIED_ACTORS[resource]
  if meta['sprite']!=sprite or sha256(ROOT/'script/monster.sct')!=QUEST_MONSTER_SCT_SHA256:
   raise ValueError(f'actor {resource}: changed quest Monster SCT mapping')
  for ext,expected in (('ina',ina_sha),('an',an_sha)):
   if sha256(ROOT/'sprite'/f'{name}.{ext}')!=expected:
    raise ValueError(f'actor {resource}: changed quest sprite {name}.{ext}')
 ina=parse_ina(ROOT/'sprite'/f'{name}.ina');imgs=an(name+'.an')
 enabled=[i for i,v in enumerate(ina['enabled'])if v]
 if resource==287:
  # mh264 is destination-dependent RGB565, not a second opaque PNG.
  # Export only the independent ordinary first layer of this pinned actor.
  if (enabled!=[0,1] or ina['names'][:2]!=['mh120','mh264']
      or sha256(ROOT/'sprite/mh264.an')!=SOURCES['extra']):
   raise ValueError('Changed mixed-layer actor 287')
  enabled=[0]
 if len(enabled)!=1:
  raise ValueError(f'actor {resource} ({name}): unsupported enabled layers {enabled}')
 layer=enabled[0]
 # Existing exporter supports one original image layer, not guessed composites.
 if ina['names'][layer].lower()!=name:
  raise ValueError(f'actor {resource} ({name}): unexpected image layer source')
 for act in ina['actions']:
  if not 0<=act['id']<=5:continue
  for direction in range(ina['directions']):
   for step in act['steps']:
    idx,_=resolve(ina,act,step,layer,direction)
    if not 0<=idx<len(imgs):
     raise ValueError(f'actor {resource} ({name}): action {act["id"]} direction {direction} invalid AN frame {idx}')
 return name,ina,imgs,layer

def export_actor(resource,loaded,folder):
 name,ina,imgs,layer=loaded
 textures=[];unique={};clips={}
 for act in ina['actions']:
  if not 0<=act['id']<=5:continue
  for direction in range(ina['directions']):
   timeline=[]
   for i,step in enumerate(act['steps']):
    idx,flip=resolve(ina,act,step,layer,direction);key=(idx,flip)
    if key not in unique:
     f=imgs[idx]
     if f:
      dx,dy,im=f
      if flip:dx=-dx-im.width;im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
     else:dx=dy=0;im=Image.new('RGBA',(1,1))
     unique[key]=len(textures);textures.append({'dx':dx,'dy':dy,'im':im,'source_frame':idx,'flip':flip})
    timeline.append({'texture':unique[key],'ms':duration_ms('pet',i)})
   clips[f"{act['id']}:{direction}"]={'steps':timeline,'duration':sum(f['ms']for f in timeline)}
 if not textures:raise ValueError(f'actor {resource} ({name}): no actions 0..5')
 x=y=row=0
 for t in textures:
  im=t['im']
  if im.width>2048:raise ValueError(f'actor {resource}: frame wider than atlas')
  if x+im.width>2048:x=0;y+=row+2;row=0
  t.update(sx=x,sy=y,w=im.width,h=im.height);x+=im.width+2;row=max(row,im.height)
 atlas=Image.new('RGBA',(2048,y+row))
 for t in textures:atlas.alpha_composite(t.pop('im'),(t['sx'],t['sy']))
 atlas.save(folder/f'{resource}.png')
 pack={'source':name,'atlas':f'gameplay/{resource}.png','clips':clips,'textures':textures}
 coverage={'source':name,'layer':layer,'directions':ina['directions'],
           'source_frames':len(imgs),'textures':len(textures),'clips':len(clips),
           'step_references':sum(len(c['steps'])for c in clips.values()),
           'missing_actions':[a for a in range(6)if not any(c.startswith(f'{a}:')for c in clips)],
           'empty_source_frames':sorted({t['source_frame']for t in textures if imgs[t['source_frame']]is None}),
           'missing_frame_references':[]}
 return pack,coverage

def build(out):
    folder = out/'gameplay'
    folder.mkdir(parents=True, exist_ok=True)
    catalog = {int(r[0]): int(r[2]) for r in rows('monster')}
    packs, by_source = {}, {}
    for resource in SOURCES['ids']:
        data = load_actor(resource, {'sprite': catalog[resource]})
        if resource in SOURCES['aliases'] and data[0] in by_source:
            packs[resource] = by_source[data[0]]
        else:
            packs[resource], _ = export_actor(resource, data, folder)
            by_source.setdefault(data[0], packs[resource])
    (out/'gameplay-assets.js').write_text('window.GAMEPLAY_ASSETS='+json.dumps(packs,separators=(',',':'))+';\n')
