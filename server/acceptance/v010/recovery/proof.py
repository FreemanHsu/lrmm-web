"""Read only the aggregate artifacts from the December 2026 recovery trials."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'audit'))
sys.path.insert(0, str(HERE.parent/'soak'))
import audit
import backup_cycle as backups

BASE = HERE.parents[3]/'var/v010'
PACKAGE = '1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3'
BINARY = '4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d'


def read(dir_name, item='report'):
    return json.loads((BASE/dir_name/(item+'.json')).read_bytes())


def check():
    old = 'upgrade-hi8iej_i'
    v = read(old)
    assert v['rollback'] and v['package']==PACKAGE and v['tables']==33
    assert v['archive']==backups.digest(BASE/'base/v09.dump')
    assert read(old,'upgrade-prior')==read(old,'after')==read(old,'rollback-prior')
    assert read(old,'replay')==dict(lookups=30,replayed=9,conflicts=9)
    assert not audit.verify(audit.read(BASE/old/'audit.json'),[])
    prior = read('workshop-zfj_h__3')
    assert prior['product']==53 and prior['upgrade']==10
    assert read('workshop-zfj_h__3','upgrades')==dict(level=10,tries=21,failures=11)
    trade = read('workshop-tob3i2mc','trade')
    assert trade['pass_trade'] and trade['upgrade']==10
    ledgers = {}
    for name in ('workbefore','workafter','traded','recovered','continued','durable'):
        j = audit.read(BASE/'s86'/(name+'.json'))
        assert not audit.verify(j,['kills','pickups','core_pickups','enhance_pity','mix_success'],True)
        ledgers[name] = j
    assert ledgers['workbefore']==ledgers['workafter']
    assert ledgers['workbefore']['stats']['operations']==93618+prior['version']
    restored = 'restore-final-5doqq0oj'
    assert ledgers['traded']==ledgers['recovered']==audit.read(BASE/restored/'ledger.json')
    assert ledgers['continued']==ledgers['durable']
    s = ledgers['traded']['stats']
    assert s['operations']==97550 and s['trade']==s['traded_items']==s['traded_pets']==1
    assert s['gp_in']-s['gp_out']==177000
    assert ledgers['continued']['stats']==dict(s,operations=97551,grants=s['grants']+1,gp_in=s['gp_in']+1000)
    delta = {k for k,h in ledgers['traded']['hashes'].items() if ledgers['continued']['hashes'][k]!=h}
    assert delta=={'progress','receipts','gp_ledger','reward_grants','character_assets'}
    source = read('observe-77aor98i')
    recovery = read('observe-r4fy8s4a')
    new = recovery.pop('continued')
    assert recovery==source and all(x['fields']==31 for x in source.values())
    assert new!=source['B'] and new['fields']==31 and read('observe-v93twith')==dict(source,B=new)
    sealed = 'sealed-v3cU7g'
    receipt = read(sealed,'receipt')
    sent = read(sealed,'verified')
    assert receipt['pkg']==PACKAGE and receipt['id']==sent['id']
    assert receipt['name']==sent['name'] and backups.NAME.fullmatch(sent['name'])
    metadata = backups.verify(BASE/sealed/sent['name'], BINARY)
    assert metadata['sha256']==sent['sha256'] and metadata['characters']==3
    assert metadata['at']==sent['at']<=metadata['completed_at']<=sent['started']<=sent['stored']<=sent['verified']
    result = read(restored,'check')
    assert result['ledger_sha256']==backups.digest(BASE/restored/'ledger.json')
    assert s==result['stats']
    print(json.dumps(dict(package=PACKAGE,tables=len(audit.TABLES),checks=len(ledgers['durable']['checks']),
        before=s['operations'],after=ledgers['durable']['stats']['operations'],delta=sorted(delta),
        fields=new['fields'],restore_seconds=result['restore_seconds'],replay=read(old,'replay'))))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('requires assertions')
    check()
