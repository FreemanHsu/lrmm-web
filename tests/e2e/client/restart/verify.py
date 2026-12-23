"""Replay private evidence and hash isolated candidate backups. No HTTP, PG, service control, browser or player file."""
import argparse
from pathlib import Path
import re

from . import checks as c, linked
from ..lab import PINS, LAB, binary_for, digest
from .. import recovery
from server.acceptance.v010.audit import audit


def load(folder, stage):
    path = c.owned(folder/stage,directory=True,private=True)
    summary,ledger,extra,ops = [c.read(path,k) for k in ('summary','audit','extra','operators')]
    assert ledger==audit.read(path/'audit.json') and not audit.verify(ledger,[],fresh=True)
    assert set(extra)==set(recovery.EXTRA)|{'receipts','login_leases'}
    assert all(r['table']==k and c.HEX.fullmatch(r['sha256']) for k,r in extra.items())
    assert summary['active']==0 and summary['schema']==15 and summary['manifest']==c.CONTENT
    assert ops and all(r['linked'] for r in ops)
    return summary,ledger,extra,ops


def check_result(result, inc, old):
    assert result['action']=='auto' and result['writes']==1
    assert result['credit_seconds']==result['active']==0 and result['relogin'] is True
    assert result['old_state']==[200,401,401,401]
    assert result['auto_after'] is inc['auto'] and result['auto_before'] is not result['auto_after']
    assert all(type(result[k]) is bool for k in ('auto_before','auto_after'))
    assert old['version']==result['version_before']==result['version_after']-1==inc['version']-1
    assert inc['event']>0 and c.HEX.fullmatch(inc['request_sha256'])
    assert result['epochs']==[old['epoch'],inc['epoch'],old['epoch']+2] and inc['epoch']==old['epoch']+1
    first,second = result['saved_versions']
    assert first==inc['saved_version'] and min(first,second)>0
    assert inc['before']!=inc['after'] and result['readback']==inc['after']


def projections(folder, result, inc, old):
    audit = c.web_audit
    def check(label, version, auto):
        record = c.read(folder,label)
        proof = record['proof']
        audit.query_sql(proof)  # Validate the projection structure without running SQL.
        assert proof['actor']==audit.digest(old['cid'])
        assert proof['fields']['version']==audit.digest(version)
        assert proof['fields']['auto']==audit.digest(auto)
        return proof,audit.verify(proof,record['rows'])
    initial,left = check('entry',old['version'],result['auto_before'])
    changed,right = check('changed',inc['version'],inc['auto'])
    fresh,readback = check('readback',inc['version'],inc['auto'])
    c.verify_projection(initial,changed)
    assert changed==fresh
    audit.compare(left,inc['before'])
    audit.compare(right,inc['after'])
    audit.compare(right,readback)
    audit.compare(readback,result['readback'])


def receipts(folder, source, result, inc, old):
    expected = [source[k]['logout'] for k in ('seed','restored')]
    first,last = result['logouts']
    assert inc['logout']==first and [first['epoch'],last['epoch']]==result['epochs'][1:]
    assert [first['saved_version'],last['saved_version']]==result['saved_versions']
    assert all(c.HEX.fullmatch(row['request_sha256']) for row in (first,last))
    assert inc['request_sha256'] not in {r['request_sha256'] for r in [*expected,first,last]}
    prior = c.read(folder/'before','receipts')
    linked.match_receipts(old['cid'],expected,prior['logouts'])
    assert prior['owner']==source['owner']
    assert prior['game'] is None and prior['version']==old['version']
    assert prior['auto'] is result['auto_before'] and c.HEX.fullmatch(prior['unchanged'])
    expected.append(first)
    game = dict(epoch=inc['epoch'],version=inc['version'],request_sha256=inc['request_sha256'],
                result=c.message(inc['auto']))
    for label in ('committed','restarted','final'):
        if label=='final':
            expected.append(last)
        row = c.read(folder/label,'receipts')
        linked.match_receipts(old['cid'],expected,row['logouts'])
        assert row==dict(prior,logouts=row['logouts'],games=prior['games']+1,game=game,
                         version=inc['version'],auto=inc['auto'])


def windows(folder, meta, summary, extra):
    leases = c.read(folder,'leases')
    assert leases['leases']==extra['login_leases']['count']
    linked.quiet(c.read(folder,'drain'),leases,meta,summary)
    return leases


