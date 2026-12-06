"""Fixed SELECT of NPC configuration column names; no account or game mutation."""
import argparse
import hashlib
import json
from pathlib import Path
from check_inventory_save import load_credentials,run_console
QUERY="SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',COLUMN_NAME) FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA='S_Data' AND TABLE_NAME='s_npc' ORDER BY ORDINAL_POSITION;"
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run_console({**load_credentials(a.setup_doc),'query':QUERY})
    result={'read_only':r['read_only'],'query':QUERY,'columns':r['npc_columns'],'probe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if not result['columns']:raise ValueError('No s_npc columns returned')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
