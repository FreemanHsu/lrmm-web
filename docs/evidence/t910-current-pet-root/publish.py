"""Root publication of independently rebuilt three-pet base art, preserve old cache."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.JSONDecoder().raw_decode(p.read_text().split('window.GAMEPLAY_ASSETS=',1)[1])[0]
def main():
    build=ROOT/'var/t910-root-build';other=Path('/Users/jun/.codex/worktrees/t910/lrmm-web/var/t910/build');web=ROOT/'web'
    paths=[p for p in build.rglob('*')if p.is_file()]
    assert all(p.read_bytes()==(other/p.relative_to(build)).read_bytes()for p in paths)
    before=load(web/'gameplay-assets.js');new=load(build/'gameplay-assets.js')
    assert set(new)=={'341','327','278'} and not set(new)&set(before)
    mp=ROOT/'assets-manifest.json';manifest=json.loads(mp.read_text())
    preserved={n:sha(web/n)for n in manifest['files']if n!='gameplay-assets.js'}
    for key in new:shutil.copyfile(build/f'gameplay/{key}.png',web/f'gameplay/{key}.png')
    (web/'gameplay-assets.js').write_text('window.GAMEPLAY_ASSETS='+json.dumps({**before,**new},ensure_ascii=False,separators=(',',':'))+';\n')
    after=load(web/'gameplay-assets.js');assert all(after[k]==v for k,v in before.items())
    assert all(sha(web/n)==h for n,h in preserved.items())
    changed=['gameplay-assets.js']+[f'gameplay/{k}.png'for k in new]
    for n in changed:manifest['files'][n]={'bytes':(web/n).stat().st_size,'sha256':sha(web/n)}
    mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    result={'status':'passed','all_isolated_outputs_equal':len(paths),'preserved_actors':sorted(before),'preserved_cache_files':len(preserved),'published':{n:sha(web/n)for n in changed}}
    (ROOT/'var/t910-publication.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k!='published'and k!='preserved_actors'}))
if __name__=='__main__':main()
