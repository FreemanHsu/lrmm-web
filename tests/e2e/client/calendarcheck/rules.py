"""Offline Go overlay. No database, network, app process or clock changes."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from ..lab import ROOT, CONTENT, digest
from ..source_catalog import source_catalog
from ..upgrade.run import PINS as UPGRADE_FILES

HERE = Path(__file__).resolve().parent
CAT = ROOT/'server/content/v010.json'
BOUNTIES = (405,502,506,602,610,704,708,802,812)
EXPECTED = {(1,2,354):0,(1,2,355):0,(1,2,356):0,
            (2,1,354):1,(2,1,355):1,(2,1,356):1,(2,2,357):1,
            (139,2,4418):10,(201,2,8624):3,(202,2,8624):5,(401,2,376):1}


def book():
    # Used by observe.py for the pinned, installed client-11 sessions only.
    assert digest(CAT)==UPGRADE_FILES['content/v010.json']
    cat = json.loads(CAT.read_bytes())
    assert cat['id']==CONTENT
    return _rows(cat)


def source_book():
    return _rows(source_catalog(), 94)


def _rows(cat, count=80):
    quests = {q['id']:q for q in cat['catalog']['quests']}
    assert len(quests)==count and sorted(k for k,v in quests.items() if v['repeat'])==list(BOUNTIES)
    return quests


def parse(output, quests):
    assert all('--- PASS: '+k+' ' in output for k in ('TestCalendar11','TestMaterial11'))
    stages, materials = Counter(), {}
    for line in output.splitlines():
        if line.startswith('A4 '):
            n,i,k,x,r = map(int,line.split()[1:])
            assert (k,x,r)==(quests[n]['kills'],quests[n]['xp'],2)
            stages[n,i]+=1
        if line.startswith('MAT '):
            n,i,k,b,a = map(int,line.split()[1:])
            key = n,i,k
            assert key not in materials and b>=dict(quests[n]['materials'][i-1])[k] and a>=0
            materials[key] = b-a
    assert stages==Counter((n,i) for n in BOUNTIES for i in range(2))
    assert materials==EXPECTED
    return dict(bounties=list(BOUNTIES),rounds_per_trace=2,materials=[[*k,v] for k,v in materials.items()])


def main():
    if not __debug__ or Path.cwd()!=ROOT:
        raise SystemExit('run from checkout with assertions')
    src = ROOT/'server/internal/quests'
    sources = sorted(p for p in src.glob('*.go') if not p.name.endswith('_test.go'))
    assert {p.name for p in sources}=={'quests.go','publication.go','expedition.go'}
    sources.extend([ROOT/'server/internal/store/adventure.go',ROOT/'server/internal/tuning/values.go'])
    for path in sources:
        assert not re.search(r'["`]time["`]|\b(?:CURRENT_DATE|CURRENT_TIMESTAMP|date_trunc|now)\b',
                             path.read_text(),re.I), 'review direct calendar use'
    target = src/'calendar11_test.go'
    test = HERE/'boundary.go.in'
    assert not os.path.lexists(target)
    with tempfile.TemporaryDirectory(prefix='calendar11-') as tmp:
        spec = Path(tmp)/'overlay.json'
        spec.write_text(json.dumps({'Replace':{str(target):str(test)}}))
        env = {k:v for k,v in os.environ.items() if k in ('PATH','HOME','USER')}
        env.update(GOPATH=str(ROOT/'var/s1/go'),GOCACHE=tmp+'/cache',TMPDIR=tmp,
                   GOENV='off',GOPROXY='off',GOSUMDB='off',GOWORK='off',GOTOOLCHAIN='local')
        cmd = ['/opt/homebrew/bin/go','test','-mod=readonly','-count=1','-v','-overlay',str(spec),
               '-run','^Test(Calendar|Material)11$','./internal/quests']
        output = subprocess.check_output(cmd,cwd=ROOT/'server',env=env,text=True,timeout=300)
    report = parse(output,source_book())
    report.update(kind='synthetic-reload',clock_changed=False,observed_midnight=False,
        dates_are_labels_only=True,zone='Asia/Shanghai',direct_calendar_references=0,
        sources={str(p.relative_to(ROOT)):digest(p) for p in [*sources,test,src/'quests_test.go',CAT,Path(__file__)]})
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
