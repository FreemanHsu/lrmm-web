"""Root-only reviewed cache publication. No network or configuration access."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read_js(p):return json.JSONDecoder().raw_decode(p.read_text().split('window.GAMEPLAY_ASSETS=',1)[1])[0]
def main():
    pet=ROOT/'var/t906-root-pet-target-01';actor=ROOT/'var/t906-root-gameplay-208-01'
    isolated=Path('/Users/jun/.codex/worktrees/t906/lrmm-web/var/t906')
    compared=[]
    for source,other in [(pet,isolated/'pet-target-01'),(actor,isolated/'gameplay-208-01')]:
        for p in sorted(source.rglob('*')):
            if p.is_file():
                rel=p.relative_to(source);assert p.read_bytes()==(other/rel).read_bytes(),str(rel)
                compared.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p)})
    web=ROOT/'web';before=read_js(web/'gameplay-assets.js');new=read_js(actor/'gameplay-assets.js')
    assert set(new)=={'208'} and '208' not in before
    manifest_path=ROOT/'assets-manifest.json';manifest=json.loads(manifest_path.read_text())
    preserved={n:sha(web/n)for n in manifest['files']if n!='gameplay-assets.js'}
    assert not (web/'pet-target').exists()
    shutil.copytree(pet,web/'pet-target');shutil.copyfile(actor/'gameplay/208.png',web/'gameplay/208.png')
    (web/'gameplay-assets.js').write_text('window.GAMEPLAY_ASSETS='+json.dumps({**before,**new},ensure_ascii=False,separators=(',',':'))+';\n')
    after=read_js(web/'gameplay-assets.js');assert all(after[k]==v for k,v in before.items())
    assert all(sha(web/n)==h for n,h in preserved.items())
    paths=[web/'gameplay-assets.js',web/'gameplay/208.png',*sorted((web/'pet-target').iterdir())]
    for p in paths:manifest['files'][p.relative_to(web).as_posix()]={'bytes':p.stat().st_size,'sha256':sha(p)}
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    report={'status':'passed','offline_only':True,'compared':compared,'preserved_actors':sorted(before),'preserved_cache_count':len(preserved),'published':{p.relative_to(web).as_posix():sha(p)for p in paths}}
    (ROOT/'var/t907-cache-publication.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','compared':len(compared),'preserved_actors':len(before),'preserved_cache':len(preserved)}))
if __name__=='__main__':main()
