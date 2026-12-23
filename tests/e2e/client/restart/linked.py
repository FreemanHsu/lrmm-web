"""Link the two prior sessions, backups, receipt order and the stopped windows."""
import re
from pathlib import Path

from . import checks as c
from .. import recovery
from ..extension.evidence import revision
from ..lab import binary_for, digest
from ..progression import verify as progression


def archive(marker, rules, totals=None):
    source = marker['source']
    assert source in c.PINS and re.fullmatch(r'(rc|restore)[1-9][0-9]*',source)
    assert recovery.ARCHIVE.fullmatch(marker['archive'])
    path = c.owned(c.LAB/source/'var/s1/candidate/backups'/marker['archive'],directory=True)
    meta = c.read(path,'metadata')
    assert meta['name']==marker['archive'] and meta['database']=='lrmm_s1_candidate'
    assert meta['software_sha256']==binary_for(marker['package']) and marker['package']==c.PINS[source]
    assert meta['manifest']==c.CONTENT and meta['schema']==15
    assert meta['rules_digest']==rules==revision(meta['rules_version'],c.CONTENT)['digest']
    assert marker['sha256']==meta['sha256']==digest(c.owned(path/'database.dump',private=True))
    if totals is not None:
        assert all(meta[k]==v for k,v in totals.items() if k!='active')
    return digest(path/'metadata.json')


def request_hash(rid):
    assert re.fullmatch('[a-zA-Z0-9_-]{1,80}',rid)
    return c.fingerprint(rid)


def session(folder, actor):
    files = progression.evidence(folder)
    assert c.read(folder,'seal')==files
    required = {'saved.json','confirmed.json','initial.json','final.json','run.json','result.json','network.jsonl'}
    if actor['mode']=='restored':
        required.update(('duration.json','restore.json','activity.jsonl','events.jsonl','levels.jsonl'))
    assert required<=files.keys()
    saved = c.read(folder,'saved')
    assert saved['revoked'] is True and saved['epoch']==actor['epoch'] and saved['cid']==actor['cid']
    assert saved['asset_version']==actor['version'] and saved['saved_version']>=saved['session_version']>0
    assert saved['request_id']==progression.logout_id(folder)
    return dict(folder=folder.name,files=files,seal=digest(folder/'seal.json'),
                logout=receipt(saved['epoch'],saved['request_id'],saved['saved_version']))


def receipt(epoch, rid, version):
    assert type(epoch) is int and epoch>0 and type(version) is int and version>0
    return dict(epoch=epoch,request_sha256=request_hash(rid),saved_version=version)


def source(meta, actor):
    target = Path(meta['installation']).name
    c.restore_name(target)
    assert meta['installation']==str(c.LAB/target) and meta['package']==c.PINS[target]
    folder = c.directory(c.OUTPUT/meta['prior'],c.OUTPUT,'progression')
    restore = c.read(folder,'restore')
    marker = c.read(c.LAB,target+'-source')
    assert marker=={k:restore[k] for k in ('source','archive','sha256','system_id','package')}
    assert re.fullmatch(r'rc[1-9][0-9]*',marker['source'])
    assert marker['system_id']==meta['system_id']!=restore['source_system_id']
    assert marker['package']==meta['package']
    seed = c.directory(c.OUTPUT/restore['prior'],c.OUTPUT,'progression')
    prior = c.verified_run(seed,False)
    assert prior['cid']==actor['cid'] and prior['epoch']==restore['epoch']==actor['epoch']-1
    assert c.read(seed,'final')['assets']==restore['saved']==c.read(folder,'initial')['assets']
    for path,name,cluster in [(seed,marker['source'],restore['source_system_id']),(folder,target,meta['system_id'])]:
        proof = dict(package=meta['package'],binary=binary_for(meta['package']),installation=str(c.LAB/name),
                     system_id=cluster,catalog=c.CONTENT,origin=c.BASE,schema=15)
        assert c.read(path,'confirmed')==proof
        run = c.read(path,'run')
        assert all(run[k]==v for k,v in proof.items()) and run['rules_digest']==meta['rules']
    owner = c.read(seed,'run')['owner']
    assert c.HEX.fullmatch(owner) and owner==c.read(folder,'run')['owner']
    first = session(seed,prior)
    assert restore['seed_sha256']==first['seal']
    return dict(owner=owner,seed=first,restored=session(folder,actor),marker=digest(c.LAB/(target+'-source.json')),
                metadata=archive(marker,meta['rules']),dump=marker['sha256'])


def receipt_query(cid, expected):
    # A logout has no character_id. Resolve it through the preceding select on
    # this same account and epoch. Never read the raw account or request body.
    assert re.fullmatch(r'[1-9][0-9]{0,18}',cid)
    epochs = [r['epoch'] for r in expected]
    assert all(type(n) is int and n>0 for n in epochs) and epochs==sorted(set(epochs)) and epochs
    return f"""SELECT json_build_object('epoch',r.epoch,'saved_version',r.version,
        'request_sha256',encode(sha256(convert_to(r.request_id,'UTF8')),'hex'),
        'selected',(SELECT s.character_id::text FROM receipts s WHERE s.account=r.account
                    AND s.epoch=r.epoch AND s.kind='select' AND s.sequence_no<r.sequence_no),
        'last',NOT EXISTS(SELECT 1 FROM receipts n WHERE n.account=r.account
                          AND n.epoch=r.epoch AND n.sequence_no>r.sequence_no))
      FROM characters c JOIN receipts r ON r.account=c.account
      WHERE c.id={cid} AND r.kind='logout' AND r.epoch IN ({','.join(map(str,epochs))})
      ORDER BY r.sequence_no"""


def match_receipts(cid, expected, rows):
    assert len({r['request_sha256'] for r in expected})==len(expected)
    assert rows==[dict(r,selected=cid,last=True) for r in expected]


def quiet(record, leases, meta, summary):
    assert record['role']=='viewer' and record['package']==meta['package'] and record['system_id']==meta['system_id']
    assert record['rules_digest']==meta['rules']==summary['rules_digest']
    assert record['rules_version']==summary['rules_version']
    assert record['leases']==leases and leases['unreleased']==summary['active']==0
    assert all(type(leases[k]) is int and leases[k]>=0 for k in ('leases','unreleased','epochs'))
    first,second = record['windows']
    assert 0<record['started_ms']<first['start_ms'] and first['end_ms']==second['start_ms']
    for window in (first,second):
        assert 1500<=window['end_ms']-window['start_ms']<=2500
        assert all(type(window[k]) is int and window[k]==0 for k in ('online','pending_max','truncated','overflow'))
