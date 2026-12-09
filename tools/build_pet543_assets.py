#!/usr/bin/env python3
"""T931: fixed 543 mixed ordinary/marked actor; explicit, fresh output only."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import struct
from ina import parse_ina_bytes, resolve, duration_ms
from research_core_icons import an_frames
from build_core_icons import decode_words, read_monsters
from fireball_effect import decode_marked_an
from research_character_options import pe_read
PROFILE = '1707-pet543-mixed-rgb565-v1'
PINS = {
 'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
 'data/script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
 'data/sprite/mh124.ina': 'cb87af80fce0df873af6e07e958f2c5af6d54337afa636937718269cdad7d631',
 'data/sprite/mh124.an': '86ac134552d0df95119797f68424200d5383c89230310773e261160ef393c2e8',
 'data/sprite/mh248.an': 'ef7e70e3f1a797a002d2e0f4e8caf21dc0939c64607e667d2f8ad80a26ef374b',
}
WINDOWS = [(0x458f40,528,'873180d44cdd4201d10dc64d403ad16607ca9ebe997d029f2d98b5380bcbd45f'),
           (0x45b900,471,'2cddfc45b28d356059887b1309f954e667a118e9db3a3e65af200cba3edf3e2c')]
LIMITATIONS = ['Base actor only; skill19 effect and sound175 not played.',
 '50ms INA steps match existing basic actors; original combat speed and Windows playback unverified.',
 'RGB565 branch; active Windows pixel format and live normal-page acceptance remain separate.']
def sha(data): return hashlib.sha256(data).hexdigest()
def require(ok,message):
 if not ok: raise ValueError(message)
def aux_offset(aux,direction):
 """458f40..459150: signed halves truncate toward zero, before bank folding."""
 a,b,c=aux;ah,ch=int(a/2),int(c/2)
 return [(a,b+c),(a+ch,b-ah+c),(c,b-a),(ch-a,b-ah-c),
         (-a,b-c),(-a-ch,b+ah-c),(-c,b+a),(a-ch,b+c+ah)][direction]
def packed_pixels(records, marked=False):
 data=b''.join(struct.pack('<HHBH' if marked else '<HHH',*p) for p in records)
 return dict(pixel_count=len(data)//(7 if marked else 6),pixels_base64=base64.b64encode(data).decode('ascii'))
def frames_ordinary(raw):
 result=[]
 for f in an_frames(raw):
  if f is None:
   result.append(dict(x=0,y=0,width=0,height=0,**packed_pixels([])));continue
  w=f['w']
  result.append(dict(x=f['x'],y=f['y'],width=w,height=f['h'],**packed_pixels(
   (i%w,i//w,word) for i,word in enumerate(decode_words(f)) if word is not None)))
 return result
def frames_marked(raw):
 """Full bounded containers including empty frames; shared parser unchanged."""
 require(len(raw)<=8*1024*1024,'Marked source too large')
 count,=struct.unpack_from('<I',raw);require(count==340,'Changed marked count')
 pos,result=4,[]
 for _ in range(count):
  start=pos;marker,=struct.unpack_from('<H',raw,pos)
  if marker==0x7530:
   pos+=2;result.append(dict(x=0,y=0,width=0,height=0,**packed_pixels([])));continue
  require(marker==0x7531,'Unknown marked frame')
  size,=struct.unpack_from('<I',raw,pos+10);pos+=14+size
  require(pos<=len(raw),'Truncated marked frame')
  f=decode_marked_an(struct.pack('<I',1)+raw[start:pos],max_frames=1,max_pixels=1000000)['frames'][0]
  result.append(dict({k:f[k] for k in ('x','y','width','height')},**packed_pixels(f['pixels'],marked=True)))
 require(pos==len(raw),'Marked tail');return result
def make_pack(blobs):
 require(read_monsters(blobs['data/script/monster.sct'])['543']['sprite']==124,'Changed mapping')
 ina=parse_ina_bytes(blobs['data/sprite/mh124.ina'])
 require(ina['enabled']==[1,1,0,0,0,0,0,0] and ina['names'][:2]==['mh124','mh248'],'Changed layers')
 require(ina['directions']==8 and ina['strides'][:2]==[29,68] and ina['banks'][:2]==[5,5],'Changed banks')
 frames=[frames_ordinary(blobs['data/sprite/mh124.an']),frames_marked(blobs['data/sprite/mh248.an'])]
 clips={}
 for action in ina['actions']:
  for direction in range(8):
   timeline=[]
   for i,step in enumerate(action['steps']):
    layers,ox,oy=[],0,0
    # Native first matching layer per order, including disabled entries.
    for order in range(8):
     layer=next((j for j,r in enumerate(step['layers']) if r['order'][direction]==order),None)
     if layer not in (0,1): continue
     rec=step['layers'][layer];visible=rec['frame']>=0 and rec['flags']&0xf0>0x10
     d=(direction+action['direction_offsets'][direction]+rec['rotation'])%8
     idx,flip=resolve(ina,action,step,layer,direction)
     delta=aux_offset(rec['raw_aux'],d) if visible else (0,0)
     ox,oy=ox+delta[0],oy+delta[1]
     if visible: require(0<=idx<len(frames[layer]) and frames[layer][idx]['pixel_count'],'Missing source')
     layers.append(dict(layer=layer,order=order,frame=idx if visible else -1,
      source_frame=rec['frame'],flags=rec['flags'],visible=visible,direction=d,flip=bool(flip),
      raw_aux=rec['raw_aux'],delta=list(delta),offset=[ox,oy]))
    require(len(layers)==2,'Both source layers required')
    timeline.append(dict(ms=duration_ms('pet',i),ina_step=i,events=step['events'],layers=layers))
   clips[f"{action['id']}:{direction}"]=dict(duration=sum(s['ms'] for s in timeline),steps=timeline)
 require(len(clips)==48,'Missing clips')
 return dict(schema_version=1,profile=PROFILE,resource=543,directions=8,source_sha256=PINS,
  layers=[dict(source='mh124',format='ordinary_rgb555',pixel_encoding='base64-le-u16x-u16y-u16color',frames=frames[0]),
          dict(source='mh248',format='marked_rgb565',pixel_encoding='base64-le-u16x-u16y-u8keep-u16color',frames=frames[1])],clips=clips,limitations=LIMITATIONS)
def build_pet543_assets(client_root,output_dir):
 root,output=Path(client_root).resolve(),Path(output_dir).absolute()
 require(not output.exists() and not output.is_symlink(),'Fresh output directory required')
 require(root!=output.resolve() and root not in output.resolve().parents,'Output inside original source forbidden')
 blobs={name:(root/name).read_bytes() for name in PINS}
 for name,expected in PINS.items(): require(sha(blobs[name])==expected,'Source fingerprint differs: '+name)
 for va,size,expected in WINDOWS: require(sha(pe_read(blobs['MixMaster.exe'],va,size))==expected,'Native window differs')
 pack=make_pack(blobs);encoded=json.dumps(pack,ensure_ascii=False,separators=(',',':'))
 outputs={'pet543-assets.js':('window.PET543_ASSETS='+encoded+';\n').encode()}
 manifest=dict(profile=PROFILE,resource=543,source_sha256=PINS,
  code_windows=[dict(va=hex(a),size=n,sha256=h) for a,n,h in WINDOWS],clips=48,steps=1000,
  visible_layer_references=1984,hidden_layer_references=16,
  frame_counts=[len(l['frames']) for l in pack['layers']],
  pixel_counts=[sum(f['pixel_count'] for f in l['frames']) for l in pack['layers']],
  output_sha256={k:sha(v) for k,v in outputs.items()},limitations=LIMITATIONS)
 output.mkdir(parents=True)
 for name,data in outputs.items(): (output/name).write_bytes(data)
 (output/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 return manifest
def build_pet543_cache(client_root):
 import tempfile
 root=Path(__file__).resolve().parents[1];cache=root/'web/pet543';client=Path(client_root).resolve()
 def check():
  require(not any(p.is_symlink() for p in (root/'var',root/'web',cache)),'Cache symlink forbidden')
  require(not cache.is_relative_to(client) and not client.is_relative_to(cache),'Cache/source overlap')
  if cache.exists():require(cache.is_dir() and all(p.name in ('pet543-assets.js','manifest.json') and p.is_file() and not p.is_symlink() for p in cache.iterdir()),'Unexpected cache entry')
 check();(root/'var').mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='pet543-rebuild-',dir=root/'var') as temporary:
  stage=Path(temporary)/'pack';result=build_pet543_assets(client,stage);check();cache.mkdir(exist_ok=True)
  for name in ('manifest.json','pet543-assets.js'):(stage/name).replace(cache/name)
 return result

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--client-root',type=Path,required=True)
 output=parser.add_mutually_exclusive_group(required=True)
 output.add_argument('--output',type=Path);output.add_argument('--cache',action='store_true')
 args=parser.parse_args();result=build_pet543_cache(args.client_root)if args.cache else build_pet543_assets(args.client_root,args.output)
 print(json.dumps(result,ensure_ascii=False,indent=2))
