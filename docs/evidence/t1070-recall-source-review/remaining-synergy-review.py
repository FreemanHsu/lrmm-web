"""Fixed local original branch evidence; no runtime or DB access."""
import hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import virtual_read
from protocol import crypt,TABLE
OUT=Path(__file__).parent
base=Path('/Users/jun/Repos/lrmm-web/var/research-sources')
paths={'server':base/'ZoneServer','asm':base/'ZoneServer.asm','monster_sct':Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/monster.sct')}
pins={'server':'5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb','asm':'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea','monster_sct':'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820'}
blobs={k:p.read_bytes() for k,p in paths.items()}
for k,b in blobs.items():assert hashlib.sha256(b).hexdigest()==pins[k]
windows=[]
for label,start,end in [('race and level-step key',0x806b570,0x806b5bd),('remove source from its group; min representative and return',0x806bdb0,0x806bf49),('divide-list wrapper',0x806bd30,0x806bdb0),('remaining same-group representative branch',0x80ab74d,0x80ab8b2)]:
 raw=virtual_read(blobs['server'],start,end-start)
 lines=[line for line in blobs['asm'].decode().splitlines() if (m:=re.match(r'\s*([0-9a-f]+):',line)) and start<=int(m[1],16)<end]
 windows.append(dict(label=label,start=hex(start),end_exclusive=hex(end),sha256=hashlib.sha256(raw).hexdigest(),hex=raw.hex(),assembly=lines))
monsters={}
for line in crypt(blobs['monster_sct'],123,TABLE[500]).decode('gb18030').splitlines():
 cols=line.split('\t')
 if cols[0] in ('543','2034','2035'):monsters[cols[0]]=dict(columns=cols,race=int(cols[4]),line_sha256=hashlib.sha256(line.encode()).hexdigest())
assert monsters['2035']['race']==7 and monsters['2034']['race']==6
result=dict(sources={k:dict(path=str(p),sha256=pins[k],size=len(blobs[k])) for k,p in paths.items()},windows=windows,original_client_monsters=monsters,conclusion='If current server monster races match pinned original client races, source2035 and remaining2034 have distinct keys regardless of level-step; source group becomes empty and BattleOff returns after MinuseHench=1 without remaining BC. Original synergy=1 does not establish a shared group.',current_server_config_directly_verified=False,actual_remaining_recall_executed=False,non_source_guard_unchanged=True)
(OUT/'remaining-synergy-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
for k,p in paths.items():assert hashlib.sha256(p.read_bytes()).hexdigest()==pins[k]
print(json.dumps(dict(native_windows=len(windows),original_races={'2035':7,'2034':6},current_server_config_directly_verified=False)))
