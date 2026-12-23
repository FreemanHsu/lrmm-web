"""Compile and exercise the high7 renderer against the in-memory S8-B account store."""
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace

from server.acceptance.client11.fixture import ROOT, render, restricted_env, save


TEST=r"""
func TestStorage(t *testing.T) {
    if err:=validate(); err!=nil {t.Fatal(err)}
    atlas,err:=maps.Load()
    if err!=nil {t.Fatal(err)}
    for _,pair:=range plans {
        f:=new(memory)
        if _,err:=prepare(t.Context(),f,pair); err!=nil || !f.released || len(f.changes)!=2 {
            t.Fatal("fixture did not complete",err)
        }
        for _,ch:=range f.changes {
            a:=ch.Assets
            if len(a.Pets)!=81 || len(a.Bag)!=7 || len(a.MixMiss)!=0 || a.MixSkill!=0 || a.BoundGold!=25000 {
                t.Fatal("unexpected setup")
            }
            ch.Hero.Map,ch.Hero.Cell,ch.Hero.EntryLayer="057",maps.Cell{91,110},254
            for i,p:=range a.Pets[3:] {
                if p.Place!="vault" || p.Slot!=i || !p.Bound || p.HP!=p.MaxHP || p.MP!=p.MaxMP ||
                   p.Kind!=[]int{2,85}[i%2] {t.Fatal("storage") }
            }
            for i,p:=range a.Pets[3:5] {
                if code:=pets.Apply(atlas,&ch,pets.Command{Action:"pet_pocket", Target:p.ID,Slot:i},nil); code!="" {
                    t.Fatal(code)
                }
            }
            // The ordinary pre-confirmation check never rolls or charges.
            code:=pets.Apply(atlas,&ch,pets.Command{Action:"pet_mix",Target:a.Pets[3].ID,Other:a.Pets[4].ID},nil)
            if code!="CONFIRM_MIX" || ch.Assets.BoundGold!=25000 { t.Fatal(code) }
        }
    }
}
"""


def main():
    if not __debug__ or ROOT!=Path.cwd():
        raise SystemExit('Expected client-11 worktree root and assertions')
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as temp:
        folder=Path(temp)
        site=SimpleNamespace(root=folder,profile=folder/'unavailable',system_id='1')
        source=render(site,False,storage=True)
        original=ROOT/'server/acceptance/s8b'
        tests=(original/'main_test.go').read_text()
        tests=tests.replace('import (','import (\n "lrmm/internal/maps"\n "lrmm/internal/pets"',1)
        (folder/'main.go').write_text(source)
        (folder/'main_test.go').write_text(tests+TEST)
        overlay=folder/'overlay.json'
        save(overlay,dict(Replace={str(original/n):str(folder/n) for n in ('main.go','main_test.go')}))
        env=dict(restricted_env(),GOPATH=str(ROOT/'var/s1/go'),GOCACHE=str(folder/'cache'),
                 GOENV='off',GOPROXY='off',GOWORK='off',GOTOOLCHAIN='local',GOSUMDB='off')
        subprocess.run(['/opt/homebrew/bin/go','test','-overlay',overlay,'-mod=readonly','-run',
                        '^(TestStorage|TestIsolation)$','./acceptance/s8b'],cwd=ROOT/'server',
                       env=env,check=True)


if __name__=='__main__':
    main()
