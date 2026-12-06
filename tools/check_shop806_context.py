"""T092 fixed readonly current806 attributes and Zone executable hashes."""
import argparse,datetime,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('idx','type','price','maxCnt','require_level','require_type','require_value','equip_type','equip_part0','equip_part1','equip_part2','block_part0','block_part1','duration','duration_type','restrict_type','make_synergy_type','make_synergy_level')
QUERY='SELECT '+','.join(FIELDS)+' FROM S_Data.s_item WHERE idx=806;'
EXPECTED=[806,2,200,0]+[0]*14
SERVER='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.resolve();assert out.is_relative_to(ROOT/'var') and not out.exists()
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline' and not state['connected']
 credentials=load_credentials(a.setup_doc);result=run_console({**credentials,'query':QUERY});fingerprint=run_console({**credentials,'operation':'server_fingerprint'})
 report={'read_only':True,'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query':QUERY,'fields':FIELDS,'rows':result['tabular_rows'],
         'matches_research':result['tabular_rows']==[EXPECTED],'fingerprints':fingerprint['fingerprints'],
         'all_fingerprints_match_research':bool(fingerprint['fingerprints']) and all(r['sha256']==SERVER for r in fingerprint['fingerprints']),
         'console_logged_out':result['console_logged_out'] and fingerprint['console_logged_out'],'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'limits':['Current SQL and executable hashes, not process-memory item table or economic outcome','No purchase, use, currency change or database write']}
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report[k] for k in ('rows','matches_research','all_fingerprints_match_research','console_logged_out')}))
 if not report['matches_research'] or not report['all_fingerprints_match_research']:raise ValueError('Current context differs; do not enable purchase')
if __name__=='__main__':main()
