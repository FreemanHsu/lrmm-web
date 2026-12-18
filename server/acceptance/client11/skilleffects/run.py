"""Offline combat overlays. Only the Go compiler needs the local module cache."""
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BASE='eab4619c'
PIN='890f5f0398bdbfc2f92f50f3943cb0a0aea3af143aa2ad8c38a8345d115145d9'
CAT='dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa'
TESTS=('TestClient11Effects','TestClient11Spells','TestAdvancedWards','TestAdvancedSkills',
       'TestAreaResistAndStatus','TestSpecializations','TestSpecializationActualHealing',
       'TestFireballAdmissionAndInterrupt','TestPetCast','TestHealingAndFocus',
       'TestCastOutcomesCostAndRangeRecheck')


def sources():
    paths=['server/internal/'+name for name in ('combat','world','store','maps','tuning')]
    paths.extend(['server/content/v010.json','server/go.mod','server/go.sum'])
    subprocess.run(['git','diff','--exit-code','--quiet',BASE,'--',*paths],cwd=ROOT,check=True)
    files=[HERE/'effects.go.in',HERE/'run.py',HERE/'mapping.tsv',HERE.parent/'coverage/combat.go.in']
    for rel in paths:
        p=ROOT/rel
        files.extend(p.glob('*.go') if p.is_dir() else [p])
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def main():
    if not __debug__ or Path.cwd()!=ROOT:
        raise SystemExit('Run from worktree root with assertions enabled')
    os.umask(0o077)
    out=Path(tempfile.mkdtemp(prefix='client11-effects-',dir='/private/tmp'))
    print(out,flush=True)
    before=sources()
    published=json.loads((ROOT/'server/content/v010.json').read_bytes())
    assert published['id']==CAT
    skills={r['Key']:r for r in published['catalog']['skills']}
    assert len(skills)==30
    env={k:os.environ[k] for k in ('PATH','HOME','USER') if k in os.environ}
    env.update(GOCACHE=str(out/'cache'),TMPDIR=str(out),GOPATH=str(out/'go'),
               GOMODCACHE=str(ROOT/'var/s1/go/pkg/mod'),GOENV='off',GOWORK='off',
               GOPROXY='off',GOSUMDB='off',GOTOOLCHAIN='local',GOVCS='*:off')
    overlay={}
    for path,name in [(HERE/'effects.go.in','effects'),(HERE.parent/'coverage/combat.go.in','spells')]:
        target=ROOT/'server/internal/combat'/('client11_'+name+'_test.go')
        assert not os.path.lexists(target)
        overlay[str(target)]=str(path)
    spec=out/'overlay.json'
    spec.write_text(json.dumps({'Replace':overlay}))
    cmd=['/opt/homebrew/bin/go','test','-overlay',str(spec),'-mod=readonly','-count=1','-v',
         '-run','^('+'|'.join(TESTS)+')$','./internal/combat']
    with (out/'go.log').open('x') as log:
        subprocess.run(cmd,cwd=ROOT/'server',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    lines=(out/'go.log').read_text().splitlines()
    passed=[r.split()[2] for r in lines if r.lstrip().startswith('--- PASS: ')]
    assert not any('--- SKIP:' in r for r in lines)
    effects={f'TestClient11Effects/{k}/rank{r}' for k in skills for r in (1,2,3)}
    assert Counter(passed)==Counter(set(TESTS)|effects)
    admissions=[json.loads(r.removeprefix('C11 skills ')) for r in lines if r.startswith('C11 skills ')]
    assert len({(v['type'],v['key'],v['rank']) for v in admissions})==len(admissions)==252
    assert Counter((v['type'],v['rank']) for v in admissions)==Counter({(t,r):21 for t in range(4) for r in (1,2,3)})
    assert set(skills)=={v['key'] for v in admissions}
    for v in admissions:
        s=skills[v['key']]
        assert (v['mp'],v['cooldown_ms'])==(s['MP'],s['Cooldown'])
        assert (v['hero_delta'],v['pet_delta'])==((0,v['mp']) if v['pet'] else (v['mp'],0))
    def table(p):
        with p.open() as f:
            return list(csv.DictReader(f,delimiter='\t'))
    items={r['id']:r for r in table(ROOT/'docs/evidence/client-phase-11/matrix/items.tsv')}
    rows=table(HERE/'mapping.tsv')
    assert [r['id'] for r in rows]==['B'+str(i) for i in range(44,77)]
    for row in rows:
        item=items[row['id']]
        assert row['legacy']==item['name']
        keys=row['keys'].split(',')
        if row['id']!='B44':
            assert item['old_ref']=='skill:'+keys[0]
        row['cases']=[f'TestClient11Effects/{k}/rank{r}' for k in keys for r in (1,2,3)]
        if row['id']=='B44':
            row['cases'].append('TestAdvancedWards')
        assert set(row['cases'])<=set(passed)
    assert sources()==before
    report=dict(kind='synthetic-go-only',base=BASE,reference_package=PIN,manifest=CAT,
                skills=30,effects=len(effects),admissions=len(admissions),items=len(rows),
                tests=TESTS,go_log_sha256=hashlib.sha256((out/'go.log').read_bytes()).hexdigest())
    print(report)
    (out/'summary.json').write_text(json.dumps(dict(report,rows=rows,sources=before),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
