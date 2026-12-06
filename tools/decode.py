from pathlib import Path
import struct,os,json
from PIL import Image,ImageDraw
PROJECT=Path(__file__).resolve().parents[1]
config_path=Path(os.environ.get('LRMM_CONFIG',str(PROJECT/'config.local.json'))).expanduser()
_config=json.loads(config_path.read_text())if config_path.is_file()else{}
CLIENT=Path(os.environ.get('LRMM_CLIENT_ROOT',_config.get('client_root',str(PROJECT/'client-data')))).expanduser()
ROOT=CLIENT/'data'
OUT=PROJECT/'web';OUT.mkdir(exist_ok=True)
def decode(b,w=None,h=None):
 if not b:return Image.new('RGBA',(128,64))
 p=2;x=0;y=0;pts=[];widths=[]
 while p<len(b):
  op=struct.unpack_from('<H',b,p)[0];p+=2
  if op==0:
   skip=struct.unpack_from('<H',b,p)[0];p+=2;x+=skip
  elif op==65535:
   width=struct.unpack_from('<H',b,p)[0];p+=2
   assert x==width,(x,width,p)
   widths.append(width);x=0;y+=1
  else:
   for v in struct.unpack_from('<'+'H'*op,b,p):
    pts.append((x,y,((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)));x+=1
   p+=op*2
 assert p==len(b)
 assert h is None or y==h, (y,h)
 assert w is None or all(v==w for v in widths)
 im=Image.new('RGBA',(w or max(widths),h or y))
 for x,y,c in pts:im.putpixel((x,y),c)
 return im

def an(name):
 b=(ROOT/name if '/' in name else ROOT/'sprite'/name).read_bytes();p=4;frames=[]
 for i in range(struct.unpack_from('<I',b)[0]):
  if b[p:p+2]==b'\x30\x75':frames.append(None);p+=2;continue
  x,y,w,h,s=struct.unpack_from('<hhHHI',b,p);p+=12
  im=decode(b[p:p+s],w,h);p+=s;frames.append((x,y,im))
 assert p==len(b),(p,len(b))
 return frames

def tiles(name):
 b=(ROOT/'tile'/name).read_bytes();p=4;frames=[]
 for i in range(struct.unpack_from('<I',b)[0]):
  s=struct.unpack_from('<I',b,p)[0];p+=4;frames.append(decode(b[p:p+s]));p+=s
 assert p==len(b)
 return frames
