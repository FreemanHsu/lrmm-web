"""Read SHA-256 of running ZoneServer executables without changing game state."""
import argparse
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from check_inventory_save import load_credentials, run_console

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--setup-doc', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
result = run_console({**load_credentials(args.setup_doc), 'operation': 'server_fingerprint'})
if not result['fingerprints'] or not any(row['path'].startswith('/proc/') for row in result['fingerprints']):
    raise RuntimeError('No running ZoneServer fingerprint found')
result.pop('rows', None)
result.pop('tabular_rows', None)
result['observed_at_utc'] = datetime.now(timezone.utc).isoformat()
result['probe_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
result['research_reference_sha256'] = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
result['all_match_research_reference'] = all(row['sha256'] == result['research_reference_sha256'] for row in result['fingerprints'])
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
