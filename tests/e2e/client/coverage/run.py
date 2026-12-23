"""No service or database. Overlay local tests, verify distinct results against the pinned publication."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CAT = ROOT/'server/content/v010.json'
PIN = 'dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa'
GO = '/opt/homebrew/bin/go'


def go_tests(folder, grids):
    profile = {k:v for k,v in os.environ.items() if k in ('PATH','HOME','TMPDIR','USER')}
    profile.update(GOPATH=str(ROOT/'var/s1/go'),GOCACHE=str(ROOT/'var/s1/buildcache'),
                   GOENV='off',GOPROXY='off',GOSUMDB='off',GOWORK='off',GOTOOLCHAIN='local')
    def go(*args):
        return subprocess.check_output([GO,*args],cwd=ROOT/'server',env=profile)
    assert go('run','./cmd/catalog')==CAT.read_bytes()
    if grids:
        (folder/'grids.json').write_bytes(go('run','./acceptance/client11/coverage/grid'))
    overlay = {}
    for package in ['combat','quests','pets']:
        path = ROOT/'server/internal'/package/'client11_test.go'
        assert not os.path.lexists(path)
        overlay[str(path)] = str(HERE/(package+'.go.in'))
    spec = folder/'overlay.json'
    spec.write_text(json.dumps({'Replace':overlay}))
    checks = 'TestClient11.*|TestAtlasNavigation|TestPublishedMapGraph|TestStations|TestHuntRecipesThroughRevival|TestEachPublishedChapter|TestFullExpedition|TestSevenStages|TestCastOutcomesCostAndRangeRecheck|TestAdvancedSkills|TestSpecializations'
    cmd = [GO,'test','-overlay',str(spec),'-mod=readonly','-count=1','-v','-run','^('+checks+')$',
           './internal/combat','./internal/pets','./internal/quests','./internal/maps','./internal/world']
    result = subprocess.run(cmd,cwd=ROOT/'server',env=profile,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (folder/'go.log').write_text(result.stdout)
    if result.returncode:
        print('\n'.join(line[:400] for line in result.stdout.splitlines() if not line.startswith('C11 '))[-4000:])
        result.check_returncode()
    rows = {'skills':[], 'recipes':[], 'quests':[]}
    for line in result.stdout.splitlines():
        if line.startswith('C11 '):
            _,key,value = line.split(' ',2)
            rows[key].append(json.loads(value))
    for test in checks.split('|')[1:]:
        assert '--- PASS: '+test+' ' in result.stdout,test
    return rows


def validate(rows,cat):
    skills = rows['skills']
    by_key = {x['Key']:x for x in cat['skills']}
    assert len(by_key)==30 and {r['key'] for r in skills}==set(by_key)
    assert Counter((r['type'],r['rank']) for r in skills)==Counter({(t,k):21 for t in range(4) for k in (1,2,3)})
    assert len({(r['type'],r['key'],r['rank']) for r in skills})==len(skills)
    assert set(Counter((r['type'],r['key']) for r in skills).values())=={3}
    for row in skills:
        skill = by_key[row['key']]
        assert row['mp']==skill['MP'] and row['cooldown_ms']==skill['Cooldown']
        assert (row['hero_delta'],row['pet_delta'])==((0,row['mp']) if row['pet'] else (row['mp'],0))
    recipes = {tuple(r[:2]):r for r in cat['companions']['recipes']}
    assert len(recipes)==len(rows['recipes'])==120
    assert sorted(r['recipe'] for r in rows['recipes'])==sorted(recipes.values())
    for row in rows['recipes']:
        a,b,*_ = row['recipe']
        assert row['attempts']==3 and row['fee_paid']==3*row['recipe'][-1]
        assert row['reverse_cost']==recipes.get((b,a),[0])[-1]
    quests = {q['id']:q for q in cat['quests']}
    assert len(quests)==len(rows['quests'])==80 and sorted(r['id'] for r in rows['quests'])==sorted(quests)
    for row in rows['quests']:
        expected = quests[row['id']]
        assert row['rounds']==(3 if expected['repeat'] else 1)
        assert all(row[k]==expected[k] for k in row if k!='rounds')


def sources():
    paths = [CAT,ROOT/'server/acceptance/client11/coverage/grid/main.go',*HERE.glob('*.go.in'),*HERE.glob('*.py'),HERE/'maps.js',
             ROOT/'tests/js/test_world_maps.js',ROOT/'server/internal/maps/atlas.json']
    for package in ('combat','maps','pets','quests','world','httpapi','store'):
        paths.extend((ROOT/'server/internal'/package).glob('*.go'))
    return {str(path.relative_to(ROOT)):sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def head():
    return subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()


def main():
    if not __debug__ or ROOT!=Path('/Users/jun/.codex/worktrees/client-11/lrmm-web') or Path.cwd()!=ROOT:
        raise SystemExit('Run from client-11 worktree with assertions')
    os.umask(0o077)
    ap=argparse.ArgumentParser()
    ap.add_argument('--go-only',action='store_true')
    args=ap.parse_args()
    folder = Path(tempfile.mkdtemp(prefix='coverage-',dir=HERE))
    print(folder,flush=True)
    start, before = head(), sources()
    publication = json.loads(CAT.read_bytes())
    assert publication['id']==PIN
    rows = go_tests(folder,not args.go_only)
    validate(rows,publication['catalog'])
    summary = dict(classification='offline-domain-synthetic',manifest=PIN,skills=30,
                   casts=len(rows['skills']),recipes=len(rows['recipes']),quests=len(rows['quests']),
                   deliveries=sum(r['rounds'] for r in rows['quests']))
    if not args.go_only:
        from .maps import check_maps
        rows['maps'] = check_maps(folder)
        summary.update(maps=len(rows['maps']),gates=sum(r['gates'] for r in rows['maps']))
    for name,values in rows.items():
        (folder/(name+'.json')).write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n')
    assert before==sources(),'Code changed during run'
    (folder/'sources.json').write_text(json.dumps(before,indent=2)+'\n')
    summary['files'] = {p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir()) if p.is_file()}
    summary.update(start_head=start,head=head())
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    main()
