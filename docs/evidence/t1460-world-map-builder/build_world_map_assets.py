"""Pinned 1707 M world map. Original frame0 only; no invented cursor pixels.

Candidate destination: tools/build_world_map_assets.py. No configuration, network,
source mutation or cache construction. Explicit source and bounded output paths.
"""
from pathlib import Path
import argparse,base64,hashlib,json,os,struct,sys,tempfile,zlib
ROOT=Path(__file__).resolve().parents[1] if Path(__file__).resolve().parent.name=='tools' else Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from ina import parse_ina_bytes
from research_core_icons import an_frames,pixels
from research_inventory import virtual_read
from protocol import crypt,TABLE
PROFILE='original1707-world-map-et009-v1'
EVIDENCE_SHA256='a1e35747561eff0a08e87c08df68dccd4637221ada1953a25ce6ae3fab976a7c'
PINS={
 'MixMaster.exe':'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
 'data/sprite/et009.ina':'1b220b7e5b084ecd4a98a893156c56bbcbae29c3d71a5e45695176725912838e',
 'data/sprite/et009.an':'d20783a24aff78c4cabd700d37933ffa426760a63240949210220a51c993f086',
 'data/script/map.sct':'2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87',
 'data/script/h007.sct':'62e059cb9ccbbf26ce30c7cccdaee454f2655abd2b8b7d8b5177da1317dea59e'}
DEPENDENCY_PINS={
 'tools/ina.py':'1032a7a1fc5677937e8ec04ff9ca6b56ad46968ba8146e0c8dc897b9fda3e3c6',
 'tools/research_core_icons.py':'9d3940396c1a150d8667d45fbb4c61d7b04afdba5b062ce872ffa35cdf213e20',
 'tools/research_inventory.py':'36a659f67d1213a41e609cb90b7e1a769326058ae33af028aa20d9fa68d065e8',
 'gateway/protocol.py':'d020533e47da6110ae1c55d3c4aa90332973c480972efad1176c4682ae591135',
 'gateway/cipher-table.json':'6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792'}
def require(ok,message):
 if not ok:raise ValueError(message)
def digest(data):return hashlib.sha256(data).hexdigest()
def png_rgba(width,height,rgba):
 require(type(width)is int and type(height)is int and (width,height)==(800,600)and type(rgba)is bytes and len(rgba)==width*height*4,'Exact world-map raster')
 def chunk(kind,body):return struct.pack('>I',len(body))+kind+body+struct.pack('>I',zlib.crc32(kind+body)&0xffffffff)
 rows=b''.join(b'\0'+rgba[y*width*4:(y+1)*width*4]for y in range(height))
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b'')
def map_table(text):
 require(type(text)is str,'Map plaintext required');result={}
 for line in text.splitlines():
  require(bool(line),'No empty map rows');v=line.split('\t');require(len(v)==8,'Eight complete original map columns')
  require(v[0].isascii()and v[0].isdigit()and all(s.isascii()and s.isdigit()for s in v[2:]),'Original integer map fields')
  ident=int(v[0]);x,y=map(int,v[2:4]);key=f'{ident:03d}'
  require(1<=ident<=255 and key not in result and v[1] and 0<=x<800 and 0<=y<600,'Unique bounded original map row')
  result[key]={'x':x,'y':y,'name':v[1]}
 require(len(result)==212 and sum(v['x']!=0 for v in result.values())==36,'Complete original map table')
 return result

