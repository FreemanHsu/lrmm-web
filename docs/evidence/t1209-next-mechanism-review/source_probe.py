"""T1209 bounded original business-file scan. No Lua/SQL/network execution."""
import hashlib,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=ROOT/'var/t1209'
sys.path.insert(0,str(ROOT/'tools'))
from research_hp_item import RawExt,ROOT_IMAGE
from research_npc_dialog import Lua51Reader,LUA_OPS
from research_option_upgrade import member
sha=lambda b:hashlib.sha256(b).hexdigest()
def entries(fs,ino):
 b=fs.content(ino);at=0;out=[]
 while at<len(b):
  child,length,count,kind=struct.unpack_from('<IHBB',b,at)
  assert length>=8 and at+length<=len(b) and count<=length-8
  name=b[at+8:at+8+count]
  if child and name not in (b'.',b'..'):out.append((name,child,kind))
  at+=length
 return out
def lookup(fs,path):
 ino=2
 for part in path.split('/'):
  choices=[child for name,child,_ in entries(fs,ino) if name==part.encode()]
  assert len(choices)==1,(path,part)
  ino=choices[0]
 return ino
def protos(p):
 yield p
 for child in p['children']:yield from protos(child)
fs=RawExt(ROOT_IMAGE);files=[];matches=[];errors=[]
try:
 path='root/mm2/server/zs1/script';folder=entries(fs,lookup(fs,path));assert len(folder)<1000
 total=0
 for name,ino,kind in sorted(folder):
  if not name.endswith(b'.lua'):continue
  data=fs.content(ino);total+=len(data);assert total<=32*1024*1024
  try:label=name.decode('utf8')
  except UnicodeError:label=name.decode('gb18030')
  row=dict(file=label,bytes=len(data),sha256=sha(data));files.append(row)
  if data.startswith(b'\x1bLua'):
   try:
    reader=Lua51Reader(data);top=reader.prototype();assert reader.pos==len(data)
    for p in protos(top):
     hit=[i for i,c in enumerate(p['constants']) if (type(c) in (int,float) and c==8114) or (type(c)is str and re.search(r'(?<!\d)8114(?!\d)',c))]
     if hit:
      code=[]
      for pc,w in enumerate(p['code'],1):
       op,a,b,c=w&63,(w>>6)&255,w>>23,(w>>14)&511
       line=dict(pc=pc,op=LUA_OPS[op],a=a,b=b,c=c)
       if op in (1,5,7):line['constant']=p['constants'][w>>14]
       if op in (22,31,32):line['target']=pc+1+(w>>14)-131071
       code.append(line)
      matches.append(dict(**row,kind='bytecode',offset=p['offset'],lines=[p['first'],p['last']],constants=p['constants'],hit_indices=hit,code=code))
   except Exception as e:errors.append(dict(**row,error=type(e).__name__+': '+str(e)))
  else:
   try:text=data.decode('gb18030')
   except UnicodeError:text=data.decode('utf8')
   lines=text.splitlines();hits=[i for i,l in enumerate(lines) if re.search(r'(?<!\d)8114(?!\d)',l)]
   if hits:matches.append(dict(**row,kind='source',hits=[dict(line=i+1,context=[dict(line=j+1,text=lines[j]) for j in range(max(0,i-8),min(len(lines),i+9))]) for i in hits]))
 sales=member(fs,'s_npc_sale.MYD');assert len(sales)%10==0
 sale_matches=[dict(offset=at,npc=npc,sale_type=typ,item=item,buy_ratio=ratio) for at in range(0,len(sales),10) for marker,npc,typ,item,ratio in [struct.unpack_from('<BHBIH',sales,at)] if marker==255 and item==8114]
 table_names=[name.decode() for name,_,_ in entries(fs,lookup(fs,'var/lib/mysql/S_Data')) if name.endswith((b'.frm',b'.MYD')) and any(k in name.lower() for k in (b'item',b'drop',b'reward',b'quest'))]
finally:fs.f.close()
result=dict(scope='fixed original script directory and s_npc_sale only; no execution or current config',script_directory=path,file_count=len(files),total_bytes=total,files=files,matches=matches,parse_errors=errors,sale_sha256=sha(sales),sale_rows=len(sales)//10,sale_matches=sale_matches,candidate_static_table_names=sorted(table_names))
(OUT/'source-probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('files','matches')},ensure_ascii=False,indent=2));print('matching scripts/prototypes',[(r['file'],r.get('lines'))for r in matches])
