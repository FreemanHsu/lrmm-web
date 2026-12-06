"""Build browser clips from INA timelines, not hand-picked AN ranges."""
from decode import ROOT,OUT,an
from ina import parse_ina,resolve,duration_ms
from PIL import Image
import json,hashlib,itertools
from pathlib import Path

LABELS=['待机','行走','动作 2','动作 3','倒地过程','倒地保持','动作 6','动作 7','动作 8']
def build():
 result={'logic_tick_ms':25,'timing_basis':'1707 EXE static analysis; default speed field = 2; not runtime calibrated','actors':{}}
 sources=['MixMaster.exe'];summaries={}
 for actor,source,profile,mapping in [('character','hg000.ina','player',{1:'hb000.an',2:'he000.an',4:'hh000.an'}),('pet','mh001.ina','pet',{0:'mh001.an'})]:
  ina=parse_ina(ROOT/'sprite'/source);assets={k:an(v) for k,v in mapping.items()};images=[];seen={};clips=[];summary=[]
  sources+=['data/sprite/'+source]+['data/sprite/'+v for v in mapping.values()]
  for action in ina['actions']:
   for direction in range(ina['directions']):
    timeline=[]
    for ti,step in enumerate(action['steps']):
     canvas=Image.new('RGBA',(160,160));refs=[]
     for layer in sorted(mapping,key=lambda k:step['layers'][k]['order'][direction]):
      rec=step['layers'][layer]
      if rec['frame']<0 or (rec['flags']&0xf0)<=0x10:continue
      idx,flip=resolve(ina,action,step,layer,direction)
      if not 0<=idx<len(assets[layer]):raise ValueError((source,action['id'],direction,ti,layer,idx))
      refs.append({'layer':layer,'file':mapping[layer],'frame':idx,'mirror':flip})
      f=assets[layer][idx]
      if f:
       x,y,img=f
       if flip:x=-x-img.width;img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
       canvas.alpha_composite(img,(80+x,120+y))
     key=canvas.tobytes()
     if key not in seen:seen[key]=len(images);images.append(canvas)
     timeline.append({'tile':seen[key],'ms':duration_ms(profile,ti),'source_offset':step['offset'],'refs':refs,'events':step['events']})
    clips.append({'action':action['id'],'label':LABELS[action['id']] if action['id']<len(LABELS) else f"动作 {action['id']}",'direction':direction,'direction_offset':action['direction_offsets'][direction],'steps':timeline,'duration_ms':sum(s['ms'] for s in timeline)})
   layer=next(iter(mapping));seq=[s['layers'][layer]['frame'] for s in action['steps']]
   summary.append({'action':action['id'],'steps':len(seq),'runs':[[v,len(list(g))] for v,g in itertools.groupby(seq)],'duration_ms':sum(duration_ms(profile,i) for i in range(len(seq)))})
  atlas=Image.new('RGBA',(160*10,160*((len(images)+9)//10)))
  for i,img in enumerate(images):atlas.alpha_composite(img,(i%10*160,i//10*160))
  atlas.save(OUT/f'{actor}-ina-atlas.png')
  entry={'source':source,'profile':profile,'layer_mapping':mapping,'unique_images':len(images),'atlas':f'{actor}-ina-atlas.png','clips':clips}
  result['actors'][actor]=entry;summaries[actor]=summary
  default=next(c for c in clips if c['action']==1 and c['direction']==0)
  frames=[];dur=[]
  for s in default['steps']:
   c=Image.new('RGBA',(160,160),'#263338');c.alpha_composite(images[s['tile']]);frames.append(c.resize((320,320),Image.Resampling.NEAREST));dur.append(s['ms'])
  frames[0].save(OUT/f'{actor}.webp',save_all=True,append_images=frames[1:],duration=dur,loop=0,lossless=True)
  # GIF has a 10ms time quantum; carry rounding error rather than lose time each tick.
  cumulative=0;last=0;gifdur=[]
  for d in dur:
   cumulative+=d;end=round(cumulative/10)*10;gifdur.append(end-last);last=end
  frames[0].convert('RGB').save(OUT/f'{actor}.gif',save_all=True,append_images=[f.convert('RGB') for f in frames[1:]],duration=gifdur,loop=0)
 (OUT/'animations.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 (OUT/'animations.js').write_text('window.INA_ANIMATIONS = '+json.dumps(result,ensure_ascii=False)+';\n')
 report={'timing':result['timing_basis'],'summary':summaries,'source_sha256':{s:hashlib.sha256((ROOT.parent/s).read_bytes()).hexdigest() for s in sorted(set(sources))}}
 (OUT/'ina-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(summaries,ensure_ascii=False))
 return result
if __name__=='__main__':build()
