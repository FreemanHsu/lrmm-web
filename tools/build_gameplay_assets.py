"""SCT decoder and scoped battle art export; original files remain read-only.
SCT: client 0x446920, seed 123/mix TABLE[500]. Monster sprite column 2:
0x425a45 -> 0x8a269a, consumed by 0x411194. Item icon column 4:
0x425dd9 -> 0xd2e6cc; decimal action/step split at 0x419cc0.
"""
from pathlib import Path
import sys,json,hashlib
from PIL import Image
from decode import ROOT,OUT,an
from ina import parse_ina,resolve,duration_ms
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateway'))
from protocol import crypt,TABLE

def rows(name):
 b=(ROOT/'script'/f'{name}.sct').read_bytes()
 return [r.split('\t')for r in crypt(b,123,TABLE[500]).decode('gb18030',errors='replace').splitlines()if r.split('\t')[0].isdigit()]

def build():
 catalog={'items':{},'monsters':{}}
 for r in rows('monster'):catalog['monsters'][r[0]]={'name':r[1],'sprite':int(r[2]),'race':int(r[4])}
 for r in rows('item'):catalog['items'][r[0]]={'name':r[1],'icon_code':int(r[4]),'max_stack':int(r[7]),'type':int(r[9])}
 folder=OUT/'gameplay';folder.mkdir(exist_ok=True)
 ina=parse_ina(ROOT/'sprite/it000.ina');imgs=an('it000.an');unique={};icons=[]
 for item in catalog['items'].values():
  action,step=divmod(item['icon_code'],10000)
  try:
   act=next(a for a in ina['actions']if a['id']==action);idx=act['steps'][step]['layers'][0]['frame']+ina['strides'][0];flip=False # 0x45b835 always applies stride; icon call direction=1
   if not imgs[idx]:item['icon']=None;continue
   if idx not in unique:
    frame=imgs[idx];thumb=Image.new('RGBA',(40,40))
    if frame:
     im=frame[2].copy();im.thumbnail((36,36));thumb.alpha_composite(im,((40-im.width)//2,(40-im.height)//2))
    unique[idx]=len(icons);icons.append(thumb)
   item['icon']=unique[idx]
  except (IndexError,StopIteration):item['icon']=None
 atlas=Image.new('RGBA',(40*32,40*((len(icons)+31)//32)))
 for i,im in enumerate(icons):atlas.alpha_composite(im,(i%32*40,i//32*40))
 atlas.save(folder/'items.png')
 actors={}
 for resource in [372,373,374,419,1318,2034,2035]:
  meta=catalog['monsters'][str(resource)];name=f"mh{meta['sprite']:03d}"
  ina=parse_ina(ROOT/'sprite'/f'{name}.ina');imgs=an(name+'.an');textures=[];unique={};clips={}
  assert sum(bool(v)for v in ina['enabled'])==1
  layer=next(i for i,v in enumerate(ina['enabled'])if v)
  for act in ina['actions']:
   if act['id']>5:continue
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
  x=y=row=0
  for t in textures:
   im=t['im']
   if x+im.width>2048:x=0;y+=row+2;row=0
   t.update(sx=x,sy=y,w=im.width,h=im.height);x+=im.width+2;row=max(row,im.height)
  atlas=Image.new('RGBA',(2048,y+row))
  for t in textures:atlas.alpha_composite(t.pop('im'),(t['sx'],t['sy']))
  atlas.save(folder/f'{resource}.png')
  actors[str(resource)]={'source':name,'atlas':f'gameplay/{resource}.png','clips':clips,'textures':textures}
  print(resource,name,len(textures),flush=True)
 (OUT/'game-catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')))
 (OUT/'game-catalog.js').write_text('window.GAME_CATALOG='+json.dumps(catalog,ensure_ascii=False,separators=(',',':'))+';\n')
 (OUT/'gameplay-assets.js').write_text('window.GAMEPLAY_ASSETS='+json.dumps(actors,separators=(',',':'))+';\n')
 report={'monsters':len(catalog['monsters']),'items':len(catalog['items']),'icon_textures':len(icons),'missing_icons':sum(i['icon']is None for i in catalog['items'].values()),'actors':{k:v['source']for k,v in actors.items()},'source_sha256':{n:hashlib.sha256((ROOT/'script'/f'{n}.sct').read_bytes()).hexdigest()for n in ['monster','item']},'scope':'SCT mappings and INA actions 0..5; default INA timing, no claim of full combat-effect/attack-speed fidelity'}
 (OUT/'gameplay-assets-validation.json').write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':build()
