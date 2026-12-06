"""Hash Lua files under each running ZoneServer's actual cwd; no Lua execution."""
import argparse,hashlib,json,datetime
from pathlib import Path
from check_inventory_save import load_credentials,run_console
REFERENCE='7db0a0d984eb415f387e4cdb2b0b95b288e8a10995fd5e11426d38578e8c8cb9'
def decode(value):
    raw=bytes.fromhex(value)
    try:return raw.decode('utf8')
    except UnicodeDecodeError:return raw.decode('gb18030')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 r=run_console({**load_credentials(a.setup_doc),'operation':'npc_deployment'})
 if not r['npc_scripts']:raise ValueError('No deployment fingerprint rows returned')
 groups={}
 for row in r['npc_scripts']:
    root=decode(row['root_hex']);name=decode(row['name_hex']);key=(row['pid'],root)
    groups.setdefault(key,[]).append({'file':name,'sha256':row['sha256'],'candidate_295_literals':row['candidate_295_literals']})
 servers=[]
 for (pid,root),rows in groups.items():
    rows.sort(key=lambda x:x['file']);digest=hashlib.sha256(''.join(x['file']+'\0'+x['sha256']+'\n' for x in rows).encode()).hexdigest()
    servers.append({'pid':pid,'script_root':root,'manifest_sha256':digest,'matches_research_copy':digest==REFERENCE,'files':rows})
 result={'read_only':True,'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'servers':servers,
         'limits':['current files and process cwd; Lua VM globals are not dumped'],'probe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps([{k:v for k,v in x.items() if k!='files'}|{'files':len(x['files'])} for x in servers]))
