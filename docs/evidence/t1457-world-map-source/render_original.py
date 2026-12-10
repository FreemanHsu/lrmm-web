"""Two original AN resources only; extract pure pinned decoder, no config import."""
import ast,json,struct
from pathlib import Path
from PIL import Image
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1457';C=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/interface')
def require(v,m):
 if not v:raise AssertionError(m)
t=ast.parse((R/'tools/research_core_icons.py').read_text());ns={'struct':struct,'require':require}
exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in ('an_frames','pixels')],type_ignores=[]),'<two-pure-AN-functions>','exec'),ns)
for name in ('worldmap','worldmapcursor'):
 f=ns['an_frames']((C/(name+'.an')).read_bytes());assert len(f)==1
 im=Image.new('RGBA',(f[0]['w'],f[0]['h']))
 for x,y,v in ns['pixels'](f[0]):im.putpixel((x,y),((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255))
 im.save(O/(name+'.png'))
print('Two original single frames decoded with exact EOF/scanline bounds; no game playback.')
p=C.parent/'sprite/et009.an';frames=ns['an_frames'](p.read_bytes());result=[]
for i,f in enumerate(frames):
 if f is None:continue
 im=Image.new('RGBA',(f['w'],f['h']))
 for x,y,v in ns['pixels'](f):im.putpixel((x,y),((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255))
 im.save(O/f'et009-frame{i}.png');result.append({k:f[k]for k in ('x','y','w','h')})
(O/'et009-frames.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
