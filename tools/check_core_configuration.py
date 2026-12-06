"""Read only CORE_RATE and hashes from active ZoneServer cwd configuration."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state'))
 if s['phase']!='offline' or s['connected']:raise ValueError('Exclusive offline inspection required')
 r=run_console({**load_credentials(a.setup_doc),'operation':'core_configuration'})
 result={k:r[k] for k in ('read_only','console_logged_out','core_config_hashes','core_config_rates')}
 result.update(runtime_multiplier_verified=False,probe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
 if len(result['core_config_rates'])!=2:raise ValueError('Expected both current ZoneServer configuration rates')
