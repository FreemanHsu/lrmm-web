"""Read only the two S6 characters' fees and concurrent kill credits."""
import json
import os
import re
import subprocess

from tests.integration import audit


def query(ids):
    assert len(ids)==2 and len(set(ids))==2
    assert all(type(i) is str and re.fullmatch(r'[1-9][0-9]{0,18}',i) for i in ids)
    return """
    SELECT json_build_object('id',c.id::text,
      'fees',COALESCE((SELECT json_agg(json_build_object(
        'version',r.version,'fee',r.fee,'wallet_before',r.wallet_before,'wallet_after',r.wallet_after)
        ORDER BY r.version) FROM revival_ledger r WHERE r.character_id=c.id),'[]'),
      'kills',COALESCE((SELECT json_agg(json_build_array(k.version,k.gain) ORDER BY k.version)
        FROM (SELECT version,SUM(gp-forfeit_gp) AS gain FROM kill_settlements
          WHERE character_id=c.id GROUP BY version) k),'[]'))
    FROM characters c
    WHERE current_database()='lrmm_s1_e2e' AND c.id IN (%s) ORDER BY c.id
    """ % ','.join(ids)


def read(ids):
    sql=query(ids)
    env={k:v for k,v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS']='-c default_transaction_read_only=on'
    result=subprocess.run(['psql','-XAt','-v','ON_ERROR_STOP=1','-w','-h',str(audit.SOCKET),
        '-U','lrmm_s1','-p','55447','-d','lrmm_s1_e2e','-c',sql],
        env=env,check=True,text=True,capture_output=True,timeout=30)
    rows=[json.loads(line) for line in result.stdout.splitlines()]
    assert len(rows)==2 and {r['id'] for r in rows}==set(ids)
    return {r['id']:r for r in rows}


def verify_revivals(r,observed,book):
    """The fee applies after all same-version credits, even at net zero."""
    assert r['id']==book['id']
    credits=dict(book['kills'])
    assert len(credits)==len(book['kills']) and all(g>=0 for g in credits.values())
    messages={}
    amounts={}
    for version,result in r['operations']:
        if '已在马吉利塔复活' in result:
            assert version not in messages
            messages[version]=result
        earned=re.findall(r'获得 \d+ 经验，宠物合计 \d+，(\d+) GP',result)
        if earned:amounts[version]=sum(map(int,earned))
    assert credits==amounts
    fees=book['fees']
    versions=[row['version'] for row in fees]
    assert versions==sorted(messages)==[event['version'] for event in observed]
    gp={row['version']:row for row in r['gp']}
    assert len(gp)==len(r['gp'])
    charged=set()
    for row,event in zip(fees,observed):
        v,fee,before,after=(row[k] for k in ('version','fee','wallet_before','wallet_after'))
        result=messages[v]
        assert event['result']==result and f'已在马吉利塔复活，支付 {fee} GP，经验、物品与宠物保留' in result
        assert event['gold']==after and event['fee']==fee
        prior=max((version for version in gp if version<v),default=None)
        wallet=gp[prior]['balance_after'] if prior is not None else 0
        assert before==wallet+credits.get(v,0)
        assert fee==min(30,before//2) and before-fee==after
        if after==wallet:
            assert v not in gp
        else:
            assert v in gp,('missing revival GP change',v)
            change=gp[v]
            assert change['reason']=='revival' and change['delta']==after-wallet
            assert (change['balance_before'],change['balance_after'])==(wallet,after)
            charged.add(v)
    assert charged=={v for v,row in gp.items() if row['reason']=='revival'}
