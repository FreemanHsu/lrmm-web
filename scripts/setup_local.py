"""Import local assets and optional existing launcher credentials without logging secrets."""
import argparse,hashlib,json,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--client-root',type=Path,help='Original client folder containing data/ and MixMaster.exe')
    p.add_argument('--preview-output',type=Path,help='Existing generated preview output directory')
    p.add_argument('--launcher',type=Path,help='Optional existing account launcher; credentials stay in ignored config.local.json')
    p.add_argument('--character',default='arlen1707')
    args=p.parse_args()
    config_path=ROOT/'config.local.json'
    config=json.loads(config_path.read_text())if config_path.exists()else{}
    if args.client_root:
        client=args.client_root.expanduser().resolve()
        if not (client/'data').is_dir():p.error('client root must contain data/')
        config['client_root']=str(client)
    if args.launcher:
        if 'account'in config or 'password'in config:p.error('Local credentials already configured; edit the ignored local file explicitly to replace them')
        lines=args.launcher.read_bytes().decode('gb18030').splitlines()
        argv=next((line.split()[1:]for line in lines if line.startswith('MixMaster.exe')),None)
        if not argv or len(argv)<6:p.error('Unrecognized original launcher format')
        config.update(version=float(argv[0]),account=argv[4],password=argv[5],character=args.character)
    if config:
        descriptor=os.open(config_path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(descriptor,'w')as f:json.dump(config,f,ensure_ascii=False,indent=2);f.write('\n')
        config_path.chmod(0o600)
    if args.preview_output:
        manifest=json.loads((ROOT/'assets-manifest.json').read_text())['files']
        # Validate all files before writing anything to the local cache.
        for name,meta in manifest.items():
            source=args.preview_output/name
            if not source.is_file()or hashlib.sha256(source.read_bytes()).hexdigest()!=meta['sha256']:
                p.error('Missing or changed cached asset: '+name+'; rebuild from original files instead')
        for name in manifest:
            target=ROOT/'web'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(args.preview_output/name,target)
        print(f'Imported {len(manifest)} verified generated assets.')
    (ROOT/'var').mkdir(exist_ok=True)
    print('Local setup complete; credentials are not printed or tracked.')
if __name__=='__main__':main()
