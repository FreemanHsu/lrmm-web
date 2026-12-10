"""Fixed057 original-source check; no game/config/network or audio playback."""
from pathlib import Path
import hashlib,json,re,struct,sys
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tools')]
from protocol import crypt,TABLE
from research_inventory import virtual_read
CLIENT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
OUT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
paths={'client':CLIENT/'MixMaster.exe','asm':ASM,'map_sct':CLIENT/'data/script/map.sct','track101':CLIENT/'data/bgm/101.mp3','mss32':CLIENT/'mss32.dll'}
pins={'client':'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a','asm':'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e','map_sct':'2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87','track101':'85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62','mss32':'10d40012051e42e6d67a1319662bff0cb48d42e087675c648baea28135b3ba62'}
blobs={k:p.read_bytes() for k,p in paths.items()}
for k,b in blobs.items():assert sha(b)==pins[k],k
exe=blobs['client'];lines=blobs['asm'].decode().splitlines()
windows={
'map_sct_open_decode':(0x425470,0x425547),
'map_columns_loader':(0x4255a0,0x42566e),
'current_map_to_loader':(0x480734,0x480743),
'map_bgm_consumption':(0x42ca65,0x42cb79),
'stream_select_and_loop999':(0x454290,0x4542e6),
'stream_start_close_pause_resume_volume':(0x453d20,0x453de6),
'bgm_toggle':(0x48c697,0x48c6d0),
'bgm_volume_control':(0x487a92,0x487ae3),
'nonmap_track0':(0x494fa0,0x494fd4),
'pause_call_site_a':(0x4945f2,0x494608),
'pause_call_site_b':(0x495993,0x4959a9)}
code={}
for name,(lo,hi) in windows.items():
 body=virtual_read(exe,lo,hi-lo)
 excerpt='\n'.join(line for line in lines if re.match(r'^[0-9a-f]{8} ',line) and lo<=int(line[:8],16)<hi)+'\n'
 assert excerpt.startswith(f'{lo:08x} '),name
 code[name]={'start':hex(lo),'end_exclusive':hex(hi),'bytes':len(body),'sha256':sha(body),'hex':body.hex(),'assembly':excerpt}
# Binding constants and instructions are read from the pinned EXE itself.
assert virtual_read(exe,0x51c16c,18)==b'.\\Data\\BGM\\%d.mp3\0'
assert virtual_read(exe,0x4542cc,5)==bytes.fromhex('68e7030000')
assert 'word ptr [esi + 0x62dc8c]' in code['map_columns_loader']['assembly']
assert 'word ptr [esi + 0x62dc8c]' in code['map_bgm_consumption']['assembly']
assert 'imul esi, esi, 0x94' in code['map_bgm_consumption']['assembly']
# Resolve imported audio APIs through the original PE import table.
pe=struct.unpack_from('<I',exe,60)[0];opt=pe+24;base=struct.unpack_from('<I',exe,opt+28)[0]
def u32(va):return struct.unpack('<I',virtual_read(exe,va,4))[0]
def string(va):
 data=bytearray()
 for i in range(256):
  b=virtual_read(exe,va+i,1)
  if b==b'\0':return data.decode('ascii')
  data+=b
 raise ValueError('Unterminated original string')
imports={};desc=base+struct.unpack_from('<I',exe,opt+104)[0]
while any(virtual_read(exe,desc,20)):
 original,_,_,name,iat=struct.unpack('<5I',virtual_read(exe,desc,20));i=0
 while (r:=u32(base+(original or iat)+i*4)):
  va=base+iat+i*4
  if 0x51b3cc<=va<=0x51b430:
   assert not r>>31
   imports[hex(va)]={'dll':string(base+name),'name':string(base+r+2)}
  i+=1
 desc+=20
assert imports['0x51b414']['name']=='_AIL_set_stream_loop_count@8'
assert imports['0x51b42c']['name']=='_AIL_pause_stream@8'
assert imports['0x51b428']['name']=='_AIL_set_stream_volume@8'
rows=[line.split('\t') for line in crypt(blobs['map_sct'],123,TABLE[500]).decode('gb18030').splitlines()]
selected=[r for r in rows if r[0]=='57'];assert selected==[['57','马吉利塔','461','565','101','0','0','0']]
# Structural MPEG frame verification only, not a decoder or listening verdict.
d=blobs['track101'];assert d[:3]==b'ID3' and d[-128:-125]==b'TAG'
start=10+sum(v<<(7*(3-i)) for i,v in enumerate(d[6:10]));off=start;end=len(d)-128;count=0;rates=set();bitrates=set();channels=set()
while off<end:
 h=int.from_bytes(d[off:off+4],'big');assert h>>21==2047
 assert (h>>19)&3==3 and (h>>17)&3==1
 bi=(h>>12)&15;sr=(h>>10)&3;assert 1<=bi<=14 and sr<3
 br=[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320][bi];rate=[44100,48000,32000][sr]
 size=144000*br//rate+((h>>9)&1);assert off+size<=end
 count+=1;rates.add(rate);bitrates.add(br);channels.add(1 if (h>>6)&3==3 else 2);off+=size
assert off==end and count==3064 and rates=={44100} and bitrates=={128} and channels=={2}
source={'sources':{k:{'path':str(paths[k]),'bytes':len(blobs[k]),'sha256':pins[k]} for k in paths},'windows':code,'imports':imports,'map057':{'original_columns':selected[0],'music_column_zero_based':4,'record_stride':148,'field_address':'map_index*0x94+0x62dc8c','track_id':101,'original_path':'.\\Data\\BGM\\101.mp3'},'audio':{'format':'MPEG1 Layer III','id3v2_bytes':start,'mpeg_frames':count,'sample_rate':44100,'channels':2,'bitrate_kbps':128,'frame_samples':count*1152,'frame_duration_seconds':count*1152/44100,'duration_scope':'frame aggregate, encoder padding/gapless/playback latency not verified','id3v1_bytes':128,'first_header':d[start:start+4].hex()},'native_loop_parameter':999,'loop_scope':'exact original API argument, not an assertion of infinite looping'}
(OUT/'source-evidence.json').write_text(json.dumps(source,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'status':'fixed057_original_mapping_and_audio_structurally_verified','windows':len(code),'original_sha_verified':list(paths),'map057_track':101,'audio_frames':count,'audio_bytes':len(d),'loop_argument':999,'no_audio_playback':True,'no_system_dat_read':True},indent=2))