def match_withdraw(meta, report, final, stages):
    c.restore_name(report['source'])
    assert re.fullmatch(r'withdraw[1-9][0-9]*',report['target'])
    match_backup(meta,report,final,stages)


def match_backup(meta, report, final, stages):
    source,target=report['source'],report['target']
    if re.fullmatch(r'rc[1-9][0-9]*',source):
        c.restore_name(target)
    else:
        c.restore_name(source)
        assert re.fullmatch(r'withdraw[1-9][0-9]*',target)
    assert meta['installation']==str(LAB/source)
    assert all(isinstance(v,str) and v.isdecimal() for v in (meta['system_id'],report['system_id']))
    assert report['package']==meta['package']==PINS[report['source']]==PINS[report['target']]
    assert report['system_id']!=meta['system_id'] and report['totals']==final[0]
    assert recovery.ARCHIVE.fullmatch(report['archive']) and c.HEX.fullmatch(report['sha256'])
    assert final==stages['before']==stages['drained']
    assert final[:3]==stages['adopted'][:3]==stages['closed'][:3]
    assert stages['fallback']==stages['closed']
    ops = stages['closed'][3]
    dest = ops[-1]['dest']
    assert re.fullmatch('r[0-9a-f]{8}',dest)
    recovery.match_archive(final[3],ops,stages['adopted'][3],report['archive'],dest)


def verify(folder, withdrawal=None):
    c.directory(folder,c.OUTPUT,'restart')
    meta = c.read(folder,'run')
    installation = Path(meta['installation'])
    c.restore_name(installation.name)
    assert installation.parent==LAB and meta['package']==PINS[installation.name]
    assert meta['binary']==binary_for(meta['package']) and meta['origin']==c.BASE
    assert meta['schema']==15 and meta['catalog']==c.CONTENT
    prior = c.OUTPUT/meta['prior']
    old = c.verified_run(prior,True)
    assert digest(prior/'result.json')==meta['prior_sha256']
    source = c.read(folder,'source')
    assert digest(folder/'source.json')==meta['source_sha256']
    assert linked.source(meta,old)==source
    confirmed = c.read(prior,'confirmed')
    assert all(meta[k]==v for k,v in confirmed.items())
    assert c.read(c.OUTPUT,'restart-claim-'+prior.name)==dict(folder=folder.name)
    restart = c.read(folder,'restart')
    assert min(restart['stop_seconds'],restart['ready_seconds'])>0
    pids = restart['before']+restart['after']
    assert len(pids)==len(set(pids))==4 and min(pids)>1
    inc,result = c.read(folder,'increment'),c.read(folder,'result')
    check_result(result,inc,old)
    projections(folder,result,inc,old)
    receipts(folder,source,result,inc,old)
    before,commit,reboot,final = [load(folder,k) for k in ('before','committed','restarted','final')]
    assert before[0]['rules_digest']==meta['rules'] and commit==reboot
    leases = windows(folder/'committed',meta,commit[0],commit[2])
    for label,change in [('before',-1),('restarted',0),('final',1)]:
        assert c.read(folder/label,'leases')==dict(leases,epochs=leases['epochs']+change)
    c.difference(before,commit,increment=True)
    c.difference(reboot,final,increment=False)
    if withdrawal:
        c.directory(withdrawal,LAB,'rehearsal')
        stages = {k:load(withdrawal,k) for k in ('before','drained','closed','adopted','fallback')}
        report = c.read(withdrawal,'result')
        match_withdraw(meta,report,final,stages)
        marker = c.read(LAB,report['target']+'-source')
        assert marker=={k:report[k] for k in ('source','archive','sha256','system_id','package')}
        linked.archive(marker,meta['rules'],final[0])
        last = windows(withdrawal/'before',meta,final[0],final[2])
        assert c.read(folder/'final','leases')==last
        assert all(c.read(withdrawal/k,'leases')==last for k in stages)
    return result


if __name__=='__main__':
    c.gate()
    parser = argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--withdrawal',type=Path)
    args = parser.parse_args()
    try:
        verify(args.folder,args.withdrawal)
    except Exception as exc:
        raise SystemExit(type(exc).__name__) from None
    print('PASS restart and withdrawal' if args.withdrawal else 'PASS restart')
