"""Read-only checkpoints and second-restore comparison for the single S8-E trio."""
import json
import os
from pathlib import Path
import re
import sys
from types import SimpleNamespace

from run import BASELINE, PROFILE, RECOVERY, ROOT, Recovery, digest, owned
sys.path.insert(0,str(ROOT))
from server.acceptance import audit
from server.acceptance.s7c.browser import settlements_sql
from server.acceptance.s8e.awards import check
from server.acceptance.s8e.review import standard


def database(path,folder):
    assert __debug__ and RECOVERY.fullmatch(path)
    assert folder.parent==ROOT/'var/s8' and re.fullmatch('new-[0-9a-f]{24}',folder.name)
    owned(folder,directory=True,private=True)
    root = owned(Path(path),directory=True,private=True)
    profile = owned(root/PROFILE,directory=True,private=True)
    meta = json.loads(owned(profile/'restored.json',private=True).read_bytes())
    standard(meta)
    assert digest(owned(root/'lrmm'))==meta['software_sha256']
    marker = owned(profile/'cluster.id').read_text().split()
    assert len(marker)==2 and marker[0]==path and marker[1].isdecimal()
    binpath = Path(owned(profile/'pgbin').read_text().strip()).resolve(strict=True)
    db = SimpleNamespace(root=root,data=owned(profile/'data',directory=True,private=True),
        SOCKET=owned(profile/'socket',directory=True,private=True),
        system_id=marker[1],psql=owned(binpath/'psql'))
    return db,meta


def compare(path,folder):
    db,meta = database(path,folder)
    profile = db.root/PROFILE
    with (folder/'events.jsonl').open() as f:
        start = json.loads(next(f))
    ids = start['ids']
    assert start['event']=='fresh trio' and len(set(ids))==3
    claim = profile/'acceptance.claim'
    if claim.exists():
        assert json.loads(owned(claim,private=True).read_bytes())['evidence']==folder.name
    else:
        assert (folder/'complete.json').is_file()
    sql = ';\n'.join([BASELINE,audit.accounts_sql(ids,recovered=True),settlements_sql(ids,recovered=True)])
    stats,*rows = Recovery.query(db,sql)
    standard(stats)
    ledger = {r['id']:r for r in rows[:3]}
    kills = rows[3:]
    assert list(ledger)==ids and stats['rules_version']==meta['rules_version']
    audit.check(ledger)
    summary = check(ledger,kills)
    if (folder/'complete.json').is_file():
        assert stats['active']==0
        for key in ('ledger','kills'):
            actual = ledger if key=='ledger' else kills
            assert actual==json.loads((folder/(key+'-after.json')).read_bytes()), key
        record = json.loads((folder/'restart.json').read_bytes())
        assert stats == dict(record['aggregate'],active=0)
        if not claim.exists():
            assert all(meta[key]==v for key,v in stats.items() if key!='active')
        print('complete ledger and death comparison OK')
    print(json.dumps(dict(summary,active_leases=stats['active'],level=ledger[ids[0]]['level'])))


if __name__=='__main__':
    os.umask(0o077)
    compare(sys.argv[1],Path(sys.argv[2]))
