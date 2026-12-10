"""T1349: bounded static extraction; no program loading or network."""
import hashlib,json,struct
from pathlib import Path
OUT=Path(__file__).resolve().parent
BASE=Path('/Users/jun/Repos/lrmm-web')
EXE=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
MSG=EXE.parent/'data/script/systemmessage.sct'
CIPHER=BASE/'gateway/cipher-table.json'
def sha(b):return hashlib.sha256(b).hexdigest()
inputs=[EXE,ASM,MSG,CIPHER,BASE/'docs/evidence/t1345-native-capture-review/REVIEW.md',BASE/'docs/evidence/t1332-active-vital-next-conditions/REVIEW.md',BASE/'docs/CURRENT.md',BASE/'tools/research_login_manager_rejection.py']
initial={str(p):sha(p.read_bytes()) for p in inputs}
assert initial[str(EXE)]=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
assert initial[str(ASM)]=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
b=EXE.read_bytes();pe=struct.unpack_from('<I',b,0x3c)[0];op=pe+24
base=struct.unpack_from('<I',b,op+28)[0];n=struct.unpack_from('<H',b,pe+6)[0];ss=op+struct.unpack_from('<H',b,pe+20)[0]
sections=[struct.unpack_from('<IIII',b,ss+i*40+8) for i in range(n)]
def offset(va):
 r=va-base
 for virtual_size,rva,raw_size,ptr in sections:
  if rva<=r<rva+raw_size:return ptr+r-rva
 raise AssertionError(hex(va))
def read(va,size):
 o=offset(va);return b[o:o+size]
def u32(va):return struct.unpack('<I',read(va,4))[0]
def rel(va):
 assert read(va,1) in (b'\xe8',b'\xe9')
 return va+5+struct.unpack('<i',read(va+1,4))[0]
# Only two UI direct chains; shared packet/lifecycle support windows.
ranges=[('dispatch',0x48a58f,0x48a5dd),('control341',0x48c3ac,0x48c4bf),('control342',0x48c4bf,0x48c598),('dialog_install',0x48e08c,0x48e0a5),('dialog_callback_store',0x4412a0,0x441304),('exit_confirm',0x481380,0x4813c1),('both_countdown_branches',0x47bbb5,0x47bcef),('world_registration',0x519aa0,0x519ab6),('world_vtable_ctor',0x42a9bf,0x42a9d8),('engine_exit',0x44d820,0x44d850),('main_termination',0x415e6e,0x415ec4),('socket_registration',0x519a00,0x519a16),('socket_destructor_thunk',0x51a6b0,0x51a6ba),('socket_destructor',0x420fa0,0x420fef),('socket_base_destructor',0x453770,0x453796),('closesocket_import_thunk',0x4f5cc8,0x4f5cce),('empty_packet',0x451530,0x451541),('append_u8',0x4515c0,0x4515d1),('preserve_application_body',0x41432c,0x414354),('local_config_writer',0x4264b0,0x4265eb)]
asm=[]
for line in ASM.read_text().splitlines():
 try:a=int(line[:8],16)
 except ValueError:continue
 asm.append((a,line))
windows=[]
for name,a,z in ranges:
 raw=read(a,z-a);windows.append(dict(name=name,start=hex(a),end_exclusive=hex(z),file_offset=hex(offset(a)),size=len(raw),sha256=sha(raw),hex=raw.hex(),asm=[l for addr,l in asm if a<=addr<z]))
checks=[]
def ok(name,cond):
 assert cond,name
 checks.append(name)
controls=[]
for control,target in [(341,0x48c3ac),(342,0x48c4bf)]:
 selector=read(0x492054+control-8,1)[0];ptr=0x491c74+selector*4
 ok(f'control_{control}',u32(ptr)==target)
 controls.append(dict(control=control,selector=selector,selector_va=hex(0x492054+control-8),pointer_va=hex(ptr),pointer_bytes=read(ptr,4).hex(),target=hex(target)))
ok('world_constructor',rel(0x519aa5)==0x42a9a0 and read(0x519aa0,5).hex()=='b9a8125500')
ok('world_update_vtable',u32(0x51c160)==0x47b2c0)
ok('confirm_callback_immediate',read(0x48c58b,5).hex()=='6880134800')
ok('message_24_immediate',read(0x48c590,2).hex()=='6a18')
ok('exit_flag',read(0x4813b9,7).hex()=='c605c612550001')
ok('exit_engine_call',rel(0x47bce6)==0x44d830)
ok('b2_packet',read(0x47bc37,5).hex()=='68b2000000' and rel(0x47bc4b)==0x4515c0 and rel(0x47bc58)==0x4141e0)
ok('conditional_c8_packet',read(0x48c517,5).hex()=='68c8000000' and read(0x48c533,2).hex()=='6a10' and read(0x48c541,2).hex()=='6a02' and all(rel(x)==0x4515c0 for x in [0x48c52e,0x48c53c,0x48c54a]) and rel(0x48c557)==0x4141e0)
ok('byte_append',read(0x4515c0,17).hex()=='0fb7018a5424048854080666ff01c20400cc')
ok('destructor_close_call',rel(0x51a6b5)==0x420fa0 and rel(0x420fda)==0x453770 and rel(0x453784)==0x4f5cc8)
ok('close_import_pointer',read(0x4f5cc8,6).hex()=='ff25a4b35100')
# Parse the fixed PE import entry, not runtime memory.
idir=base+struct.unpack_from('<I',b,op+104)[0];imports=[]
def cstr(va):
 o=offset(va);return b[o:b.index(b'\0',o)].decode('ascii')
for k in range(100):
 d=read(idir+k*20,20);oft,stamp,chain,name,ft=struct.unpack('<IIIII',d)
 if not any((oft,stamp,chain,name,ft)):break
 dll=cstr(base+name)
 for j in range(1000):
  v=u32(base+(oft or ft)+j*4)
  if not v:break
  iat=base+ft+j*4
  if iat in (0x51b3a4,0x51b220,0x51b29c):imports.append(dict(iat=hex(iat),dll=dll,symbol=('ordinal:'+str(v&0xffff)) if v&0x80000000 else cstr(base+v+2)))
ok('ws2_ordinal3',any(x['iat']=='0x51b3a4' and x['dll'].lower()=='ws2_32.dll' and x['symbol']=='ordinal:3' for x in imports))
table=json.loads(CIPHER.read_text());raw=MSG.read_bytes();plain=bytes(v^table[511-2*(i&255)]^table[247]^table[500] for i,v in enumerate(raw));lines=plain.decode('gb18030').splitlines();selected=[x for x in lines if x.startswith('24\t')]
ok('original_exit_message',len(selected)==1 and '确定退出游戏' in selected[0])
final={str(p):sha(p.read_bytes()) for p in inputs};ok('source_unchanged',initial==final)
result=dict(status='passed_static_only',checks=checks,controls=controls,imports=imports,message_24=selected[0],windows=windows,limitations=['no native execution or TX capture','conditional C8 context not semantically identified','full shutdown callees/CRT queue flush not exhaustively followed','no database save acknowledgement established'])
(OUT/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(OUT/'source-sha256.json').write_text(json.dumps(dict(before=initial,after=final),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(checks),windows=len(windows),controls=controls,imports=imports),ensure_ascii=False))
