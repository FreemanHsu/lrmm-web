"""Read-only current NPC placement for reviewed dialog candidates and nearby maps."""
import argparse,json,hashlib
from pathlib import Path
from check_inventory_save import load_credentials,run_console
QUERY='SELECT idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE idx IN (263,283,295) OR (birth_zone_idx IN (57,111,112) AND type IN (51,52)) ORDER BY birth_zone_idx,idx;'
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 r=run_console({**load_credentials(a.setup_doc),'query':QUERY})
 result={'read_only':r['read_only'],'query':QUERY,'rows':r['tabular_rows'],'probe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
