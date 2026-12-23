"""Local Go checks. No DSN or service access. Require individual PASS markers."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from ..lab import ROOT, CONTENT, PINS, digest, restricted_env, save

TESTS={
    'combat':['TestGain','TestClient11HeroThresholds'],
    'economy':['TestQuoteScope','TestBatchAndRare','TestBankBoundsAndView','TestRejectedOrders',
               'TestRoadsideShopsAndQuestStacks','TestUpgradedOrdinarySale','TestShopFundingAndResale',
               'TestRecoveryFlows','TestEveryRecipeWearAndPublication','TestWorkshopQuoteAndSpace',
               'TestUpgradePityAndRetry','TestUpgradeBoundFailureAndSort','TestStarterUpgrade','TestProgressionGear',
               'TestTierTradeAndResale','TestTierRoadsideQuotes'],
}


def main():
    if not __debug__ or ROOT!=Path.cwd() or ROOT!=Path('/Users/jun/.codex/worktrees/client-11/lrmm-web'):
        raise SystemExit('expected isolated tree with assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('candidate',choices=('rc6','rc7'),nargs='?',default='rc6')
    candidate=parser.parse_args().candidate
    os.umask(0o077)
    assert digest(ROOT/'var'/candidate/'SHA256SUMS')==PINS[candidate]
    out=ROOT/'var/client11'
    assert out.resolve()==out
    out.mkdir(exist_ok=True,parents=True)
    folder=Path(tempfile.mkdtemp(dir=out,prefix='limits-domain-'))
    print(folder,flush=True)
    env=dict(restricted_env(),GOWORK='off',GOPROXY='off',GOENV='off',GOSUMDB='off',
             GOPATH=str(ROOT/'var/s1/go'),GOCACHE=str(ROOT/'var/s1/buildcache'),GOTOOLCHAIN='local')
    path=ROOT/'server/internal/combat/client11_hero_test.go'
    assert not os.path.lexists(path)
    src=Path(__file__).with_name('hero_test.go.txt').resolve()
    overlay=folder/'overlay.json'
    save(overlay,dict(Replace={str(path):str(src)}))
    logs={}
    for pkg,tests in TESTS.items():
        cmd=['/opt/homebrew/bin/go','test','-overlay',str(overlay),'-mod=readonly','-count=1','-v',
             '-run','^('+'|'.join(tests)+')$','./internal/'+pkg]
        run=subprocess.run(cmd,cwd=ROOT/'server',env=env,text=True,stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT,timeout=300)
        log=folder/(pkg+'.log')
        with log.open('x') as f:
            f.write(run.stdout)
        print(run.stdout,flush=True)
        assert run.returncode==0 and 'SKIP' not in run.stdout
        assert all(run.stdout.count('--- PASS: '+name+' (')==1 for name in tests)
        logs[pkg]=digest(log)
    save(folder/'result.json',dict(source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
         compared_package=PINS[candidate],catalog=CONTENT,tests=TESTS,logs=logs,overlay=digest(src),
         driver=digest(Path(__file__)),channel='synthetic source checks'))


if __name__=='__main__':
    main()
