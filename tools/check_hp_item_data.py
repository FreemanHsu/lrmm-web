"""Read only the two current server configuration rows for ordinary HP potion 3704."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from check_inventory_save import load_credentials, run_console

QUERY = ('SELECT item_idx,effective_type,effective_sub_type,effective_value FROM S_Data.s_ItemEffectiveData WHERE item_idx=3704; '
         'SELECT idx,type,maxCnt,require_level,require_type,require_value,equip_type,duration_type,restrict_type FROM S_Data.s_item WHERE idx=3704;')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--setup-doc', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
result = run_console({**load_credentials(args.setup_doc), 'query': QUERY})
rows = result['tabular_rows']
if len(rows) != 2 or [len(row) for row in rows] != [4, 9]:
    raise RuntimeError('Unexpected server item table shape; no assumptions applied')
report = {'read_only': True, 'query': QUERY, 'rows': rows,
          'matches_offline_reference': rows == [[3704, 1, 10, 65535], [3704, 2, 999, 0, 0, 0, 0, 0, 262]],
          'observed_at_utc': datetime.now(timezone.utc).isoformat(),
          'probe_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report))
