"""Offline combat overlays. Only the Go compiler needs the local module cache."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from ..lab import PINS

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]

BASES={'rc6':'eab4619c','rc7':'f4f0ef4c'}
CAT='dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa'
TESTS=('TestClient11Effects','TestClient11Spells','TestAdvancedWards','TestAdvancedSkills',
       'TestAreaResistAndStatus','TestSpecializations','TestSpecializationActualHealing',
       'TestFireballAdmissionAndInterrupt','TestPetCast','TestHealingAndFocus',
       'TestCastOutcomesCostAndRangeRecheck')


def sources(base):
    paths=['server/internal/'+name for name in ('combat','world','store','maps','tuning')]
    paths.extend(['server/content/v010.json','server/go.mod','server/go.sum'])
    subprocess.run(['git','diff','--exit-code','--quiet',base,'--',*paths],cwd=ROOT,check=True)
    files=[HERE/'effects.go.in',HERE/'run.py',HERE/'mapping.tsv',HERE.parent/'coverage/combat.go.in']
    for rel in paths:
        p=ROOT/rel
        files.extend(p.glob('*.go') if p.is_dir() else [p])
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def main():
    if not __debug__ or Path.cwd()!=ROOT:
        raise SystemExit('Run from worktree root with assertions enabled')
    parser=argparse.ArgumentParser()
    parser.add_argument('candidate',choices=('rc6','rc7'),nargs='?',default='rc6')
    candidate=parser.parse_args().candidate
    os.umask(0o077)
    base=BASES[candidate]
    out=Path(tempfile.mkdtemp(prefix='client11-effects-',dir='/private/tmp'))
    print(out,flush=True)
    before=sources(base)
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
    items={r['id']:r for r in table(ROOT/'server/acceptance/client11/fixtures/matrix/items.tsv')}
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
    assert sources(base)==before
    report=dict(kind='synthetic-go-only',base=base,reference_package=PINS[candidate],manifest=CAT,
                skills=30,effects=len(effects),admissions=len(admissions),items=len(rows),
                tests=TESTS,go_log_sha256=hashlib.sha256((out/'go.log').read_bytes()).hexdigest())
    print(report)
    (out/'summary.json').write_text(json.dumps(dict(report,rows=rows,sources=before),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
