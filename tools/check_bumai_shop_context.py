"""T089 fixed read-only current NPC66/3704 configuration and original menu."""
import argparse,datetime,hashlib,json,sys,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'gateway'))
from protocol import crypt,TABLE
QUERY=('SELECT 1,idx,type,birth_zone_idx,birth_zone_x,birth_zone_y,0 FROM S_Data.s_npc WHERE idx=66 '
       'UNION ALL SELECT 2,npc_idx,sale_type,sale_idx,buy_ratio,0,0 FROM S_Data.s_npc_sale WHERE npc_idx=66 '
       'UNION ALL SELECT 3,idx,type,price,maxCnt,require_level,restrict_type FROM S_Data.s_item WHERE idx=3704;')
SCT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/N0066.sct')
SHA='926b3e8583d2fd74ea853f2291d3a9676914bed5bdf663045da3ddec443f2b39'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.resolve();assert out.is_relative_to(ROOT/'var') and not out.exists()
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline' and not state['connected']
 raw=SCT.read_bytes();assert hashlib.sha256(raw).hexdigest()==SHA
 plain=crypt(raw,123,TABLE[500]).decode('gb18030');header=plain.splitlines()[0].split('\t');assert header[0]=='66' and header[5]=='2'
 result=run_console({**load_credentials(a.setup_doc),'query':QUERY});rows=result['tabular_rows'];assert rows and all(len(row)==7 and row[0] in (1,2,3) for row in rows)
 report={'read_only':True,'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query':QUERY,'rows':rows,'npc_sct_sha256':SHA,'npc_sct_plain':plain,
         'console_logged_out':result['console_logged_out'],'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'limits':['Current configuration and pinned original menu only, not current runtime catalog or purchase','No game request, currency/item mutation or DB write']}
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'npc':[r for r in rows if r[0]==1],'sale_rows':sum(r[0]==2 for r in rows),'3704':[r for r in rows if r[0]==2 and r[3]==3704],'console_logged_out':report['console_logged_out']}))
if __name__=='__main__':main()
