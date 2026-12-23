"""Offline independent cross-check of a completed run. No credentials, DB or network."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tests.integration import audit
from tests.recovery.restore.verify import verify
from tests.recovery.restore.timing import rows


def standard(meta):
    manifest = json.loads((ROOT/'server/content/v07.json').read_bytes())['id']
    values = dict(experience=2,gold=2,drop_percent=100,respawn_seconds=5,market_percent=100,
                  mix_percent=100,skill_percent=100,quest_percent=100,revive_gp=30)
    data = json.dumps(dict(manifest=manifest,values=values),separators=(',',':')).encode()
    assert meta['schema']==13 and meta['manifest']==manifest
    assert meta['rules_digest']==hashlib.sha256(data).hexdigest()


def process_evidence(record, event, before, ids):
    assert len(ids)==3 and len(set(ids))==3 and [s['hero']['id'] for s in before]==ids
    for key in ('before','after'):
        pids = record[key]
        assert pids==event[key] and len(pids)==len(set(pids))==2
        assert all(type(p) is int and p>1 for p in pids)
    assert all(p!=q for p,q in zip(record['before'],record['after'],strict=True))
    assert record['released']==record['aggregate']['active']==3
    assert record['ready_ms']>=record['started_ms']>0


def check(folder, meta):
    standard(meta)
    read = lambda name:json.loads((folder/(name+'.json')).read_bytes())
    result = verify(folder, audit)
    assert result==read('verified')
    completed = read('complete')
    assert completed['verified']==result and completed['recovery']==folder.name
    assert completed['logged_out']==completed['relogins']==3
    events = list(rows(folder/'events.jsonl'))
    ids = events[0]['ids']
    assert events[0]['epochs']==[1,1,1]
    reboot, = [e for e in events if e['event']=='Go and PG restarted']
    record = read('restart')
    process_evidence(record, reboot, read('before'), ids)
    assert record['snapshot']==meta['sha256'] and record['software']==meta['software_sha256']
    assert completed['at_ms']>=record['ready_ms']
    stats = record['aggregate']
    for name in ('schema','manifest','rules_version','rules_digest'):
        assert stats[name]==meta[name]
    for name in ('accounts','characters'):
        assert stats[name]==meta[name]+3
    ledger = read('ledger-after')
    for name, field in [('gold','wallet'),('bank','bank')]:
        assert stats[name]==meta[name]+sum(int(r[field]) for r in ledger.values())
    observer = ledger[ids[-1]]
    assert observer['kills']==observer['picks']==0 and not observer['trades']
    for d in read('kills-after'):
        assert all(str(s['character_id']) in ids[:2] for s in d['shares'])
    print(json.dumps(dict(result, restart_ms=record['ready_ms']-record['started_ms'],
                          wall=read('duration')['wall'], excluded=read('duration')['excluded'])))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:
        raise SystemExit('usage: review.py <evidence dir> <restored.json>, assertions required')
    check(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes()))
