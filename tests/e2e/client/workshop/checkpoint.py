"""Read-only verification for a craft interrupted immediately after equipping."""
import json

from ..progression.main import owner
from tests.recovery.restore.run import owned


def parse(rows):
    first=rows[0]
    assert first['event']=='entered' and first['player']=='A' and first['epoch']==1
    assert first['cid'].isascii() and first['cid'].isdecimal()
    mined,=[x for x in rows if x['event']=='mined']
    assert mined['ore']>=84 and mined['kills']>0
    craft,=[x for x in rows if x['event']=='craft']
    upgrades=[x for x in rows if x['event']=='enhance']
    assert rows[-1] is upgrades[-1] and upgrades[-1]['offer']['next']==10
    assert '强化成功' in upgrades[-1]['receipt']['result']
    assert not any(x['event']=='mix' for x in rows)
    failures=sum('失败' in x['receipt']['result'] for x in upgrades)
    assert len(upgrades)==10+failures
    drops=[x for x in rows if x['event']=='lost-response']
    series=[(x['receipt']['version'],x['receipt']['request_id'],x['receipt']['result'])
            for x in [craft,*upgrades]]
    assert len(set(x[1] for x in series))==len(series)
    assert all(v==series[0][0]+i for i,(v,_,_) in enumerate(series))
    assert [(x['version'],x['request_id']) for x in drops]==[
        (x['receipt']['version'],x['receipt']['request_id']) for x in [craft,*upgrades]
        if x['receipt'].get('replayed')]
    return first,mined,rows[-1],len(upgrades),failures,len(drops),series


def load(site,player,prior):
    assert not (prior/'result.json').exists() and not (prior/'owner.json').exists()
    owned(prior/'helmet.png')
    rows=list(map(json.loads,owned(prior/'work.jsonl').read_bytes().splitlines()))
    *data,series=parse(rows)
    cid=data[0]['cid']
    who,=site.query(f"""select json_build_object('epoch',l.epoch,'id',c.id::text,
        'version',a.state->'version') from login_leases l join characters c using(account)
        join character_assets a on a.character_id=c.id
        where encode(sha256(convert_to(l.account,'UTF8')),'hex')='{owner(player)}'
        and not l.disabled and (l.expires_at is null or l.expires_at<now())""")
    assert who==dict(epoch=1,id=cid,version=series[-1][0]+1)
    receipts=site.query(f"""select json_build_array(version,request_id,result) from receipts
        where character_id={cid} and kind='game' and version>={series[0][0]} order by version""")
    assert [tuple(r) for r in receipts[:-1]]==series
    assert receipts[-1][0]==who['version'] and receipts[-1][2]=='已装备棉质头罩'
    return data