def build_pack(client_root):
 source=Path(client_root).resolve();blobs={}
 for name,pin in PINS.items():
  path=source/name;require(path.is_file()and not path.is_symlink(),'Regular original source required: '+name)
  raw=path.read_bytes();require(digest(raw)==pin,'Source SHA differs: '+name);blobs[name]=raw
 for name,pin in DEPENDENCY_PINS.items():require(digest((ROOT/name).read_bytes())==pin,'Reviewed decoder changed: '+name)
 exe=blobs['MixMaster.exe']
 require(virtual_read(exe,0x45b72c+12*4,4)==struct.pack('<I',0x45b126)
  and virtual_read(exe,0x51d26c,10)==b'et%03d.ina' and virtual_read(exe,0x51bf0c,15)==b'.\\Data\\sprite\\\0','Original type12 resource path')
 ina=parse_ina_bytes(blobs['data/sprite/et009.ina'])
 require(ina['names'][0]=='et009'and ina['enabled']==[1]+[0]*7 and ina['directions']==8 and ina['banks'][0]==0
  and len(ina['actions'])==2,'Exact original world-map INA')
 for i,action in enumerate(ina['actions']):
  require(action['id']==i and action['direction_offsets']==[0]*8 and len(action['steps'])==1,'Original actions')
  step=action['steps'][0];require(step['events']==[-1]*5,'No embedded action events')
  require(all(l['order']==[j]*8 and l['frame']==(i if j==0 else -1)and l['rotation']==0 and l['raw_aux']==[0]*3 and l['flags']==(32 if j==0 else 0)for j,l in enumerate(step['layers'])),'Exact layer and missing-frame reference')
 frames=an_frames(blobs['data/sprite/et009.an'])
 require(len(frames)==1 and frames[0]is not None,'Exactly original frame0; no fabricated frame1')
 f=frames[0];require((f['x'],f['y'],f['w'],f['h'])==(-400,-300,800,600),'Original background frame extent')
 rgba=bytearray(800*600*4)
 for x,y,v in pixels(f):
  p=(y*800+x)*4;rgba[p:p+4]=bytes(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255))
 rgba=bytes(rgba);png=png_rgba(800,600,rgba)
 decode=lambda name:crypt(blobs['data/script/'+name+'.sct'],123,TABLE[500]).decode('gb18030')
 helptext=decode('h007');require('大地图：按快捷键“ M”'in helptext and '是以箭头来标志的。'in helptext,'Original M/current-map help')
 maps=map_table(decode('map'))
 require(maps['057']==dict(x=461,y=565,name='马吉利塔')and maps['111']==dict(x=90,y=255,name='布迈')and maps['130']['x']==0,'Known original anchor rows')
 return dict(schema_version=1,profile=PROFILE,evidence_sha256=EVIDENCE_SHA256,source_sha256=dict(PINS),decoder_sha256=dict(DEPENDENCY_PINS),
  width=800,height=600,image_data_url='data:image/png;base64,'+base64.b64encode(png).decode('ascii'),
  background=dict(resource='et009',frame=0,png_sha256=digest(png),rgba_sha256=digest(rgba),native_top_left=[112,84],an_origin=[-400,-300],origin_applied=False),
  maps=maps,marker_rule='x_nonzero',marker_semantics='current_map_region_not_player_cell',
  cursor=dict(original_available=False,referenced_action=1,referenced_frame=1,available_frame_count=1,web_adapted_marker_required=True),
  limitations=['No original cursor pixels exported; action1 references unavailable frame1.','Map art and labels are original; no route, teleport, collision or player-cell inference.','Static source validation only; not Windows runtime or gameplay acceptance.'])

def javascript(pack):
 return '(function(root){const p='+json.dumps(pack,ensure_ascii=False,separators=(',',':'))+';root.WORLD_MAP_ASSETS=p;if(typeof module==="object"&&module.exports)module.exports=p;})(typeof window==="object"?window:globalThis);\n'
def checked_output(client_root,output_dir):
 source=Path(client_root).resolve();requested=Path(output_dir).absolute()
 require(not requested.is_symlink()and requested.resolve()==requested,'No symlink in output path')
 out=requested.resolve();publish=out==ROOT/'web/world-map'
 require(publish or (out.is_relative_to(ROOT/'var/t1460')and out!=ROOT/'var/t1460'),'Output must be web/world-map or isolated var/t1460 child')
 require(publish or not out.exists(),'Fresh isolated output only')
 require(not out.exists()or out.is_dir(),'Output directory required')
 require(not out.is_relative_to(source)and not source.is_relative_to(out),'No original source/output overlap')
 for name in ('world-map-assets.js','world-map.png','manifest.json'):
  p=out/name;require(not p.is_symlink()and(not p.exists()or p.is_file()),'Unsafe output file')
 return out,publish

def build(client_root,output_dir):
 out,publish=checked_output(client_root,output_dir)
 # Validate/decode/encode everything before even creating the output directory.
 pack=build_pack(client_root);js=javascript(pack).encode('utf-8');png=base64.b64decode(pack['image_data_url'].split(',',1)[1],validate=True)
 files={'world-map-assets.js':js,'world-map.png':png}
 manifest=dict(profile=PROFILE,source_sha256=pack['source_sha256'],decoder_sha256=pack['decoder_sha256'],evidence_sha256=EVIDENCE_SHA256,output_sha256={n:digest(b)for n,b in files.items()},map_count=len(pack['maps']),original_cursor_exported=False)
 files['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
 out.parent.mkdir(parents=True,exist_ok=True)
 stage=Path(tempfile.mkdtemp(prefix='.world-map-',dir=out.parent))
 try:
  for name,data in files.items():(stage/name).write_bytes(data)
  # Recheck allowed output before publication; isolated runs never overwrite.
  checked_output(client_root,output_dir)
  if publish and out.exists():
   for name in files:os.replace(stage/name,out/name)
  else:
   require(not out.exists(),'Output appeared during build');stage.rename(out)
 finally:
  if stage.exists():
   for p in stage.iterdir():p.unlink()
   stage.rmdir()
 return pack
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--client-root',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
 pack=build(args.client_root,args.output_dir);print(json.dumps(dict(status='built_original_world_map',profile=pack['profile'],maps=len(pack['maps']),original_cursor_exported=False)))
